"""
API端到端测试脚本
测试所有API端点：start → get_template → verify → result → stats
"""
import httpx
import time
import sys
import os
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

BASE_URL = "http://127.0.0.1:8000"
TIMEOUT = 30.0

def log(msg):
    """输出日志"""
    print(f"[API_TEST] {msg}")

def test_health():
    """测试健康检查端点"""
    log("测试 /health...")
    response = httpx.get(f"{BASE_URL}/health", timeout=TIMEOUT)
    assert response.status_code == 200, f"Health check failed: {response.status_code}"
    data = response.json()
    assert data["status"] == "ok", f"Unexpected status: {data}"
    log("✓ /health 正常")

def test_start_consent():
    """测试开始知情流程"""
    log("测试 POST /consent/start...")
    payload = {
        "patient_id": "TEST_PATIENT_001",
        "template_name": "Surgery_consent_template"
    }
    response = httpx.post(f"{BASE_URL}/consent/start", json=payload, timeout=TIMEOUT)
    assert response.status_code == 200, f"Start consent failed: {response.status_code} - {response.text}"
    data = response.json()

    assert "consent_form_id" in data, f"Missing consent_form_id: {data}"
    assert "template" in data, f"Missing template: {data}"
    assert len(data["template"]["clauses"]) > 0, "No clauses returned"

    consent_form_id = data["consent_form_id"]
    log(f"✓ /consent/start 正常 (consent_form_id={consent_form_id})")
    return consent_form_id

def test_get_template(consent_form_id):
    """测试获取模板"""
    log(f"测试 GET /consent/{consent_form_id}/template...")
    response = httpx.get(f"{BASE_URL}/consent/{consent_form_id}/template", timeout=TIMEOUT)
    assert response.status_code == 200, f"Get template failed: {response.status_code} - {response.text}"
    data = response.json()

    assert "template_name" in data, f"Missing template_name: {data}"
    assert "clauses" in data, f"Missing clauses: {data}"
    assert len(data["clauses"]) > 0, "No clauses returned"

    log(f"✓ /consent/{{id}}/template 正常 (条款数={len(data['clauses'])})")

def test_verify_answers(consent_form_id):
    """测试答题验证"""
    log(f"测试 POST /consent/{consent_form_id}/verify...")
    payload = {
        "consent_form_id": consent_form_id,
        "answers": {}  # 空答案（演示用）
    }
    response = httpx.post(f"{BASE_URL}/consent/{consent_form_id}/verify", json=payload, timeout=TIMEOUT)
    assert response.status_code == 200, f"Verify answers failed: {response.status_code} - {response.text}"
    data = response.json()

    assert "consent_form_id" in data, f"Missing consent_form_id: {data}"
    assert "passed" in data, f"Missing passed: {data}"
    assert "score" in data, f"Missing score: {data}"

    log(f"✓ /consent/{{id}}/verify 正常 (passed={data['passed']}, score={data['score']})")

def test_get_result(consent_form_id):
    """测试获取结果"""
    log(f"测试 GET /consent/{consent_form_id}/result...")
    response = httpx.get(f"{BASE_URL}/consent/{consent_form_id}/result", timeout=TIMEOUT)
    assert response.status_code == 200, f"Get result failed: {response.status_code} - {response.text}"
    data = response.json()

    assert "consent_form_id" in data, f"Missing consent_form_id: {data}"
    assert "passed" in data, f"Missing passed: {data}"

    log(f"✓ /consent/{{id}}/result 正常")

def test_get_misunderstanding_stats():
    """测试误解统计"""
    log("测试 GET /stats/misunderstanding...")
    response = httpx.get(f"{BASE_URL}/stats/misunderstanding", timeout=TIMEOUT)
    assert response.status_code == 200, f"Get stats failed: {response.status_code} - {response.text}"
    data = response.json()

    assert "stats" in data, f"Missing stats: {data}"
    assert "overall_rate" in data, f"Missing overall_rate: {data}"

    log(f"✓ /stats/misunderstanding 正常 (总计={data['total_attempts']}次尝试)")

def test_get_report():
    """测试报告生成"""
    log("测试 GET /stats/report...")
    response = httpx.get(f"{BASE_URL}/stats/report", timeout=TIMEOUT)
    assert response.status_code == 200, f"Get report failed: {response.status_code} - {response.text}"
    data = response.json()

    assert "report" in data, f"Missing report: {data}"

    log(f"✓ /stats/report 正常")

def test_error_handling():
    """测试错误处理"""
    log("测试错误处理（不存在的模板）...")
    payload = {
        "patient_id": "TEST_PATIENT_002",
        "template_name": "NonExistent_template"
    }
    response = httpx.post(f"{BASE_URL}/consent/start", json=payload, timeout=TIMEOUT)
    assert response.status_code == 404, f"Expected 404, got {response.status_code}"
    data = response.json()
    assert "detail" in data, f"Expected detail field: {data}"
    log("✓ 404错误处理正常")

    log("测试错误处理（不存在的consent_form_id）...")
    response = httpx.get(f"{BASE_URL}/consent/99999/template", timeout=TIMEOUT)
    assert response.status_code == 404, f"Expected 404, got {response.status_code}"
    log("✓ 404错误处理正常")

def run_tests():
    """运行所有测试"""
    log("="*50)
    log("开始API端到端测试")
    log("="*50)

    try:
        test_health()
        consent_form_id = test_start_consent()
        test_get_template(consent_form_id)
        test_verify_answers(consent_form_id)
        test_get_result(consent_form_id)
        test_get_misunderstanding_stats()
        test_get_report()
        test_error_handling()

        log("="*50)
        log("✓ 所有API测试通过！")
        log("="*50)
        return True
    except Exception as e:
        log(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)