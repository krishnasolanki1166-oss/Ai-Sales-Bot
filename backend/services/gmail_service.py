from __future__ import annotations

import base64
import logging
from datetime import datetime, timezone
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config import get_settings
from utils.gmail_oauth import oauth_setup_instructions, resolve_redirect_uri
from utils.oauth_state_store import load_flow_state, save_flow_state
from utils.email_parser import (
    decode_message_body,
    extract_company,
    extract_phone,
    parse_sender,
)

logger = logging.getLogger(__name__)
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.labels",
]


class GmailService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._service = None

    @property
    def is_configured(self) -> bool:
        return self.settings.gmail_oauth_configured

    @property
    def is_authenticated(self) -> bool:
        return Path(self.settings.gmail_token_path).exists() and self._get_credentials() is not None

    def get_redirect_uri(self) -> str:
        return resolve_redirect_uri(self.settings)

    def get_oauth_setup(self) -> dict:
        return oauth_setup_instructions(self.settings)

    def get_auth_url(self) -> tuple[str, str]:
        redirect_uri = self.get_redirect_uri()
        flow = self._create_flow()
        auth_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent",
        )
        save_flow_state(state, flow, redirect_uri)
        logger.info(
            "Gmail OAuth started redirect_uri=%s client must register this URI in Google Cloud",
            redirect_uri,
        )
        return auth_url, state

    def handle_oauth_callback(self, code: str, state: str) -> None:
        stored = load_flow_state(state)
        if stored is None:
            raise ValueError(
                "OAuth session expired or invalid. Click Connect Gmail again and "
                "complete sign-in within 10 minutes."
            )

        flow = self._create_flow()
        code_verifier = stored.get("code_verifier")
        if code_verifier:
            flow.fetch_token(code=code, code_verifier=code_verifier)
        else:
            flow.fetch_token(code=code)
        creds = flow.credentials
        token_path = Path(self.settings.gmail_token_path)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json())
        self._service = None
        logger.info("Gmail OAuth token saved")

    def _create_flow(self) -> Flow:
        if not self.is_configured:
            raise FileNotFoundError(
                "Gmail OAuth not configured. Add backend/credentials.json "
                "or set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env"
            )

        redirect_uri = self.get_redirect_uri()
        cred_path = Path(self.settings.gmail_credentials_path)

        if cred_path.exists():
            return Flow.from_client_secrets_file(
                str(cred_path),
                scopes=SCOPES,
                redirect_uri=redirect_uri,
            )

        client_config = {
            "web": {
                "client_id": self.settings.google_client_id,
                "client_secret": self.settings.google_client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [redirect_uri],
            }
        }
        return Flow.from_client_config(
            client_config,
            scopes=SCOPES,
            redirect_uri=redirect_uri,
        )

    def _get_credentials(self) -> Credentials | None:
        token_path = Path(self.settings.gmail_token_path)
        if not token_path.exists():
            return None
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            token_path.write_text(creds.to_json())
        if not creds or not creds.valid:
            return None
        return creds

    def _get_service(self):
        if self._service is not None:
            return self._service
        creds = self._get_credentials()
        if not creds:
            raise RuntimeError("Gmail not authenticated. Complete OAuth flow first.")
        self._service = build("gmail", "v1", credentials=creds, cache_discovery=False)
        return self._service

    def _get_label_id(self, label_name: str) -> str | None:
        service = self._get_service()
        result = service.users().labels().list(userId="me").execute()
        for label in result.get("labels", []):
            if label.get("name", "").lower() == label_name.lower():
                return label["id"]
        return None

    def fetch_leads_from_label(self, max_results: int = 50) -> list[dict[str, Any]]:
        service = self._get_service()
        label_id = self._get_label_id(self.settings.gmail_leads_label)
        if not label_id:
            raise ValueError(
                f'Gmail label "{self.settings.gmail_leads_label}" not found. '
                "Create the label and apply it to inbound lead emails."
            )

        query = f"label:{self.settings.gmail_leads_label}"
        response = (
            service.users()
            .messages()
            .list(userId="me", labelIds=[label_id], q=query, maxResults=max_results)
            .execute()
        )

        messages = response.get("messages", [])
        leads: list[dict[str, Any]] = []

        for msg_ref in messages:
            try:
                parsed = self._parse_message(service, msg_ref["id"])
                if parsed:
                    leads.append(parsed)
            except HttpError as exc:
                logger.warning("Failed to parse message %s: %s", msg_ref.get("id"), exc)

        return leads

    def _parse_message(self, service, message_id: str) -> dict[str, Any] | None:
        msg = (
            service.users()
            .messages()
            .get(userId="me", id=message_id, format="full")
            .execute()
        )
        headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
        from_header = headers.get("from", "")
        subject = headers.get("subject", "")
        sender_name, email = parse_sender(from_header)
        if not email:
            return None

        body = decode_message_body(msg.get("payload", {}))
        phone = extract_phone(body)
        company = extract_company(body, email)

        internal_date = msg.get("internalDate")
        received_at = None
        if internal_date:
            received_at = datetime.fromtimestamp(
                int(internal_date) / 1000, tz=timezone.utc
            )

        return {
            "gmail_message_id": message_id,
            "gmail_thread_id": msg.get("threadId"),
            "sender_name": sender_name,
            "email": email,
            "company": company,
            "phone": phone,
            "subject": subject,
            "message_body": body,
            "received_at": received_at,
        }

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        *,
        thread_id: str | None = None,
    ) -> str:
        service = self._get_service()
        message = MIMEText(body)
        message["to"] = to
        message["subject"] = subject
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        payload: dict[str, Any] = {"raw": raw}
        if thread_id:
            payload["threadId"] = thread_id

        sent = (
            service.users()
            .messages()
            .send(userId="me", body=payload)
            .execute()
        )
        logger.info("Email sent to %s, message id %s", to, sent.get("id"))
        return sent.get("id", "")
