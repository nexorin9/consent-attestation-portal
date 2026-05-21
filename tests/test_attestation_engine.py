"""
答题认证引擎单元测试
"""
import pytest
from src.attestation_engine import (
    AttestationEngine,
    AttestationResult,
    QuestionResult
)


class TestAttestationEngine:
    """答题认证引擎测试"""

    def test_init_default(self):
        """测试默认初始化"""
        engine = AttestationEngine()
        assert engine.pass_threshold == 1.0
        assert engine.use_llm is False

    def test_init_custom_threshold(self):
        """测试自定义通过阈值"""
        engine = AttestationEngine(pass_threshold=0.7)
        assert engine.pass_threshold == 0.7

    def test_init_with_llm(self):
        """测试LLM模式初始化"""
        engine = AttestationEngine(use_llm=True)
        assert engine.use_llm is True

    def test_score_question_correct(self):
        """测试正确答案评分"""
        engine = AttestationEngine()
        question = {
            "id": 1,
            "question_text": "手术的目的是什么？",
            "options": {"A": "治疗疾病", "B": "美化外观", "C": "实验目的", "D": "其他"},
            "correct_answer": "A",
            "explanation": "手术的主要目的是治疗疾病"
        }
        assert engine.score_question(question, "A") == 1

    def test_score_question_incorrect(self):
        """测试错误答案评分"""
        engine = AttestationEngine()
        question = {
            "id": 1,
            "question_text": "手术的目的是什么？",
            "options": {"A": "治疗疾病", "B": "美化外观", "C": "实验目的", "D": "其他"},
            "correct_answer": "A",
            "explanation": "手术的主要目的是治疗疾病"
        }
        assert engine.score_question(question, "B") == 0

    def test_score_question_case_insensitive(self):
        """测试答案大小写不敏感"""
        engine = AttestationEngine()
        question = {
            "id": 1,
            "correct_answer": "A"
        }
        assert engine.score_question(question, "a") == 1
        assert engine.score_question(question, "A") == 1

    def test_score_question_with_prefix(self):
        """测试带前缀的正确答案"""
        engine = AttestationEngine()
        question = {
            "id": 1,
            "correct_answer": "答案: A"
        }
        assert engine.score_question(question, "A") == 1

    def test_score_question_with_chinese_prefix(self):
        """测试带中文前缀的正确答案"""
        engine = AttestationEngine()
        question = {
            "id": 1,
            "correct_answer": "正确答案: B"
        }
        assert engine.score_question(question, "B") == 1

    def test_score_question_partial_match(self):
        """测试部分匹配"""
        engine = AttestationEngine()
        question = {
            "id": 1,
            "correct_answer": "答案是A"
        }
        assert engine.score_question(question, "A") == 1

    def test_score_question_empty_answer(self):
        """测试空答案"""
        engine = AttestationEngine()
        question = {
            "id": 1,
            "correct_answer": "A"
        }
        assert engine.score_question(question, "") == 0

    def test_verify_answers_all_correct(self):
        """测试全部答对的情况"""
        engine = AttestationEngine(pass_threshold=1.0)
        questions = [
            {
                "id": 1,
                "question_text": "题目1",
                "correct_answer": "A",
                "explanation": "解释1"
            },
            {
                "id": 2,
                "question_text": "题目2",
                "correct_answer": "B",
                "explanation": "解释2"
            },
            {
                "id": 3,
                "question_text": "题目3",
                "correct_answer": "C",
                "explanation": "解释3"
            }
        ]
        user_answers = {0: "A", 1: "B", 2: "C"}

        result = engine.verify_answers(questions, user_answers)

        assert result.passed is True
        assert result.correct_count == 3
        assert result.score == 1.0
        assert result.total_questions == 3

    def test_verify_answers_partial_correct(self):
        """测试部分答对的情况"""
        engine = AttestationEngine(pass_threshold=0.7)
        questions = [
            {
                "id": 1,
                "question_text": "题目1",
                "correct_answer": "A",
                "explanation": "解释1"
            },
            {
                "id": 2,
                "question_text": "题目2",
                "correct_answer": "B",
                "explanation": "解释2"
            },
            {
                "id": 3,
                "question_text": "题目3",
                "correct_answer": "C",
                "explanation": "解释3"
            }
        ]
        user_answers = {0: "A", 1: "B", 2: "A"}  # 2题正确

        result = engine.verify_answers(questions, user_answers)

        # 2/3 = 0.667 < 0.7，不通过
        assert result.passed is False
        assert result.correct_count == 2
        assert abs(result.score - 0.667) < 0.01

    def test_verify_answers_all_incorrect(self):
        """测试全部答错的情况"""
        engine = AttestationEngine(pass_threshold=1.0)
        questions = [
            {
                "id": 1,
                "question_text": "题目1",
                "correct_answer": "A",
                "explanation": "解释1"
            },
            {
                "id": 2,
                "question_text": "题目2",
                "correct_answer": "B",
                "explanation": "解释2"
            }
        ]
        user_answers = {0: "C", 1: "D"}

        result = engine.verify_answers(questions, user_answers)

        assert result.passed is False
        assert result.correct_count == 0
        assert result.score == 0.0

    def test_verify_answers_missing_answer(self):
        """测试漏答题目的情况"""
        engine = AttestationEngine(pass_threshold=1.0)
        questions = [
            {
                "id": 1,
                "question_text": "题目1",
                "correct_answer": "A",
                "explanation": "解释1"
            },
            {
                "id": 2,
                "question_text": "题目2",
                "correct_answer": "B",
                "explanation": "解释2"
            }
        ]
        user_answers = {0: "A"}  # 缺少第2题

        result = engine.verify_answers(questions, user_answers)

        assert result.correct_count == 1
        assert result.score == 0.5
        assert result.passed is False

    def test_verify_answers_empty_questions(self):
        """测试空题目列表"""
        engine = AttestationEngine()
        result = engine.verify_answers([], {})

        assert result.total_questions == 0
        assert result.correct_count == 0
        # 空题目列表视为通过（没有题目需要认证，得分1.0）
        assert result.score == 1.0
        assert result.passed is True

    def test_generate_report_passed(self):
        """测试生成通过报告"""
        engine = AttestationEngine()
        result = AttestationResult(
            total_questions=3,
            correct_count=3,
            score=1.0,
            passed=True,
            details=[],
            pass_threshold=1.0
        )

        report = engine.generate_report(result)

        assert "通过" in report
        assert "总题数: 3" in report
        assert "答对题数: 3" in report
        assert "得分: 100.0%" in report

    def test_generate_report_failed(self):
        """测试生成未通过报告"""
        engine = AttestationEngine()
        result = AttestationResult(
            total_questions=3,
            correct_count=1,
            score=0.333,
            passed=False,
            details=[
                QuestionResult(
                    question_id=1,
                    question_text="题目1",
                    user_answer="B",
                    correct_answer="A",
                    score=0,
                    explanation="解释"
                ),
                QuestionResult(
                    question_id=2,
                    question_text="题目2",
                    user_answer="B",
                    correct_answer="B",
                    score=1,
                    explanation="解释"
                ),
                QuestionResult(
                    question_id=3,
                    question_text="题目3",
                    user_answer="C",
                    correct_answer="A",
                    score=0,
                    explanation="解释"
                )
            ],
            pass_threshold=1.0
        )

        report = engine.generate_report(result)

        assert "未通过" in report
        assert "错误题目" in report
        assert "第1题" in report
        assert "第3题" in report

    def test_threshold_0_7_full_pass(self):
        """测试阈值0.7时全部答对通过"""
        engine = AttestationEngine(pass_threshold=0.7)
        questions = [
            {"id": 1, "question_text": "题目1", "correct_answer": "A"},
            {"id": 2, "question_text": "题目2", "correct_answer": "B"},
            {"id": 3, "question_text": "题目3", "correct_answer": "C"}
        ]
        user_answers = {0: "A", 1: "B", 2: "C"}

        result = engine.verify_answers(questions, user_answers)

        assert result.passed is True
        assert result.score == 1.0

    def test_threshold_0_7_partial_pass(self):
        """测试阈值0.7时部分答对通过"""
        engine = AttestationEngine(pass_threshold=0.7)
        questions = [
            {"id": 1, "question_text": "题目1", "correct_answer": "A"},
            {"id": 2, "question_text": "题目2", "correct_answer": "B"},
            {"id": 3, "question_text": "题目3", "correct_answer": "C"}
        ]
        user_answers = {0: "A", 1: "B", 2: "A"}  # 2题正确 = 0.667

        result = engine.verify_answers(questions, user_answers)

        # 2/3 = 0.667 < 0.7，应该不通过
        assert result.passed is False
        assert result.correct_count == 2


class TestQuestionResult:
    """QuestionResult数据类测试"""

    def test_question_result_creation(self):
        """测试QuestionResult创建"""
        result = QuestionResult(
            question_id=1,
            question_text="测试题目",
            user_answer="A",
            correct_answer="A",
            score=1,
            explanation="测试解释"
        )

        assert result.question_id == 1
        assert result.question_text == "测试题目"
        assert result.user_answer == "A"
        assert result.correct_answer == "A"
        assert result.score == 1
        assert result.explanation == "测试解释"


class TestAttestationResult:
    """AttestationResult数据类测试"""

    def test_attestation_result_creation(self):
        """测试AttestationResult创建"""
        result = AttestationResult(
            total_questions=5,
            correct_count=4,
            score=0.8,
            passed=True,
            details=[],
            pass_threshold=0.7
        )

        assert result.total_questions == 5
        assert result.correct_count == 4
        assert result.score == 0.8
        assert result.passed is True
        assert result.pass_threshold == 0.7