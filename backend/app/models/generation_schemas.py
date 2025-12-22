"""
Pydantic Models for AI Generation Endpoints
"""
from pydantic import BaseModel, Field
from typing import Optional, Literal


class ReadmeRequest(BaseModel):
    """Request for README generation."""
    url: str = Field(..., description="GitHub repository URL")
    summary: Optional[str] = Field(
        None, 
        description="Optional project summary to guide generation"
    )


class UnitTestRequest(BaseModel):
    """Request for unit test generation."""
    url: str = Field(..., description="GitHub repository URL")
    file_path: str = Field(..., description="Relative path to file for test generation")


class ReadmeResponse(BaseModel):
    """Response for README generation."""
    content: str = Field(..., description="Generated README.md content")
    repository_url: str


class UnitTestResponse(BaseModel):
    """Response for unit test generation."""
    test_code: str = Field(..., description="Generated unit test code")
    file_path: str
    language: str


# SSE Event Types
class SSEEventType(str):
    """Server-Sent Event types for streaming."""
    LOG = "log"
    PARSE_COMPLETE = "parse_complete"
    FILE_START = "file_start"
    FILE_COMPLETE = "file_complete"
    ERROR = "error"
    COMPLETE = "complete"


class SSELogEvent(BaseModel):
    """Log message event."""
    message: str
    level: Literal["info", "warning", "error"] = "info"


class SSEFileStartEvent(BaseModel):
    """File processing start event."""
    file_path: str
    file_number: int
    total_files: int


class SSEFileCompleteEvent(BaseModel):
    """File processing complete event."""
    file_path: str
    documentation: str
    file_number: int
    total_files: int


class SSEParseCompleteEvent(BaseModel):
    """Repository parsing complete event."""
    total_files: int
    languages: dict


class SSEErrorEvent(BaseModel):
    """Error event."""
    error: str
    file_path: Optional[str] = None


class SSECompleteEvent(BaseModel):
    """Process complete event."""
    total_files_documented: int
    total_time_seconds: float
