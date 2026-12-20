
import logging

from services.intent_classifier import classify_intent

from services.capability_manager import (
    handle_unsupported_request
)

from services.error_handler import InvalidInputError

from services.question_processor import (
    process_general_question,
    process_document_question,
    process_json_question,
    summarize_document
)


logger = logging.getLogger(__name__)


# ----------------------------------
# Identify Summary Type
# ----------------------------------

def identify_summary_type(question):

    question = question.lower()

    if "executive" in question:
        return "executive"

    elif "bullet" in question:
        return "bullet"

    elif "short" in question or "brief" in question:
        return "short"

    return "detailed"


# ----------------------------------
# Fallback Intent Classification
# ----------------------------------

def fallback_intent(question, content_type=None):

    normalized_question = question.lower()

    summary_prefixes = (
        "summarize",
        "summarise",
        "give me a summary",
        "provide a summary",
        "generate a summary",
        "generate an executive summary"
    )

    if content_type in ["text", "json"]:

        if normalized_question.startswith(
            summary_prefixes
        ):
            return "summarization"

    return None


# ----------------------------------
# Advanced Question Router
# ----------------------------------

def route_question(question, uploaded_file=None):

    question = question.strip()

    if not question:

        raise InvalidInputError(
            "Question cannot be empty."
        )

    content_type = (
        uploaded_file["content_type"]
        if uploaded_file is not None
        else None
    )

    # Identify intent using Gemini

    try:

        classification = classify_intent(
            question,
            content_type
        )

        intent = classification["intent"]

    except Exception:

        logger.warning(
            "Intent classification failed."
        )

        intent = fallback_intent(
            question,
            content_type
        )

        if intent is None:

            from services.error_handler import AIServiceError

            raise AIServiceError(
                "Unable to understand your request. "
                "Please try again."
            )

    # Unsupported requests

    if intent == "unsupported":

        response = handle_unsupported_request(
            question
        )

    # General conversation

    elif uploaded_file is None:

        response = process_general_question(
            question
        )

    # Document summarization

    elif (
        intent == "summarization"
        and content_type in ["text", "json"]
    ):

        response = summarize_document(
            uploaded_file,
            identify_summary_type(question)
        )

    # Document processing

    elif content_type == "text":

        response = process_document_question(
            question,
            uploaded_file
        )

    # JSON processing

    elif content_type == "json":

        response = process_json_question(
            question,
            uploaded_file
        )

    # Structured data processing

    elif content_type == "structured":

        if intent in [
            "data_analysis",
            "visualization",
            "comparison"
        ]:

            response = {
                "question": question,
                "response_type": "structured",
                "source": "data_analysis"
            }

        else:

            response = handle_unsupported_request(
                question
            )

            response["answer"] = (
                "This task is not yet supported for "
                "structured datasets. Please ask a "
                "supported data analysis or chart question."
            )

    else:

        raise InvalidInputError(
            "Unsupported content type."
        )

    response["question"] = question
    response["intent"] = intent

    return response
