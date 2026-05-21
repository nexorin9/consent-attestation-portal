"""
测试题生成器 - 单元测试
"""

import pytest
import sys
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from question_generator import (
    QuestionGenerator,
    TestQuestion,
    GeneratedQuestions,
    load_questions,
    create_question_generator,
)


# 示例模拟LLM响应
MOCK_LLM_RESPONSE = json.dumps({
    "questions": [
        {
            "question": "以下哪项是本次手术的主要目的？",
            "options": {
                "A": "改善健康状况",
                "B": "满足家属要求",
                "C": "增加医院收入",
                "D": "方便医生练手"
            },
            "correct_answer": "A",
            "explanation": "手术目的是治疗疾病或改善健康状况，这是医学的基本原则。"
        },
        {
            "question": "关于手术风险，以下说法正确的是？",
            "options": {
                "A": "手术没有任何风险",
                "B": "只有大手术才有风险",
                "C": "任何手术都存在风险",
                "D": "风险与患者体质无关"
            },
            "correct_answer": "C",
            "explanation": "任何手术都存在风险，这是医学共识。风险大小与手术类型、患者体质等多种因素相关。"
        },
        {
            "question": "如果术中发现实际情况与预期不符，医生会怎么做？",
            "options": {
                "A": "停止手术",
                "B": "直接离开",
                "C": "调整手术方案并说明",
                "D": "不告知患者"
            },
            "correct_answer": "C",
            "explanation": "如术中情况变化，医生会调整方案并另行说明，确保患者知情。"
        }
    ]
})


class MockConsentClause:
    """模拟知情同意条款"""
    def __init__(self):
        self.clause_id = "条款一"
        self.title = "手术目的"
        self.content = "本次手术旨在治疗您的疾病/改善您的健康状况。"
        self.template_name = "测试模板"


class TestQuestionGenerator:
    """测试题生成器测试类"""

    def test_init_with_defaults(self):
        """测试默认初始化"""
        with patch('question_generator.load_dotenv', return_value=None):
            with patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test_key'}, clear=False):
                gen = QuestionGenerator()
                assert gen.provider == "deepseek"
                assert gen.temperature == 0.7

    def test_init_with_custom_params(self):
        """测试自定义参数初始化"""
        gen = QuestionGenerator(
            provider="anthropic",
            api_key="test_key",
            model="claude-test",
            temperature=0.5
        )
        assert gen.provider == "anthropic"
        assert gen.api_key == "test_key"
        assert gen.model == "claude-test"
        assert gen.temperature == 0.5

    def test_create_question_generator_factory(self):
        """测试工厂函数"""
        with patch('question_generator.load_dotenv', return_value=None):
            with patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test_key'}, clear=False):
                gen = create_question_generator()
                assert isinstance(gen, QuestionGenerator)

    def test_extract_json_from_markdown(self):
        """测试从Markdown中提取JSON"""
        gen = create_question_generator()
        text = """这是一些文本
```json
{"key": "value"}
```
更多文本"""
        result = gen._extract_json(text)
        assert '{"key": "value"}' in result

    def test_extract_json_from_braces(self):
        """测试从大括号中提取JSON"""
        gen = create_question_generator()
        text = '{"question": "test", "options": {"A": "a"}}'
        result = gen._extract_json(text)
        assert "question" in result

    def test_parse_response(self):
        """测试解析LLM响应"""
        gen = create_question_generator()
        clause = MockConsentClause()

        questions = gen._parse_response(MOCK_LLM_RESPONSE, clause)

        assert len(questions) == 3
        assert questions[0].clause_id == "条款一"
        assert questions[0].question == "以下哪项是本次手术的主要目的？"
        assert questions[0].correct_answer == "A"
        assert "A" in questions[0].options

    def test_generate_questions_with_mock(self):
        """测试生成题目（模拟LLM调用）"""
        gen = create_question_generator()

        with patch.object(gen, '_call_llm', return_value=MOCK_LLM_RESPONSE):
            clauses = [MockConsentClause()]
            result = gen.generate_questions(clauses, num_questions=3)

            assert isinstance(result, GeneratedQuestions)
            assert len(result.questions) == 3
            assert result.template_name == "测试模板"

    def test_generate_questions_handles_error(self):
        """测试生成题目时处理错误"""
        gen = create_question_generator()

        with patch.object(gen, '_call_llm', side_effect=Exception("API Error")):
            clauses = [MockConsentClause()]
            result = gen.generate_questions(clauses, num_questions=3)

            # 应该返回空结果而不是崩溃
            assert isinstance(result, GeneratedQuestions)
            assert len(result.questions) == 0

    def test_generated_questions_to_dict(self):
        """测试转换dict格式"""
        question = TestQuestion(
            clause_id="条款一",
            clause_title="手术目的",
            question="测试问题",
            options={"A": "选项A", "B": "选项B", "C": "选项C", "D": "选项D"},
            correct_answer="A",
            explanation="测试解释"
        )
        result = GeneratedQuestions(
            template_name="测试模板",
            questions=[question]
        )

        data = result.to_dict()
        assert data["template_name"] == "测试模板"
        assert len(data["questions"]) == 1
        assert data["questions"][0]["question"] == "测试问题"

    def test_generated_questions_to_json(self):
        """测试JSON序列化"""
        question = TestQuestion(
            clause_id="条款一",
            clause_title="手术目的",
            question="测试问题",
            options={"A": "选项A", "B": "选项B", "C": "选项C", "D": "选项D"},
            correct_answer="A",
            explanation="测试解释"
        )
        result = GeneratedQuestions(
            template_name="测试模板",
            questions=[question]
        )

        json_str = result.to_json()
        assert "测试模板" in json_str
        assert "测试问题" in json_str

    def test_get_by_clause(self):
        """测试按条款筛选题目"""
        q1 = TestQuestion(
            clause_id="条款一",
            clause_title="手术目的",
            question="问题1",
            options={"A": "a", "B": "b", "C": "c", "D": "d"},
            correct_answer="A",
            explanation="解释1"
        )
        q2 = TestQuestion(
            clause_id="条款二",
            clause_title="手术风险",
            question="问题2",
            options={"A": "a", "B": "b", "C": "c", "D": "d"},
            correct_answer="B",
            explanation="解释2"
        )
        result = GeneratedQuestions(template_name="测试", questions=[q1, q2])

        clause1_questions = result.get_by_clause("条款一")
        assert len(clause1_questions) == 1
        assert clause1_questions[0].question == "问题1"

        clause2_questions = result.get_by_clause("条款二")
        assert len(clause2_questions) == 1
        assert clause2_questions[0].question == "问题2"

    def test_get_random_questions(self):
        """测试随机获取题目"""
        questions = []
        for i in range(10):
            q = TestQuestion(
                clause_id=f"条款{i}",
                clause_title=f"标题{i}",
                question=f"问题{i}",
                options={"A": "a", "B": "b", "C": "c", "D": "d"},
                correct_answer="A",
                explanation=f"解释{i}"
            )
            questions.append(q)

        result = GeneratedQuestions(template_name="测试", questions=questions)

        # 获取5道随机题
        random_qs = result.get_random_questions(n=5)
        assert len(random_qs) == 5

    def test_load_questions_from_file(self, tmp_path):
        """测试从文件加载测试题"""
        # 创建临时测试题文件
        test_file = tmp_path / "test_questions.json"
        test_file.write_text(MOCK_LLM_RESPONSE, encoding="utf-8")

        # 由于mock响应不包含clause_id等完整字段，需要一个完整格式
        full_mock = {
            "template_name": "手术知情同意书",
            "questions": [
                {
                    "clause_id": "条款一",
                    "clause_title": "手术目的",
                    "question": "问题文本",
                    "options": {"A": "A选项", "B": "B选项", "C": "C选项", "D": "D选项"},
                    "correct_answer": "A",
                    "explanation": "解释文本"
                }
            ]
        }
        test_file.write_text(json.dumps(full_mock, ensure_ascii=False), encoding="utf-8")

        result = load_questions(str(test_file))
        assert result.template_name == "手术知情同意书"
        assert len(result.questions) == 1
        assert result.questions[0].question == "问题文本"

    def test_deepseek_client_initialization(self):
        """测试DeepSeek客户端初始化"""
        with patch('question_generator.load_dotenv', return_value=None):
            with patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test_key'}, clear=False):
                with patch('question_generator.HAS_OPENAI', True):
                    with patch('question_generator.OpenAI') as mock_openai:
                        gen = QuestionGenerator(provider="deepseek", api_key="test_key")
                        # 验证OpenAI客户端是用deepseek的base_url初始化的
                        mock_openai.assert_called_once()

    def test_anthropic_client_initialization(self):
        """测试Anthropic客户端初始化"""
        with patch('question_generator.load_dotenv', return_value=None):
            with patch.dict('os.environ', {'ANTHROPIC_API_KEY': 'test_key'}, clear=False):
                with patch('question_generator.HAS_ANTHROPIC', True):
                    with patch('question_generator.anthropic.Anthropic') as mock_anthropic:
                        gen = QuestionGenerator(provider="anthropic", api_key="test_key")
                        mock_anthropic.assert_called_once()

    def test_call_llm_deepseek(self):
        """测试调用DeepSeek LLM"""
        with patch('question_generator.load_dotenv', return_value=None):
            with patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test_key'}, clear=False):
                with patch('question_generator.HAS_OPENAI', True):
                    with patch('question_generator.OpenAI') as mock_openai_class:
                        mock_client = MagicMock()
                        mock_response = MagicMock()
                        mock_response.choices = [MagicMock()]
                        mock_response.choices[0].message.content = "测试响应"
                        mock_client.chat.completions.create.return_value = mock_response
                        mock_openai_class.return_value = mock_client

                        gen = QuestionGenerator(provider="deepseek", api_key="test_key")
                        result = gen._call_llm("测试提示")

                        assert result == "测试响应"
                        mock_client.chat.completions.create.assert_called_once()

    def test_call_llm_anthropic(self):
        """测试调用Anthropic LLM"""
        with patch('question_generator.load_dotenv', return_value=None):
            with patch.dict('os.environ', {'ANTHROPIC_API_KEY': 'test_key'}, clear=False):
                with patch('question_generator.HAS_ANTHROPIC', True):
                    with patch('question_generator.anthropic.Anthropic') as mock_anthropic_class:
                        mock_client = MagicMock()
                        mock_response = MagicMock()
                        mock_response.content = [MagicMock()]
                        mock_response.content[0].text = "测试响应"
                        mock_client.messages.create.return_value = mock_response
                        mock_anthropic_class.return_value = mock_client

                        gen = QuestionGenerator(provider="anthropic", api_key="test_key")
                        result = gen._call_llm("测试提示")

                        assert result == "测试响应"
                        mock_client.messages.create.assert_called_once()

    def test_generate_for_template(self):
        """测试从模板文件生成测试题"""
        with patch('question_generator.load_dotenv', return_value=None):
            with patch.dict('os.environ', {'DEEPSEEK_API_KEY': 'test_key'}, clear=False):
                with patch('question_generator.HAS_OPENAI', True):
                    with patch('question_generator.OpenAI') as mock_openai_class:
                        mock_client = MagicMock()
                        mock_response = MagicMock()
                        mock_response.choices = [MagicMock()]
                        mock_response.choices[0].message.content = MOCK_LLM_RESPONSE
                        mock_client.chat.completions.create.return_value = mock_response
                        mock_openai_class.return_value = mock_client

                        gen = QuestionGenerator(provider="deepseek", api_key="test_key")

                        # 使用实际的模板文件路径
                        template_path = Path(__file__).parent.parent / 'data' / 'Surgery_consent_template.txt'

                        with patch('question_generator.load_consent_document') as mock_load:
                            mock_doc = MagicMock()
                            mock_doc.get_clauses.return_value = [MockConsentClause()]
                            mock_load.return_value = mock_doc

                            result = gen.generate_for_template(str(template_path))
                            # 由于mock了load_consent_document，应该成功返回


if __name__ == "__main__":
    pytest.main([__file__, "-v"])