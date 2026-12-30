import os
import requests
from dotenv import load_dotenv

load_dotenv()

key = os.getenv("OPENROUTER_API_KEY")

print("KEY FOUND:", bool(key))

response = requests.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json"
    },
    json={
        "model": "openai/gpt-4.1-mini",
        "messages": [
            {
                "role": "user",
                "content": "Say hello"
            }
        ]
    }
)

print(response.status_code)
print(response.text)