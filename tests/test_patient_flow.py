"""
患者端答题全流程 - 端到端测试
测试患者完整知情同意流程：选择模板 → 阅读条款 → 答题 → 查看结果 → 数据库记录验证
"""
import pytest
import sys
import json
import os
from pathlib import Path
from unittest.mock import Mock, patch

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.consent_parser import ConsentDocument, ConsentClause
from src.attestation_engine import AttestationEngine, QuestionResult, AttestationResult
from src.database import Database, Patient, ConsentForm, QuestionRecord, init_db


class TestPatientFlow:
    """患者端答题全流程测试"""

    @pytest.fixture(autouse=True)
    def setup_method(self, tmp_path, sample_consent_text, sample_questions):
        """每个测试方法前的setup"""
        self.test_db_path = tmp_path / "test_patient_flow.db"
        self.db = Database(str(self.test_db_path))
        self.db.init_db()

        # 创建示例知情同意书模板
        self.template_path = tmp_path / "test_consent_template.txt"
        self.template_path.write_text(sample_consent_text, encoding='utf-8')

        self.sample_questions = sample_questions

    def test_step1_select_template(self):
        """Step 1: 选择模板"""
        # 测试模板文件存在
        assert self.template_path.exists()

        # 测试解析模板
        doc = ConsentDocument()
        doc.load_template(str(self.template_path))
        assert doc.template_name == "test_consent_template"
        assert doc.get_clause_count() == 5

        # 测试模板包含预期条款
        clauses = doc.get_clauses()
        clause_ids = [c.clause_id for c in clauses]
        assert "条款一" in clause_ids
        assert "条款二" in clause_ids

    def test_step2_read_consent(self, sample_consent_text):
        """Step 2: 阅读知情同意书"""
        doc = ConsentDocument()
        doc.load_from_text(sample_consent_text, template_name="测试模板")

        # 验证条款内容
        clauses = doc.get_clauses()
        assert len(clauses) == 5

        # 验证HTML渲染
        html = doc.render_html()
        assert "条款一" in html
        assert "手术目的" in html

        # 验证纯文本渲染
        text = doc.render_text()
        assert "条款一" in text
        assert "手术目的" in text

    def test_step3_take_test_with_mock_questions(self):
        """Step 3: 使用Mock题目答题"""
        engine = AttestationEngine(pass_threshold=1.0)

        # 模拟3道题目的答案
        questions = [
            {
                "id": 0,
                "clause_id": "条款一",
                "question_text": "本手术的主要目的是什么？",
                "options": ["A. 诊断疾病", "B. 治疗疾病", "C. 缓解症状", "D. 预防疾病"],
                "correct_answer": "B",
                "explanation": "手术的主要目的是治疗疾病。"
            },
            {
                "id": 1,
                "clause_id": "条款二",
                "question_text": "以下哪项是手术的潜在风险？",
                "options": ["A. 痊愈", "B. 好转", "C. 感染", "D. 康复"],
                "correct_answer": "C",
                "explanation": "感染是手术的潜在风险之一。"
            },
            {
                "id": 2,
                "clause_id": "条款三",
                "question_text": "替代方案包括哪些？",
                "options": ["A. 保守治疗", "B. 介入治疗", "C. 药物治疗", "D. 以上全部"],
                "correct_answer": "D",
                "explanation": "替代方案包括保守治疗、药物治疗和介入治疗。"
            }
        ]

        # 测试全部答对的情况
        user_answers = {0: "B", 1: "C", 2: "D"}
        result = engine.verify_answers(questions, user_answers)

        assert result.total_questions == 3
        assert result.correct_count == 3
        assert result.passed is True
        assert result.score == 1.0

    def test_step3_partial_answers_fail(self):
        """Step 3: 部分答错应该失败（pass_threshold=1.0）"""
        engine = AttestationEngine(pass_threshold=1.0)

        questions = [
            {
                "id": 0,
                "question_text": "测试题1",
                "correct_answer": "A",
                "explanation": "解释1"
            },
            {
                "id": 1,
                "question_text": "测试题2",
                "correct_answer": "B",
                "explanation": "解释2"
            }
        ]

        # 答错一题
        user_answers = {0: "A", 1: "A"}  # 第二题答错
        result = engine.verify_answers(questions, user_answers)

        assert result.total_questions == 2
        assert result.correct_count == 1
        assert result.passed is False
        assert result.score == 0.5

    def test_step3_answer_variations(self):
        """Step 3: 测试各种答案格式"""
        engine = AttestationEngine(pass_threshold=1.0)

        questions = [{
            "id": 0,
            "question_text": "测试题",
            "correct_answer": "B",
            "explanation": "解释"
        }]

        # 测试不同格式的正确答案
        test_cases = [
            ("B", 1),  # 纯字母
            ("B", 1),  # 带空格
            ("答案是B", 1),  # "答案是"格式
            ("正确答案：B", 1),  # "正确答案："格式
            ("A", 0),  # 错误答案
            ("C", 0),  # 错误答案
        ]

        for user_answer, expected_score in test_cases:
            result = engine.verify_answers(questions, {0: user_answer})
            assert result.correct_count == expected_score, f"Failed for answer: {user_answer}"

    def test_step4_show_result_pass(self):
        """Step 4: 显示认证结果 - 通过"""
        engine = AttestationEngine(pass_threshold=1.0)

        questions = [{
            "id": 0,
            "question_text": "测试题",
            "correct_answer": "A",
            "explanation": "解释"
        }]

        result = engine.verify_answers(questions, {0: "A"})
        report = engine.generate_report(result)

        assert "通过" in report
        assert "总题数: 1" in report
        assert "答对题数: 1" in report

    def test_step4_show_result_fail(self):
        """Step 4: 显示认证结果 - 未通过"""
        engine = AttestationEngine(pass_threshold=1.0)

        questions = [{
            "id": 0,
            "question_text": "测试题",
            "correct_answer": "A",
            "explanation": "解释"
        }]

        result = engine.verify_answers(questions, {0: "B"})
        report = engine.generate_report(result)

        assert "未通过" in report
        assert "错误题目:" in report

    def test_step5_database_record_patient(self):
        """Step 5: 数据库记录 - 患者创建"""
        # 创建患者
        patient = self.db.create_patient(
            patient_id="P001",
            name="张三",
            department="心外科"
        )
        assert patient.patient_id == "P001"
        assert patient.name == "张三"

        # 获取患者
        retrieved = self.db.get_patient("P001")
        assert retrieved is not None
        assert retrieved.name == "张三"

    def test_step5_database_record_consent_form(self):
        """Step 5: 数据库记录 - 知情同意书"""
        # 创建患者
        self.db.create_patient(patient_id="P001", name="张三")

        # 创建知情同意书
        consent = self.db.create_consent_form(
            patient_id="P001",
            template_name="手术知情同意书",
            total_questions=3
        )
        assert consent.patient_id == "P001"
        assert consent.template_name == "手术知情同意书"
        assert consent.passed is False

        # 更新结果
        updated = self.db.update_consent_form_result(
            consent_form_id=consent.id,
            passed=True,
            score=3
        )
        assert updated.passed is True
        assert updated.score == 3

    def test_step5_database_record_questions(self):
        """Step 5: 数据库记录 - 答题记录"""
        # 创建患者和知情同意书
        self.db.create_patient(patient_id="P001", name="张三")
        consent = self.db.create_consent_form(
            patient_id="P001",
            template_name="手术知情同意书",
            total_questions=3
        )

        # 记录答题
        self.db.create_question_record(
            consent_form_id=consent.id,
            clause_id="条款一",
            question_id=0,
            user_answer="B",
            correct=True
        )
        self.db.create_question_record(
            consent_form_id=consent.id,
            clause_id="条款二",
            question_id=1,
            user_answer="C",
            correct=True
        )
        self.db.create_question_record(
            consent_form_id=consent.id,
            clause_id="条款三",
            question_id=2,
            user_answer="D",
            correct=False
        )

        # 验证记录
        records = self.db.get_consent_form_records(consent.id)
        assert len(records) == 3

        correct_count = sum(1 for r in records if r.correct)
        assert correct_count == 2

    def test_step5_misunderstanding_stats(self):
        """Step 5: 数据库记录 - 误解统计"""
        # 创建患者和知情同意书
        self.db.create_patient(patient_id="P001", name="张三")
        consent = self.db.create_consent_form(
            patient_id="P001",
            template_name="手术知情同意书",
            total_questions=3
        )

        # 模拟答题：条款一答错2次，条款二答错1次
        for _ in range(2):
            self.db.update_misunderstanding_stat(
                template_name="手术知情同意书",
                clause_id="条款一",
                clause_title="手术目的",
                is_misunderstanding=True
            )
        self.db.update_misunderstanding_stat(
            template_name="手术知情同意书",
            clause_id="条款二",
            clause_title="手术风险",
            is_misunderstanding=True
        )
        # 条款三全部答对
        self.db.update_misunderstanding_stat(
            template_name="手术知情同意书",
            clause_id="条款三",
            clause_title="替代方案",
            is_misunderstanding=False
        )

        # 获取统计
        stats = self.db.get_misunderstanding_stats(template_name="手术知情同意书")
        assert len(stats) == 3

        # 按误解率排序
        stat_dict = {s.clause_id: s for s in stats}
        assert stat_dict["条款一"].misunderstanding_count == 2
        assert stat_dict["条款一"].total_attempts == 2
        assert stat_dict["条款三"].misunderstanding_count == 0

    def test_full_flow_pass(self):
        """完整流程测试 - 通过"""
        # Step 1: 选择模板
        doc = ConsentDocument()
        doc.load_from_text(
            "条款一、手术目的：测试内容\n条款二、手术风险：测试内容",
            template_name="测试模板"
        )
        assert doc.get_clause_count() == 2

        # Step 2: 阅读（验证解析）
        clauses = doc.get_clauses()
        assert len(clauses) == 2

        # Step 3: 答题
        engine = AttestationEngine(pass_threshold=1.0)
        questions = [
            {"id": 0, "clause_id": "条款一", "question_text": "手术目的是？", "correct_answer": "A", "explanation": ""},
            {"id": 1, "clause_id": "条款二", "question_text": "手术风险是？", "correct_answer": "B", "explanation": ""}
        ]
        result = engine.verify_answers(questions, {0: "A", 1: "B"})
        assert result.passed is True

        # Step 4: 查看结果
        report = engine.generate_report(result)
        assert "通过" in report

        # Step 5: 数据库记录
        patient = self.db.create_patient(patient_id="P001", name="测试患者")
        consent = self.db.create_consent_form(
            patient_id=patient.patient_id,
            template_name="测试模板",
            total_questions=2
        )
        self.db.update_consent_form_result(consent.id, passed=True, score=2)
        saved = self.db.get_consent_form(consent.id)
        assert saved.passed is True

    def test_full_flow_fail(self):
        """完整流程测试 - 未通过（答错一题）"""
        # Step 3: 答题 - 故意答错
        engine = AttestationEngine(pass_threshold=1.0)
        questions = [
            {"id": 0, "question_text": "题1", "correct_answer": "A", "explanation": ""},
            {"id": 1, "question_text": "题2", "correct_answer": "B", "explanation": ""}
        ]
        result = engine.verify_answers(questions, {0: "A", 1: "A"})  # 第二题答错
        assert result.passed is False

        # Step 4: 查看结果 - 验证错误提示
        report = engine.generate_report(result)
        assert "未通过" in report
        assert "错误题目" in report

    def test_pass_threshold_configurable(self):
        """测试通过阈值可配置"""
        # 80%通过阈值
        engine_80 = AttestationEngine(pass_threshold=0.8)
        questions = [
            {"id": 0, "question_text": "题1", "correct_answer": "A", "explanation": ""},
            {"id": 1, "question_text": "题2", "correct_answer": "B", "explanation": ""},
            {"id": 2, "question_text": "题3", "correct_answer": "C", "explanation": ""},
            {"id": 3, "question_text": "题4", "correct_answer": "D", "explanation": ""},
            {"id": 4, "question_text": "题5", "correct_answer": "A", "explanation": ""}
        ]

        # 答对4/5 = 80%
        result = engine_80.verify_answers(questions, {
            0: "A", 1: "B", 2: "C", 3: "D", 4: "A"
        })
        assert result.passed is True

        # 答对3/5 = 60% < 80% → should fail
        result2 = engine_80.verify_answers(questions, {
            0: "A", 1: "B", 2: "A", 3: "A", 4: "A"
        })
        assert result2.passed is False

    def test_empty_questions_handling(self):
        """测试空题目列表"""
        engine = AttestationEngine(pass_threshold=1.0)
        result = engine.verify_answers([], {})
        assert result.passed is True
        assert result.score == 1.0

    def test_database_patient_history(self):
        """测试患者历史记录查询"""
        # 创建多个患者
        for i in range(3):
            self.db.create_patient(patient_id=f"P00{i+1}", name=f"患者{i+1}")

        # 创建知情同意书记录
        for i in range(3):
            self.db.create_consent_form(
                patient_id="P001",
                template_name=f"模板{i+1}",
                total_questions=3
            )

        # 获取患者历史
        history = self.db.get_patient_consent_forms("P001")
        assert len(history) == 3

    def test_consent_form_not_found(self):
        """测试获取不存在的知情同意书"""
        result = self.db.get_consent_form(99999)
        assert result is None

    def test_patient_not_found(self):
        """测试获取不存在的患者"""
        result = self.db.get_patient("NOT_EXIST")
        assert result is None


class TestPatientFlowEdgeCases:
    """边界情况测试"""

    @pytest.fixture(autouse=True)
    def setup_method(self, tmp_path):
        """每个测试方法前的setup"""
        self.test_db_path = tmp_path / "test_edge_cases.db"
        self.db = Database(str(self.test_db_path))
        self.db.init_db()

    def test_answer_with_whitespace(self):
        """答案带空格的情况"""
        engine = AttestationEngine(pass_threshold=1.0)
        questions = [{"id": 0, "question_text": "测试", "correct_answer": "B", "explanation": ""}]

        result = engine.verify_answers(questions, {0: "  B  "})
        assert result.correct_count == 1

    def test_answer_case_insensitive(self):
        """答案大小写不敏感"""
        engine = AttestationEngine(pass_threshold=1.0)
        questions = [{"id": 0, "question_text": "测试", "correct_answer": "b", "explanation": ""}]

        result = engine.verify_answers(questions, {0: "B"})
        assert result.correct_count == 1

    def test_multiple_consent_forms_same_patient(self):
        """同一患者多个知情同意书"""
        self.db.create_patient(patient_id="P001", name="张三")

        for i in range(5):
            consent = self.db.create_consent_form(
                patient_id="P001",
                template_name=f"模板{i}",
                total_questions=3
            )
            self.db.update_consent_form_result(consent.id, passed=(i % 2 == 0), score=i)

        history = self.db.get_patient_consent_forms("P001")
        assert len(history) == 5

        passed_count = sum(1 for c in history if c.passed)
        assert passed_count == 3

    def test_misunderstanding_rate_calculation(self):
        """误解率计算"""
        # 创建统计记录
        for i in range(10):
            self.db.update_misunderstanding_stat(
                template_name="测试模板",
                clause_id="条款一",
                clause_title="测试条款",
                is_misunderstanding=(i < 6)  # 6次误解，4次正确
            )

        stats = self.db.get_misunderstanding_stats(template_name="测试模板")
        stat = stats[0]  # 按误解率排序，第一个应该是条款一

        assert stat.total_attempts == 10
        assert stat.misunderstanding_count == 6
        assert abs(stat.misunderstanding_rate - 0.6) < 0.001


if __name__ == "__main__":
    # 直接运行时执行测试
    pytest.main([__file__, "-v", "--tb=short"])