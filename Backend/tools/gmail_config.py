
from pathlib import Path


# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent


# Gmail credentials directory
GMAIL_CREDENTIALS_DIR = BASE_DIR / "gmail_credentials"


# OAuth credentials file
GMAIL_CREDENTIALS_FILE = (
    GMAIL_CREDENTIALS_DIR / "credentials.json"
)


# OAuth token file
GMAIL_TOKEN_FILE = (
    GMAIL_CREDENTIALS_DIR / "token.json"
)


# Gmail OAuth permissions
GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose"
]


# Gmail API configuration
GMAIL_API_SERVICE = "gmail"
GMAIL_API_VERSION = "v1"


def get_gmail_configuration():
    """
    Return Gmail configuration status
    without exposing sensitive credentials.
    """

    return {
        "service": GMAIL_API_SERVICE,
        "version": GMAIL_API_VERSION,
        "credentials_available": (
            GMAIL_CREDENTIALS_FILE.is_file()
        ),
        "token_available": (
            GMAIL_TOKEN_FILE.is_file()
        ),
        "scopes": GMAIL_SCOPES,
        "access_mode": "read_and_compose"
    }
