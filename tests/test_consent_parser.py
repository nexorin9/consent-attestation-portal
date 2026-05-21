"""
知情同意书解析引擎 - 单元测试
"""

import pytest
import sys
from pathlib import Path

# 添加src目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from consent_parser import ConsentDocument, load_consent_document


class TestConsentParser:
    """解析引擎测试类"""

    def setup_method(self):
        """每个测试方法前的setup"""
        self.maxDiff = None

    def test_parse_surgery_consent(self):
        """测试解析手术知情同意书"""
        doc = ConsentDocument()
        template_path = Path(__file__).parent.parent / 'data' / 'Surgery_consent_template.txt'
        doc.load_template(str(template_path))

        assert doc.template_name == 'Surgery_consent_template'
        assert doc.get_clause_count() == 10

        clauses = doc.get_clauses()
        assert len(clauses) == 10

        # 验证第一个条款
        assert '条款一' in clauses[0].clause_id
        assert clauses[0].title == '手术目的'
        assert '治疗' in clauses[0].content

        # 验证最后一个条款
        assert '条款十' in clauses[-1].clause_id
        assert clauses[-1].title == '患者声明'

    def test_parse_anesthesia_consent(self):
        """测试解析麻醉知情同意书"""
        doc = ConsentDocument()
        template_path = Path(__file__).parent.parent / 'data' / 'Anesthesia_consent_template.txt'
        doc.load_template(str(template_path))

        assert doc.get_clause_count() >= 6  # 至少6个条款

    def test_parse_blood_transfusion_consent(self):
        """测试解析输血知情同意书"""
        doc = ConsentDocument()
        template_path = Path(__file__).parent.parent / 'data' / 'Blood_transfusion_consent_template.txt'
        doc.load_template(str(template_path))

        assert doc.get_clause_count() >= 5  # 至少5个条款

    def test_load_from_text(self):
        """测试从文本内容加载"""
        text = """【测试知情同意书】

条款一：测试目的
这是测试内容的第一段。
这是测试内容的第二段。

条款二：测试风险
风险1
风险2
"""
        doc = ConsentDocument()
        doc.load_from_text(text, "测试模板")

        assert doc.template_name == "测试模板"
        assert doc.get_clause_count() == 2

        clauses = doc.get_clauses()
        assert clauses[0].title == "测试目的"
        assert "第一段" in clauses[0].content

    def test_render_text(self):
        """测试渲染为纯文本"""
        doc = ConsentDocument()
        text = """【测试模板】

条款一：测试标题
这是内容
"""
        doc.load_from_text(text, "测试模板")
        rendered = doc.render_text()

        assert "测试模板" in rendered
        assert "条款一" in rendered
        assert "测试标题" in rendered

    def test_render_html(self):
        """测试渲染为HTML"""
        doc = ConsentDocument()
        text = """【测试模板】

条款一：测试标题
这是内容
"""
        doc.load_from_text(text, "测试模板")
        rendered = doc.render_html()

        assert "consent-document" in rendered
        assert "测试模板" in rendered
        assert 'data-template="测试模板"' in rendered

    def test_get_clause_by_id(self):
        """测试根据条款ID获取条款"""
        doc = ConsentDocument()
        text = """【测试模板】

条款一：第一条
内容一

条款二：第二条
内容二
"""
        doc.load_from_text(text, "测试模板")

        clause = doc.get_clause_by_id("条款一")
        assert clause is not None
        assert clause.title == "第一条"

        clause = doc.get_clause_by_id("条款二")
        assert clause is not None
        assert clause.title == "第二条"

        # 不存在的条款
        clause = doc.get_clause_by_id("条款三")
        assert clause is None

    def test_get_summary(self):
        """测试获取文档摘要"""
        doc = ConsentDocument()
        text = """【测试模板】

条款一：第一条
内容一

条款二：第二条
内容二
"""
        doc.load_from_text(text, "测试模板")
        summary = doc.get_summary()

        assert summary["template_name"] == "测试模板"
        assert summary["clause_count"] == 2
        assert len(summary["titles"]) == 2

    def test_empty_document(self):
        """测试空文档"""
        doc = ConsentDocument()
        doc.load_from_text("", "空模板")

        assert doc.get_clause_count() == 0
        assert doc.get_clauses() == []

    def test_load_consent_document_factory(self):
        """测试工厂函数"""
        doc = load_consent_document(
            str(Path(__file__).parent.parent / 'data' / 'Surgery_consent_template.txt')
        )
        assert isinstance(doc, ConsentDocument)
        assert doc.get_clause_count() == 10

    def test_clause_id_patterns(self):
        """测试各种条款编号格式"""
        doc = ConsentDocument()

        # 测试 条款一 这种格式
        text1 = """【模板】

条款一：标题一
内容一
"""
        doc.load_from_text(text1, "模板1")
        assert doc.get_clause_count() == 1

        # 测试 第一条 这种格式
        doc2 = ConsentDocument()
        text2 = """【模板】

第一条：标题一
内容一
"""
        doc2.load_from_text(text2, "模板2")
        assert doc2.get_clause_count() == 1

    def test_content_preserves_newlines(self):
        """测试内容保留换行"""
        doc = ConsentDocument()
        text = """【测试】

条款一：测试
第一行
第二行
第三行
"""
        doc.load_from_text(text, "测试")
        clause = doc.get_clause_by_id("条款一")
        assert "\n" in clause.content
        assert "第一行" in clause.content
        assert "第二行" in clause.content


if __name__ == "__main__":
    pytest.main([__file__, "-v"])