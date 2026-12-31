
from time import perf_counter

from tools.gmail_content_tools import get_full_email

from tools.gmail_search_tools import search_emails

from tools.gmail_summarization_tools import (
    summarize_email,
    validate_summary_type
)

from tools.gmail_information_tools import (
    extract_important_information
)

from tools.gmail_reply_tools import (
    generate_email_reply,
    validate_reply_type
)


SUPPORTED_OPERATIONS = {
    "summarize",
    "extract_information",
    "generate_reply",
    "full_analysis"
}

MAX_EMAILS_PER_REQUEST = 10


def validate_operation(operation):

    if not isinstance(operation, str):
        raise ValueError("Invalid operation.")

    operation = operation.strip().lower()

    if operation not in SUPPORTED_OPERATIONS:

        raise ValueError(
            "Unsupported email intelligence operation."
        )

    return operation


def validate_intelligence_request(
    operation,
    summary_type,
    reply_type,
    user_name
):

    operation = validate_operation(operation)

    if operation in {
        "summarize",
        "full_analysis"
    }:

        validate_summary_type(summary_type)

    if (
        operation == "generate_reply"
        or (
            operation == "full_analysis"
            and reply_type is not None
        )
    ):

        validate_reply_type(reply_type)

        if (
            not isinstance(user_name, str)
            or not user_name.strip()
        ):

            raise ValueError(
                "User name is required for reply generation."
            )

    return operation


def analyze_email(
    email,
    operation="full_analysis",
    summary_type="medium",
    reply_type=None,
    user_name=None,
    additional_message=""
):

    start_time = perf_counter()

    if not isinstance(email, dict):
        raise ValueError("Invalid email object.")

    operation = validate_intelligence_request(
        operation,
        summary_type,
        reply_type,
        user_name
    )

    results = {}

    execution_steps = []

    errors = []

    # Email summarization

    if operation in {
        "summarize",
        "full_analysis"
    }:

        try:

            results["summary"] = summarize_email(
                email=email,
                summary_type=summary_type
            )

            execution_steps.append(
                "email_summarization"
            )

        except Exception as error:

            errors.append({
                "operation": "summarize",
                "error_type": type(error).__name__
            })

    # Important information extraction

    if operation in {
        "extract_information",
        "full_analysis"
    }:

        try:

            results["information"] = (
                extract_important_information(email)
            )

            execution_steps.append(
                "information_extraction"
            )

        except Exception as error:

            errors.append({
                "operation": "extract_information",
                "error_type": type(error).__name__
            })

    # Professional reply generation

    if (
        operation == "generate_reply"
        or (
            operation == "full_analysis"
            and reply_type is not None
        )
    ):

        try:

            results["reply"] = generate_email_reply(
                email=email,
                reply_type=reply_type,
                user_name=user_name,
                additional_message=additional_message
            )

            execution_steps.append(
                "reply_generation"
            )

        except Exception as error:

            errors.append({
                "operation": "generate_reply",
                "error_type": type(error).__name__
            })

    # Determine execution status

    if results and errors:

        status = "partial_success"

    elif results:

        status = "success"

    else:

        status = "error"

    return {
        "status": status,
        "tool": "gmail_intelligence_engine",
        "operation": operation,
        "email_information": {
            "message_id": email.get("message_id"),
            "thread_id": email.get("thread_id"),
            "subject": email.get("subject", ""),
            "sender": email.get("sender", ""),
            "date": email.get("date", ""),
            "has_attachments": email.get(
                "has_attachments", False
            ),
            "attachment_count": email.get(
                "attachment_count", 0
            )
        },
        "results": results,
        "execution_steps": execution_steps,
        "completed_operations": len(execution_steps),
        "failed_operations": len(errors),
        "errors": errors,
        "reply_generated": "reply" in results,
        "draft_created": False,
        "email_sent": False,
        "requires_user_approval": "reply" in results,
        "external_llm_used": False,
        "content_is_untrusted": True,
        "execution_time_seconds": round(
            perf_counter() - start_time, 4
        )
    }


def analyze_email_by_id(
    message_id,
    operation="full_analysis",
    summary_type="medium",
    reply_type=None,
    user_name=None,
    additional_message=""
):

    operation = validate_intelligence_request(
        operation,
        summary_type,
        reply_type,
        user_name
    )

    email = get_full_email(message_id)

    return analyze_email(
        email=email,
        operation=operation,
        summary_type=summary_type,
        reply_type=reply_type,
        user_name=user_name,
        additional_message=additional_message
    )


def search_and_analyze_emails(
    query="",
    max_results=5,
    operation="full_analysis",
    summary_type="medium"
):

    operation = validate_operation(operation)

    # Batch reply generation is not supported

    if operation == "generate_reply":

        raise ValueError(
            "Select an individual email for reply generation."
        )

    validate_intelligence_request(
        operation,
        summary_type,
        None,
        None
    )

    if (
        type(max_results) is not int
        or not 1 <= max_results <= MAX_EMAILS_PER_REQUEST
    ):

        raise ValueError(
            "Maximum results must be between 1 and 10."
        )

    start_time = perf_counter()

    search_result = search_emails(
        query=query,
        max_results=max_results
    )

    analyzed_emails = []

    failed_emails = []

    for message in search_result["messages"]:

        message_id = message["id"]

        try:

            result = analyze_email_by_id(
                message_id=message_id,
                operation=operation,
                summary_type=summary_type
            )

            if result["status"] in {
                "success",
                "partial_success"
            }:

                analyzed_emails.append(result)

            else:

                failed_emails.append({
                    "message_id": message_id,
                    "errors": result["errors"]
                })

        except Exception as error:

            failed_emails.append({
                "message_id": message_id,
                "error_type": type(error).__name__
            })

    partial_count = sum(
        result["status"] == "partial_success"
        for result in analyzed_emails
    )

    if not analyzed_emails:

        status = "no_emails_analyzed"

    elif failed_emails or partial_count:

        status = "partial_success"

    else:

        status = "success"

    return {
        "status": status,
        "tool": "gmail_search_and_analyze",
        "query": query,
        "operation": operation,
        "total_emails": len(
            search_result["messages"]
        ),
        "analyzed_count": len(analyzed_emails),
        "partial_count": partial_count,
        "failed_count": len(failed_emails),
        "analyzed_emails": analyzed_emails,
        "failed_emails": failed_emails,
        "has_more_results": search_result.get(
            "has_more_results", False
        ),
        "email_sent": False,
        "external_llm_used": False,
        "content_is_untrusted": True,
        "execution_time_seconds": round(
            perf_counter() - start_time, 4
        )
    }


def get_email_intelligence_capabilities():

    return {
        "supported_operations": sorted(
            SUPPORTED_OPERATIONS
        ),
        "email_summarization": True,
        "information_extraction": True,
        "professional_reply_generation": True,
        "single_email_analysis": True,
        "multiple_email_analysis": True,
        "search_and_analysis": True,
        "partial_failure_handling": True,
        "execution_tracking": True,
        "max_emails_per_request": MAX_EMAILS_PER_REQUEST,
        "batch_reply_generation": False,
        "draft_creation": False,
        "email_sending": False,
        "external_llm_required": False
    }
