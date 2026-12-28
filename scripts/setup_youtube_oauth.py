"""One-time helper to authorize your YouTube channel and get a Refresh Token.

Usage (on your Windows/Mac/Linux PC):
  1. Download OAuth Desktop client JSON from Google Cloud Console -> save as client_secret.json
  2. Run: python scripts/setup_youtube_oauth.py
  3. Sign in with your YouTube channel Google Account in the browser window
  4. Copy the printed values into .env or GitHub Repository Secrets
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main() -> None:
    secret_path = Path("client_secret.json")
    if not secret_path.exists():
        print("ERROR: 'client_secret.json' not found in the current folder.")
        print("Download it from Google Cloud Console -> APIs & Services -> Credentials -> OAuth 2.0 Client ID (Desktop).")
        sys.exit(1)

    flow = InstalledAppFlow.from_client_secrets_file(str(secret_path), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")

    raw = json.loads(secret_path.read_text(encoding="utf-8"))
    info = raw.get("installed") or raw.get("web") or {}

    print("\n=== COPY THESE INTO .env OR GITHUB REPOSITORY SECRETS ===")
    print(f"YOUTUBE_CLIENT_ID={info.get('client_id', '')}")
    print(f"YOUTUBE_CLIENT_SECRET={info.get('client_secret', '')}")
    print(f"YOUTUBE_REFRESH_TOKEN={creds.refresh_token}")
    print("=========================================================\n")


if __name__ == "__main__":
    main()
