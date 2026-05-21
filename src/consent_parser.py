"""
知情同意书解析引擎
解析模板文本，提取条款编号/标题/内容，支持HTML渲染和纯文本两种格式导出
"""

import re
from pathlib import Path
from typing import List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class ConsentClause:
    """知情同意书条款"""
    clause_id: str  # 条款编号，如 "条款一"
    title: str      # 条款标题
    content: str    # 条款内容（不含标题）


class ConsentDocument:
    """知情同意书文档解析器"""

    def __init__(self):
        self.template_name: Optional[str] = None
        self.clauses: List[ConsentClause] = []

    def load_template(self, path: str) -> None:
        """
        从文件加载知情同意书模板

        Args:
            path: 模板文件路径
        """
        self.template_name = Path(path).stem
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
        self._parse(text)

    def load_from_text(self, text: str, template_name: str = "untitled") -> None:
        """
        从文本内容加载知情同意书

        Args:
            text: 知情同意书文本内容
            template_name: 模板名称
        """
        self.template_name = template_name
        self._parse(text)

    def _parse(self, text: str) -> None:
        """解析知情同意书文本，提取条款"""
        self.clauses = []

        # 移除标题行（第一行）
        lines = text.strip().split('\n')
        if lines and '【' in lines[0] and '】' in lines[0]:
            lines = lines[1:]

        current_clause: Optional[ConsentClause] = None
        current_content_lines: List[str] = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 匹配条款标题行：条款一、条款二、... 或 一、二、...
            clause_pattern = r'^(条款[一二三四五六七八九十\d]+|第[一二三四五六七八九十\d]+条)\s*[:：]?\s*(.*)'
            match = re.match(clause_pattern, line)

            if match:
                # 保存前一个条款
                if current_clause is not None:
                    current_clause.content = '\n'.join(current_content_lines).strip()
                    self.clauses.append(current_clause)

                # 开始新条款
                clause_id = match.group(1)
                title = match.group(2) if match.group(2) else ""
                current_clause = ConsentClause(
                    clause_id=clause_id,
                    title=title,
                    content=""
                )
                current_content_lines = []
            elif current_clause is not None:
                current_content_lines.append(line)

        # 保存最后一个条款
        if current_clause is not None:
            current_clause.content = '\n'.join(current_content_lines).strip()
            self.clauses.append(current_clause)

    def get_clauses(self) -> List[ConsentClause]:
        """获取所有条款"""
        return self.clauses

    def get_clause_count(self) -> int:
        """获取条款数量"""
        return len(self.clauses)

    def render_html(self) -> str:
        """
        渲染为HTML格式

        Returns:
            HTML字符串
        """
        if not self.clauses:
            return "<p>无条款内容</p>"

        html_parts = [f'<div class="consent-document" data-template="{self.template_name}">']
        html_parts.append(f'<h1 class="consent-title">【{self.template_name}】</h1>')

        for clause in self.clauses:
            content_html = clause.content.replace('\n', '<br>')
            html_parts.append(f'''
            <div class="clause" id="clause-{clause.clause_id}">
                <h2 class="clause-header">{clause.clause_id}：{clause.title}</h2>
                <div class="clause-content">
                    {content_html}
                </div>
            </div>
            ''')

        html_parts.append('</div>')
        return '\n'.join(html_parts)

    def render_text(self) -> str:
        """
        渲染为纯文本格式

        Returns:
            纯文本字符串
        """
        if not self.clauses:
            return "无条款内容"

        text_parts = [f"【{self.template_name}】\n"]

        for clause in self.clauses:
            text_parts.append(f"\n{clause.clause_id}：{clause.title}\n")
            text_parts.append(f"{clause.content}\n")

        return '\n'.join(text_parts)

    def get_clause_by_id(self, clause_id: str) -> Optional[ConsentClause]:
        """根据条款ID获取条款"""
        for clause in self.clauses:
            if clause.clause_id == clause_id:
                return clause
        return None

    def get_summary(self) -> dict:
        """获取文档摘要"""
        return {
            "template_name": self.template_name,
            "clause_count": len(self.clauses),
            "titles": [c.title for c in self.clauses],
            "total_characters": sum(len(c.content) for c in self.clauses)
        }


# 简单工厂函数
def load_consent_document(path: str) -> ConsentDocument:
    """加载知情同意书文档"""
    doc = ConsentDocument()
    doc.load_template(path)
    return doc