"""
数据库模块 - SQLite数据存储层
使用SQLAlchemy实现知情同意书认证系统的数据持久化
"""
import os
from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    create_engine,
)
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

Base = declarative_base()


class Patient(Base):
    """患者表"""
    __tablename__ = "patients"

    patient_id = Column(String(50), primary_key=True)
    name = Column(String(100), nullable=False)
    department = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关联关系
    consent_forms = relationship("ConsentForm", back_populates="patient")

    def __repr__(self) -> str:
        return f"<Patient(patient_id={self.patient_id}, name={self.name})>"


class ConsentForm(Base):
    """知情同意书记录表"""
    __tablename__ = "consent_forms"

    id = Column(Integer, primary_key=True, autoincrement=True)
    patient_id = Column(String(50), ForeignKey("patients.patient_id"), nullable=False)
    template_name = Column(String(200), nullable=False)
    signed_at = Column(DateTime, default=datetime.utcnow)
    passed = Column(Boolean, default=False)
    score = Column(Integer, default=0)  # 答对题数
    total_questions = Column(Integer, default=0)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    # 关联关系
    patient = relationship("Patient", back_populates="consent_forms")
    question_records = relationship("QuestionRecord", back_populates="consent_form")

    def __repr__(self) -> str:
        return f"<ConsentForm(id={self.id}, patient_id={self.patient_id}, template={self.template_name}, passed={self.passed})>"


class QuestionRecord(Base):
    """答题记录表"""
    __tablename__ = "question_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    consent_form_id = Column(Integer, ForeignKey("consent_forms.id"), nullable=False)
    clause_id = Column(String(50), nullable=False)  # 条款ID
    question_id = Column(Integer, nullable=False)  # 题目编号
    user_answer = Column(String(10), nullable=True)
    correct = Column(Boolean, default=False)

    # 关联关系
    consent_form = relationship("ConsentForm", back_populates="question_records")

    def __repr__(self) -> str:
        return f"<QuestionRecord(consent_form_id={self.consent_form_id}, question_id={self.question_id}, correct={self.correct})>"


class MisunderstandingStat(Base):
    """误解统计数据表"""
    __tablename__ = "misunderstanding_stats"

    id = Column(Integer, primary_key=True, autoincrement=True)
    template_name = Column(String(200), nullable=False)
    clause_id = Column(String(50), nullable=False)
    clause_title = Column(String(200), nullable=True)
    misunderstanding_count = Column(Integer, default=0)
    total_attempts = Column(Integer, default=0)

    @property
    def misunderstanding_rate(self) -> float:
        """计算误解率"""
        if self.total_attempts == 0:
            return 0.0
        return self.misunderstanding_count / self.total_attempts

    def __repr__(self) -> str:
        return f"<MisunderstandingStat(clause_id={self.clause_id}, rate={self.misunderstanding_rate:.2%})>"


class Database:
    """数据库管理类"""

    def __init__(self, db_path: Optional[str] = None):
        """
        初始化数据库连接

        Args:
            db_path: 数据库文件路径，默认为 data/consent.db
        """
        if db_path is None:
            project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            db_path = os.path.join(project_root, "data", "consent.db")

        self.db_path = db_path
        self.engine = create_engine(
            f"sqlite:///{db_path}",
            echo=False,
            connect_args={"check_same_thread": False},
        )
        self.SessionLocal = sessionmaker(bind=self.engine)

    def create_tables(self) -> None:
        """创建所有数据表"""
        Base.metadata.create_all(self.engine)

    def get_session(self) -> Session:
        """获取数据库会话"""
        return self.SessionLocal()

    def init_db(self) -> None:
        """初始化数据库（创建表）"""
        self.create_tables()

    # ========== 患者操作 ==========

    def create_patient(self, patient_id: str, name: str, department: Optional[str] = None) -> Patient:
        """创建患者记录"""
        session = self.get_session()
        try:
            patient = Patient(patient_id=patient_id, name=name, department=department)
            session.add(patient)
            session.commit()
            session.refresh(patient)
            return patient
        finally:
            session.close()

    def get_patient(self, patient_id: str) -> Optional[Patient]:
        """获取患者信息"""
        session = self.get_session()
        try:
            return session.query(Patient).filter(Patient.patient_id == patient_id).first()
        finally:
            session.close()

    # ========== 知情同意书操作 ==========

    def create_consent_form(
        self,
        patient_id: str,
        template_name: str,
        total_questions: int = 0,
    ) -> ConsentForm:
        """创建知情同意书记录"""
        session = self.get_session()
        try:
            consent_form = ConsentForm(
                patient_id=patient_id,
                template_name=template_name,
                total_questions=total_questions,
            )
            session.add(consent_form)
            session.commit()
            session.refresh(consent_form)
            return consent_form
        finally:
            session.close()

    def update_consent_form_result(
        self,
        consent_form_id: int,
        passed: bool,
        score: int,
    ) -> Optional[ConsentForm]:
        """更新知情同意书认证结果"""
        session = self.get_session()
        try:
            consent_form = session.query(ConsentForm).filter(ConsentForm.id == consent_form_id).first()
            if consent_form:
                consent_form.passed = passed
                consent_form.score = score
                consent_form.completed_at = datetime.utcnow()
                session.commit()
                session.refresh(consent_form)
            return consent_form
        finally:
            session.close()

    def get_consent_form(self, consent_form_id: int) -> Optional[ConsentForm]:
        """获取知情同意书记录"""
        session = self.get_session()
        try:
            return session.query(ConsentForm).filter(ConsentForm.id == consent_form_id).first()
        finally:
            session.close()

    def get_patient_consent_forms(self, patient_id: str) -> list[ConsentForm]:
        """获取患者的所有知情同意书记录"""
        session = self.get_session()
        try:
            return session.query(ConsentForm).filter(ConsentForm.patient_id == patient_id).all()
        finally:
            session.close()

    # ========== 答题记录操作 ==========

    def create_question_record(
        self,
        consent_form_id: int,
        clause_id: str,
        question_id: int,
        user_answer: Optional[str],
        correct: bool,
    ) -> QuestionRecord:
        """创建答题记录"""
        session = self.get_session()
        try:
            record = QuestionRecord(
                consent_form_id=consent_form_id,
                clause_id=clause_id,
                question_id=question_id,
                user_answer=user_answer,
                correct=correct,
            )
            session.add(record)
            session.commit()
            session.refresh(record)
            return record
        finally:
            session.close()

    def get_consent_form_records(self, consent_form_id: int) -> list[QuestionRecord]:
        """获取知情同意书的所有答题记录"""
        session = self.get_session()
        try:
            return (
                session.query(QuestionRecord)
                .filter(QuestionRecord.consent_form_id == consent_form_id)
                .all()
            )
        finally:
            session.close()

    # ========== 误解统计操作 ==========

    def update_misunderstanding_stat(
        self,
        template_name: str,
        clause_id: str,
        clause_title: Optional[str] = None,
        is_misunderstanding: bool = True,
    ) -> MisunderstandingStat:
        """更新误解统计数据"""
        session = self.get_session()
        try:
            stat = (
                session.query(MisunderstandingStat)
                .filter(
                    MisunderstandingStat.template_name == template_name,
                    MisunderstandingStat.clause_id == clause_id,
                )
                .first()
            )

            if stat is None:
                stat = MisunderstandingStat(
                    template_name=template_name,
                    clause_id=clause_id,
                    clause_title=clause_title,
                    misunderstanding_count=0,
                    total_attempts=0,
                )
                session.add(stat)

            stat.total_attempts += 1
            if is_misunderstanding:
                stat.misunderstanding_count += 1

            session.commit()
            session.refresh(stat)
            return stat
        finally:
            session.close()

    def get_misunderstanding_stats(
        self,
        template_name: Optional[str] = None,
    ) -> list[MisunderstandingStat]:
        """获取误解统计数据"""
        session = self.get_session()
        try:
            query = session.query(MisunderstandingStat)
            if template_name:
                query = query.filter(MisunderstandingStat.template_name == template_name)
            # 按误解率排序（使用表达式而非属性）
            return query.order_by(
                (MisunderstandingStat.misunderstanding_count * 1.0 / MisunderstandingStat.total_attempts).desc()
            ).all()
        finally:
            session.close()

    def get_all_misunderstanding_stats(self) -> list[MisunderstandingStat]:
        """获取所有误解统计数据（跨模板）"""
        return self.get_misunderstanding_stats()


# 全局数据库实例
_db: Optional[Database] = None


def get_database(db_path: Optional[str] = None) -> Database:
    """获取全局数据库实例"""
    global _db
    if _db is None:
        _db = Database(db_path)
    return _db


def init_db(db_path: Optional[str] = None) -> Database:
    """初始化数据库并返回实例"""
    db = get_database(db_path)
    db.init_db()
    return db