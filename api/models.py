"""
API数据模型 - Pydantic模型定义
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ========== 认证模型 ==========

class TokenData(BaseModel):
    """Token数据"""
    username: Optional[str] = None


# ========== 请求模型 ==========

class ConsentStartRequest(BaseModel):
    """开始知情流程请求"""
    patient_id: str = Field(..., description="患者ID")
    template_name: str = Field(..., description="知情同意书模板名称")


class AnswerVerifyRequest(BaseModel):
    """答题验证请求"""
    consent_form_id: int = Field(..., description="知情同意书记录ID")
    answers: dict[int, str] = Field(..., description="用户答案，key为题目索引，value为用户答案")


# ========== 响应模型 ==========

class ClauseResponse(BaseModel):
    """条款响应"""
    clause_id: str
    title: str
    content: str


class TemplateResponse(BaseModel):
    """模板响应"""
    template_name: str
    clauses: list[ClauseResponse]


class QuestionResponse(BaseModel):
    """题目响应"""
    id: int
    question_text: str
    options: dict[str, str]  # A/B/C/D -> 选项文本
    clause_id: str


class ConsentStartResponse(BaseModel):
    """开始知情流程响应"""
    consent_form_id: int
    template_name: str
    template: TemplateResponse


class AnswerResultItem(BaseModel):
    """单题答案结果"""
    question_id: int
    question_text: str
    user_answer: str
    correct_answer: str
    correct: bool
    explanation: Optional[str] = None


class AttestationResultResponse(BaseModel):
    """认证结果响应"""
    consent_form_id: int
    total_questions: int
    correct_count: int
    score: float
    passed: bool
    pass_threshold: float
    details: list[AnswerResultItem]


class MisunderstandingStatItem(BaseModel):
    """误解统计项"""
    clause_id: str
    clause_title: Optional[str]
    template_name: str
    misunderstanding_count: int
    total_attempts: int
    misunderstanding_rate: float


class MisunderstandingStatsResponse(BaseModel):
    """误解统计响应"""
    stats: list[MisunderstandingStatItem]
    total_attempts: int
    total_misunderstandings: int
    overall_rate: float


class ReportResponse(BaseModel):
    """报告响应"""
    report: str


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str
    timestamp: datetime