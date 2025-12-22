"""
Custom Exception Classes
Defines application-specific exceptions for better error handling.
"""


class AppException(Exception):
    """Base exception for all application errors."""
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class RateLimitExceeded(AppException):
    """Raised when API rate limit is exceeded."""
    def __init__(self, message: str = "Rate limit exceeded"):
        super().__init__(message, status_code=429)


class ValidationError(AppException):
    """Raised when input validation fails."""
    def __init__(self, message: str):
        super().__init__(message, status_code=422)


class GitHubError(AppException):
    """Raised when GitHub operations fail."""
    def __init__(self, message: str):
        super().__init__(message, status_code=400)


class AIGenerationError(AppException):
    """Raised when AI generation fails."""
    def __init__(self, message: str):
        super().__init__(message, status_code=500)


class StorageError(AppException):
    """Raised when file system operations fail."""
    def __init__(self, message: str):
        super().__init__(message, status_code=500)