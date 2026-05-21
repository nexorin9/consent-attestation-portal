"""
CLI测试题生成工具 - 为知情同意书模板生成测试题
用法:
    python -m consent_attestation_portal.cli.generate_tool --template Surgery_consent_template
    python -m consent_attestation_portal.cli.generate_tool --template Anesthesia_consent_template --n 5
"""
import argparse
import sys
from pathlib import Path

# 添加项目根目录到路径
# __file__ is consent-attestation-portal/cli/generate_tool.py
# parent is consent-attestation-portal/cli
# parent.parent is consent-attestation-portal
# parent.parent.parent is round root
cli_dir = Path(__file__).parent
project_root = cli_dir.parent  # consent-attestation-portal
src_dir = project_root / "src"
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(src_dir))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax

from src.consent_parser import load_consent_document
from src.question_generator import QuestionGenerator, load_questions


console = Console()


def find_template_path(template_name: str) -> Path | None:
    """查找模板文件路径"""
    data_dir = project_root / "data"

    # 如果给定了完整路径
    if Path(template_name).exists():
        return Path(template_name)

    # 尝试在data目录中查找
    possible_names = [
        f"{template_name}.txt",
        f"{template_name}_consent_template.txt",
        f"Surgery_consent_template.txt",
        f"Anesthesia_consent_template.txt",
        f"Blood_transfusion_consent_template.txt",
    ]

    for name in possible_names:
        path = data_dir / name
        if path.exists():
            return path

    # 搜索data目录下的所有txt文件
    for txt_file in data_dir.glob("*_consent_template.txt"):
        if template_name.lower() in txt_file.stem.lower():
            return txt_file

    for txt_file in data_dir.glob("*.txt"):
        if template_name.lower() in txt_file.stem.lower():
            return txt_file

    return None


def cmd_generate(
    template_name: str,
    num_questions: int = 3,
    output_path: str | None = None,
    preview: bool = True,
) -> None:
    """生成测试题"""
    # 查找模板
    template_path = find_template_path(template_name)

    if template_path is None:
        console.print(f"[red]错误: 找不到模板 '{template_name}'[/red]")
        console.print("[yellow]提示: 可用的模板有:[/yellow]")
        data_dir = project_root / "data"
        for txt_file in data_dir.glob("*_consent_template.txt"):
            console.print(f"  - [cyan]{txt_file.stem}[/cyan]")
        return

    console.print(f"[green]✓[/green] 找到模板: [cyan]{template_path}[/cyan]")

    # 加载知情同意书
    try:
        doc = load_consent_document(str(template_path))
        clauses = doc.get_clauses()
        console.print(f"  加载了 {len(clauses)} 个条款")
    except Exception as e:
        console.print(f"[red]错误: 无法加载模板: {e}[/red]")
        return

    if not clauses:
        console.print("[red]错误: 模板中没有找到条款[/red]")
        return

    # 初始化生成器（使用lazy init，不真实调用API）
    try:
        generator = QuestionGenerator(lazy_init=True)
    except Exception as e:
        console.print(f"[red]错误: 无法初始化生成器: {e}[/red]")
        return

    console.print(f"\n[bold cyan]开始生成测试题...[/bold cyan]")
    console.print(f"  每个条款生成 {num_questions} 道题目\n")

    # 预览条款列表
    if preview:
        preview_table = Table(
            title="[bold]知情同意书条款预览[/bold]",
            show_header=True,
            header_style="bold magenta"
        )
        preview_table.add_column("条款ID", style="cyan")
        preview_table.add_column("条款标题", style="white")
        preview_table.add_column("内容长度", justify="right", style="dim")

        for clause in clauses:
            preview_table.add_row(
                clause.clause_id,
                clause.title[:40] + "..." if len(clause.title) > 40 else clause.title,
                f"{len(clause.content)} 字"
            )

        console.print(preview_table)

    # 检查是否有预生成的测试题
    pregenerated_path = project_root / "data" / "pregenerated_questions.json"
    if pregenerated_path.exists():
        console.print("\n[yellow]⚠ 发现预生成测试题文件，使用本地测试题而非API调用[/yellow]")
        try:
            questions_data = load_questions(str(pregenerated_path))
            # 筛选当前模板的题目
            template_questions = [q for q in questions_data.questions if doc.template_name in q.clause_id or True]

            # 显示预览
            preview_questions_table = Table(
                title=f"[bold]生成测试题预览 (共 {len(questions_data.questions)} 题)[/bold]",
                show_header=True,
                header_style="bold green"
            )
            preview_questions_table.add_column("序号", justify="right", style="cyan")
            preview_questions_table.add_column("条款", style="yellow")
            preview_questions_table.add_column("题目", style="white")

            for idx, q in enumerate(questions_data.questions[:min(9, len(questions_data.questions))], 1):
                preview_questions_table.add_row(
                    str(idx),
                    q.clause_id[:20],
                    q.question[:60] + "..." if len(q.question) > 60 else q.question
                )

            console.print(preview_questions_table)

            # 导出
            if output_path is None:
                output_path = str(project_root / "data" / f"{doc.template_name}_questions.json")

            generator.save_questions(questions_data, output_path)
            console.print(f"\n[green]✓[/green] 测试题已保存: [cyan]{output_path}[/cyan]")
            return

        except Exception as e:
            console.print(f"[yellow]⚠ 预生成文件读取失败: {e}，将尝试调用API[/yellow]")

    # 如果没有预生成文件或读取失败，显示模拟结果
    console.print("[dim]提示: 如需调用真实LLM API，请设置 DEEPSEEK_API_KEY 或 ANTHROPIC_API_KEY 环境变量[/dim]\n")

    # 创建模拟测试题（不调用真实API）
    from src.question_generator import TestQuestion, GeneratedQuestions

    mock_questions = []
    for clause in clauses:
        for i in range(num_questions):
            mock_q = TestQuestion(
                clause_id=clause.clause_id,
                clause_title=clause.title,
                question=f"[模拟] 关于「{clause.title}」的理解测试题 {i+1}",
                options={
                    "A": "选项A - 正确",
                    "B": "选项B",
                    "C": "选项C",
                    "D": "选项D"
                },
                correct_answer="A",
                explanation=f"本题考察患者对「{clause.title}」的理解。（实际题目需LLM API生成）"
            )
            mock_questions.append(mock_q)

    mock_generated = GeneratedQuestions(
        template_name=doc.template_name,
        questions=mock_questions
    )

    # 显示模拟结果预览
    preview_questions_table = Table(
        title=f"[bold]测试题预览 (共 {len(mock_questions)} 题)[/bold]",
        show_header=True,
        header_style="bold green"
    )
    preview_questions_table.add_column("序号", justify="right", style="cyan")
    preview_questions_table.add_column("条款", style="yellow")
    preview_questions_table.add_column("题目", style="white")

    for idx, q in enumerate(mock_questions[:min(9, len(mock_questions))], 1):
        preview_questions_table.add_row(
            str(idx),
            q.clause_id[:20],
            q.question[:60] + "..." if len(q.question) > 60 else q.question
        )

    console.print(preview_questions_table)

    # 保存模拟结果
    if output_path is None:
        output_path = str(project_root / "data" / f"{doc.template_name}_questions.json")

    generator.save_questions(mock_generated, output_path)
    console.print(f"\n[green]✓[/green] 测试题已保存: [cyan]{output_path}[/cyan]")
    console.print("\n[yellow]⚠ 注意: 以上为模拟测试题，真实测试题需配置 LLM API 密钥后重新生成[/yellow]")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="知情同意书测试题生成工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python -m consent_attestation-portal.cli.generate_tool --template Surgery_consent_template
  python -m consent_attestation-portal.cli.generate_tool --template Surgery_consent_template --n 5
  python -m consent_attestation-portal.cli.generate_tool --template Anesthesia_consent_template -o ./my_questions.json
        """
    )

    parser.add_argument(
        "--template", "-t",
        type=str,
        required=True,
        help="模板名称或路径（如 Surgery_consent_template.txt 或 ./template.txt）"
    )
    parser.add_argument(
        "--num-questions", "-n",
        type=int,
        default=3,
        help="每个条款生成的题目数量（默认: 3）"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="输出JSON文件路径（默认: data/<template_name>_questions.json）"
    )
    parser.add_argument(
        "--no-preview",
        action="store_true",
        help="不显示预览表格"
    )

    args = parser.parse_args()

    cmd_generate(
        template_name=args.template,
        num_questions=args.num_questions,
        output_path=args.output,
        preview=not args.no_preview
    )


if __name__ == "__main__":
    main()