
from tools.conversation_history import get_recent_messages


DEFAULT_MESSAGE_LIMIT = 10

DEFAULT_CONTEXT_CHAR_LIMIT = 12000

ALLOWED_CONTEXT_ROLES = {
    "user",
    "assistant"
}


def validate_context_settings(
    message_limit,
    max_context_chars
):

    if type(message_limit) is not int or not 1 <= message_limit <= 100:

        raise ValueError(
            "Message limit must be between 1 and 100."
        )

    if type(max_context_chars) is not int or not 100 <= max_context_chars <= 100000:

        raise ValueError(
            "Context character limit must be between 100 and 100000."
        )


def format_context_message(message):

    role = message["role"]

    content = message["content"]

    if role == "user":

        return f"User: {content}"

    if role == "assistant":

        return f"Assistant: {content}"

    raise ValueError(
        "Unsupported context message role."
    )


def build_context_window(
    messages: list,
    max_context_chars: int = DEFAULT_CONTEXT_CHAR_LIMIT
):

    validate_context_settings(
        DEFAULT_MESSAGE_LIMIT,
        max_context_chars
    )

    if not isinstance(messages, list):

        raise ValueError(
            "Messages must be a list."
        )

    eligible_messages = [

        message for message in messages

        if message["role"] in ALLOWED_CONTEXT_ROLES

    ]

    selected_messages = []

    formatted_messages = []

    current_length = 0

    for message in reversed(eligible_messages):

        formatted_message = format_context_message(
            message
        )

        separator_length = (
            2 if formatted_messages else 0
        )

        required_length = (
            len(formatted_message)
            + separator_length
        )

        if current_length + required_length > max_context_chars:

            break

        selected_messages.append(message)

        formatted_messages.append(
            formatted_message
        )

        current_length += required_length

    selected_messages.reverse()

    formatted_messages.reverse()

    context = "\n\n".join(formatted_messages)

    return {
        "context": context,
        "context_length": len(context),
        "maximum_context_length": max_context_chars,
        "original_messages": len(messages),
        "eligible_messages": len(eligible_messages),
        "included_messages": len(selected_messages),
        "excluded_by_role": (
            len(messages) - len(eligible_messages)
        ),
        "excluded_by_budget": (
            len(eligible_messages) - len(selected_messages)
        ),
        "context_limit_reached": (
            len(selected_messages) < len(eligible_messages)
        ),
        "messages": selected_messages
    }


def get_conversation_context(
    session_id: str,
    user_id: str,
    message_limit: int = DEFAULT_MESSAGE_LIMIT,
    max_context_chars: int = DEFAULT_CONTEXT_CHAR_LIMIT
):

    validate_context_settings(
        message_limit,
        max_context_chars
    )

    messages = get_recent_messages(
        session_id=session_id,
        user_id=user_id,
        limit=message_limit
    )

    result = build_context_window(
        messages=messages,
        max_context_chars=max_context_chars
    )

    return {
        "status": "success",
        "session_id": session_id,
        "context_available": bool(
            result["context"]
        ),
        "requested_message_limit": message_limit,
        **result
    }
