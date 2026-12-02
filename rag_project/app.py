import os
import subprocess
from urllib.parse import urlencode

import streamlit as st

from model_api import DeepSeek, ModelError
from qa import answer_question
from retrieval import Retriever, active_generation
from sources import BOOK, BOOK_TITLE, LECTURES, render_page, textbook_links

st.set_page_config(page_title="光电材料答疑", page_icon="🔎", layout="centered")


@st.cache_resource(show_spinner=False)
def load_retriever(generation):
    return Retriever(generation)


def page_url(source, page):
    return "?" + urlencode({"source": source, "page": page})


def show_pdf_page(source):
    path = BOOK if source == "book" else LECTURES.get(source)
    label = BOOK_TITLE if source == "book" else path.stem if path else "资料"
    st.title(label)
    st.markdown("[返回课程答疑](?)")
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

st.title("光电材料课程答疑")
st.caption("依据第一至第六章讲义作答，重点概念可跳转至《半导体物理学》。")

with st.sidebar:
    if os.getenv("DEEPSEEK_API_KEY"):
        st.caption("已配置 DeepSeek API Key")
        api_key = None
    else:
        api_key = st.text_input("DeepSeek API Key", type="password", help="仅供当前页面会话使用。留空可使用已配置的本机钥匙串。")
    st.caption("本地完成检索，DeepSeek 接收问题和命中的讲义片段。")

with st.form("question"):
    question = st.text_area("你的问题", placeholder="例如：为什么 p 型半导体的多数载流子是空穴？", height=115)
    submitted = st.form_submit_button("提交问题", type="primary")
    previewed = st.form_submit_button("只查看讲义证据")

if submitted or previewed:
    st.session_state.pop("result", None)
    st.session_state.pop("preview", None)
    try:
        if not question.strip():
            raise ValueError("请输入问题。")
        client = DeepSeek(api_key) if submitted else None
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

if "preview" in st.session_state:
    st.subheader("检索到的讲义片段")
    for chunk in st.session_state["preview"]:
        with st.expander(f"{chunk['chapter']} · PDF 第 {chunk['page']} 页"):
            st.caption(chunk["section"])
            st.text(chunk["quote"])
            st.markdown(f"[打开讲义原页]({page_url(chunk['source_id'], chunk['page'])})")

if "result" in st.session_state:
    submitted_question, result = st.session_state["result"]
    st.subheader("答案")
    if result["status"] in {"answered", "partial"}:
        st.markdown(result["answer"])
        if result["status"] == "partial":
            st.info(result["reason"])
    elif result["status"] == "missing_conditions":
        st.info("需要补充题设。 " + result["reason"])
    else:
        st.info("讲义证据不足。 " + result["reason"])

    cited = {}
    for citation in result["citations"]:
        cited.setdefault(citation["evidence_id"], []).append(citation["claim"])
    sections = []
    if cited:
        st.subheader("讲义引用")
        for evidence_id, claims in cited.items():
            chunk = result["evidence"][evidence_id]
            sections.append(chunk["section"])
            label = f"{evidence_id} · {chunk['chapter']} · PDF 第 {chunk['page']} 页"
            with st.expander(label):
                st.caption(chunk["section"])
                st.write("支持的内容：" + "；".join(claims))
                st.text(chunk["quote"])
                st.markdown(f"[打开讲义原页]({page_url(chunk['source_id'], chunk['page'])})")

    links = textbook_links(submitted_question, sections)
    if links:
        st.subheader("教材延伸阅读")
        for concept in links:
            page = concept["pdf_page"]
            label = f"{concept['name']} · {concept['section']} · PDF 第 {page} 页"
            st.markdown(f"- [{label}]({page_url('book', page)})")

with st.sidebar:
    with st.expander("对照评测"):
        st.caption("15 道习题和 5 道拒答题，每题分别运行两组，最多 40 项。")
        if st.button("运行启用 / 关闭检索对照"):
            from evaluate import new_output, run

            output = new_output()
            bar = st.progress(0, text="正在准备评测")
            try:
                summary = run(
                    output, api_key=api_key,
                    progress=lambda done, total: bar.progress(done / total, text=f"已记录 {done}/{total} 项"),
                )
                st.session_state["evaluation"] = (output, summary)
            except (ValueError, ModelError, OSError) as exc:
                st.error(str(exc))
            finally:
                bar.empty()
        if "evaluation" in st.session_state:
            directory, summary = st.session_state["evaluation"]
            st.caption(f"已记录 {summary['completed_requests']}/{summary['planned_requests']} 项，失败 {summary['errors']} 项。")
            st.download_button("下载人工评分表", (directory / "review.csv").read_bytes(), "review.csv", "text/csv")
