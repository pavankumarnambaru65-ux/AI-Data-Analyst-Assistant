
from time import perf_counter

from tools.gmail_draft_tools import (
    create_gmail_draft,
    create_draft_from_reply
)

from tools.gmail_outgoing_attachment_tools import (
    create_draft_with_attachments,
    create_reply_draft_with_attachments
)

from tools.gmail_draft_management import (
    list_gmail_drafts,
    get_gmail_draft,
    update_gmail_draft,
    delete_gmail_draft
)

from tools.gmail_thread_tools import (
    create_thread_reply_draft,
    get_thread_messages
)


SUPPORTED_OPERATIONS = {
    "create_draft",
    "create_reply_draft",
    "create_thread_reply",
    "list_drafts",
    "get_draft",
    "update_draft",
    "delete_draft",
    "get_thread"
}


OPERATION_PARAMETERS = {
    "create_draft": {
        "recipient", "subject", "body", "filenames"
    },
    "create_reply_draft": {
        "reply", "filenames"
    },
    "create_thread_reply": {
        "message_id", "body", "filenames"
    },
    "list_drafts": {
        "max_results"
    },
    "get_draft": {
        "draft_id"
    },
    "update_draft": {
        "draft_id", "recipient",
        "subject", "body", "filenames"
    },
    "delete_draft": {
        "draft_id", "confirmed"
    },
    "get_thread": {
        "thread_id"
    }
}


REQUIRED_PARAMETERS = {
    "create_draft": {
        "recipient", "subject", "body"
    },
    "create_reply_draft": {
        "reply"
    },
    "create_thread_reply": {
        "message_id", "body"
    },
    "list_drafts": set(),
    "get_draft": {
        "draft_id"
    },
    "update_draft": {
        "draft_id"
    },
    "delete_draft": {
        "draft_id"
    },
    "get_thread": {
        "thread_id"
    }
}


def validate_draft_operation(operation):

    if not isinstance(operation, str):
        raise ValueError("Invalid operation.")

    operation = operation.strip().lower()

    if operation not in SUPPORTED_OPERATIONS:
        raise ValueError(
            f"Unsupported draft operation: {operation}"
        )

    return operation


def validate_operation_parameters(
    operation,
    parameters
):

    if not isinstance(parameters, dict):
        raise ValueError(
            "Parameters must be a dictionary."
        )

    allowed = OPERATION_PARAMETERS[operation]

    required = REQUIRED_PARAMETERS[operation]

    unexpected = set(parameters) - allowed

    if unexpected:
        raise ValueError(
            f"Unexpected parameters: {sorted(unexpected)}"
        )

    missing = required - set(parameters)

    if missing:
        raise ValueError(
            f"Missing parameters: {sorted(missing)}"
        )

    for parameter in required:

        if parameters[parameter] is None:
            raise ValueError(
                f"{parameter} cannot be None."
            )

    filenames = parameters.get("filenames")

    if filenames is not None:

        if not isinstance(filenames, list):
            raise ValueError(
                "filenames must be a list."
            )

        if any(
            not isinstance(name, str)
            or not name.strip()
            for name in filenames
        ):
            raise ValueError(
                "Invalid attachment filename."
            )


def execute_draft_operation(
    operation,
    parameters=None
):

    start_time = perf_counter()

    operation = validate_draft_operation(
        operation
    )

    if parameters is None:
        parameters = {}

    validate_operation_parameters(
        operation,
        parameters
    )

    filenames = parameters.get("filenames")

    if operation == "create_draft":

        if filenames:

            result = create_draft_with_attachments(
                recipient=parameters["recipient"],
                subject=parameters["subject"],
                body=parameters["body"],
                filenames=filenames
            )

        else:

            result = create_gmail_draft(
                recipient=parameters["recipient"],
                subject=parameters["subject"],
                body=parameters["body"]
            )

    elif operation == "create_reply_draft":

        if filenames:

            result = create_reply_draft_with_attachments(
                reply=parameters["reply"],
                filenames=filenames
            )

        else:

            result = create_draft_from_reply(
                parameters["reply"]
            )

    elif operation == "create_thread_reply":

        result = create_thread_reply_draft(
            message_id=parameters["message_id"],
            body=parameters["body"],
            filenames=filenames
        )

    elif operation == "list_drafts":

        result = list_gmail_drafts(
            max_results=parameters.get(
                "max_results", 10
            )
        )

    elif operation == "get_draft":

        result = get_gmail_draft(
            parameters["draft_id"]
        )

    elif operation == "update_draft":

        result = update_gmail_draft(
            draft_id=parameters["draft_id"],
            recipient=parameters.get("recipient"),
            subject=parameters.get("subject"),
            body=parameters.get("body"),
            filenames=filenames
        )

    elif operation == "delete_draft":

        # Deletion must be approved outside the
        # AI-controlled operation router.

        result = delete_gmail_draft(
            draft_id=parameters["draft_id"],
            confirmed=False
        )

    elif operation == "get_thread":

        result = get_thread_messages(
            parameters["thread_id"]
        )

    return {
        "status": result.get("status", "unknown"),
        "tool": "gmail_draft_engine",
        "operation": operation,
        "result": result,
        "email_sent": False,
        "external_llm_used": False,
        "execution_time_seconds": round(
            perf_counter() - start_time, 4
        )
    }


def get_draft_engine_capabilities():

    return {
        "engine": "gmail_draft_engine",
        "supported_operations": sorted(
            SUPPORTED_OPERATIONS
        ),
        "total_operations": len(
            SUPPORTED_OPERATIONS
        ),
        "draft_creation": True,
        "reply_generation_integration": True,
        "attachment_support": True,
        "thread_integration": True,
        "draft_retrieval": True,
        "draft_update": True,
        "draft_deletion_request": True,
        "direct_deletion_through_engine": False,
        "email_sending": False,
        "external_llm_required": False
    }
