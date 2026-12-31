
from time import perf_counter

from tools.gmail_approval_db import (
    initialize_approval_database
)

from tools.gmail_approval_manager import (
    create_approval_request,
    get_approval_request,
    list_approval_requests
)

from tools.gmail_human_approval import (
    get_human_review_preview,
    review_and_decide
)

from tools.gmail_secure_send import (
    send_approved_email
)

from tools.gmail_execution_audit import (
    get_execution_history,
    get_execution_summary,
    get_execution_details,
    find_stale_processing_requests,
    recover_stale_execution
)

from tools.gmail_draft_fingerprint import (
    validate_identifier
)


AGENT_OPERATIONS = {
    "create_approval",
    "get_approval",
    "list_approvals",
    "get_execution_details",
    "get_execution_history",
    "get_execution_summary"
}


HUMAN_OPERATIONS = {
    "review_preview",
    "review_and_decide",
    "send_approved_email",
    "find_stale_executions",
    "recover_stale_execution"
}


OPERATION_PARAMETERS = {

    "create_approval": {"draft_id"},

    "get_approval": {"approval_id"},

    "list_approvals": {
        "approval_status",
        "max_results"
    },

    "get_execution_details": {
        "approval_id"
    },

    "get_execution_history": {
        "execution_status",
        "max_results"
    },

    "get_execution_summary": set(),

    "review_preview": {"approval_id"},

    "review_and_decide": {"approval_id"},

    "send_approved_email": {"approval_id"},

    "find_stale_executions": set(),

    "recover_stale_execution": {
        "approval_id"
    }
}


REQUIRED_PARAMETERS = {

    "create_approval": {"draft_id"},

    "get_approval": {"approval_id"},

    "get_execution_details": {
        "approval_id"
    },

    "review_preview": {"approval_id"},

    "review_and_decide": {"approval_id"},

    "send_approved_email": {"approval_id"},

    "recover_stale_execution": {
        "approval_id"
    }
}


def validate_hitl_operation(
    operation,
    allowed_operations
):

    operation = validate_identifier(
        operation,
        "operation"
    ).lower()

    if operation not in allowed_operations:

        raise ValueError(
            "Operation is not permitted "
            "through this interface."
        )

    return operation


def validate_hitl_parameters(
    operation,
    parameters
):

    if parameters is None:
        parameters = {}

    if not isinstance(parameters, dict):

        raise ValueError(
            "Parameters must be a dictionary."
        )

    allowed = OPERATION_PARAMETERS[operation]

    required = REQUIRED_PARAMETERS.get(
        operation,
        set()
    )

    unexpected = set(parameters) - allowed

    if unexpected:

        raise ValueError(
            f"Unexpected parameters: {unexpected}"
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

    return parameters


def format_hitl_result(
    operation,
    result,
    interface,
    start_time
):

    return {
        "status": result.get(
            "status", "unknown"
        ),
        "tool": "gmail_hitl_engine",
        "operation": operation,
        "interface": interface,
        "result": result,
        "email_sent": result.get(
            "email_sent", None
        ),
        "external_llm_used": False,
        "execution_time_seconds": round(
            perf_counter() - start_time,
            4
        )
    }


def execute_agent_hitl_operation(
    operation,
    user_id,
    parameters=None
):

    start_time = perf_counter()

    operation = validate_hitl_operation(
        operation,
        AGENT_OPERATIONS
    )

    parameters = validate_hitl_parameters(
        operation,
        parameters
    )

    user_id = validate_identifier(
        user_id,
        "user ID"
    )

    initialize_approval_database()

    if operation == "create_approval":

        result = create_approval_request(
            user_id=user_id,
            draft_id=parameters["draft_id"]
        )

    elif operation == "get_approval":

        result = get_approval_request(
            approval_id=parameters["approval_id"],
            user_id=user_id
        )

    elif operation == "list_approvals":

        result = list_approval_requests(
            user_id=user_id,
            approval_status=parameters.get(
                "approval_status"
            ),
            max_results=parameters.get(
                "max_results", 10
            )
        )

    elif operation == "get_execution_details":

        result = get_execution_details(
            approval_id=parameters["approval_id"],
            user_id=user_id
        )

    elif operation == "get_execution_history":

        result = get_execution_history(
            user_id=user_id,
            execution_status=parameters.get(
                "execution_status"
            ),
            max_results=parameters.get(
                "max_results", 10
            )
        )

    elif operation == "get_execution_summary":

        result = get_execution_summary(
            user_id=user_id
        )

    return format_hitl_result(
        operation=operation,
        result=result,
        interface="agent",
        start_time=start_time
    )


def execute_human_hitl_operation(
    operation,
    user_id,
    parameters=None
):

    # Trusted local interface only.
    # Never register this function as an AI tool.

    start_time = perf_counter()

    operation = validate_hitl_operation(
        operation,
        HUMAN_OPERATIONS
    )

    parameters = validate_hitl_parameters(
        operation,
        parameters
    )

    user_id = validate_identifier(
        user_id,
        "user ID"
    )

    initialize_approval_database()

    if operation == "review_preview":

        result = get_human_review_preview(
            approval_id=parameters["approval_id"],
            user_id=user_id
        )

    elif operation == "review_and_decide":

        result = review_and_decide(
            approval_id=parameters["approval_id"],
            user_id=user_id
        )

    elif operation == "send_approved_email":

        details = get_approval_request(
            approval_id=parameters["approval_id"],
            user_id=user_id
        )

        if details["status"] != "success":

            result = details

        elif details["approval"]["status"] != "approved":

            result = {
                "status": "sending_blocked",
                "approval_status":
                    details["approval"]["status"],
                "email_sent": False
            }

        else:

            print("\nApproved email sending request")

            print(
                "Approval ID:",
                repr(parameters["approval_id"])
            )

            print(
                "Draft ID:",
                repr(details["approval"]["draft_id"])
            )

            confirmation = input(
                "Type SEND to execute: "
            ).strip()

            if confirmation != "SEND":

                result = {
                    "status": "sending_cancelled",
                    "email_sent": False
                }

            else:

                result = send_approved_email(
                    approval_id=parameters["approval_id"],
                    user_id=user_id
                )

    elif operation == "find_stale_executions":

        result = find_stale_processing_requests(
            user_id=user_id
        )

    elif operation == "recover_stale_execution":

        confirmation = input(
            "Confirm original process has stopped. "
            "Type RECOVER: "
        ).strip()

        if confirmation != "RECOVER":

            result = {
                "status": "recovery_cancelled",
                "email_sent": None
            }

        else:

            result = recover_stale_execution(
                approval_id=parameters["approval_id"],
                user_id=user_id
            )

    return format_hitl_result(
        operation=operation,
        result=result,
        interface="human",
        start_time=start_time
    )


def get_hitl_engine_capabilities():

    return {
        "engine": "gmail_hitl_engine",
        "agent_operations": sorted(
            AGENT_OPERATIONS
        ),
        "human_operations": sorted(
            HUMAN_OPERATIONS
        ),
        "total_operations": len(
            AGENT_OPERATIONS | HUMAN_OPERATIONS
        ),
        "approval_management": True,
        "human_review": True,
        "secure_email_sending": True,
        "execution_audit": True,
        "stale_execution_recovery": True,
        "agent_can_approve": False,
        "agent_can_send": False,
        "automatic_retry": False,
        "external_llm_required": False
    }
