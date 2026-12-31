
import os
import tempfile

from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from tools.gmail_config import (
    GMAIL_CREDENTIALS_DIR,
    GMAIL_CREDENTIALS_FILE,
    GMAIL_TOKEN_FILE,
    GMAIL_SCOPES,
    GMAIL_API_SERVICE,
    GMAIL_API_VERSION
)


def save_gmail_token(credentials):
    """
    Save OAuth tokens securely.
    """

    GMAIL_CREDENTIALS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    os.chmod(GMAIL_CREDENTIALS_DIR, 0o700)

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            dir=GMAIL_CREDENTIALS_DIR,
            delete=False
        ) as temp_file:

            temp_path = temp_file.name

            os.chmod(temp_path, 0o600)

            temp_file.write(credentials.to_json())

        os.replace(temp_path, GMAIL_TOKEN_FILE)

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)


def get_gmail_credentials():
    """
    Load, refresh or generate Gmail credentials.
    """

    credentials = None

    # Load existing token
    if GMAIL_TOKEN_FILE.is_file():

        credentials = (
            Credentials.from_authorized_user_file(
                str(GMAIL_TOKEN_FILE),
                GMAIL_SCOPES
            )
        )

    # Return valid credentials
    if credentials and credentials.valid:
        return credentials

    # Refresh expired credentials
    if (
        credentials
        and credentials.expired
        and credentials.refresh_token
    ):
        try:
            credentials.refresh(Request())

            save_gmail_token(credentials)

            return credentials

        except RefreshError:
            credentials = None

    # First-time authorization
    if not GMAIL_CREDENTIALS_FILE.is_file():
        raise FileNotFoundError(
            "Gmail credentials.json file not found."
        )

    flow = InstalledAppFlow.from_client_secrets_file(
        str(GMAIL_CREDENTIALS_FILE),
        GMAIL_SCOPES
    )

    credentials = flow.run_local_server(
        port=0,
        access_type="offline",
        prompt="consent"
    )

    save_gmail_token(credentials)

    return credentials


def get_gmail_service():
    """
    Create an authenticated Gmail API service.
    """

    credentials = get_gmail_credentials()

    service = build(
        GMAIL_API_SERVICE,
        GMAIL_API_VERSION,
        credentials=credentials,
        cache_discovery=False
    )

    return service


def get_gmail_authentication_status():
    """
    Verify Gmail API connectivity.
    """

    service = get_gmail_service()

    service.users().getProfile(
        userId="me"
    ).execute()

    return {
        "status": "success",
        "authenticated": True,
        "token_available": GMAIL_TOKEN_FILE.is_file(),
        "access_mode": "read_and_compose",
        "message": "Gmail authentication successful."
    }
