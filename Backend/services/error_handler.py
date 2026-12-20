
import logging


logger = logging.getLogger(__name__)


# ----------------------------------
# Base Application Error
# ----------------------------------

class OmniAgentError(Exception):

    def __init__(
        self,
        message,
        error_code="APPLICATION_ERROR",
        status_code=500
    ):

        super().__init__(message)

        self.message = message
        self.error_code = error_code
        self.status_code = status_code


# ----------------------------------
# Invalid User Input
# ----------------------------------

class InvalidInputError(OmniAgentError):

    def __init__(self, message="Invalid user input."):

        super().__init__(
            message,
            error_code="INVALID_INPUT",
            status_code=400
        )


# ----------------------------------
# File Processing Error
# ----------------------------------

class FileProcessingError(OmniAgentError):

    def __init__(self, message="Unable to process the file."):

        super().__init__(
            message,
            error_code="FILE_PROCESSING_ERROR",
            status_code=400
        )


# ----------------------------------
# AI Service Error
# ----------------------------------

class AIServiceError(OmniAgentError):

    def __init__(
        self,
        message="AI service is temporarily unavailable."
    ):

        super().__init__(
            message,
            error_code="AI_SERVICE_ERROR",
            status_code=503
        )


# ----------------------------------
# Data Analysis Error
# ----------------------------------

class DataAnalysisError(OmniAgentError):

    def __init__(
        self,
        message="Unable to complete the data analysis."
    ):

        super().__init__(
            message,
            error_code="DATA_ANALYSIS_ERROR",
            status_code=400
        )


# ----------------------------------
# Unified Error Response
# ----------------------------------

def format_error_response(error, question=None):

    if isinstance(error, OmniAgentError):

        message = error.message
        error_code = error.error_code
        status_code = error.status_code

    else:

        message = (
            "An unexpected error occurred. "
            "Please try again later."
        )

        error_code = "INTERNAL_SERVER_ERROR"
        status_code = 500

    logger.warning(
        "OmniAgent error: code=%s, status=%s",
        error_code,
        status_code
    )

    return {
        "status": "error",
        "question": question,
        "response_type": "error",
        "error_code": error_code,
        "message": message,
        "status_code": status_code
    }
