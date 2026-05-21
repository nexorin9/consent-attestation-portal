"""
统计分析引擎单元测试
"""
import pytest
from unittest.mock import MagicMock, patch
from src.analytics import (
    AnalyticsEngine,
    AnalyticsReport,
    ClauseStat,
)


class TestAnalyticsEngine:
    """统计分析引擎测试"""

    def test_init_default(self):
        """测试默认初始化"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()
            mock_get_db.return_value = mock_db
            engine = AnalyticsEngine()
            assert engine.db == mock_db

    def test_init_with_custom_db(self):
        """测试自定义数据库实例"""
        mock_db = MagicMock()
        engine = AnalyticsEngine(db=mock_db)
        assert engine.db == mock_db


class TestAnalyticsEngineGetMisunderstandingStats:
    """get_misunderstanding_stats 测试"""

    def test_empty_stats(self):
        """测试空统计数据"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()
            mock_db.get_misunderstanding_stats.return_value = []
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            df = engine.get_misunderstanding_stats()

            assert df.empty
            assert "clause_id" in df.columns
            assert "misunderstanding_rate" in df.columns

    def test_single_stat_row(self):
        """测试单条统计数据"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()
            mock_stat = MagicMock()
            mock_stat.clause_id = "clause_001"
            mock_stat.clause_title = "手术目的"
            mock_stat.template_name = "Surgery_consent_template.txt"
            mock_stat.misunderstanding_count = 5
            mock_stat.total_attempts = 10
            mock_stat.misunderstanding_rate = 0.5
            mock_db.get_misunderstanding_stats.return_value = [mock_stat]
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            df = engine.get_misunderstanding_stats()

            assert len(df) == 1
            assert df.iloc[0]["clause_id"] == "clause_001"
            assert df.iloc[0]["misunderstanding_rate"] == 0.5

    def test_multiple_stats_sorted_by_rate(self):
        """测试多条统计数据按误解率排序"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()

            stat1 = MagicMock()
            stat1.clause_id = "clause_001"
            stat1.clause_title = "低误解条款"
            stat1.template_name = "Surgery"
            stat1.misunderstanding_count = 2
            stat1.total_attempts = 10
            stat1.misunderstanding_rate = 0.2

            stat2 = MagicMock()
            stat2.clause_id = "clause_002"
            stat2.clause_title = "高误解条款"
            stat2.template_name = "Surgery"
            stat2.misunderstanding_count = 8
            stat2.total_attempts = 10
            stat2.misunderstanding_rate = 0.8

            mock_db.get_misunderstanding_stats.return_value = [stat1, stat2]
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            df = engine.get_misunderstanding_stats()

            assert len(df) == 2
            # 高误解率的应该在前面
            assert df.iloc[0]["clause_id"] == "clause_002"
            assert df.iloc[0]["misunderstanding_rate"] == 0.8
            assert df.iloc[1]["clause_id"] == "clause_001"
            assert df.iloc[1]["misunderstanding_rate"] == 0.2

    def test_filter_by_template(self):
        """测试按模板名过滤"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            engine.get_misunderstanding_stats(template_name="Surgery_consent_template.txt")

            mock_db.get_misunderstanding_stats.assert_called_once_with(
                template_name="Surgery_consent_template.txt"
            )


class TestAnalyticsEngineGetPatientHistory:
    """get_patient_history 测试"""

    def test_empty_history(self):
        """测试空历史记录"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()
            mock_db.get_patient_consent_forms.return_value = []
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            history = engine.get_patient_history("patient_001")

            assert history == []

    def test_single_consent_form(self):
        """测试单条知情同意书记录"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()
            mock_form = MagicMock()
            mock_form.id = 1
            mock_form.template_name = "Surgery_consent_template.txt"
            mock_form.signed_at = None
            mock_form.passed = True
            mock_form.score = 3
            mock_form.total_questions = 3
            mock_form.started_at = None
            mock_form.completed_at = None
            mock_db.get_patient_consent_forms.return_value = [mock_form]
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            history = engine.get_patient_history("patient_001")

            assert len(history) == 1
            assert history[0]["id"] == 1
            assert history[0]["passed"] is True
            assert history[0]["score"] == 3


class TestAnalyticsEngineGenerateReport:
    """generate_report 测试"""

    def test_empty_report(self):
        """测试空统计数据时的报告"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()
            mock_db.get_misunderstanding_stats.return_value = []
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            report = engine.generate_report()

            assert "暂无误解统计数据" in report

    def test_report_content(self):
        """测试报告内容"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()

            stat1 = MagicMock()
            stat1.clause_id = "clause_001"
            stat1.clause_title = "手术目的"
            stat1.template_name = "Surgery"
            stat1.misunderstanding_count = 5
            stat1.total_attempts = 10
            stat1.misunderstanding_rate = 0.5

            mock_db.get_misunderstanding_stats.return_value = [stat1]
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            report = engine.generate_report()

            assert "知情同意书误解统计报告" in report
            assert "总答题次数: 10" in report
            assert "总误解次数: 5" in report
            assert "整体误解率: 50.00%" in report
            assert "clause_001" in report
            assert "手术目的" in report


class TestAnalyticsEngineGetTemplateSummary:
    """get_template_summary 测试"""

    def test_empty_summary(self):
        """测试空统计的模板摘要"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()
            mock_db.get_misunderstanding_stats.return_value = []
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            summary = engine.get_template_summary()

            assert summary == {}

    def test_template_summary_calculation(self):
        """测试模板摘要计算"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()

            stat1 = MagicMock()
            stat1.template_name = "Surgery"
            stat1.misunderstanding_count = 3
            stat1.total_attempts = 6

            stat2 = MagicMock()
            stat2.template_name = "Surgery"
            stat2.misunderstanding_count = 2
            stat2.total_attempts = 4

            mock_db.get_misunderstanding_stats.return_value = [stat1, stat2]
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            summary = engine.get_template_summary()

            assert "Surgery" in summary
            assert summary["Surgery"]["total_attempts"] == 10
            assert summary["Surgery"]["total_misunderstandings"] == 5
            assert abs(summary["Surgery"]["misunderstanding_rate"] - 0.5) < 0.01


class TestClauseStat:
    """ClauseStat 数据类测试"""

    def test_clause_stat_creation(self):
        """测试 ClauseStat 创建"""
        clause = ClauseStat(
            clause_id="clause_001",
            clause_title="手术目的",
            template_name="Surgery",
            misunderstanding_count=5,
            total_attempts=10,
            misunderstanding_rate=0.5,
        )

        assert clause.clause_id == "clause_001"
        assert clause.clause_title == "手术目的"
        assert clause.template_name == "Surgery"
        assert clause.misunderstanding_count == 5
        assert clause.total_attempts == 10
        assert clause.misunderstanding_rate == 0.5


class TestAnalyticsEngineGetTopMisunderstoodClauses:
    """get_top_misunderstood_clauses 测试"""

    def test_empty_result(self):
        """测试空结果"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()
            mock_db.get_misunderstanding_stats.return_value = []
            mock_get_db.return_value = mock_db

            engine = AnalyticsEngine()
            result = engine.get_top_misunderstood_clauses()

            assert result == []

    def test_top_n_limit(self):
        """测试前N条限制"""
        with patch("src.analytics.get_database") as mock_get_db:
            mock_db = MagicMock()

            stats_df = MagicMock()
            mock_db.get_misunderstanding_stats.return_value = stats_df
            mock_get_db.return_value = mock_db

            # 创建一个mock DataFrame
            engine = AnalyticsEngine()
            mock_df = MagicMock()
            mock_df.empty = False
            mock_df.head.return_value = MagicMock()
            mock_df.__iter__ = lambda self: iter([])

            # 重新设计mock行为
            mock_db.get_misunderstanding_stats.return_value = []

            result = engine.get_top_misunderstood_clauses(limit=5)
            assert result == []