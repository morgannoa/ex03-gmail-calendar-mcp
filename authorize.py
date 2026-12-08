"""One-time sign-in: opens the browser, asks for consent, saves token.json.

Run once (and again if the token expires - in Google "Testing" mode refresh
tokens expire after 7 days):

    GOOGLE_PRIVATE_DIR=~/secrets/gmail-mcp uv run authorize.py

token.json is written next to the client file, inside GOOGLE_PRIVATE_DIR,
never inside this project. Nothing secret is printed.
"""

from google_auth_oauthlib.flow import InstalledAppFlow

from google_auth import SCOPES, client_secret_file, token_file


def main() -> None:
    flow = InstalledAppFlow.from_client_secrets_file(str(client_secret_file()), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent")
    token_file().write_text(creds.to_json())
    token_file().chmod(0o600)
    print(f"Signed in. Token saved to: {token_file()}")


if __name__ == "__main__":
    main()
