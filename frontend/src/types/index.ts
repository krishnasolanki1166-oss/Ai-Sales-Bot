export interface Lead {
  id: number;
  gmail_message_id: string | null;
  sender_name: string;
  email: string;
  company: string | null;
  phone: string | null;
  subject: string;
  message_body: string;
  status: string;
  ai_summary: string | null;
  consent_confirmed: boolean;
  lead_origin?: string;
  source_channel?: string | null;
  score?: number;
  intent_needs?: string | null;
  outreach_status?: string;
  is_test_lead?: boolean;
  received_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface LeadListResponse {
  items: Lead[];
  total: number;
}

export interface EmailDraft {
  id: number;
  lead_id: number;
  subject: string;
  body: string;
  draft_type: string;
  status: string;
  created_at: string;
  sent_at: string | null;
}

export interface CallLog {
  id: number;
  lead_id: number;
  outcome: string;
  notes: string;
  script: string | null;
  user_initiated: boolean;
  called_at: string;
}

export interface FollowUpTask {
  id: number;
  lead_id: number | null;
  title: string;
  description: string;
  due_at: string | null;
  status: string;
  priority: string;
  created_at: string;
  completed_at: string | null;
}

export interface Analytics {
  total_leads: number;
  leads_with_phone: number;
  leads_by_status: Record<string, number>;
  emails_sent: number;
  drafts_pending: number;
  calls_logged: number;
  tasks_open: number;
  tasks_completed: number;
  conversion_rate: number;
}

export interface GmailStatus {
  configured: boolean;
  authenticated: boolean;
  leads_label: string;
  setup_hint?: string | null;
  redirect_uri?: string;
  oauth_client_type?: string | null;
  redirect_uris_in_credentials?: string[];
  google_console_steps?: string[];
  client_id_hint?: string | null;
}
