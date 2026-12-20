
# ----------------------------------
# Unified Response Formatter
# ----------------------------------

def format_response(response, question=None, intent=None):

    if not isinstance(response, dict):
        raise ValueError("Invalid response format.")

    response_type = response.get("response_type", "text")

    if response_type not in ["text", "structured"]:
        raise ValueError("Unsupported response type.")

    formatted_response = {

        "status": (
            "unsupported"
            if response.get("source") == "unsupported"
            else "success"
        ),

        "question": (
            question
            if question is not None
            else response.get("question", "")
        ),

        "intent": (
            intent
            if intent is not None
            else response.get("intent")
        ),

        "response_type": response_type,

        "source": response.get("source", "general"),

        "answer": response.get("answer"),

        "filename": response.get("filename"),

        "summary_type": response.get("summary_type"),

        "context_truncated": response.get(
            "context_truncated", False
        ),

        "chart": response.get("chart"),

        "insights": response.get("insights", []),

        "data": response.get("data", [])

    }

    return formatted_response
