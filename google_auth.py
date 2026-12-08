"""Load Google credentials for the gmail-calendar MCP server.

Secrets are NEVER stored in this project. They live in a private folder whose
path is given by the environment variable GOOGLE_PRIVATE_DIR:

    $GOOGLE_PRIVATE_DIR/
        client_secret_*.json   <- OAuth "Desktop app" client from Google Cloud
        token.json             <- access/refresh token, created by authorize.py

The server itself never opens a browser. If there is no valid token, it tells
the user to run `uv run authorize.py` once.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# gmail.modify = read + create drafts (the server exposes no send/delete tool).
# calendar     = read + create events.
SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/calendar",
]

TIME_ZONE = "Asia/Jerusalem"


def private_dir() -> Path:
    """Return the private secrets folder from GOOGLE_PRIVATE_DIR."""
    value = os.environ.get("GOOGLE_PRIVATE_DIR")
    if not value:
        raise RuntimeError(
            "GOOGLE_PRIVATE_DIR is not set. Point it to the folder that holds "
            "client_secret_*.json and token.json."
        )
    folder = Path(value).expanduser()
    if not folder.is_dir():
        raise RuntimeError(f"GOOGLE_PRIVATE_DIR must be a folder, got: {folder}")
    return folder


def client_secret_file() -> Path:
    """Find the OAuth client file (client_secret*.json) in the private folder."""
    matches = sorted(private_dir().glob("client_secret*.json"))
    if not matches:
        raise RuntimeError("No client_secret*.json found in GOOGLE_PRIVATE_DIR.")
    return matches[0]


def token_file() -> Path:
    return private_dir() / "token.json"


def load_credentials() -> Credentials:
    """Load token.json, refreshing it if needed. Never opens a browser."""
    path = token_file()
    if not path.exists():
        raise RuntimeError(
            "token.json not found. Run `uv run authorize.py` once to sign in."
        )
    creds = Credentials.from_authorized_user_file(str(path), SCOPES)
    if creds.valid:
        return creds
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        path.write_text(creds.to_json())
        return creds
    raise RuntimeError("token.json is invalid. Run `uv run authorize.py` again.")


@lru_cache(maxsize=1)
def gmail_service():
    return build("gmail", "v1", credentials=load_credentials(), cache_discovery=False)


@lru_cache(maxsize=1)
def calendar_service():
    return build("calendar", "v3", credentials=load_credentials(), cache_discovery=False)
