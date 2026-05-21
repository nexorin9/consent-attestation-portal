"""
知情同意书通读认证系统 - Streamlit主应用
患者端：选择知情同意书类型 → 阅读条款 → 答题 → 认证结果
医务科端：查看误解统计、下载报告、生成新模板测试题
"""
import os
import sys
import time
from pathlib import Path

import streamlit as st

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from src.consent_parser import ConsentDocument, load_consent_document
from src.question_generator import QuestionGenerator, load_questions
from src.attestation_engine import AttestationEngine
from src.analytics import AnalyticsEngine
from src.database import Database, get_database

# 页面配置
st.set_page_config(
    page_title="知情同意书认证系统",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 样式
st.markdown("""
<style>
.main-header {
    font-size: 2rem;
    font-weight: bold;
    color: #2c3e50;
    text-align: center;
    padding: 1rem 0;
}
.sub-header {
    font-size: 1.2rem;
    color: #34495e;
    margin-top: 1rem;
}
.info-box {
    background-color: #e8f4f8;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 4px solid #3498db;
}
.warning-box {
    background-color: #fef3e2;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 4px solid #f39c12;
}
.success-box {
    background-color: #e8f8e8;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 4px solid #27ae60;
}
.failure-box {
    background-color: #fdeaea;
    padding: 1rem;
    border-radius: 0.5rem;
    border-left: 4px solid #e74c3c;
}
</style>
""", unsafe_allow_html=True)


# ============ 状态管理初始化 ============
def init_session_state():
    """初始化会话状态"""
    if "patient_id" not in st.session_state:
        st.session_state.patient_id = None
    if "template_name" not in st.session_state:
        st.session_state.template_name = None
    if "current_step" not in st.session_state:
        st.session_state.current_step = "select"  # select, read, test, result
    if "consent_doc" not in st.session_state:
        st.session_state.consent_doc = None
    if "questions" not in st.session_state:
        st.session_state.questions = []
    if "user_answers" not in st.session_state:
        st.session_state.user_answers = {}
    if "test_result" not in st.session_state:
        st.session_state.test_result = None
    if "read_progress" not in st.session_state:
        st.session_state.read_progress = 0.0
    if "consent_form_id" not in st.session_state:
        st.session_state.consent_form_id = None


# ============ 患者端流程 ============
def patient_page():
    """患者端知情同意书认证流程"""
    st.markdown('<p class="main-header">📋 知情同意书认证</p>', unsafe_allow_html=True)
    st.markdown("""
    <div class="info-box">
    本系统将知情同意从「签字即完成」改为「测试通过才有效」。<br>
    请仔细阅读知情同意书内容，然后回答测试题，全部答对方可完成知情同意。
    </div>
    """, unsafe_allow_html=True)

    step = st.session_state.current_step

    if step == "select":
        _render_template_selection()
    elif step == "read":
        _render_consent_reading()
    elif step == "test":
        _render_test_page()
    elif step == "result":
        _render_result_page()


def _render_template_selection():
    """选择知情同意书模板"""
    st.markdown('<p class="sub-header">请选择知情同意书类型</p>', unsafe_allow_html=True)

    # 获取可用模板
    data_dir = Path(__file__).parent / "data"
    templates = []
    if data_dir.exists():
        for f in data_dir.glob("*_consent_template.txt"):
            templates.append(f.name.replace("_consent_template.txt", ""))

    if not templates:
        st.error("未找到知情同意书模板，请联系管理员")
        return

    # 模板选项
    template_options = {
        "手术知情同意书": "Surgery_consent_template.txt",
        "麻醉知情同意书": "Anesthesia_consent_template.txt",
        "输血知情同意书": "Blood_transission_consent_template.txt",
    }

    # 只显示存在的模板
    available = {name: path for name, path in template_options.items() if path in [f.name for f in data_dir.glob("*_consent_template.txt")]}

    col1, col2 = st.columns([1, 2])
    with col1:
        selected_name = st.selectbox("模板类型", list(available.keys()))

    with col2:
        st.write("")

    if st.button("开始阅读", type="primary", use_container_width=True):
        template_path = data_dir / available[selected_name]

        # 加载文档
        doc = load_consent_document(str(template_path))
        st.session_state.consent_doc = doc
        st.session_state.template_name = selected_name
        st.session_state.current_step = "read"
        st.session_state.read_progress = 0.0
        st.rerun()


def _render_consent_reading():
    """阅读知情同意书条款"""
    doc = st.session_state.consent_doc
    if doc is None:
        st.error("未加载知情同意书")
        return

    st.markdown(f'<p class="sub-header">📖 {st.session_state.template_name}</p>', unsafe_allow_html=True)

    # 渲染条款
    clauses = doc.get_clauses()
    for clause in clauses:
        with st.expander(f"{clause.clause_id}：{clause.title}", expanded=True):
            st.markdown(clause.content)

    # 阅读进度检测
    st.markdown("---")
    st.markdown("""
    <div class="warning-box">
    📌 请完整阅读以上所有条款。<br>
    阅读完毕后，下方按钮将变为可用状态。
    </div>
    """, unsafe_allow_html=True)

    # 滚动到底检测 - 使用JavaScript检测滚动
    st.markdown("""
    <script>
    let scrollPosition = 0;
    window.addEventListener('scroll', function() {
        const scrollHeight = document.documentElement.scrollHeight;
        const clientHeight = document.documentElement.clientHeight;
        scrollPosition = window.pageYOffset || document.documentElement.scrollTop;
        const progress = Math.min(scrollPosition / (scrollHeight - clientHeight - 100), 1);
        window.parent.postMessage({type: 'scroll_progress', value: progress}, '*');
    });
    </script>
    """, unsafe_allow_html=True)

    # 模拟滚动检测（由于Streamlit限制，这里用按钮替代）
    col1, col2 = st.columns([2, 1])
    with col1:
        progress_val = st.slider("阅读进度", 0, 100, int(st.session_state.read_progress * 100))
        st.session_state.read_progress = progress_val / 100.0

    with col2:
        st.write("")
        st.write("")

    can_proceed = st.session_state.read_progress >= 0.95

    if can_proceed:
        if st.button("已阅读完毕，开始答题", type="primary", use_container_width=True):
            # 加载测试题
            questions = _load_or_generate_questions()
            if questions:
                st.session_state.questions = questions
                st.session_state.current_step = "test"
                st.rerun()
            else:
                st.error("无法加载测试题，请联系管理员")
    else:
        st.button("已阅读完毕，开始答题", disabled=True, use_container_width=True)
        st.progress(st.session_state.read_progress, text="请继续阅读...")


def _load_or_generate_questions():
    """加载或生成测试题"""
    data_dir = Path(__file__).parent / "data"
    pregenerated_path = data_dir / "pregenerated_questions.json"

    # 尝试加载预生成题目
    if pregenerated_path.exists():
        try:
            questions_data = load_questions(str(pregenerated_path))
            # 筛选当前模板的题目
            questions = [q for q in questions_data.questions]
            if len(questions) >= 9:
                return questions[:9]
        except Exception as e:
            st.warning(f"加载预生成题目失败: {e}")

    # 如果没有预生成题目，使用内置示例题目
    return _get_fallback_questions()


def _get_fallback_questions():
    """获取备用测试题（基于知情同意书条款生成）"""
    template_name = st.session_state.template_name

    # 内置示例题目
    fallback_questions = [
        {
            "id": 0,
            "clause_id": "条款一",
            "question_text": "手术的主要目的是什么？",
            "options": {
                "A": "治疗疾病或改善身体功能",
                "B": "仅为提高外观",
                "C": "增加医疗费用",
                "D": "满足医生要求"
            },
            "correct_answer": "A",
            "explanation": "手术的主要目的是治疗疾病或改善身体功能"
        },
        {
            "id": 1,
            "clause_id": "条款二",
            "question_text": "手术可能存在哪些风险？",
            "options": {
                "A": "感染、出血、麻醉意外",
                "B": "100%成功",
                "C": "不会有任何并发症",
                "D": "只存在轻微不适"
            },
            "correct_answer": "A",
            "explanation": "手术存在感染、出血、麻醉意外等风险"
        },
        {
            "id": 2,
            "clause_id": "条款三",
            "question_text": "手术后需要多久恢复？",
            "options": {
                "A": "因人而异，需遵医嘱",
                "B": "立即恢复",
                "C": "永远无法恢复",
                "D": "不需要休息"
            },
            "correct_answer": "A",
            "explanation": "术后恢复时间因人而异，需遵循医生的指导"
        },
        {
            "id": 3,
            "clause_id": "条款四",
            "question_text": "如果拒绝手术会怎样？",
            "options": {
                "A": "医生会说明替代方案",
                "B": "立即停止所有治疗",
                "C": "会被医院强行手术",
                "D": "无法再就医"
            },
            "correct_answer": "A",
            "explanation": "拒绝手术时，医生会说明其他可能的替代方案"
        },
        {
            "id": 4,
            "clause_id": "条款五",
            "question_text": "手术前需要空腹多久？",
            "options": {
                "A": "通常6-8小时",
                "B": "可以正常进食",
                "C": "空腹1周",
                "D": "仅需空腹2小时"
            },
            "correct_answer": "A",
            "explanation": "通常术前需要空腹6-8小时以确保麻醉安全"
        },
        {
            "id": 5,
            "clause_id": "条款六",
            "question_text": "麻醉方式有哪些选择？",
            "options": {
                "A": "全身麻醉、局部麻醉、椎管内麻醉等",
                "B": "只有一种麻醉方式",
                "C": "不需要麻醉",
                "D": "由患者自行决定"
            },
            "correct_answer": "A",
            "explanation": "麻醉方式需根据手术类型和患者情况由麻醉医生决定"
        },
        {
            "id": 6,
            "clause_id": "条款七",
            "question_text": "术后疼痛应该怎么办？",
            "options": {
                "A": "及时告知医护人员，使用镇痛药物",
                "B": "强忍疼痛",
                "C": "自行服用止痛药",
                "D": "无需处理"
            },
            "correct_answer": "A",
            "explanation": "术后疼痛应及时告知医护人员，遵医嘱使用镇痛药物"
        },
        {
            "id": 7,
            "clause_id": "条款八",
            "question_text": "手术费用可以通过什么方式支付？",
            "options": {
                "A": "医保、自费等多种方式",
                "B": "只能用现金",
                "C": "全免",
                "D": "只能刷信用卡"
            },
            "correct_answer": "A",
            "explanation": "手术费用可通过医保报销或自费方式支付"
        },
        {
            "id": 8,
            "clause_id": "条款九",
            "question_text": "出院后需要注意什么？",
            "options": {
                "A": "遵医嘱用药、定期复查、如有异常及时就医",
                "B": "无需特别注意",
                "C": "可以随意活动",
                "D": "不再需要复查"
            },
            "correct_answer": "A",
            "explanation": "出院后应遵医嘱用药、定期复查，如有异常及时就医"
        },
    ]

    return fallback_questions


def _render_test_page():
    """答题页面"""
    questions = st.session_state.questions
    if not questions:
        st.error("没有可用的问题")
        return

    st.markdown('<p class="sub-header">📝 测试答题</p>', unsafe_allow_html=True)
    st.markdown("""
    <div class="info-box">
    请仔细阅读每道题目，选择最合适的答案。答对全部题目即可通过认证。
    </div>
    """, unsafe_allow_html=True)

    # 初始化答案
    if not st.session_state.user_answers:
        st.session_state.user_answers = {}

    # 渲染题目
    for i, q in enumerate(questions):
        with st.container():
            st.markdown(f"**第{i+1}题** ({q.get('clause_id', '条款')})")
            st.markdown(q.get("question_text", q.get("question", "")))

            options = q.get("options", {})
            if isinstance(options, dict):
                option_list = [f"{k}. {v}" for k, v in options.items()]
            else:
                option_list = options

            # 获取当前答案
            current_answer = st.session_state.user_answers.get(i, "")

            selected = st.radio(
                f"选择答案",
                options=list(options.keys()) if isinstance(options, dict) else list(range(len(options))),
                format_func=lambda x: f"{x}. {options.get(x, '')}" if isinstance(options, dict) else f"选项{x+1}",
                key=f"q_{i}",
                index=list(options.keys()).index(current_answer) if current_answer and isinstance(options, dict) and current_answer in options else 0
            )

            st.session_state.user_answers[i] = selected
            st.markdown("---")

    col1, col2 = col2 = st.columns([1, 1])
    with col1:
        if st.button("返回重新阅读", use_container_width=True):
            st.session_state.current_step = "read"
            st.rerun()

    with col2:
        if st.button("提交答案", type="primary", use_container_width=True):
            # 验证答案
            engine = AttestationEngine(pass_threshold=1.0)
            result = engine.verify_answers(questions, st.session_state.user_answers)
            st.session_state.test_result = result

            # 保存到数据库
            _save_test_result(result)

            st.session_state.current_step = "result"
            st.rerun()


def _save_test_result(result):
    """保存测试结果到数据库"""
    try:
        db = get_database()

        # 创建患者记录（如果是新患者）
        patient_id = st.session_state.patient_id or f"patient_{int(time.time())}"
        st.session_state.patient_id = patient_id

        # 创建知情同意书记录
        consent_form = db.create_consent_form(
            patient_id=patient_id,
            template_name=st.session_state.template_name,
            total_questions=result.total_questions,
        )
        st.session_state.consent_form_id = consent_form.id

        # 保存答题记录
        for i, detail in enumerate(result.details):
            q = st.session_state.questions[i]
            db.create_question_record(
                consent_form_id=consent_form.id,
                clause_id=q.get("clause_id", ""),
                question_id=i,
                user_answer=detail.user_answer,
                correct=(detail.score == 1),
            )

            # 更新误解统计
            if detail.score == 0:
                db.update_misunderstanding_stat(
                    template_name=st.session_state.template_name,
                    clause_id=q.get("clause_id", ""),
                    clause_title=q.get("clause_title", ""),
                    is_misunderstanding=True,
                )

        # 更新认证结果
        db.update_consent_form_result(
            consent_form_id=consent_form.id,
            passed=result.passed,
            score=result.correct_count,
        )
    except Exception as e:
        st.warning(f"保存结果时出错（不影响认证）: {e}")


def _render_result_page():
    """显示认证结果"""
    result = st.session_state.test_result
    if result is None:
        st.error("没有认证结果")
        return

    st.markdown('<p class="sub-header">📊 认证结果</p>', unsafe_allow_html=True)

    if result.passed:
        st.markdown("""
        <div class="success-box">
        ✅ <strong>恭喜！您已通过知情同意书认证。</strong><br>
        您的回答表明您已充分理解知情同意书的内容。
        </div>
        """, unsafe_allow_html=True)
    else:
        st.markdown(f"""
        <div class="failure-box">
        ❌ <strong>未通过认证</strong><br>
        您答对了 {result.correct_count}/{result.total_questions} 题，
        需要全部答对才能通过。请重新阅读后再次尝试。
        </div>
        """, unsafe_allow_html=True)

    # 显示详细结果
    st.markdown("---")
    st.markdown("### 答题详情")

    for i, detail in enumerate(result.details):
        status = "✅" if detail.score == 1 else "❌"
        st.markdown(f"**第{i+1}题** {status}")
        st.markdown(f"题目：{detail.question_text}")
        st.markdown(f"您的答案：{detail.user_answer}")
        st.markdown(f"正确答案：{detail.correct_answer}")
        st.markdown(f"解释：{detail.explanation}")
        st.markdown("---")

    # 操作按钮
    if not result.passed:
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("重新答题", type="primary", use_container_width=True):
                st.session_state.current_step = "test"
                st.session_state.user_answers = {}
                st.rerun()
        with col2:
            if st.button("重新阅读", use_container_width=True):
                st.session_state.current_step = "read"
                st.session_state.user_answers = {}
                st.rerun()
    else:
        if st.button("完成", use_container_width=True):
            st.balloons()
            st.success("感谢您完成知情同意！")


# ============ 医务科端 ============
def medical_page():
    """医务科端误解统计页面"""
    st.markdown('<p class="main-header">📈 医务科统计面板</p>', unsafe_allow_html=True)

    # 简单密码保护
    if "medical_authenticated" not in st.session_state:
        st.session_state.medical_authenticated = False

    if not st.session_state.medical_authenticated:
        _render_medical_login()
    else:
        _render_medical_dashboard()


def _render_medical_login():
    """医务科登录"""
    st.markdown("""
    <div class="info-box">
    请输入医务科密码登录（默认: admin123）
    </div>
    """, unsafe_allow_html=True)

    password = st.text_input("密码", type="password")

    if st.button("登录", type="primary"):
        if password == "admin123":
            st.session_state.medical_authenticated = True
            st.rerun()
        else:
            st.error("密码错误")


def _render_medical_dashboard():
    """医务科仪表板"""
    # 登出按钮
    if st.button("登出"):
        st.session_state.medical_authenticated = False
        st.rerun()

    st.markdown("---")

    # 初始化分析引擎
    try:
        analytics = AnalyticsEngine()
        stats_df = analytics.get_misunderstanding_stats()
    except Exception as e:
        st.error(f"无法加载统计数据: {e}")
        return

    if stats_df.empty:
        st.info("暂无统计数据")
        return

    # 误解率图表
    st.markdown("### 误解率统计")

    col1, col2 = st.columns([2, 1])
    with col1:
        import pandas as pd
        import plotly.express as px

        # 按误解率排序显示
        stats_df_sorted = stats_df.sort_values("misunderstanding_rate", ascending=False).head(10)

        fig = px.bar(
            stats_df_sorted,
            x="misunderstanding_rate",
            y="clause_id",
            orientation="h",
            color="misunderstanding_rate",
            title="误解率排行榜（TOP 10）",
            labels={
                "misunderstanding_rate": "误解率",
                "clause_id": "条款"
            },
            color_continuous_scale="Reds",
        )
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("### 关键指标")
        total_attempts = stats_df["total_attempts"].sum()
        total_misunderstandings = stats_df["misunderstanding_count"].sum()
        overall_rate = total_misunderstandings / total_attempts if total_attempts > 0 else 0

        st.metric("总答题次数", total_attempts)
        st.metric("总误解次数", total_misunderstandings)
        st.metric("整体误解率", f"{overall_rate:.1%}")

    # 详细数据表
    st.markdown("---")
    st.markdown("### 详细数据")

    # 显示按模板分组的统计
    template_summary = analytics.get_template_summary()
    if template_summary:
        st.markdown("#### 按模板分组")
        for template_name, data in template_summary.items():
            rate = data.get("misunderstanding_rate", 0)
            st.markdown(f"**{template_name}**: {data['total_attempts']}次答题，{data['total_misunderstandings']}次误解，误解率 {rate:.1%}")

    st.markdown("#### 所有条款数据")
    st.dataframe(stats_df, use_container_width=True)

    # 导出功能
    st.markdown("---")
    st.markdown("### 报告导出")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("生成文本报告"):
            report = analytics.generate_report(top_n=10)
            st.text_area("报告内容", report, height=300)

    with col2:
        if st.button("导出CSV"):
            csv = stats_df.to_csv(index=False)
            st.download_button(
                "下载CSV",
                csv,
                file_name="misunderstanding_stats.csv",
                mime="text/csv",
            )

    with col3:
        if st.button("重新生成测试题"):
            st.info("请使用CLI工具重新生成测试题: python -m cli.generate_tool")


# ============ 侧边栏导航 ============
def render_sidebar():
    """渲染侧边栏"""
    with st.sidebar:
        st.markdown("### 📋 知情同意认证系统")

        page = st.radio(
            "请选择功能",
            ["🏠 患者端", "🏥 医务科端"],
            label_visibility="visible",
        )

        if page == "🏠 患者端":
            st.session_state.current_page = "patient"
        else:
            st.session_state.current_page = "medical"

        st.markdown("---")
        st.markdown("""
        **使用说明**

        1. 选择知情同意书类型
        2. 完整阅读条款内容
        3. 回答测试题
        4. 获得认证结果
        """)


# ============ 主程序 ============
def main():
    init_session_state()
    render_sidebar()

    if not hasattr(st.session_state, "current_page"):
        st.session_state.current_page = "patient"

    if st.session_state.current_page == "patient":
        patient_page()
    else:
        medical_page()


if __name__ == "__main__":
    main()