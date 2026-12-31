
from time import perf_counter

from tools.gmail_search_tools import (
    search_and_retrieve_emails
)

from tools.gmail_content_tools import (
    get_full_email
)

from tools.gmail_document_processor import (
    process_email_attachments
)

from tools.gmail_intelligence_engine import (
    analyze_email_by_id,
    search_and_analyze_emails
)

from tools.gmail_draft_engine import (
    execute_draft_operation
)

from tools.gmail_hitl_engine import (
    execute_agent_hitl_operation
)

from tools.gmail_draft_fingerprint import (
    validate_identifier
)


SUPPORTED_OPERATIONS = {

    "search_emails",
    "get_email",
    "process_attachments",
    "analyze_email",
    "search_and_analyze",
    "draft_operation",
    "approval_operation",
    "prepare_email_reply"
}


OPERATION_PARAMETERS = {

    "search_emails": {
        "query", "max_results"
    },

    "get_email": {
        "message_id"
    },

    "process_attachments": {
        "message_id"
    },

    "analyze_email": {
        "message_id",
        "operation",
        "summary_type",
        "reply_type",
        "user_name",
        "additional_message"
    },

    "search_and_analyze": {
        "query",
        "max_results",
        "operation",
        "summary_type"
    },

    "draft_operation": {
        "operation", "parameters"
    },

    "approval_operation": {
        "operation", "parameters"
    },

    "prepare_email_reply": {
        "message_id",
        "reply_type",
        "user_name",
        "additional_message",
        "filenames"
    }
}


REQUIRED_PARAMETERS = {

    "get_email": {"message_id"},

    "process_attachments": {
        "message_id"
    },

    "analyze_email": {
        "message_id"
    },

    "draft_operation": {
        "operation"
    },

    "approval_operation": {
        "operation"
    },

    "prepare_email_reply": {
        "message_id",
        "reply_type",
        "user_name"
    }
}


def validate_automation_request(
    operation,
    parameters
):

    operation = validate_identifier(
        operation,
        "operation"
    ).lower()

    if operation not in SUPPORTED_OPERATIONS:

        raise ValueError(
            "Unsupported Gmail operation."
        )

    if parameters is None:
        parameters = {}

    if not isinstance(parameters, dict):

        raise ValueError(
            "Parameters must be a dictionary."
        )

    unexpected = (
        set(parameters)
        - OPERATION_PARAMETERS[operation]
    )

    if unexpected:

        raise ValueError(
            f"Unexpected parameters: {unexpected}"
        )

    required = REQUIRED_PARAMETERS.get(
        operation, set()
    )

    missing = required - set(parameters)

    if missing:

        raise ValueError(
            f"Missing parameters: {missing}"
        )

    for field in required:

        validate_identifier(
            parameters[field],
            field
        )

    return operation, parameters


def prepare_email_reply(
    user_id,
    message_id,
    reply_type,
    user_name,
    additional_message="",
    filenames=None
):

    if filenames is None:
        filenames = []

    if not isinstance(filenames, list):
        raise ValueError(
            "Filenames must be a list."
        )

    if any(
        not isinstance(name, str)
        or not name.strip()
        for name in filenames
    ):
        raise ValueError(
            "Invalid attachment filename."
        )

    execution_steps = []

    analysis = analyze_email_by_id(
        message_id=message_id,
        operation="generate_reply",
        reply_type=reply_type,
        user_name=user_name,
        additional_message=additional_message
    )

    if analysis["status"] != "success":

        return {
            "status": "reply_generation_failed",
            "draft_created": False,
            "email_sent": False
        }

    reply = analysis["results"]["reply"]

    if reply.get("status") != "success":

        return {
            "status": "reply_generation_failed",
            "draft_created": False,
            "email_sent": False
        }

    execution_steps.append(
        "Reply generated"
    )

    if (
        reply.get("attachment_required")
        and not filenames
    ):

        return {
            "status": "attachment_required",
            "draft_created": False,
            "email_sent": False
        }

    draft = execute_draft_operation(
        operation="create_thread_reply",
        parameters={
            "message_id": message_id,
            "body": reply["body"],
            "filenames": filenames
        }
    )

    draft_result = draft["result"]

    if draft["status"] != "success":

        return {
            "status": "draft_verification_required",
            "draft": draft_result,
            "email_sent": False
        }

    draft_id = draft_result["draft_id"]

    execution_steps.append(
        "Threaded draft created"
    )

    try:

        approval = execute_agent_hitl_operation(
            operation="create_approval",
            user_id=user_id,
            parameters={
                "draft_id": draft_id
            }
        )

    except Exception as error:

        return {
            "status": "approval_creation_failed",
            "draft_created": True,
            "draft_id": draft_id,
            "error_type": type(error).__name__,
            "email_sent": False
        }

    if approval["status"] != "success":

        return {
            "status": "approval_creation_failed",
            "draft_created": True,
            "draft_id": draft_id,
            "email_sent": False
        }

    execution_steps.append(
        "Approval request created"
    )

    return {
        "status": "awaiting_human_approval",
        "message_id": message_id,
        "draft_id": draft_id,
        "approval_id":
            approval["result"]["approval_id"],
        "reply": reply,
        "draft": draft_result,
        "approval": approval["result"],
        "execution_steps": execution_steps,
        "draft_created": True,
        "requires_human_approval": True,
        "email_sent": False
    }


def execute_gmail_automation(
    operation,
    user_id,
    parameters=None
):

    start_time = perf_counter()

    user_id = validate_identifier(
        user_id,
        "user ID"
    )

    operation, parameters = (
        validate_automation_request(
            operation,
            parameters
        )
    )

    if operation == "search_emails":

        result = search_and_retrieve_emails(
            **parameters
        )

    elif operation == "get_email":

        result = get_full_email(
            **parameters
        )

    elif operation == "process_attachments":

        result = process_email_attachments(
            **parameters
        )

    elif operation == "analyze_email":

        result = analyze_email_by_id(
            **parameters
        )

    elif operation == "search_and_analyze":

        result = search_and_analyze_emails(
            **parameters
        )

    elif operation == "draft_operation":

        result = execute_draft_operation(
            **parameters
        )

    elif operation == "approval_operation":

        result = execute_agent_hitl_operation(
            user_id=user_id,
            **parameters
        )

    elif operation == "prepare_email_reply":

        result = prepare_email_reply(
            user_id=user_id,
            **parameters
        )

    return {
        "status": result.get(
            "status", "unknown"
        ),
        "tool": "gmail_automation_engine",
        "operation": operation,
        "result": result,
        "send_attempted": False,
        "external_llm_used": False,
        "execution_time_seconds": round(
            perf_counter() - start_time,
            4
        )
    }


def get_gmail_automation_capabilities():

    return {
        "engine": "gmail_automation_engine",
        "supported_operations": sorted(
            SUPPORTED_OPERATIONS
        ),
        "total_operations": len(
            SUPPORTED_OPERATIONS
        ),
        "email_search": True,
        "email_retrieval": True,
        "attachment_processing": True,
        "email_intelligence": True,
        "draft_management": True,
        "automated_reply_preparation": True,
        "approval_management": True,
        "human_approval_required": True,
        "direct_email_sending": False,
        "automatic_retry": False,
        "external_llm_required": False
    }
