"""
答题认证引擎 - 验证患者知情同意书测试答案
"""
import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class QuestionResult:
    """单题评分结果"""
    question_id: int
    question_text: str
    user_answer: str
    correct_answer: str
    score: int  # 0-1
    explanation: str


@dataclass
class AttestationResult:
    """完整认证结果"""
    total_questions: int
    correct_count: int
    score: float  # 0-1
    passed: bool
    details: list[QuestionResult]
    pass_threshold: float


class AttestationEngine:
    """
    答题认证引擎

    支持两种评分模式:
    - 规则匹配模式: 直接匹配选项字母(A/B/C/D)
    - LLM辅助评分模式: 使用LLM评估开放式回答
    """

    def __init__(self, pass_threshold: float = 1.0, use_llm: bool = False):
        """
        初始化认证引擎

        Args:
            pass_threshold: 通过阈值（默认1.0表示全部答对才算通过）
            use_llm: 是否使用LLM辅助评分（默认False）
        """
        self.pass_threshold = pass_threshold
        self.use_llm = use_llm

    def score_question(self, question: dict, user_answer: str) -> int:
        """
        单题评分

        Args:
            question: 题目字典，包含正确选项
            user_answer: 用户答案

        Returns:
            得分 0 或 1
        """
        if self.use_llm:
            return self._score_with_llm(question, user_answer)
        return self._score_with_rules(question, user_answer)

    def _score_with_rules(self, question: dict, user_answer: str) -> int:
        """基于规则评分 - 仅匹配选项"""
        correct = question.get("correct_answer", "").strip().upper()
        user = user_answer.strip().upper()

        # 标准化答案格式
        if correct.startswith("答案:") or correct.startswith("正确答案:"):
            correct = re.sub(r"^[答案正确答案:：\s]+", "", correct).strip()

        # 直接匹配
        if user == correct:
            return 1

        # 提取字母选项匹配 (支持"答案是A"等格式)
        correct_match = re.search(r"\b([A-D])\b", correct)
        user_match = re.search(r"\b([A-D])\b", user)

        if correct_match and user_match:
            return 1 if correct_match.group(1) == user_match.group(1) else 0

        # 额外处理：正确答案可能是"答案是A"而用户答案是"A"
        # 从正确答案中提取最后一个A-D字母
        correct_letters = re.findall(r"[A-D]", correct)
        user_letters = re.findall(r"[A-D]", user)
        if correct_letters and user_letters:
            return 1 if correct_letters[-1] == user_letters[-1] else 0

        return 0

    def _score_with_llm(self, question: dict, user_answer: str) -> int:
        """
        使用LLM辅助评分（占位实现）

        实际使用时需要调用LLM API评估开放式回答
        当前版本返回规则匹配结果
        """
        # TODO: 实现LLM评分逻辑
        return self._score_with_rules(question, user_answer)

    def verify_answers(
        self,
        questions: list[dict],
        user_answers: dict[int, str],
        patient_id: Optional[str] = None
    ) -> AttestationResult:
        """
        验证患者答题结果

        Args:
            questions: 题目列表，每个题目包含 id, question_text, options, correct_answer, explanation
            user_answers: 用户答案字典，key为题目索引，value为用户答案
            patient_id: 患者ID（可选，用于日志）

        Returns:
            AttestationResult: 包含通过/未通过判定和详细得分
        """
        results: list[QuestionResult] = []
        correct_count = 0

        for i, q in enumerate(questions):
            user_answer = user_answers.get(i, "")
            score = self.score_question(q, user_answer)
            correct_count += score

            results.append(QuestionResult(
                question_id=q.get("id", i),
                question_text=q.get("question_text", ""),
                user_answer=user_answer,
                correct_answer=q.get("correct_answer", ""),
                score=score,
                explanation=q.get("explanation", "")
            ))

        total = len(questions)
        # 空题目列表视为通过（没有题目需要认证）
        if total == 0:
            final_score = 1.0
            passed = True
        else:
            final_score = correct_count / total
            passed = final_score >= self.pass_threshold

        return AttestationResult(
            total_questions=total,
            correct_count=correct_count,
            score=final_score,
            passed=passed,
            details=results,
            pass_threshold=self.pass_threshold
        )

    def generate_report(self, result: AttestationResult) -> str:
        """
        生成认证结果文本报告

        Args:
            result: 认证结果

        Returns:
            格式化的文本报告
        """
        status = "通过" if result.passed else "未通过"
        lines = [
            "=" * 40,
            "知情同意书认证报告",
            "=" * 40,
            f"总题数: {result.total_questions}",
            f"答对题数: {result.correct_count}",
            f"得分: {result.score:.1%}",
            f"结果: {status}",
            "=" * 40,
        ]

        if not result.passed:
            lines.append("")
            lines.append("错误题目:")
            for detail in result.details:
                if detail.score == 0:
                    lines.append(f"  - 第{detail.question_id}题: {detail.question_text}")
                    lines.append(f"    正确答案: {detail.correct_answer}")
                    lines.append(f"    您的答案: {detail.user_answer}")

        return "\n".join(lines)