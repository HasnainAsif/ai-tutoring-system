from typing import List, Optional

from pydantic import BaseModel


class TestResultSchema(BaseModel):
    topic: str
    score: float
    max_score: float = 100.0


class AnalyzeRequest(BaseModel):
    ptb_class: int  # 6-12
    subject: str
    test_results: List[TestResultSchema]


class AnalyzeResponse(BaseModel):
    status: str  # "success" | "error"
    error_message: Optional[str] = None
    study_plan: Optional[dict] = None
    reasoning_trace: List[str] = []
    validation_score: Optional[float] = None
    validation_issues: List[str] = []
    validation_suggestions: List[str] = []
    diagnosed_gaps: List[dict] = []
