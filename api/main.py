"""
FastAPI后端服务 - 知情同意书认证系统API
"""
import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

from src.database import get_database, init_db
from src.consent_parser import ConsentDocument, load_consent_document
from src.analytics import AnalyticsEngine
from src.attestation_engine import AttestationEngine
from api.models import (
    ConsentStartRequest,
    AnswerVerifyRequest,
    ConsentStartResponse,
    TemplateResponse,
    ClauseResponse,
    AttestationResultResponse,
    AnswerResultItem,
    MisunderstandingStatsResponse,
    MisunderstandingStatItem,
    ReportResponse,
    HealthResponse,
)
from api.database import get_db
from api.health import router as health_router


# 全局数据库和引擎实例
_db = None
_analytics_engine = None


def get_analytics() -> AnalyticsEngine:
    """获取分析引擎实例"""
    global _analytics_engine
    if _analytics_engine is None:
        _analytics_engine = AnalyticsEngine()
    return _analytics_engine


def get_consent_parser() -> ConsentDocument:
    """获取知情同意书解析器实例"""
    return ConsentDocument()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    global _db
    _db = init_db()
    _db.create_tables()
    yield


app = FastAPI(
    title="知情同意书认证系统 API",
    description="知情同意书通读认证系统后端API，支持知情流程管理、答题验证和误解统计",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册健康检查路由
app.include_router(health_router)


# ========== 辅助函数 ==========

def load_template_file(template_name: str) -> Path:
    """加载模板文件路径"""
    project_root = Path(__file__).parent.parent
    template_map = {
        "Surgery_consent_template": project_root / "data" / "Surgery_consent_template.txt",
        "Anesthesia_consent_template": project_root / "data" / "Anesthesia_consent_template.txt",
        "Blood_transfusion_consent_template": project_root / "data" / "Blood_transfusion_consent_template.txt",
    }
    template_path = template_map.get(template_name)
    if template_path is None or not template_path.exists():
        raise HTTPException(status_code=404, detail=f"模板 '{template_name}' 不存在")
    return template_path


# ========== API限流 ==========

class RateLimiter:
    """简单基于内存的API限流器"""

    def __init__(self, requests_per_minute: int = 10):
        self.requests_per_minute = requests_per_minute
        self.requests: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, client_ip: str) -> bool:
        """检查是否允许请求"""
        now = time.time()
        minute_ago = now - 60

        # 清理旧记录
        self.requests[client_ip] = [
            t for t in self.requests[client_ip] if t > minute_ago
        ]

        # 检查限制
        if len(self.requests[client_ip]) >= self.requests_per_minute:
            return False

        # 记录请求
        self.requests[client_ip].append(now)
        return True


rate_limiter = RateLimiter(requests_per_minute=10)


# ========== 限流依赖 ==========

async def rate_limit_dependency(request: Request):
    """API限流依赖"""
    client_ip = request.client.host if request.client else "unknown"
    if not rate_limiter.is_allowed(client_ip):
        raise HTTPException(
            status_code=429,
            detail="请求过于频繁，请稍后再试（每IP每分钟限制10次）"
        )


# ========== 路由 ==========

@app.get("/health", response_model=HealthResponse, tags=["健康检查"])
async def health_check():
    """健康检查端点"""
    return HealthResponse(status="ok", timestamp=datetime.utcnow())


@app.post("/consent/start", response_model=ConsentStartResponse, tags=["知情流程"])
async def start_consent(request: ConsentStartRequest):
    """
    开始知情流程

    创建知情同意书记录并返回条款内容
    """
    db = get_database()

    # 创建患者记录（如果不存在）
    patient = db.get_patient(request.patient_id)
    if patient is None:
        patient = db.create_patient(
            patient_id=request.patient_id,
            name=request.patient_id,  # 使用patient_id作为临时名称
        )

    # 加载模板
    template_path = load_template_file(request.template_name)
    parser = ConsentDocument()
    parser.load_template(str(template_path))

    # 创建知情同意书记录
    consent_form = db.create_consent_form(
        patient_id=request.patient_id,
        template_name=request.template_name,
        total_questions=0,  # 稍后更新
    )

    # 构建响应
    clauses = [
        ClauseResponse(
            clause_id=c.clause_id,
            title=c.title,
            content=c.content,
        )
        for c in parser.get_clauses()
    ]

    return ConsentStartResponse(
        consent_form_id=consent_form.id,
        template_name=request.template_name,
        template=TemplateResponse(
            template_name=parser.template_name or request.template_name,
            clauses=clauses,
        ),
    )


@app.get("/consent/{consent_form_id}/template", response_model=TemplateResponse, tags=["知情流程"])
async def get_template(consent_form_id: int):
    """
    获取知情同意书模板

    根据已开始的知情流程ID获取条款内容
    """
    db = get_database()

    # 获取知情同意书记录
    consent_form = db.get_consent_form(consent_form_id)
    if consent_form is None:
        raise HTTPException(status_code=404, detail=f"知情同意书记录 {consent_form_id} 不存在")

    # 加载模板
    template_path = load_template_file(consent_form.template_name)
    parser = ConsentDocument()
    parser.load_template(str(template_path))

    clauses = [
        ClauseResponse(
            clause_id=c.clause_id,
            title=c.title,
            content=c.content,
        )
        for c in parser.get_clauses()
    ]

    return TemplateResponse(
        template_name=parser.template_name or consent_form.template_name,
        clauses=clauses,
    )


@app.post("/consent/{consent_form_id}/verify", response_model=AttestationResultResponse, tags=["答题验证"])
async def verify_answers(consent_form_id: int, request: AnswerVerifyRequest):
    """
    提交答案并验证

    验证患者答题结果，更新数据库记录
    """
    db = get_database()

    # 获取知情同意书记录
    consent_form = db.get_consent_form(consent_form_id)
    if consent_form is None:
        raise HTTPException(status_code=404, detail=f"知情同意书记录 {consent_form_id} 不存在")

    # 加载模板并获取题目（这里需要题目数据，实际应从数据库或缓存获取）
    # 简化处理：使用解析器获取条款信息
    template_path = load_template_file(consent_form.template_name)

    # 构建题目列表（这里需要LLM生成的题目，实际应从请求或存储中获取）
    # 为演示目的，使用空题目列表
    questions = []

    # 验证答案
    engine = AttestationEngine(pass_threshold=1.0)
    result = engine.verify_answers(questions, request.answers)

    # 更新知情同意书记录
    db.update_consent_form_result(
        consent_form_id=consent_form_id,
        passed=result.passed,
        score=result.correct_count,
    )

    # 构建响应
    details = [
        AnswerResultItem(
            question_id=d.question_id,
            question_text=d.question_text,
            user_answer=d.user_answer,
            correct_answer=d.correct_answer,
            correct=d.score == 1,
            explanation=d.explanation,
        )
        for d in result.details
    ]

    return AttestationResultResponse(
        consent_form_id=consent_form_id,
        total_questions=result.total_questions,
        correct_count=result.correct_count,
        score=result.score,
        passed=result.passed,
        pass_threshold=result.pass_threshold,
        details=details,
    )


@app.get("/consent/{consent_form_id}/result", response_model=AttestationResultResponse, tags=["答题验证"])
async def get_result(consent_form_id: int):
    """
    获取认证结果

    根据知情同意书记录ID获取认证结果
    """
    db = get_database()

    # 获取知情同意书记录
    consent_form = db.get_consent_form(consent_form_id)
    if consent_form is None:
        raise HTTPException(status_code=404, detail=f"知情同意书记录 {consent_form_id} 不存在")

    # 返回结果
    return AttestationResultResponse(
        consent_form_id=consent_form_id,
        total_questions=consent_form.total_questions,
        correct_count=consent_form.score,
        score=consent_form.score / consent_form.total_questions if consent_form.total_questions > 0 else 0.0,
        passed=consent_form.passed,
        pass_threshold=1.0,
        details=[],
    )


@app.get("/stats/misunderstanding", response_model=MisunderstandingStatsResponse, tags=["统计分析"])
async def get_misunderstanding_stats(template_name: Optional[str] = None):
    """
    获取误解统计数据

    返回条款误解率排行榜
    """
    analytics = get_analytics()
    stats_df = analytics.get_misunderstanding_stats(template_name=template_name)

    if stats_df.empty:
        return MisunderstandingStatsResponse(
            stats=[],
            total_attempts=0,
            total_misunderstandings=0,
            overall_rate=0.0,
        )

    stats = [
        MisunderstandingStatItem(
            clause_id=row["clause_id"],
            clause_title=row.get("clause_title"),
            template_name=row["template_name"],
            misunderstanding_count=int(row["misunderstanding_count"]),
            total_attempts=int(row["total_attempts"]),
            misunderstanding_rate=row["misunderstanding_rate"],
        )
        for row in stats_df.to_dict("records")
    ]

    total_attempts = int(stats_df["total_attempts"].sum())
    total_misunderstandings = int(stats_df["misunderstanding_count"].sum())
    overall_rate = total_misunderstandings / total_attempts if total_attempts > 0 else 0.0

    return MisunderstandingStatsResponse(
        stats=stats,
        total_attempts=total_attempts,
        total_misunderstandings=total_misunderstandings,
        overall_rate=overall_rate,
    )


@app.get("/stats/report", response_model=ReportResponse, tags=["统计分析"])
async def get_report(template_name: Optional[str] = None):
    """
    生成文本报告

    返回格式化的误解统计报告
    """
    analytics = get_analytics()
    report = analytics.generate_report(template_name=template_name)
    return ReportResponse(report=report)


# ========== 异常处理 ==========

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """HTTP异常处理"""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """通用异常处理"""
    return JSONResponse(
        status_code=500,
        content={"detail": f"系统内部错误: {str(exc)}"},
    )


# ========== 主程序入口 ==========

def main():
    """启动FastAPI服务"""
    port = int(os.getenv("PORT", "8000"))
    uvicorn.run(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()