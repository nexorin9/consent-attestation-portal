"""
LLM测试题生成器
基于知情同意书条款，生成患者理解测试题
"""

import json
import os
from dataclasses import dataclass, asdict
from typing import List, Optional, Dict, Any
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

# 尝试导入LLM客户端
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False

try:
    import anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False


@dataclass
class TestQuestion:
    """测试题"""
    clause_id: str
    clause_title: str
    question: str
    options: Dict[str, str]  # A/B/C/D -> 选项文本
    correct_answer: str     # A/B/C/D
    explanation: str         # 解释文本


@dataclass
class GeneratedQuestions:
    """生成的测试题集合"""
    template_name: str
    questions: List[TestQuestion]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "template_name": self.template_name,
            "questions": [asdict(q) for q in self.questions]
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    def get_by_clause(self, clause_id: str) -> List[TestQuestion]:
        return [q for q in self.questions if q.clause_id == clause_id]

    def get_random_questions(self, n: int = 9) -> List[TestQuestion]:
        """随机获取N道题"""
        import random
        return random.sample(self.questions, min(n, len(self.questions)))


class QuestionGenerator:
    """
    测试题生成器

    使用LLM为知情同意书条款生成理解测试题
    """

    # 默认Prompt模板
    DEFAULT_PROMPT_TEMPLATE = """你是一位医疗知情同意专员，负责为患者生成理解测试题。

请仔细阅读以下知情同意书条款，然后生成{num_questions}道理解测试题。

要求：
1. 题目难度适中，适合普通患者理解
2. 每题必须有4个选项（A/B/C/D），其中1个为正确答案
3. 每题必须包含解释，说明为什么该选项正确或错误
4. 题目应测试患者对条款关键信息的理解，而非死记硬背
5. 避免在选项中出现"以上都是"、"以上都不是"等模糊选项

---
条款编号：{clause_id}
条款标题：{clause_title}
条款内容：
{clause_content}
---

请以JSON格式返回，格式如下：
{{
    "questions": [
        {{
            "question": "题目文本",
            "options": {{
                "A": "选项A文本",
                "B": "选项B文本",
                "C": "选项C文本",
                "D": "选项D文本"
            }},
            "correct_answer": "A",
            "explanation": "解释文本"
        }}
    ]
}}
"""

    def __init__(
        self,
        provider: Optional[str] = None,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        temperature: float = 0.7,
        lazy_init: bool = True,
    ):
        """
        初始化测试题生成器

        Args:
            provider: LLM提供商 ("deepseek" / "anthropic" / "openai")，默认从环境变量读取
            api_key: API密钥，默认从环境变量读取
            model: 模型名称，默认从环境变量读取
            temperature: 生成温度参数
            lazy_init: 是否延迟初始化客户端（测试时设为False以快速初始化）
        """
        self._load_config(provider, api_key, model, temperature)
        self.client = None
        if not lazy_init:
            self._init_client()

    def _load_config(
        self,
        provider: Optional[str],
        api_key: Optional[str],
        model: Optional[str],
        temperature: float,
    ) -> None:
        """加载配置"""
        if load_dotenv:
            load_dotenv()

        self.provider = provider or os.getenv("LLM_PROVIDER", "deepseek")
        self.api_key = api_key or os.getenv("DEEPSEEK_API_KEY") or os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.temperature = temperature

        # 根据provider设置默认模型
        if model:
            self.model = model
        elif self.provider == "deepseek":
            self.model = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
        elif self.provider == "anthropic":
            self.model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        elif self.provider == "openai":
            self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        else:
            self.model = "deepseek-chat"

    def _init_client(self) -> None:
        """初始化LLM客户端"""
        if self.client is not None:
            return
        if self.provider == "deepseek":
            if not HAS_OPENAI:
                raise ImportError("OpenAI SDK is required for DeepSeek. Install: pip install openai")
            self.client = OpenAI(
                api_key=self.api_key,
                base_url="https://api.deepseek.com"
            )
        elif self.provider == "anthropic":
            if not HAS_ANTHROPIC:
                raise ImportError("Anthropic SDK is required. Install: pip install anthropic")
            self.client = anthropic.Anthropic(api_key=self.api_key)
        elif self.provider == "openai":
            if not HAS_OPENAI:
                raise ImportError("OpenAI SDK is required. Install: pip install openai")
            self.client = OpenAI(api_key=self.api_key)
        else:
            raise ValueError(f"Unknown provider: {self.provider}")

    def _call_llm(self, prompt: str) -> str:
        """
        调用LLM获取响应

        Args:
            prompt: 提示词

        Returns:
            LLM响应文本
        """
        if self.client is None:
            self._init_client()
        if self.provider == "deepseek":
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.temperature,
            )
            return response.choices[0].message.content
        elif self.provider == "anthropic":
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text
        elif self.provider == "openai":
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=self.temperature,
            )
            return response.choices[0].message.content
        else:
            raise ValueError(f"Unknown provider: {self.provider}")

    def generate_questions(
        self,
        clauses: List[Any],
        num_questions: int = 3,
        prompt_template: Optional[str] = None,
    ) -> GeneratedQuestions:
        """
        为条款生成测试题

        Args:
            clauses: 条款列表（ConsentClause对象列表）
            num_questions: 每个条款生成的题目数量
            prompt_template: 自定义Prompt模板

        Returns:
            GeneratedQuestions对象
        """
        template = prompt_template or self.DEFAULT_PROMPT_TEMPLATE
        all_questions: List[TestQuestion] = []
        template_name = getattr(clauses[0], "template_name", "unknown") if clauses else "unknown"

        for clause in clauses:
            prompt = template.format(
                num_questions=num_questions,
                clause_id=clause.clause_id,
                clause_title=clause.title,
                clause_content=clause.content,
            )

            try:
                response = self._call_llm(prompt)
                questions = self._parse_response(response, clause)
                all_questions.extend(questions)
            except Exception as e:
                # 如果LLM调用失败，返回错误信息
                print(f"Error generating questions for clause {clause.clause_id}: {e}")
                continue

        return GeneratedQuestions(template_name=template_name, questions=all_questions)

    def _parse_response(self, response: str, clause: Any) -> List[TestQuestion]:
        """
        解析LLM响应

        Args:
            response: LLM响应文本
            clause: 对应的条款对象

        Returns:
            TestQuestion列表
        """
        questions: List[TestQuestion] = []

        try:
            # 尝试提取JSON
            json_str = self._extract_json(response)
            data = json.loads(json_str)

            for q in data.get("questions", []):
                question = TestQuestion(
                    clause_id=clause.clause_id,
                    clause_title=clause.title,
                    question=q["question"],
                    options=q["options"],
                    correct_answer=q["correct_answer"],
                    explanation=q["explanation"],
                )
                questions.append(question)
        except json.JSONDecodeError as e:
            print(f"JSON parse error: {e}")
        except Exception as e:
            print(f"Parse error: {e}")

        return questions

    def _extract_json(self, text: str) -> str:
        """
        从文本中提取JSON字符串

        Args:
            text: 包含JSON的文本

        Returns:
            JSON字符串
        """
        # 尝试找```json ... ```格式
        import re
        json_pattern = r'```(?:json)?\s*([\s\S]*?)\s*```'
        matches = re.findall(json_pattern, text)
        if matches:
            return matches[0]

        # 尝试找{...}格式
        brace_pattern = r'\{[\s\S]*\}'
        match = re.search(brace_pattern, text)
        if match:
            return match.group()

        return text

    def generate_for_template(
        self,
        template_path: str,
        num_questions: int = 3,
    ) -> GeneratedQuestions:
        """
        从模板文件生成测试题

        Args:
            template_path: 模板文件路径
            num_questions: 每个条款生成的题目数量

        Returns:
            GeneratedQuestions对象
        """
        from consent_parser import load_consent_document

        doc = load_consent_document(template_path)
        return self.generate_questions(doc.get_clauses(), num_questions)

    def save_questions(
        self,
        questions: GeneratedQuestions,
        output_path: str,
    ) -> None:
        """
        保存测试题到文件

        Args:
            questions: 生成的测试题
            output_path: 输出文件路径
        """
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(questions.to_json())


def load_questions(path: str) -> GeneratedQuestions:
    """
    从文件加载测试题

    Args:
        path: 测试题文件路径

    Returns:
        GeneratedQuestions对象
    """
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    questions = [
        TestQuestion(
            clause_id=q["clause_id"],
            clause_title=q["clause_title"],
            question=q["question"],
            options=q["options"],
            correct_answer=q["correct_answer"],
            explanation=q["explanation"],
        )
        for q in data["questions"]
    ]

    return GeneratedQuestions(template_name=data["template_name"], questions=questions)


# 工厂函数
def create_question_generator(
    provider: Optional[str] = None,
    api_key: Optional[str] = None,
) -> QuestionGenerator:
    """创建测试题生成器"""
    return QuestionGenerator(provider=provider, api_key=api_key)
