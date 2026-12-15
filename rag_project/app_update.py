import os
import subprocess
from urllib.parse import urlencode

import streamlit as st

from model_api import DeepSeek, ModelError
from qa import answer_question
from retrieval import Retriever, active_generation
from sources import BOOK, BOOK_TITLE, LECTURES, render_page, textbook_links

st.set_page_config(
    page_title="光电材料 · 智能课堂",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 初始化会话状态
if "session_api_key" not in st.session_state:
    st.session_state["session_api_key"] = ""
if "question_input" not in st.session_state:
    st.session_state["question_input"] = ""
if "show_key_box" not in st.session_state:
    st.session_state["show_key_box"] = False
if "show_eval_box" not in st.session_state:
    st.session_state["show_eval_box"] = False

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Noto+Sans+SC:wght@400;500;600;700;800&display=swap');

:root {
  --ink: #0f172a;
  --muted: #475569;
  --accent: #3b82f6;
  --indigo: #4f46e5;
  --teal: #0d9488;
  --amber: #f59e0b;
}

html, body, [class*="css"] {
  font-family: 'Inter', 'Noto Sans SC', -apple-system, BlinkMacSystemFont, sans-serif;
  color: var(--ink);
}

/* 隐藏侧边栏及原生折叠控件 */
section[data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"],
[data-testid="collapsedControl"] {
  display: none !important;
}

[data-testid="stHeader"] {
  background: transparent !important;
}

/* 多层次色彩背景 + 抽象光波渐变 */
.stApp {
  background-color: #eef4ff;
  background-image:
    radial-gradient(circle at 8% 12%, rgba(56, 189, 248, 0.22), transparent 34%),
    radial-gradient(circle at 92% 10%, rgba(129, 140, 248, 0.24), transparent 36%),
    radial-gradient(circle at 82% 86%, rgba(45, 212, 191, 0.18), transparent 38%),
    radial-gradient(circle at 16% 88%, rgba(251, 191, 36, 0.14), transparent 34%),
    linear-gradient(145deg, #ebf3ff 0%, #f3f0ff 52%, #ecfdf5 100%) !important;
}

/* 适配电脑宽屏：放宽主容器宽度，减少无效两侧留白 */
.block-container,
[data-testid="stMainBlockContainer"] {
  max-width: 1720px !important;
  width: 100% !important;
  padding-left: 2.2rem !important;
  padding-right: 2.2rem !important;
  padding-top: 1.25rem !important;
  padding-bottom: 4rem !important;
}

/* 左侧隐蔽式功能区 */
.left-utility-wrap {
  padding-top: 0.2rem;
}

.left-key-popover {
  margin-top: 0.55rem;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(99, 102, 241, 0.24);
  border-radius: 16px;
  padding: 0.85rem 0.9rem;
  box-shadow: 0 12px 28px rgba(15, 23, 42, 0.08);
}

.left-key-title {
  font-size: 0.82rem;
  font-weight: 700;
  color: #1e293b;
  margin-bottom: 0.35rem;
}

.left-key-note {
  font-size: 0.73rem;
  color: #64748b;
  margin-top: 0.35rem;
  line-height: 1.45;
}

/* 顶部横幅与抽象几何光栅图 */
.hero-banner {
  position: relative;
  overflow: hidden;
  border-radius: 26px;
  padding: 1.85rem 2.5rem;
  margin-bottom: 1.5rem;
  color: #ffffff;
  background: linear-gradient(122deg, #172554 0%, #312e81 48%, #0f766e 100%);
  box-shadow: 0 18px 40px rgba(30, 41, 82, 0.18);
}

.hero-svg-art {
  position: absolute;
  right: 12px;
  top: -12px;
  width: 440px;
  height: 230px;
  opacity: 0.92;
  pointer-events: none;
}

.hero-kicker {
  display: inline-block;
  font-size: 0.76rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: #a5f3fc;
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.2);
  padding: 0.26rem 0.78rem;
  border-radius: 999px;
  margin-bottom: 0.6rem;
}

.hero-title {
  font-size: 2rem;
  font-weight: 800;
  letter-spacing: -0.025em;
  margin: 0;
  line-height: 1.25;
}

.hero-desc {
  font-size: 0.96rem;
  color: rgba(241, 245, 249, 0.9);
  margin: 0.5rem 0 0;
  max-width: 760px;
}

/* 中央搜索区 */
.search-header {
  text-align: center;
  margin: 0.2rem 0 0.85rem;
}

.search-title {
  font-size: 1.38rem;
  font-weight: 800;
  color: var(--ink);
  margin: 0;
}

.search-sub {
  font-size: 0.9rem;
  color: var(--muted);
  margin-top: 0.25rem;
}

div[data-testid="stForm"] {
  background: linear-gradient(155deg, rgba(255, 255, 255, 0.93), rgba(240, 247, 255, 0.9)) !important;
  backdrop-filter: blur(12px);
  border: 1.5px solid rgba(99, 102, 241, 0.24) !important;
  border-radius: 24px !important;
  padding: 1.5rem 1.8rem 1.2rem !important;
  box-shadow: 0 18px 42px rgba(79, 70, 229, 0.10) !important;
}

div[data-testid="stTextArea"] textarea {
  background: rgba(248, 250, 252, 0.94) !important;
  border: 1.5px solid rgba(148, 163, 184, 0.4) !important;
  border-radius: 16px !important;
  padding: 1rem 1.15rem !important;
  font-size: 1.02rem !important;
  line-height: 1.75 !important;
  color: var(--ink) !important;
}

div[data-testid="stTextArea"] textarea:focus {
  background: #ffffff !important;
  border-color: var(--indigo) !important;
  box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.14) !important;
}

[data-testid="stFormSubmitButton"] button[kind="primary"] {
  background: linear-gradient(135deg, #3b82f6 0%, #6366f1 55%, #0d9488 100%) !important;
  color: #ffffff !important;
  border: none !important;
  border-radius: 13px !important;
  font-weight: 700 !important;
  font-size: 0.96rem !important;
  padding: 0.68rem 1.2rem !important;
  box-shadow: 0 8px 20px rgba(79, 70, 229, 0.24) !important;
}

[data-testid="stFormSubmitButton"] button:not([kind="primary"]) {
  background: rgba(238, 242, 255, 0.92) !important;
  color: #3730a3 !important;
  border: 1px solid rgba(99, 102, 241, 0.28) !important;
  border-radius: 13px !important;
  font-weight: 600 !important;
  font-size: 0.94rem !important;
  padding: 0.68rem 1.2rem !important;
}

/* 常见课程问题三按钮：统一框内背景、边框和文字颜色 */
.sample-row-label {
  font-size: 0.85rem;
  font-weight: 700;
  color: #475569;
  margin: 1rem 0 0.55rem;
  text-align: center;
}

.sample-buttons-anchor + div[data-testid="stHorizontalBlock"] button {
  background: rgba(255, 255, 255, 0.90) !important;
  background-color: rgba(255, 255, 255, 0.90) !important;
  color: #1e3a8a !important;
  border: 1.5px solid rgba(59, 130, 246, 0.32) !important;
  border-radius: 14px !important;
  font-weight: 600 !important;
  font-size: 0.88rem !important;
  padding: 0.65rem 0.9rem !important;
  box-shadow: 0 6px 16px rgba(30, 58, 138, 0.06) !important;
  transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.sample-buttons-anchor + div[data-testid="stHorizontalBlock"] button:hover {
  background: #eff6ff !important;
  background-color: #eff6ff !important;
  color: #1d4ed8 !important;
  border-color: #3b82f6 !important;
  transform: translateY(-1px);
  box-shadow: 0 8px 20px rgba(59, 130, 246, 0.14) !important;
}

/* 底部说明卡片 + 抽象几何装饰条 */
.info-strip {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 1.15rem;
  margin-top: 1.35rem;
}

.info-tile {
  background: rgba(255, 255, 255, 0.82);
  backdrop-filter: blur(8px);
  border: 1px solid rgba(148, 163, 184, 0.26);
  border-radius: 18px;
  padding: 1.1rem 1.25rem;
  box-shadow: 0 8px 22px rgba(15, 23, 42, 0.05);
}

.info-tile.t1 { border-top: 3.5px solid #3b82f6; }
.info-tile.t2 { border-top: 3.5px solid #0d9488; }
.info-tile.t3 { border-top: 3.5px solid #f59e0b; }

.info-tile-title {
  font-size: 0.94rem;
  font-weight: 800;
  color: var(--ink);
  margin-bottom: 0.3rem;
}

.info-tile-desc {
  font-size: 0.83rem;
  color: var(--muted);
  line-height: 1.6;
}

.abstract-footer-art {
  margin-top: 1.8rem;
  width: 100%;
  border-radius: 22px;
  overflow: hidden;
  border: 1px solid rgba(99, 102, 241, 0.14);
  background: linear-gradient(90deg, rgba(224, 242, 254, 0.65), rgba(238, 242, 255, 0.65), rgba(204, 251, 241, 0.65));
}

/* 结果展示区 */
.ans-panel {
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(99, 102, 241, 0.2);
  border-left: 5px solid var(--indigo);
  border-radius: 20px;
  padding: 1.4rem 1.65rem;
  box-shadow: 0 12px 28px rgba(15, 23, 42, 0.06);
  margin-bottom: 1rem;
  font-size: 1rem;
  line-height: 1.8;
}

div[data-testid="stExpander"] {
  background: rgba(255, 255, 255, 0.88) !important;
  border: 1px solid rgba(148, 163, 184, 0.28) !important;
  border-radius: 15px !important;
}

@media (max-width: 900px) {
  .info-strip { grid-template-columns: 1fr; }
  .hero-svg-art { opacity: 0.35; }
}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner=False)
def load_retriever(generation):
    return Retriever(generation)


def page_url(source, page):
    return "?" + urlencode({"source": source, "page": page})


def show_pdf_page(source):
    path = BOOK if source == "book" else LECTURES.get(source)
    label = BOOK_TITLE if source == "book" else path.stem if path else "资料"
    st.title(label)
    st.markdown("[← 返回课程答疑](?)")
    try:
        page = int(st.query_params.get("page", "0"))
        if not path or not 1 <= page <= 401:
            raise ValueError
        image = render_page(path, page)
        if not image.startswith(b"\x89PNG"):
            raise ValueError
    except (ValueError, OSError, subprocess.CalledProcessError):
        st.error("无法打开该资料页。")
        return
    st.caption(f"PDF 第 {page} 页")
    st.image(image, width="stretch")


source = st.query_params.get("source")
if source:
    show_pdf_page(source)
    st.stop()

env_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
effective_api_key = env_key or st.session_state["session_api_key"].strip() or None

# 宽屏三栏比例：左侧窄功能列 + 宽幅主舞台 + 右侧微留白
left_zone, center_zone, right_zone = st.columns([0.95, 7.6, 0.45], gap="medium")

# 左侧：隐藏式 API-KEY 填写与原对照评测接口
with left_zone:
    st.markdown('<div class="left-utility-wrap">', unsafe_allow_html=True)
    if env_key:
        key_btn_label = "● 密钥就绪"
    elif st.session_state["session_api_key"]:
        key_btn_label = "● 已设密钥"
    else:
        key_btn_label = "🔑 密钥"

    if st.button(key_btn_label, key="btn_toggle_key_panel", help="点击填写或修改 DeepSeek API Key"):
        st.session_state["show_key_box"] = not st.session_state["show_key_box"]

    if st.session_state["show_key_box"]:
        st.markdown('<div class="left-key-popover">', unsafe_allow_html=True)
        st.markdown('<div class="left-key-title">DeepSeek API Key</div>', unsafe_allow_html=True)
        if env_key:
            st.caption("已从环境变量 `DEEPSEEK_API_KEY` 读取。")
        else:
            entered_key = st.text_input(
                "输入 API Key",
                value=st.session_state["session_api_key"],
                type="password",
                placeholder="sk-...",
                key="api_key_text_input",
            )
            kc1, kc2 = st.columns(2)
            with kc1:
                if st.button("保存", key="btn_save_api_key", use_container_width=True):
                    st.session_state["session_api_key"] = entered_key.strip()
                    st.session_state["show_key_box"] = False
                    st.rerun()
            with kc2:
                if st.button("清除", key="btn_clear_api_key", use_container_width=True):
                    st.session_state["session_api_key"] = ""
                    st.session_state["api_key_text_input"] = ""
                    st.rerun()
        st.markdown(
            '<div class="left-key-note">密钥仅保存在当前会话，用于问答生成与对照评测接口。</div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    # 保留原侧边栏“对照评测”功能，默认收起
    if st.button("📊 对照评测", key="btn_toggle_eval_panel", help="展开或收起检索启用/关闭对照评测"):
        st.session_state["show_eval_box"] = not st.session_state["show_eval_box"]

    if st.session_state["show_eval_box"]:
        st.markdown('<div class="left-key-popover">', unsafe_allow_html=True)
        st.caption("15 道习题和 5 道拒答题，每题分别运行两组，最多 40 项。")
        if st.button("运行启用 / 关闭检索对照", key="btn_run_eval", use_container_width=True):
            from evaluate import new_output, run

            output = new_output()
            bar = st.progress(0, text="正在准备评测")
            try:
                summary = run(
                    output,
                    api_key=effective_api_key,
                    progress=lambda done, total: bar.progress(
                        done / total, text=f"已记录 {done}/{total} 项"
                    ),
                )
                st.session_state["evaluation"] = (output, summary)
            except (ValueError, ModelError, OSError) as exc:
                st.error(str(exc))
            finally:
                bar.empty()
        if "evaluation" in st.session_state:
            directory, summary = st.session_state["evaluation"]
            st.caption(
                f"已记录 {summary['completed_requests']}/{summary['planned_requests']} 项，"
                f"失败 {summary['errors']} 项。"
            )
            st.download_button(
                "下载人工评分表",
                (directory / "review.csv").read_bytes(),
                "review.csv",
                "text/csv",
                use_container_width=True,
            )
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)

# 中央主舞台
with center_zone:
    st.markdown(
        """
        <div class="hero-banner">
          <svg class="hero-svg-art" viewBox="0 0 420 220" fill="none" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="waveGrad1" x1="0" y1="0" x2="420" y2="220" gradientUnits="userSpaceOnUse">
                <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.55"/>
                <stop offset="50%" stop-color="#a78bfa" stop-opacity="0.45"/>
                <stop offset="100%" stop-color="#34d399" stop-opacity="0.55"/>
              </linearGradient>
              <radialGradient id="orbGlow" cx="50%" cy="50%" r="50%">
                <stop offset="0%" stop-color="#67e8f9" stop-opacity="0.5"/>
                <stop offset="100%" stop-color="#67e8f9" stop-opacity="0"/>
              </radialGradient>
            </defs>
            <circle cx="305" cy="95" r="98" fill="url(#orbGlow)"/>
            <circle cx="305" cy="95" r="70" stroke="url(#waveGrad1)" stroke-width="1.5" stroke-dasharray="5 5"/>
            <circle cx="305" cy="95" r="44" stroke="#e0f2fe" stroke-opacity="0.35" stroke-width="1.2"/>
            <path d="M30 165 C 120 85, 220 195, 320 95 C 355 52, 385 72, 415 55" stroke="url(#waveGrad1)" stroke-width="2.5" stroke-linecap="round"/>
            <path d="M55 190 C 145 120, 240 210, 345 120 C 375 88, 395 96, 420 85" stroke="#a5f3fc" stroke-opacity="0.32" stroke-width="1.5" stroke-linecap="round"/>
            <circle cx="202" cy="136" r="4" fill="#fde047" fill-opacity="0.85"/>
            <circle cx="320" cy="95" r="5" fill="#67e8f9"/>
            <circle cx="262" cy="64" r="3" fill="#c4b5fd"/>
          </svg>
          <div class="hero-kicker">Optoelectronic Materials · AI Learning Space</div>
          <h1 class="hero-title">光电材料 · 智能课堂答疑</h1>
          <p class="hero-desc">围绕第 1–6 章课程讲义进行检索与推理，支持页码级证据溯源与《半导体物理学》延伸阅读。</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="search-header">
          <div class="search-title">输入你的课程问题</div>
          <div class="search-sub">支持概念辨析、物理解释与习题条件追问，可一键定位讲义原页</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("question"):
        question = st.text_area(
            "课程问题",
            value=st.session_state["question_input"],
            label_visibility="collapsed",
            placeholder="例如：为什么 p 型半导体的多数载流子是空穴？描述你的疑问……",
            height=140,
        )
        btn1, btn2, btn3 = st.columns([1.6, 1.2, 0.5])
        with btn1:
            submitted = st.form_submit_button("✦ 生成智能解答", type="primary", use_container_width=True)
        with btn2:
            previewed = st.form_submit_button("🔎 仅检索讲义证据", use_container_width=True)
        with btn3:
            cleared = st.form_submit_button("清空", use_container_width=True)

    if cleared:
        st.session_state["question_input"] = ""
        st.session_state.pop("result", None)
        st.session_state.pop("preview", None)
        st.rerun()

    # 常见课程问题（三个按钮颜色完全一致）
    st.markdown('<div class="sample-row-label">点击填入常见课程问题</div>', unsafe_allow_html=True)
    st.markdown('<div class="sample-buttons-anchor"></div>', unsafe_allow_html=True)
    samples = [
        "为什么 p 型半导体的多数载流子是空穴？",
        "本征半导体与掺杂半导体的载流子浓度有何区别？",
        "光生载流子复合的主要机制有哪些？",
    ]
    sc1, sc2, sc3 = st.columns(3)
    for idx, (col, text) in enumerate(zip([sc1, sc2, sc3], samples)):
        with col:
            if st.button(text, key=f"sample_q_{idx}", use_container_width=True):
                st.session_state["question_input"] = text
                st.rerun()

    # 处理问答 / 检索请求
    if submitted or previewed:
        st.session_state.pop("result", None)
        st.session_state.pop("preview", None)
        try:
            if not question.strip():
                raise ValueError("请输入问题。")
            st.session_state["question_input"] = question
            client = DeepSeek(effective_api_key) if submitted else None
            with st.spinner("正在检索讲义…" if previewed else "正在检索讲义并生成答案…"):
                retriever = load_retriever(active_generation())
                if previewed:
                    primary, extra = retriever.search(question)
                    st.session_state["preview"] = [*primary, *extra]
                else:
                    result = answer_question(question, client, retriever)
                    st.session_state["result"] = (question, result)
        except (ModelError, ValueError, OSError) as exc:
            st.error(str(exc))

    # 展示检索片段
    if "preview" in st.session_state:
        st.markdown("### 🔎 检索到的讲义片段")
        for chunk in st.session_state["preview"]:
            with st.expander(f"{chunk['chapter']} · PDF 第 {chunk['page']} 页"):
                st.caption(chunk["section"])
                st.text(chunk["quote"])
                if LECTURES[chunk["source_id"]].is_file():
                    st.markdown(f"[↗ 打开讲义原页]({page_url(chunk['source_id'], chunk['page'])})")

    # 展示问答结果、引用与教材链接
    if "result" in st.session_state:
        submitted_question, result = st.session_state["result"]
        st.markdown("### ✦ 课程解答")
        st.markdown('<div class="ans-panel">', unsafe_allow_html=True)
        if result["status"] in {"answered", "partial"}:
            st.markdown(result["answer"])
            if result["status"] == "partial":
                st.info(result["reason"])
        elif result["status"] == "missing_conditions":
            st.info("需要补充题设。" + result["reason"])
        else:
            st.info("讲义证据不足。" + result["reason"])
        st.markdown("</div>", unsafe_allow_html=True)

        cited = {}
        for citation in result["citations"]:
            cited.setdefault(citation["evidence_id"], []).append(citation["claim"])
        sections = []
        if cited:
            st.markdown("### 📍 讲义引用与证据")
            for evidence_id, claims in cited.items():
                chunk = result["evidence"][evidence_id]
                sections.append(chunk["section"])
                label = f"{evidence_id} · {chunk['chapter']} · PDF 第 {chunk['page']} 页"
                with st.expander(label):
                    st.caption(chunk["section"])
                    st.write("支持的内容：" + "；".join(claims))
                    st.text(chunk["quote"])
                    if LECTURES[chunk["source_id"]].is_file():
                        st.markdown(f"[↗ 打开讲义原页]({page_url(chunk['source_id'], chunk['page'])})")

        links = textbook_links(submitted_question, sections)
        if links:
            st.markdown("### 🧩 教材延伸阅读")
            for concept in links:
                page = concept["pdf_page"]
                label = f"{concept['name']} · {concept['section']} · PDF 第 {page} 页"
                st.markdown(f"- [{label}]({page_url('book', page)})") if BOOK else st.markdown(f"- {label}")

    # 底部说明卡片 + 抽象几何装饰条
    st.markdown(
        """
        <div class="info-strip">
          <div class="info-tile t1">
            <div class="info-tile-title">讲义依据回答</div>
            <div class="info-tile-desc">优先围绕课程讲义组织物理图像与推导逻辑，减少脱离课堂语境的泛化回答。</div>
          </div>
          <div class="info-tile t2">
            <div class="info-tile-title">证据透明可追溯</div>
            <div class="info-tile-desc">每条结论均可对照检索原文片段、章节编号与 PDF 页码，一键直达原页。</div>
          </div>
          <div class="info-tile t3">
            <div class="info-tile-title">关联教材拓展</div>
            <div class="info-tile-desc">自动关联《半导体物理学》相关概念与页码，帮助构建完整知识网络。</div>
          </div>
        </div>

        <div class="abstract-footer-art">
          <svg viewBox="0 0 1200 120" width="100%" height="120" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <linearGradient id="ribbonA" x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.35"/>
                <stop offset="50%" stop-color="#818cf8" stop-opacity="0.38"/>
                <stop offset="100%" stop-color="#2dd4bf" stop-opacity="0.35"/>
              </linearGradient>
              <linearGradient id="ribbonB" x1="0%" y1="100%" x2="100%" y2="0%">
                <stop offset="0%" stop-color="#f59e0b" stop-opacity="0.22"/>
                <stop offset="55%" stop-color="#6366f1" stop-opacity="0.25"/>
                <stop offset="100%" stop-color="#06b6d4" stop-opacity="0.28"/>
              </linearGradient>
            </defs>
            <path d="M0,85 C240,20 440,115 680,55 C900,5 1060,95 1200,40 L1200,120 L0,120 Z" fill="url(#ribbonA)"/>
            <path d="M0,98 C300,55 560,125 840,72 C1020,42 1120,85 1200,68 L1200,120 L0,120 Z" fill="url(#ribbonB)"/>
            <circle cx="260" cy="56" r="18" fill="none" stroke="#6366f1" stroke-opacity="0.28" stroke-width="1.5"/>
            <circle cx="260" cy="56" r="4" fill="#3b82f6" fill-opacity="0.55"/>
            <circle cx="685" cy="54" r="24" fill="none" stroke="#0d9488" stroke-opacity="0.28" stroke-width="1.5" stroke-dasharray="4 4"/>
            <circle cx="685" cy="54" r="4.5" fill="#14b8a6" fill-opacity="0.6"/>
            <circle cx="995" cy="64" r="14" fill="none" stroke="#f59e0b" stroke-opacity="0.35" stroke-width="1.5"/>
          </svg>
        </div>
        """,
        unsafe_allow_html=True,
    )
