"""
统计分析模块 - 知情同意书误解统计
生成误解率排行榜、患者答题历史、文本摘要报告
"""
from dataclasses import dataclass
from typing import Optional

import pandas as pd

from src.database import Database, get_database


@dataclass
class ClauseStat:
    """条款统计数据"""
    clause_id: str
    clause_title: Optional[str]
    template_name: str
    misunderstanding_count: int
    total_attempts: int
    misunderstanding_rate: float


@dataclass
class AnalyticsReport:
    """分析报告"""
    total_responses: int
    total_misunderstandings: int
    overall_misunderstanding_rate: float
    top_misunderstood_clauses: list[ClauseStat]
    template_summary: dict[str, dict[str, int]]


class AnalyticsEngine:
    """统计分析引擎"""

    def __init__(self, db: Optional[Database] = None):
        """
        初始化分析引擎

        Args:
            db: 数据库实例，默认使用全局实例
        """
        self.db = db or get_database()

    def get_misunderstanding_stats(
        self,
        template_name: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        获取误解统计数据

        Args:
            template_name: 可选，按模板名过滤

        Returns:
            DataFrame: 包含 clause_id, template_name, misunderstanding_rate, total_attempts, misunderstanding_count, clause_title
        """
        stats = self.db.get_misunderstanding_stats(template_name=template_name)

        if not stats:
            return pd.DataFrame(
                columns=[
                    "clause_id",
                    "template_name",
                    "clause_title",
                    "misunderstanding_count",
                    "total_attempts",
                    "misunderstanding_rate",
                ]
            )

        data = []
        for stat in stats:
            rate = stat.misunderstanding_rate
            data.append(
                {
                    "clause_id": stat.clause_id,
                    "template_name": stat.template_name,
                    "clause_title": stat.clause_title,
                    "misunderstanding_count": stat.misunderstanding_count,
                    "total_attempts": stat.total_attempts,
                    "misunderstanding_rate": rate,
                }
            )

        df = pd.DataFrame(data)
        # 按误解率降序排序
        if not df.empty:
            df = df.sort_values("misunderstanding_rate", ascending=False)
        return df

    def get_patient_history(self, patient_id: str) -> list[dict]:
        """
        获取患者的知情同意书答题历史

        Args:
            patient_id: 患者ID

        Returns:
            list[dict]: 知情同意书记录列表
        """
        consent_forms = self.db.get_patient_consent_forms(patient_id)

        history = []
        for form in consent_forms:
            history.append(
                {
                    "id": form.id,
                    "template_name": form.template_name,
                    "signed_at": form.signed_at,
                    "passed": form.passed,
                    "score": form.score,
                    "total_questions": form.total_questions,
                    "started_at": form.started_at,
                    "completed_at": form.completed_at,
                }
            )
        return history

    def generate_report(
        self,
        template_name: Optional[str] = None,
        top_n: int = 10,
    ) -> str:
        """
        生成误解统计文本报告

        Args:
            template_name: 可选，按模板名过滤
            top_n: 展示前N条误解条款

        Returns:
            str: 文本报告
        """
        stats_df = self.get_misunderstanding_stats(template_name=template_name)

        if stats_df.empty:
            return "暂无误解统计数据"

        total_responses = stats_df["total_attempts"].sum()
        total_misunderstandings = stats_df["misunderstanding_count"].sum()
        overall_rate = (
            total_misunderstandings / total_responses if total_responses > 0 else 0.0
        )

        # 条款排行榜
        top_clauses = stats_df.head(top_n)

        lines = []
        lines.append("=" * 60)
        lines.append("知情同意书误解统计报告")
        lines.append("=" * 60)
        lines.append("")

        if template_name:
            lines.append(f"模板: {template_name}")
        else:
            lines.append("模板: 全部")
        lines.append(f"总答题次数: {total_responses}")
        lines.append(f"总误解次数: {total_misunderstandings}")
        lines.append(f"整体误解率: {overall_rate:.2%}")
        lines.append("")

        # 误解率排行榜
        lines.append("-" * 60)
        lines.append("误解率排行榜（TOP{}）".format(top_n))
        lines.append("-" * 60)

        for idx, row in top_clauses.iterrows():
            rate = row["misunderstanding_rate"]
            lines.append(
                "[{rate:>6.2%}] {template} / {clause_id} - {title} "
                "({count}/{total})".format(
                    rate=rate,
                    template=row["template_name"],
                    clause_id=row["clause_id"],
                    title=row["clause_title"] or "(无标题)",
                    count=row["misunderstanding_count"],
                    total=row["total_attempts"],
                )
            )

        lines.append("")
        lines.append("=" * 60)

        return "\n".join(lines)

    def get_template_summary(self, template_name: Optional[str] = None) -> dict:
        """
        获取按模板分组的统计摘要

        Args:
            template_name: 可选，按模板名过滤

        Returns:
            dict: {template_name: {total_attempts, total_misunderstandings, rate}}
        """
        stats = self.db.get_misunderstanding_stats(template_name=template_name)

        summary: dict[str, dict[str, int]] = {}
        for stat in stats:
            if stat.template_name not in summary:
                summary[stat.template_name] = {
                    "total_attempts": 0,
                    "total_misunderstandings": 0,
                }
            summary[stat.template_name]["total_attempts"] += stat.total_attempts
            summary[stat.template_name]["total_misunderstandings"] += (
                stat.misunderstanding_count
            )

        # 计算误解率
        for template_name_key, data in summary.items():
            attempts = data["total_attempts"]
            if attempts > 0:
                data["misunderstanding_rate"] = data["total_misunderstandings"] / attempts
            else:
                data["misunderstanding_rate"] = 0.0

        return summary

    def get_top_misunderstood_clauses(
        self,
        template_name: Optional[str] = None,
        limit: int = 10,
    ) -> list[ClauseStat]:
        """
        获取误解率最高的条款列表

        Args:
            template_name: 可选，按模板名过滤
            limit: 返回条数限制

        Returns:
            list[ClauseStat]: 误解条款列表
        """
        stats_df = self.get_misunderstanding_stats(template_name=template_name)

        if stats_df.empty:
            return []

        top_df = stats_df.head(limit)
        return [
            ClauseStat(
                clause_id=row["clause_id"],
                clause_title=row["clause_title"],
                template_name=row["template_name"],
                misunderstanding_count=row["misunderstanding_count"],
                total_attempts=row["total_attempts"],
                misunderstanding_rate=row["misunderstanding_rate"],
            )
            for _, row in top_df.iterrows()
        ]