from pydantic import BaseModel
from typing import Optional


class PRReviewRequest(BaseModel):
    pr_url: str
    focus: Optional[str] = None  # e.g. "security", "performance", "all"


class CodeIssue(BaseModel):
    severity: str       # "critical", "warning", "suggestion"
    file: str
    description: str
    suggestion: str


class PRReviewResponse(BaseModel):
    pr_title: str
    pr_author: str
    files_changed: int
    summary: str
    issues: list[CodeIssue]
    overall_score: int  # 1-10
    approved: bool
