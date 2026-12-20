
# ----------------------------------
# OmniAgent AI Capability Registry
# ----------------------------------

CAPABILITIES = {

    "general_conversation": True,
    "document_analysis": True,
    "summarization": True,
    "translation": True,
    "information_extraction": True,
    "json_analysis": True,
    "data_analysis": True,
    "chart_generation": True,
    "content_generation": True,
    "code_generation": True,

    "web_search": False,
    "email_sending": False,
    "external_api_actions": False,
    "file_generation": False,
    "image_analysis": False,
    "image_generation": False,
    "code_execution": False,
    "database_connection": False,
    "conversation_memory": False,
    "rag": False,
    "multi_agent_execution": False
}


# ----------------------------------
# Check Individual Capability
# ----------------------------------

def is_capability_supported(capability):

    return CAPABILITIES.get(capability, False)


# ----------------------------------
# Get Supported Capabilities
# ----------------------------------

def get_supported_capabilities():

    return [
        capability
        for capability, enabled in CAPABILITIES.items()
        if enabled
    ]


# ----------------------------------
# Get Unsupported Capabilities
# ----------------------------------

def get_unsupported_capabilities():

    return [
        capability
        for capability, enabled in CAPABILITIES.items()
        if not enabled
    ]


# ----------------------------------
# Handle Unsupported Requests
# ----------------------------------

def handle_unsupported_request(question):

    return {
        "status": "unsupported",
        "question": question,
        "intent": "unsupported",
        "response_type": "text",
        "source": "unsupported",
        "answer": (
            "I cannot complete this request with my "
            "currently available capabilities.\n\n"
            "I can help you with:\n"
            "- General questions and explanations\n"
            "- Document analysis and summarization\n"
            "- Translation and information extraction\n"
            "- Supported data analysis and charts\n"
            "- Content and code generation as text\n\n"
            "External actions and additional tools "
            "are not currently available."
        )
    }
