#!/usr/bin/env python3
"""
数据库初始化脚本
创建演示数据库 consent_demo.db，包含示例数据
"""
import os
import sys

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.database import (
    Database,
    Patient,
    ConsentForm,
    QuestionRecord,
    MisunderstandingStat,
)


def create_demo_data(db: Database) -> None:
    """创建演示数据"""
    session = db.get_session()

    try:
        # 检查是否已有数据
        existing_patients = session.query(Patient).count()
        if existing_patients > 0:
            print("数据库已包含数据，跳过初始化")
            return

        # ========== 创建示例患者 ==========
        patients_data = [
            ("P001", "张三", "心内科"),
            ("P002", "李四", "骨科"),
            ("P003", "王五", "神经内科"),
            ("P004", "赵六", "普外科"),
            ("P005", "孙七", "妇产科"),
        ]

        patients = []
        for patient_id, name, department in patients_data:
            patient = Patient(patient_id=patient_id, name=name, department=department)
            session.add(patient)
            patients.append(patient)

        session.commit()
        print(f"已创建 {len(patients)} 个示例患者")

        # ========== 创建知情同意书记录 ==========
        consent_forms_data = [
            # 通过的记录
            ("P001", "手术知情同意书", True, 3, 3),
            ("P002", "手术知情同意书", True, 3, 3),
            ("P003", "麻醉知情同意书", True, 2, 2),
            # 未通过的记录
            ("P004", "手术知情同意书", False, 2, 3),
            ("P005", "输血知情同意书", False, 1, 2),
        ]

        consent_forms = []
        for i, (patient_id, template_name, passed, score, total) in enumerate(consent_forms_data):
            consent_form = ConsentForm(
                patient_id=patient_id,
                template_name=template_name,
                passed=passed,
                score=score,
                total_questions=total,
            )
            session.add(consent_form)
            consent_forms.append(consent_form)

        session.commit()
        print(f"已创建 {len(consent_forms)} 条知情同意书记录")

        # ========== 创建答题记录 ==========
        # 为每个知情同意书创建答题记录
        records_data = [
            # P001 - 手术知情同意书 (全部正确)
            (1, "C001", 1, "A", True),
            (1, "C002", 1, "B", True),
            (1, "C003", 1, "C", True),
            # P002 - 手术知情同意书 (全部正确)
            (2, "C001", 1, "A", True),
            (2, "C002", 1, "B", True),
            (2, "C003", 1, "C", True),
            # P003 - 麻醉知情同意书 (全部正确)
            (3, "C004", 1, "A", True),
            (3, "C005", 1, "B", True),
            # P004 - 手术知情同意书 (有错误)
            (4, "C001", 1, "A", True),
            (4, "C002", 1, "A", False),  # 错误
            (4, "C003", 1, "C", True),
            # P005 - 输血知情同意书 (有错误)
            (5, "C006", 1, "A", False),  # 错误
            (5, "C007", 1, "B", True),
        ]

        for consent_form_id, clause_id, question_id, user_answer, correct in records_data:
            record = QuestionRecord(
                consent_form_id=consent_form_id,
                clause_id=clause_id,
                question_id=question_id,
                user_answer=user_answer,
                correct=correct,
            )
            session.add(record)

        session.commit()
        print(f"已创建 {len(records_data)} 条答题记录")

        # ========== 创建误解统计数据 ==========
        stats_data = [
            # 手术知情同意书
            ("手术知情同意书", "C001", "手术目的和必要性", 2, 10),
            ("手术知情同意书", "C002", "手术风险和并发症", 5, 10),
            ("手术知情同意书", "C003", "替代治疗方案", 3, 10),
            ("手术知情同意书", "C004", "麻醉方式选择", 4, 10),
            ("手术知情同意书", "C005", "术后注意事项", 2, 10),
            ("手术知情同意书", "C006", "输血可能性", 6, 10),
            ("手术知情同意书", "C007", "费用说明", 1, 10),
            ("手术知情同意书", "C008", "紧急情况处理", 3, 10),
            # 麻醉知情同意书
            ("麻醉知情同意书", "C004", "麻醉方式选择", 3, 8),
            ("麻醉知情同意书", "C005", "麻醉风险", 4, 8),
            ("麻醉知情同意书", "C006", "麻醉前准备", 2, 8),
            ("麻醉知情同意书", "C007", "术后镇痛", 3, 8),
            ("麻醉知情同意书", "C008", "麻醉并发症", 5, 8),
            # 输血知情同意书
            ("输血知情同意书", "C006", "输血必要性", 4, 6),
            ("输血知情同意书", "C007", "输血风险", 5, 6),
            ("输血知情同意书", "C008", "输血反应处理", 3, 6),
            ("输血知情同意书", "C009", "自体输血选项", 2, 6),
            ("输血知情同意书", "C010", "输血费用", 1, 6),
        ]

        for template_name, clause_id, clause_title, misunderstanding_count, total_attempts in stats_data:
            stat = MisunderstandingStat(
                template_name=template_name,
                clause_id=clause_id,
                clause_title=clause_title,
                misunderstanding_count=misunderstanding_count,
                total_attempts=total_attempts,
            )
            session.add(stat)

        session.commit()
        print(f"已创建 {len(stats_data)} 条误解统计数据")

        print("\n演示数据库初始化完成！")

    except Exception as e:
        session.rollback()
        print(f"初始化失败: {e}")
        raise
    finally:
        session.close()


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="初始化知情同意书认证系统数据库")
    parser.add_argument(
        "--db-path",
        type=str,
        default=None,
        help="数据库文件路径（默认为 data/consent_demo.db）",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="如果数据库已存在数据，是否覆盖",
    )
    args = parser.parse_args()

    if args.db_path:
        db_path = args.db_path
    else:
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        db_path = os.path.join(project_root, "data", "consent_demo.db")

    # 确保data目录存在
    db_dir = os.path.dirname(db_path)
    os.makedirs(db_dir, exist_ok=True)

    print(f"数据库路径: {db_path}")

    # 创建数据库
    db = Database(db_path)
    db.init_db()
    print("数据库表创建完成")

    # 创建演示数据
    create_demo_data(db)

    print("\n初始化完成！")
    print(f"数据库位置: {db_path}")


if __name__ == "__main__":
    main()