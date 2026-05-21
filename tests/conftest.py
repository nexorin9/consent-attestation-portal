"""知情同意书通读认证系统 - 测试配置"""
import pytest
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


@pytest.fixture
def mock_llm_response():
    """Mock LLM 响应的 fixture"""
    return {
        "choices": [
            {
                "message": {
                    "content": """测试题 JSON
{
    "questions": [
        {
            "clause_id": "条款一",
            "clause_title": "手术目的",
            "question": "本手术的主要目的是什么？",
            "options": ["A. 诊断疾病", "B. 治疗疾病", "C. 缓解症状", "D. 预防疾病"],
            "correct_answer": "B",
            "explanation": "手术的主要目的是治疗疾病。"
        }
    ]
}"""
                }
            }
        ]
    }


@pytest.fixture
def mock_llm_error_response():
    """Mock LLM 错误响应的 fixture"""
    return {"error": {"message": "API rate limit exceeded"}}


@pytest.fixture
def test_db_path(tmp_path):
    """测试数据库路径 fixture"""
    return tmp_path / "test_consent.db"


@pytest.fixture
def sample_consent_text():
    """示例知情同意书文本 fixture"""
    return """【手术知情同意书】

条款一、手术目的：
本手术旨在治疗您的疾病，缓解症状，恢复健康。

条款二、手术风险：
手术可能存在以下风险：出血、感染、麻醉意外等。

条款三、替代方案：
您可以选择保守治疗、药物治疗或介入治疗等替代方案。

条款四、麻醉方式：
本手术将采用全身麻醉方式。

条款五、输血知情：
如术中需要输血，将使用自愿献血者的血液。
"""


@pytest.fixture
def sample_clause():
    """示例条款 fixture"""
    return {
        "clause_id": "条款一",
        "title": "手术目的",
        "content": "本手术旨在治疗您的疾病，缓解症状，恢复健康。"
    }


@pytest.fixture
def sample_questions():
    """示例测试题 fixture"""
    return [
        {
            "clause_id": "条款一",
            "clause_title": "手术目的",
            "question": "本手术的主要目的是什么？",
            "options": ["A. 诊断疾病", "B. 治疗疾病", "C. 缓解症状", "D. 预防疾病"],
            "correct_answer": "B",
            "explanation": "手术的主要目的是治疗疾病。"
        },
        {
            "clause_id": "条款二",
            "clause_title": "手术风险",
            "question": "以下哪项是手术的潜在风险？",
            "options": ["A. 痊愈", "B. 好转", "C. 感染", "D. 康复"],
            "correct_answer": "C",
            "explanation": "感染是手术的潜在风险之一。"
        }
    ]


@pytest.fixture
def mock_database(mocker):
    """Mock 数据库的 fixture"""
    mock_db = mocker.Mock()
    mock_db.get_misunderstanding_stats.return_value = []
    mock_db.get_patient_consent_forms.return_value = []
    mock_db.save_consent_form.return_value = 1
    mock_db.save_question_record.return_value = 1
    return mock_db