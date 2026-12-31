
import re

from tools.gmail_content_tools import get_full_email

from tools.gmail_text_processor import get_clean_email_text


MONTH_PATTERN = (
    r"(?:January|February|March|April|May|June|"
    r"July|August|September|October|November|December|"
    r"Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)"
)

DATE_PATTERN = (
    rf"\b(?:"
    rf"{MONTH_PATTERN}\s+\d{{1,2}}"
    rf"(?:st|nd|rd|th)?(?:,?\s+\d{{4}})?"
    rf"|\d{{1,2}}(?:st|nd|rd|th)?\s+"
    rf"{MONTH_PATTERN}(?:,?\s+\d{{4}})?"
    rf"|\d{{4}}-\d{{2}}-\d{{2}}"
    rf"|\d{{1,2}}[/-]\d{{1,2}}[/-]\d{{2,4}}"
    rf")\b"
)

TIME_PATTERN = (
    r"\b(?:"
    r"(?:0?[1-9]|1[0-2])"
    r"(?::[0-5]\d)?\s*(?:AM|PM)"
    r"|(?:[01]?\d|2[0-3]):[0-5]\d"
    r")(?:\s+(?:IST|UTC|GMT|EST|EDT|PST|PDT))?\b"
)

EMAIL_PATTERN = (
    r"\b[A-Za-z0-9._%+-]+"
    r"@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
)

URL_PATTERN = r"https?://[^\s<>\"']+"

PHONE_PATTERN = (
    r"(?<!\w)(?:\+91[\s-]?)?"
    r"[6-9]\d{4}[\s-]?\d{5}(?!\w)"
)

ACTION_PATTERN = (
    r"\b(?:please|kindly|required to|"
    r"must|action required|respond|"
    r"confirm|submit|complete|share|"
    r"upload|provide|register|attend|"
    r"reply|acknowledge)\b"
)

DEADLINE_PATTERN = (
    r"\b(?:deadline|due date|"
    r"before|no later than|"
    r"on or before|last date|"
    r"within|by)\b"
)


def unique_values(values):

    result = []

    seen = set()

    for value in values:

        value = value.strip()

        key = value.lower()

        if value and key not in seen:

            result.append(value)

            seen.add(key)

    return result


def validate_text(text):

    if not isinstance(text, str):

        raise ValueError("Invalid email text.")

    return text


def extract_dates(text):

    text = validate_text(text)

    return unique_values(
        re.findall(
            DATE_PATTERN,
            text,
            flags=re.IGNORECASE
        )
    )


def extract_times(text):

    text = validate_text(text)

    return unique_values(
        re.findall(
            TIME_PATTERN,
            text,
            flags=re.IGNORECASE
        )
    )


def extract_email_addresses(text):

    text = validate_text(text)

    return unique_values(
        re.findall(EMAIL_PATTERN, text)
    )


def extract_urls(text):

    text = validate_text(text)

    urls = re.findall(
        URL_PATTERN,
        text,
        flags=re.IGNORECASE
    )

    return unique_values([
        url.rstrip(".,;:!?)]}")
        for url in urls
    ])


def extract_phone_numbers(text):

    text = validate_text(text)

    return unique_values(
        re.findall(PHONE_PATTERN, text)
    )


def split_email_sentences(text):

    text = validate_text(text)

    sentences = re.split(
        r"(?<=[.!?])\s+|\n+",
        text
    )

    return [
        sentence.strip()
        for sentence in sentences
        if sentence.strip()
    ]


def extract_action_items(text):

    sentences = split_email_sentences(text)

    actions = []

    for sentence in sentences:

        if re.search(
            ACTION_PATTERN,
            sentence,
            flags=re.IGNORECASE
        ):

            actions.append(sentence)

    return unique_values(actions)[:20]


def extract_deadlines(text):

    sentences = split_email_sentences(text)

    deadlines = []

    for sentence in sentences:

        has_deadline_keyword = re.search(
            DEADLINE_PATTERN,
            sentence,
            flags=re.IGNORECASE
        )

        has_date = bool(extract_dates(sentence))

        has_time = bool(extract_times(sentence))

        has_duration = re.search(
            r"\b\d+\s+(?:hours?|days?|weeks?)\b",
            sentence,
            flags=re.IGNORECASE
        )

        has_relative_date = re.search(
            r"\b(?:today|tomorrow|tonight)\b",
            sentence,
            flags=re.IGNORECASE
        )

        if has_deadline_keyword and (
            has_date
            or has_time
            or has_duration
            or has_relative_date
        ):

            deadlines.append(sentence)

    return unique_values(deadlines)[:20]


def extract_important_information(email):
    """
    Extract important information locally.
    """

    cleaned_email = get_clean_email_text(email)

    text = cleaned_email["cleaned_text"]

    if not text.strip():

        raise ValueError(
            "No readable email content found."
        )

    dates = extract_dates(text)

    times = extract_times(text)

    email_addresses = extract_email_addresses(text)

    urls = extract_urls(text)

    phone_numbers = extract_phone_numbers(text)

    action_items = extract_action_items(text)

    deadlines = extract_deadlines(text)

    return {
        "status": "success",
        "tool": "gmail_information_extraction",
        "message_id": email.get("message_id"),
        "subject": email.get("subject", ""),
        "sender": email.get("sender", ""),
        "information": {
            "dates": dates,
            "times": times,
            "email_addresses": email_addresses,
            "phone_numbers": phone_numbers,
            "urls": urls,
            "action_items": action_items,
            "deadlines": deadlines
        },
        "has_action_items": bool(action_items),
        "has_deadlines": bool(deadlines),
        "has_attachments": email.get(
            "has_attachments", False
        ),
        "attachment_count": email.get(
            "attachment_count", 0
        ),
        "content_source": cleaned_email["source"],
        "content_truncated": cleaned_email["truncated"],
        "extraction_method": "rule_based",
        "requires_user_verification": True,
        "external_llm_used": False,
        "content_is_untrusted": True
    }


def extract_information_by_id(message_id):

    email = get_full_email(message_id)

    return extract_important_information(email)


def get_information_extraction_capabilities():

    return {
        "date_extraction": True,
        "time_extraction": True,
        "email_address_extraction": True,
        "indian_phone_number_extraction": True,
        "url_extraction": True,
        "action_item_extraction": True,
        "deadline_extraction": True,
        "extraction_method": "rule_based",
        "external_llm_required": False
    }
