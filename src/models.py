from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

class SeverityLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class IssueType(Enum):
    CODE_QUALITY = "code_quality"
    SECURITY = "security"
    PERFORMANCE = "performance"
    MAINTAINABILITY = "maintainability"
    BUG_RISK = "bug_risk"
    STYLE = "style"

@dataclass
class CodeIssue:
    """Represents a code issue identified during review"""
    line_number: int
    column: Optional[int]
    issue_type: IssueType
    severity: SeverityLevel
    message: str
    suggestion: str
    confidence: float
    file_path: str

@dataclass
class CodeReviewResult:
    """Represents the result of a code review"""
    repository: str
    pull_request_number: int
    commit_sha: str
    issues: List[CodeIssue]
    overall_score: float
    processing_time: float
    timestamp: str
    reviewer_version: str

@dataclass
class GitHubPullRequest:
    """Represents a GitHub pull request"""
    number: int
    title: str
    body: str
    head_sha: str
    base_sha: str
    changed_files: List[str]
    additions: int
    deletions: int
    repository_name: str
    author: str

@dataclass
class ReviewConfiguration:
    """Configuration for code review process"""
    max_files_per_review: int = 50
    max_lines_per_file: int = 1000
    supported_languages: List[str] = None
    severity_threshold: SeverityLevel = SeverityLevel.LOW
    enable_ai_suggestions: bool = True
    enable_security_scan: bool = True
    
    def __post_init__(self):
        if self.supported_languages is None:
            self.supported_languages = [
                "python", "javascript", "typescript", "java", 
                "csharp", "cpp", "go", "rust", "php"
            ]
