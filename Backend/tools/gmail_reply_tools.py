
from email.utils import parseaddr

from tools.gmail_content_tools import get_full_email


SUPPORTED_REPLY_TYPES = {
    "interview_confirmation",
    "interview_followup",
    "resume_submission",
    "reschedule_request",
    "acknowledgement",
    "general_reply"
}


def validate_reply_type(reply_type):

    if not isinstance(reply_type, str):
        raise ValueError("Invalid reply type.")

    reply_type = reply_type.strip().lower()

    if reply_type not in SUPPORTED_REPLY_TYPES:
        raise ValueError("Unsupported reply type.")

    return reply_type


def generate_reply_subject(subject):

    if not isinstance(subject, str):
        raise ValueError("Invalid email subject.")

    subject = subject.strip()

    if "\r" in subject or "\n" in subject:
        raise ValueError("Invalid subject characters.")

    if not subject:
        return "Re: Your Email"

    if subject.lower().startswith("re:"):
        return subject

    return f"Re: {subject}"


def extract_reply_recipient(sender):

    if not isinstance(sender, str):
        raise ValueError("Invalid sender.")

    if "\r" in sender or "\n" in sender:
        raise ValueError("Invalid sender characters.")

    name, email_address = parseaddr(sender)

    if (
        not email_address
        or email_address.count("@") != 1
        or any(c.isspace() for c in email_address)
    ):
        raise ValueError("Invalid recipient address.")

    return {
        "name": name,
        "email_address": email_address
    }


def generate_reply_body(
    reply_type,
    user_name,
    recipient_name="",
    additional_message=""
):

    reply_type = validate_reply_type(reply_type)

    if not isinstance(user_name, str):
        raise ValueError("Invalid user name.")

    if not user_name.strip():
        raise ValueError("User name is required.")

    if not isinstance(recipient_name, str):
        raise ValueError("Invalid recipient name.")

    if not isinstance(additional_message, str):
        raise ValueError("Invalid additional message.")

    if len(additional_message) > 3000:
        raise ValueError("Additional message is too long.")

    greeting = (
        f"Dear {recipient_name},"
        if recipient_name.strip()
        else "Hello,"
    )

    templates = {

        "interview_confirmation": (
            "Thank you for sharing the interview details. "
            "I would like to confirm my availability for "
            "the scheduled interview.\n\n"
            "I look forward to discussing the opportunity "
            "with your team."
        ),

        "interview_followup": (
            "I hope you are doing well.\n\n"
            "I am writing to follow up on my interview "
            "and would appreciate any updates regarding "
            "the selection process.\n\n"
            "I remain interested in the opportunity "
            "and look forward to hearing from you."
        ),

        "resume_submission": (
            "Thank you for reaching out.\n\n"
            "I would be happy to share my updated resume "
            "for your consideration.\n\n"
            "Please let me know if any additional "
            "information is required."
        ),

        "reschedule_request": (
            "Thank you for scheduling the interview.\n\n"
            "I would like to request an alternative "
            "interview time, if possible.\n\n"
            "Please let me know the available time slots. "
            "I appreciate your understanding."
        ),

        "acknowledgement": (
            "Thank you for your email.\n\n"
            "I acknowledge receipt of the information "
            "and appreciate the update."
        ),

        "general_reply": (
            "Thank you for your email.\n\n"
            "I appreciate you sharing the information. "
            "Please let me know if any further details "
            "are required from my end."
        )
    }

    body = templates[reply_type]

    if additional_message.strip():

        body += (
            "\n\n"
            + additional_message.strip()
        )

    return (
        f"{greeting}\n\n"
        f"{body}\n\n"
        f"Best regards,\n"
        f"{user_name.strip()}"
    )


def generate_email_reply(
    email,
    reply_type,
    user_name,
    additional_message=""
):

    if not isinstance(email, dict):
        raise ValueError("Invalid email object.")

    reply_type = validate_reply_type(reply_type)

    recipient = extract_reply_recipient(
        email.get("sender", "")
    )

    subject = generate_reply_subject(
        email.get("subject", "")
    )

    body = generate_reply_body(
        reply_type=reply_type,
        user_name=user_name,
        recipient_name=recipient["name"],
        additional_message=additional_message
    )

    return {
        "status": "success",
        "tool": "gmail_reply_generation",
        "message_id": email.get("message_id"),
        "thread_id": email.get("thread_id"),
        "reply_type": reply_type,
        "recipient": recipient["email_address"],
        "subject": subject,
        "body": body,
        "attachments": [],
        "attachment_required": (
            reply_type == "resume_submission"
        ),
        "requires_user_review": True,
        "requires_user_approval": True,
        "draft_created": False,
        "email_sent": False,
        "generation_method": "template_based",
        "external_llm_used": False,
        "content_is_untrusted": True
    }


def generate_reply_by_id(
    message_id,
    reply_type,
    user_name,
    additional_message=""
):

    reply_type = validate_reply_type(reply_type)

    email = get_full_email(message_id)

    return generate_email_reply(
        email=email,
        reply_type=reply_type,
        user_name=user_name,
        additional_message=additional_message
    )


def get_reply_generation_capabilities():

    return {
        "supported_reply_types": sorted(
            SUPPORTED_REPLY_TYPES
        ),
        "automatic_subject_generation": True,
        "recipient_extraction": True,
        "custom_message_support": True,
        "professional_reply_generation": True,
        "draft_creation": False,
        "email_sending": False,
        "user_approval_required": True,
        "external_llm_required": False
    }
