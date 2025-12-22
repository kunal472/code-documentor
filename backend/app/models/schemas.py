"""
Pydantic Models for Request/Response Validation
Defines all data structures used in the API.
"""
from pydantic import BaseModel, Field, HttpUrl, field_validator
from typing import List, Optional, Dict, Literal
from enum import Enum


class LanguageType(str, Enum):
    """Supported programming languages."""
    PYTHON = "python"
    JAVASCRIPT = "javascript"
    TYPESCRIPT = "typescript"
    UNKNOWN = "unknown"


# ============== REQUEST MODELS ==============

class RepoRequest(BaseModel):
    """Request model for repository analysis."""
    url: str = Field(..., description="Public GitHub repository URL")

    @field_validator('url')
    @classmethod
    def validate_github_url(cls, v: str) -> str:
        """Validate that URL is a GitHub repository."""
        if not v.startswith(('https://github.com/', 'http://github.com/')):
            raise ValueError('URL must be a valid GitHub repository URL')
        if v.endswith('.git'):
            return v
        return v


# ============== CORE DATA MODELS ==============

class CodeElement(BaseModel):
    """Represents a function or class in source code."""
    type: Literal["function", "class"] = Field(..., description="Element type")
    name: str = Field(..., description="Element name")
    start_line: int = Field(..., ge=1, description="Starting line number")
    end_line: int = Field(..., ge=1, description="Ending line number")
    docstring: Optional[str] = Field(None, description="Documentation string")
    parameters: Optional[List[str]] = Field(default_factory=list, description="Function parameters")
    methods: Optional[List[str]] = Field(default_factory=list, description="Class methods")


class FileNode(BaseModel):
    """Represents a single source code file."""
    path: str = Field(..., description="Relative file path")
    language: LanguageType = Field(..., description="Programming language")
    size: int = Field(..., ge=0, description="File size in bytes")
    elements: List[CodeElement] = Field(default_factory=list, description="Functions/classes")
    imports: List[str] = Field(default_factory=list, description="Import statements")
    raw_imports: List[str] = Field(default_factory=list, description="Raw import lines")


# ============== GRAPH MODELS ==============

class NodePosition(BaseModel):
    """Node position in the graph (calculated client-side)."""
    x: float = 0.0
    y: float = 0.0


class NodeData(BaseModel):
    """Data payload for graph nodes."""
    label: str = Field(..., description="Display name")
    language: LanguageType = Field(..., description="File language")
    path: str = Field(..., description="Full file path")
    imports: List[str] = Field(default_factory=list, description="Imported modules")
    elements_count: int = Field(0, ge=0, description="Number of functions/classes")


class GraphNode(BaseModel):
    """React Flow compatible node structure."""
    id: str = Field(..., description="Unique node identifier")
    type: Literal["custom"] = "custom"
    data: NodeData
    position: NodePosition = Field(default_factory=NodePosition)


class GraphEdge(BaseModel):
    """React Flow compatible edge structure."""
    id: str = Field(..., description="Unique edge identifier")
    source: str = Field(..., description="Source node ID")
    target: str = Field(..., description="Target node ID")
    animated: bool = False


# ============== STATISTICS MODELS ==============

class FileStatistic(BaseModel):
    """Statistics for a single file."""
    path: str
    count: int = Field(..., ge=0)


class DependencyAnalysis(BaseModel):
    """Dependency graph statistics."""
    most_imported: List[FileStatistic] = Field(
        default_factory=list,
        description="Files that are imported most frequently"
    )
    most_importing: List[FileStatistic] = Field(
        default_factory=list,
        description="Files that import the most other files"
    )
    isolated_files: List[str] = Field(
        default_factory=list,
        description="Files with no imports or dependencies"
    )
    circular_dependencies: List[List[str]] = Field(
        default_factory=list,
        description="Detected circular dependency chains"
    )


# ============== RESPONSE MODELS ==============

class AnalysisMetadata(BaseModel):
    """Metadata about the analysis process."""
    repository_url: str
    total_files: int = Field(..., ge=0)
    languages: Dict[LanguageType, int] = Field(default_factory=dict)
    analysis_time_seconds: float = Field(..., ge=0)


class GraphResponse(BaseModel):
    """Response for /analyze/graph endpoint."""
    nodes: List[GraphNode] = Field(default_factory=list)
    edges: List[GraphEdge] = Field(default_factory=list)
    metadata: AnalysisMetadata
    statistics: DependencyAnalysis


class DependencyResponse(BaseModel):
    """Response for /analyze/dependencies endpoint."""
    statistics: DependencyAnalysis
    metadata: AnalysisMetadata


class BasicAnalysisResponse(BaseModel):
    """Response for legacy /analyze endpoint."""
    files: List[FileNode] = Field(default_factory=list)
    metadata: AnalysisMetadata