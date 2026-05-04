"""Data models."""

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    SUGGESTION = "suggestion"


class Category(str, Enum):
    NAMING = "naming"
    IMPORT = "import"
    EXCEPTION = "exception"
    LOGGING = "logging"
    COMMENT = "comment"
    SECURITY = "security"
    LOGIC_ERROR = "logic_error"
    PERFORMANCE = "performance"
    BREAKING_CHANGE = "breaking_change"
    DB_OPERATION = "db_operation"
    CONCURRENCY = "concurrency"
    OTHER = "other"


class Issue(BaseModel):
    """Code issue found during review."""

    file: str = Field(description="File path")
    line: int = Field(description="Line number")
    severity: Severity = Field(description="Severity level")
    category: Category = Field(description="Issue category")
    message: str = Field(description="Issue description")
    code_snippet: Optional[str] = Field(default=None, description="Relevant code snippet")
    fix_code: Optional[str] = Field(default=None, description="Fix code")
    fix_explanation: Optional[str] = Field(default=None, description="Fix explanation")
    auto_fixable: Optional[bool] = Field(default=None, description="Whether auto-fixable")
    decision_reason: Optional[str] = Field(default=None, description="Decision reason")


class ReviewContext(BaseModel):
    """Review context."""

    repo_name: str
    pr_number: int
    pr_title: str
    pr_description: str
    diff_content: str
    changed_files: List[str]
    base_branch: str
    head_branch: str


class ReviewReport(BaseModel):
    """Review report."""

    context: ReviewContext
    issues: List[Issue] = Field(default_factory=list)
    auto_fixable_issues: List[Issue] = Field(default_factory=list)
    need_review_issues: List[Issue] = Field(default_factory=list)
    total_tokens_used: int = 0
    processing_time_seconds: float = 0.0
