
from services.question_processor import (
    process_general_question,
    process_document_question,
    process_json_question,
    summarize_document
)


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
# Universal Question Router
# ----------------------------------

def route_question(question, uploaded_file=None):

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    # General conversation without file

    if uploaded_file is None:

        return process_general_question(question)

    content_type = uploaded_file["content_type"]

    normalized_question = question.lower()

    # Document summarization

    summary_prefixes = (
        "summarize",
        "summarise",
        "give me a summary",
        "provide a summary",
        "generate a summary",
        "generate an executive summary",
        "create a summary"
    )

    if content_type in ["text", "json"]:

        if normalized_question.startswith(summary_prefixes):

            summary_type = identify_summary_type(question)

            return summarize_document(
                uploaded_file,
                summary_type
            )

    # PDF, Word and TXT

    if content_type == "text":

        return process_document_question(
            question,
            uploaded_file
        )

    # General JSON

    elif content_type == "json":

        return process_json_question(
            question,
            uploaded_file
        )

    # Structured Data

    elif content_type == "structured":

        return {
            "question": question,
            "response_type": "structured",
            "source": "data_analysis"
        }

    else:

        raise ValueError("Unsupported content type.")
