
from tools.gmail_content_tools import get_full_email

from tools.gmail_search_tools import search_emails

from tools.gmail_text_processor import get_clean_email_text

from tools.summarization_tools import (
    generate_configurable_summary
)


SUPPORTED_SUMMARY_TYPES = {
    "short",
    "medium",
    "detailed"
}

MAX_EMAILS_PER_REQUEST = 10


def validate_summary_type(summary_type):

    if not isinstance(summary_type, str):
        raise ValueError("Invalid summary type.")

    summary_type = summary_type.strip().lower()

    if summary_type not in SUPPORTED_SUMMARY_TYPES:

        raise ValueError(
            "Summary type must be short, medium or detailed."
        )

    return summary_type


def summarize_email(
    email,
    summary_type="medium"
):
    """
    Generate a local extractive email summary.
    """

    summary_type = validate_summary_type(
        summary_type
    )

    cleaned_email = get_clean_email_text(email)

    text = cleaned_email["cleaned_text"]

    if not text.strip():

        raise ValueError(
            "No readable email content found."
        )

    summary_result = generate_configurable_summary(
        text=text,
        summary_type=summary_type
    )

    return {
        "status": "success",
        "tool": "gmail_summarization",
        "message_id": email.get("message_id"),
        "subject": email.get("subject", ""),
        "sender": email.get("sender", ""),
        "date": email.get("date", ""),
        "summary_type": summary_type,
        "summary_result": summary_result,
        "original_word_count": cleaned_email[
            "word_count"
        ],
        "content_source": cleaned_email["source"],
        "content_truncated": cleaned_email[
            "truncated"
        ],
        "has_attachments": email.get(
            "has_attachments", False
        ),
        "attachment_count": email.get(
            "attachment_count", 0
        ),
        "summarization_method": "extractive",
        "external_llm_used": False,
        "content_is_untrusted": True
    }


def summarize_email_by_id(
    message_id,
    summary_type="medium"
):
    """
    Retrieve and summarize an email by ID.
    """

    summary_type = validate_summary_type(
        summary_type
    )

    email = get_full_email(message_id)

    return summarize_email(
        email=email,
        summary_type=summary_type
    )


def summarize_multiple_emails(
    message_ids,
    summary_type="medium"
):
    """
    Summarize multiple Gmail messages.
    """

    summary_type = validate_summary_type(
        summary_type
    )

    if not isinstance(message_ids, list):

        raise ValueError(
            "Message IDs must be provided as a list."
        )

    if len(message_ids) > MAX_EMAILS_PER_REQUEST:

        raise ValueError(
            "Maximum 10 emails allowed per request."
        )

    if any(
        not isinstance(item, str) or not item.strip()
        for item in message_ids
    ):
        raise ValueError("Invalid message ID.")

    # Remove duplicate message IDs

    message_ids = list(dict.fromkeys(message_ids))

    summaries = []

    failed_emails = []

    for message_id in message_ids:

        try:

            result = summarize_email_by_id(
                message_id=message_id,
                summary_type=summary_type
            )

            summaries.append(result)

        except Exception as error:

            failed_emails.append({
                "message_id": message_id,
                "error_type": type(error).__name__
            })

    return {
        "status": (
            "success"
            if summaries
            else "no_emails_summarized"
        ),
        "tool": "gmail_multiple_summaries",
        "summary_type": summary_type,
        "total_emails": len(message_ids),
        "summarized_count": len(summaries),
        "failed_count": len(failed_emails),
        "summaries": summaries,
        "failed_emails": failed_emails,
        "external_llm_used": False,
        "content_is_untrusted": True
    }


def search_and_summarize_emails(
    query="",
    max_results=5,
    summary_type="medium"
):
    """
    Search Gmail and summarize matching emails.
    """

    summary_type = validate_summary_type(
        summary_type
    )

    if (
        type(max_results) is not int
        or not 1 <= max_results <= MAX_EMAILS_PER_REQUEST
    ):

        raise ValueError(
            "Maximum results must be between 1 and 10."
        )

    search_result = search_emails(
        query=query,
        max_results=max_results
    )

    message_ids = [
        message["id"]
        for message in search_result["messages"]
    ]

    result = summarize_multiple_emails(
        message_ids=message_ids,
        summary_type=summary_type
    )

    result["tool"] = "gmail_search_and_summarize"

    result["query"] = query

    result["has_more_results"] = search_result.get(
        "has_more_results", False
    )

    return result


def get_email_summarization_capabilities():

    return {
        "supported_summary_types": sorted(
            SUPPORTED_SUMMARY_TYPES
        ),
        "single_email_summary": True,
        "multiple_email_summaries": True,
        "search_and_summarize": True,
        "max_emails_per_request": MAX_EMAILS_PER_REQUEST,
        "summarization_method": "extractive",
        "external_llm_required": False
    }
