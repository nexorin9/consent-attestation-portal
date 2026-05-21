"""
CLI报告工具 - 知情同意书误解统计报告生成
用法:
    python -m cli.report_tool --stats
    python -m cli.report_tool --export-csv
    python -m cli.report_tool --export-html
    python -m cli.report_tool --stats --template Surgery_consent_template
"""
import argparse
import os
import sys
from pathlib import Path

# 添加项目根目录到路径
# __file__ is consent-attestation-portal/cli/report_tool.py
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

from src.analytics import AnalyticsEngine
from src.database import get_database


console = Console()


def load_database() -> tuple:
    """加载数据库和数据目录路径"""
    data_dir = project_root / "data"
    db_path = data_dir / "consent.db"

    if not db_path.exists():
        console.print(f"[red]错误: 数据库文件不存在: {db_path}[/red]")
        console.print("[yellow]提示: 请先运行 python scripts/init_database.py 初始化数据库[/yellow]")
        sys.exit(1)

    db = get_database(str(db_path))
    return db, data_dir


def cmd_stats(template_name: str | None = None) -> None:
    """输出误解统计摘要"""
    db, data_dir = load_database()
    analytics = AnalyticsEngine(db)

    if template_name:
        stats_df = analytics.get_misunderstanding_stats(template_name=template_name)
        report = analytics.generate_report(template_name=template_name)
    else:
        stats_df = analytics.get_misunderstanding_stats()
        report = analytics.generate_report()

    if stats_df.empty:
        console.print("[yellow]暂无误解统计数据[/yellow]")
        return

    # 使用Rich输出彩色报告
    console.print(Panel.fit(
        "[bold cyan]知情同意书误解统计报告[/bold cyan]",
        border_style="cyan"
    ))

    # 统计概览
    total_responses = stats_df["total_attempts"].sum()
    total_misunderstandings = stats_df["misunderstanding_count"].sum()
    overall_rate = total_misunderstandings / total_responses if total_responses > 0 else 0

    summary_table = Table(show_header=False, box=None, padding=(0, 2))
    summary_table.add_column(style="bold")
    summary_table.add_column()

    if template_name:
        summary_table.add_row("模板:", f"[yellow]{template_name}[/yellow]")
    else:
        summary_table.add_row("模板:", "[yellow]全部[/yellow]")

    summary_table.add_row("总答题次数:", f"[green]{total_responses}[/green]")
    summary_table.add_row("总误解次数:", f"[red]{total_misunderstandings}[/red]")
    summary_table.add_row("整体误解率:", f"[red]{overall_rate:.2%}[/red]")

    console.print(summary_table)
    console.print()

    # 误解率排行榜
    top_n = min(10, len(stats_df))
    top_df = stats_df.head(top_n)

    rank_table = Table(
        title=f"[bold]误解率排行榜 (TOP{top_n})[/bold]",
        show_header=True,
        header_style="bold magenta"
    )
    rank_table.add_column("排名", justify="right", style="cyan")
    rank_table.add_column("条款ID", style="yellow")
    rank_table.add_column("条款标题", style="white")
    rank_table.add_column("模板", style="blue")
    rank_table.add_column("误解率", justify="right", style="red")
    rank_table.add_column("误解/总数", justify="right")

    for idx, (_, row) in enumerate(top_df.iterrows(), 1):
        rate = row["misunderstanding_rate"]
        rate_str = f"[red]{rate:.1%}[/red]" if rate > 0.3 else f"[yellow]{rate:.1%}[/yellow]" if rate > 0.1 else f"[green]{rate:.1%}[/green]"

        rank_table.add_row(
            str(idx),
            f"[yellow]{row['clause_id']}[/yellow]",
            str(row["clause_title"] or "(无标题)")[:30],
            row["template_name"],
            rate_str,
            f"{row['misunderstanding_count']}/{row['total_attempts']}"
        )

    console.print(rank_table)

    # 同时输出纯文本报告
    console.print("\n[dim]完整文本报告:[/dim]")
    console.print(Panel(
        Syntax(report, "text", theme="monokai", line_numbers=False),
        border_style="dim"
    ))


def cmd_export_csv(output_path: str | None = None, template_name: str | None = None) -> None:
    """导出CSV报告"""
    db, data_dir = load_database()
    analytics = AnalyticsEngine(db)

    stats_df = analytics.get_misunderstanding_stats(template_name=template_name)

    if stats_df.empty:
        console.print("[yellow]暂无数据可导出[/yellow]")
        return

    if output_path is None:
        output_path = str(data_dir / "misunderstanding_report.csv")
    else:
        # 确保输出路径有效
        output_path = str(Path(output_path).expanduser().resolve())

    # 格式化误解率为百分比字符串
    stats_df_export = stats_df.copy()
    stats_df_export["misunderstanding_rate"] = stats_df_export["misunderstanding_rate"].apply(lambda x: f"{x:.2%}")

    stats_df_export.to_csv(output_path, index=False, encoding="utf-8-sig")

    console.print(f"[green]✓[/green] CSV报告已导出: [cyan]{output_path}[/cyan]")
    console.print(f"  共 {len(stats_df_export)} 条记录")


def cmd_export_html(output_path: str | None = None, template_name: str | None = None) -> None:
    """导出HTML报告"""
    db, data_dir = load_database()
    analytics = AnalyticsEngine(db)

    stats_df = analytics.get_misunderstanding_stats(template_name=template_name)

    if stats_df.empty:
        console.print("[yellow]暂无数据可导出[/yellow]")
        return

    if output_path is None:
        output_path = str(data_dir / "misunderstanding_report.html")
    else:
        output_path = str(Path(output_path).expanduser().resolve())

    total_responses = stats_df["total_attempts"].sum()
    total_misunderstandings = stats_df["misunderstanding_count"].sum()
    overall_rate = total_misunderstandings / total_responses if total_responses > 0 else 0

    html_content = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>知情同意书误解统计报告</title>
    <style>
        body {{ font-family: "Microsoft YaHei", Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }}
        h1 {{ color: #333; border-bottom: 2px solid #4CAF50; padding-bottom: 15px; }}
        .summary {{ display: flex; gap: 20px; margin: 20px 0; }}
        .stat-box {{ flex: 1; padding: 20px; background: #f9f9f9; border-radius: 8px; text-align: center; }}
        .stat-box .value {{ font-size: 2em; font-weight: bold; color: #4CAF50; }}
        .stat-box .label {{ color: #666; margin-top: 5px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 20px; }}
        th {{ background: #4CAF50; color: white; padding: 12px; text-align: left; }}
        td {{ padding: 10px 12px; border-bottom: 1px solid #ddd; }}
        tr:hover {{ background: #f5f5f5; }}
        .rate-high {{ color: #f44336; font-weight: bold; }}
        .rate-medium {{ color: #ff9800; }}
        .rate-low {{ color: #4CAF50; }}
        .footer {{ margin-top: 30px; color: #999; text-align: center; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>知情同意书误解统计报告</h1>

        <div class="summary">
            <div class="stat-box">
                <div class="value">{total_responses}</div>
                <div class="label">总答题次数</div>
            </div>
            <div class="stat-box">
                <div class="value">{total_misunderstandings}</div>
                <div class="label">总误解次数</div>
            </div>
            <div class="stat-box">
                <div class="value">{overall_rate:.2%}</div>
                <div class="label">整体误解率</div>
            </div>
        </div>

        <h2>误解率排行榜</h2>
        <table>
            <thead>
                <tr>
                    <th>条款ID</th>
                    <th>条款标题</th>
                    <th>模板</th>
                    <th>误解率</th>
                    <th>误解/总数</th>
                </tr>
            </thead>
            <tbody>
"""

    for _, row in stats_df.iterrows():
        rate = row["misunderstanding_rate"]
        rate_class = "rate-high" if rate > 0.3 else "rate-medium" if rate > 0.1 else "rate-low"
        html_content += f"""
                <tr>
                    <td>{row['clause_id']}</td>
                    <td>{row['clause_title'] or '(无标题)'}</td>
                    <td>{row['template_name']}</td>
                    <td class="{rate_class}">{rate:.2%}</td>
                    <td>{row['misunderstanding_count']}/{row['total_attempts']}</td>
                </tr>
"""

    html_content += """
            </tbody>
        </table>

        <div class="footer">
            生成时间: """ + str(__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S')) + """
        </div>
    </div>
</body>
</html>
"""

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)

    console.print(f"[green]✓[/green] HTML报告已导出: [cyan]{output_path}[/cyan]")
    console.print(f"  共 {len(stats_df)} 条记录")


def main():
    """主入口"""
    parser = argparse.ArgumentParser(
        description="知情同意书误解统计报告工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python -m cli.report_tool --stats
  python -m cli.report_tool --stats --template Surgery_consent_template
  python -m cli.report_tool --export-csv
  python -m cli.report_tool --export-html --output ./report.html
        """
    )

    parser.add_argument(
        "--stats",
        action="store_true",
        help="输出误解统计摘要（默认命令）"
    )
    parser.add_argument(
        "--export-csv",
        action="store_true",
        help="导出CSV格式报告"
    )
    parser.add_argument(
        "--export-html",
        action="store_true",
        help="导出HTML格式报告"
    )
    parser.add_argument(
        "--template",
        type=str,
        default=None,
        help="按模板名过滤（如 Surgery_consent_template）"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="输出文件路径（默认导出到 data/ 目录）"
    )

    args = parser.parse_args()

    # 默认命令：输出统计
    if args.export_csv:
        cmd_export_csv(output_path=args.output, template_name=args.template)
    elif args.export_html:
        cmd_export_html(output_path=args.output, template_name=args.template)
    else:
        # 默认输出统计
        cmd_stats(template_name=args.template)


if __name__ == "__main__":
    main()