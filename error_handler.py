from typing import Optional, Dict, Any
import logging
from sqlalchemy.exc import SQLAlchemyError, IntegrityError, OperationalError
from openai import OpenAIError, RateLimitError, APIError, APITimeoutError

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PromptForgeError(Exception):
    """Base exception class for PromptForge application"""
    def __init__(self, message: str, error_code: str = None, details: Dict[str, Any] = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.details = details or {}

class ConfigurationError(PromptForgeError):
    """Raised when there are configuration-related errors"""
    pass

class DatabaseError(PromptForgeError):
    """Raised when there are database-related errors"""
    pass

class WorkflowError(PromptForgeError):
    """Raised when there are workflow-related errors"""
    pass

class TemplateError(PromptForgeError):
    """Raised when there are template-related errors"""
    pass

class OpenAIServiceError(PromptForgeError):
    """Raised when there are OpenAI service-related errors"""
    pass

class ValidationError(PromptForgeError):
    """Raised when there are validation-related errors"""
    pass

def handle_database_error(error: SQLAlchemyError, context: str = None) -> DatabaseError:
    """Handle SQLAlchemy database errors"""
    if isinstance(error, IntegrityError):
        message = f"Database integrity error: {str(error)}"
        error_code = "DB_INTEGRITY_ERROR"
    elif isinstance(error, OperationalError):
        message = f"Database operation error: {str(error)}"
        error_code = "DB_OPERATIONAL_ERROR"
    else:
        message = f"Database error: {str(error)}"
        error_code = "DB_ERROR"

    details = {"original_error": str(error)}
    if context:
        details["context"] = context

    logger.error(f"{message} (Code: {error_code})")
    return DatabaseError(message, error_code, details)

def handle_openai_error(error: OpenAIError, context: str = None) -> OpenAIServiceError:
    """Handle OpenAI API errors"""
    if isinstance(error, RateLimitError):
        message = "OpenAI API rate limit exceeded"
        error_code = "OPENAI_RATE_LIMIT"
    elif isinstance(error, APITimeoutError):
        message = "OpenAI API request timed out"
        error_code = "OPENAI_TIMEOUT"
    elif isinstance(error, APIError):
        message = f"OpenAI API error: {str(error)}"
        error_code = "OPENAI_API_ERROR"
    else:
        message = f"OpenAI service error: {str(error)}"
        error_code = "OPENAI_ERROR"

    details = {"original_error": str(error)}
    if context:
        details["context"] = context

    logger.error(f"{message} (Code: {error_code})")
    return OpenAIServiceError(message, error_code, details)

def handle_validation_error(message: str, field: str = None, value: Any = None) -> ValidationError:
    """Handle validation errors"""
    error_code = "VALIDATION_ERROR"
    details = {}
    if field:
        details["field"] = field
    if value:
        details["value"] = value

    logger.error(f"Validation error: {message} (Code: {error_code})")
    return ValidationError(message, error_code, details)

def handle_configuration_error(message: str, missing_vars: Optional[list] = None) -> ConfigurationError:
    """Handle configuration errors"""
    error_code = "CONFIG_ERROR"
    details = {}
    if missing_vars:
        details["missing_variables"] = missing_vars

    logger.error(f"Configuration error: {message} (Code: {error_code})")
    return ConfigurationError(message, error_code, details)

def handle_workflow_error(message: str, workflow_id: str = None, node_id: str = None) -> WorkflowError:
    """Handle workflow-related errors"""
    error_code = "WORKFLOW_ERROR"
    details = {}
    if workflow_id:
        details["workflow_id"] = workflow_id
    if node_id:
        details["node_id"] = node_id

    logger.error(f"Workflow error: {message} (Code: {error_code})")
    return WorkflowError(message, error_code, details)

def handle_template_error(message: str, template_id: str = None) -> TemplateError:
    """Handle template-related errors"""
    error_code = "TEMPLATE_ERROR"
    details = {}
    if template_id:
        details["template_id"] = template_id

    logger.error(f"Template error: {message} (Code: {error_code})")
    return TemplateError(message, error_code, details)