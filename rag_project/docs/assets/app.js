(() => {
  const API_ENDPOINT = (window.APP_CONFIG && window.APP_CONFIG.API_ENDPOINT || "").trim();

  // 内置兜底脱敏知识库（即使本地直接双击打开 index.html 未经 HTTP 服务也能正常检索）
  const FALLBACK_KB = {
    evidence: [
      {
        evidence_id: "E041",
        chapter: "第四章 PN结与光生伏特效应",
        section: "4.2 PN结空间电荷区与内建电场",
        page: 118,
        summary: "P型区与N型区接触后，多数载流子因浓度梯度相互扩散，在交界处留下不可移动的电离受主负离子和电离施主正离子，形成空间电荷区（耗尽层），产生由N区指向P区的内建电场，抑制进一步扩散直至达到热平衡。",
        keywords: ["空间电荷区", "耗尽层", "内建电场", "PN结", "扩散", "电离施主", "电离受主"]
      },
      {
        evidence_id: "E042",
        chapter: "第四章 PN结与光生伏特效应",
        section: "4.3 光生伏特效应与开路电压形成",
        page: 124,
        summary: "当能量大于禁带宽度的光子入射PN结时，在空间电荷区及扩散长度内产生非平衡光生电子-空穴对。空间电荷区的内建电场（N指向P）将光生电子扫向N区、光生空穴扫向P区，导致N区积累负电荷、P区积累正电荷，从而在PN结两端建立起与内建电势方向相反的光生电动势（开路电压）。",
        keywords: ["空间电荷区", "PN结", "光照", "电压", "光生伏特效应", "光生电动势", "电子-空穴对", "内建电场"]
      },
      {
        evidence_id: "E051",
        chapter: "第五章 光电探测器与太阳电池",
        section: "5.1 光伏器件工作机理与输出特性",
        page: 152,
        summary: "在光电池与光伏探测器中，空间电荷区宽度与内建电势决定了光生载流子的分离效率；开路状态下光生电流与正向注入电流相抵消，形成稳定的光生电压输出。",
        keywords: ["PN结", "光照", "电压", "光电池", "光伏", "空间电荷区", "光生电流"]
      },
      {
        evidence_id: "E021",
        chapter: "第二章 半导体载流子统计",
        section: "2.3 杂质半导体与多子导电",
        page: 46,
        summary: "在纯净半导体中掺入三价受主杂质（如硼）后，受主能级靠近价带顶，室温下价带电子极易跃迁至受主能级并留下大量可自由移动的空穴，使空穴成为多数载流子，形成P型半导体。",
        keywords: ["p型半导体", "多数载流子", "空穴", "受主杂质", "价带", "掺杂"]
      },
      {
        evidence_id: "E031",
        chapter: "第三章 非平衡载流子与复合机制",
        section: "3.2 载流子复合类型与准费米能级",
        page: 84,
        summary: "光生非平衡载流子主要通过直接辐射复合、Shockley-Read-Hall（SRH）复合中心复合及俄歇复合恢复平衡；在非平衡态下引入电子与空穴各自的准费米能级分别描述两类载流子的统计分布。",
        keywords: ["光生载流子", "复合", "辐射复合", "SRH", "俄歇复合", "准费米能级", "非平衡"]
      }
    ],
    textbook_concepts: [
      {
        name: "PN结空间电荷区与内建电势",
        section: "《半导体物理学》第6章 6.1–6.2 节",
        pdf_page: 178,
        keywords: ["空间电荷区", "PN结", "内建电场", "耗尽层"]
      },
      {
        name: "PN结光生伏特效应",
        section: "《半导体物理学》第6章 6.6 节",
        pdf_page: 204,
        keywords: ["光照", "电压", "光生伏特", "PN结", "光生电动势"]
      },
      {
        name: "受主杂质与P型半导体",
        section: "《半导体物理学》第3章 3.2 节",
        pdf_page: 82,
        keywords: ["p型", "空穴", "多数载流子", "受主"]
      },
      {
        name: "非平衡载流子复合与准费米能级",
        section: "《半导体物理学》第5章 5.2–5.3 节",
        pdf_page: 145,
        keywords: ["复合", "准费米能级", "非平衡", "载流子"]
      }
    ],
    concept_links: {}
  };

  let kbData = FALLBACK_KB;

  const els = {
    serviceBadge: document.getElementById("serviceBadge"),
    questionForm: document.getElementById("questionForm"),
    questionInput: document.getElementById("questionInput"),
    btnAskAI: document.getElementById("btnAskAI"),
    btnSearchOnly: document.getElementById("btnSearchOnly"),
    btnClear: document.getElementById("btnClear"),
    statusBanner: document.getElementById("statusBanner"),
    subQuestionsSection: document.getElementById("subQuestionsSection"),
    subQuestionsList: document.getElementById("subQuestionsList"),
    answerSection: document.getElementById("answerSection"),
    answerPanel: document.getElementById("answerPanel"),
    evidenceSection: document.getElementById("evidenceSection"),
    evidenceHeading: document.getElementById("evidenceHeading"),
    evidenceList: document.getElementById("evidenceList"),
    textbookSection: document.getElementById("textbookSection"),
    textbookList: document.getElementById("textbookList")
  };

  async function initKnowledgeBase() {
    try {
      const resp = await fetch("./data/kb_public.json", { cache: "no-store" });
      if (resp.ok) {
        const parsed = await resp.json();
        if (parsed && Array.isArray(parsed.evidence) && parsed.evidence.length > 0) {
          kbData = parsed;
        }
      }
    } catch (_) {
      // 回退到内置脱敏知识库
    }
  }

  function updateServiceBadge() {
    if (API_ENDPOINT) {
      els.serviceBadge.textContent = "● AI 托管接口已连接（免填密钥）";
      els.serviceBadge.className = "service-badge badge-online";
    } else {
      els.serviceBadge.textContent = "● 纯证据检索模式（AI 接口待配置）";
      els.serviceBadge.className = "service-badge badge-offline";
    }
  }

  function showStatus(text, type = "info") {
    els.statusBanner.textContent = text;
    els.statusBanner.className = `status-banner status-${type}`;
  }

  function hideStatus() {
    els.statusBanner.className = "status-banner hidden";
    els.statusBanner.textContent = "";
  }

  function clearResults() {
    hideStatus();
    els.subQuestionsSection.classList.add("hidden");
    els.answerSection.classList.add("hidden");
    els.evidenceSection.classList.add("hidden");
    els.textbookSection.classList.add("hidden");
  }

  // 复合问题拆解为分问列表
  function splitSubQuestions(raw) {
    const cleaned = raw.trim().replace(/\r\n/g, "\n");
    if (!cleaned) return [];
    const parts = cleaned
      .split(/(?<=[？?；;\n])\s*/)
      .map((s) => s.trim())
      .filter((s) => s.length >= 4);
    return parts.length > 0 ? parts : [cleaned];
  }

  // 简单中英文关键词切分
  function extractTokens(text) {
    const lower = text.toLowerCase();
    const asciiTokens = lower.match(/[a-z0-9\-]+/g) || [];
    const zhChunks = lower.match(/[\u4e00-\u9fa5]{2,}/g) || [];
    const ngrams = [];
    for (const chunk of zhChunks) {
      ngrams.push(chunk);
      for (let i = 0; i <= chunk.length - 2; i++) {
        ngrams.push(chunk.slice(i, i + 2));
      }
    }
    return Array.from(new Set([...asciiTokens, ...ngrams]));
  }

  // 浏览器本地关键词加权检索
  function searchEvidence(queryText, topK = 5) {
    const tokens = extractTokens(queryText);
    const qLower = queryText.toLowerCase();

    const scored = kbData.evidence.map((item) => {
      let score = 0;
      const chapterLower = (item.chapter || "").toLowerCase();
      const sectionLower = (item.section || "").toLowerCase();
      const summaryLower = (item.summary || "").toLowerCase();
      const kwList = (item.keywords || []).map((k) => k.toLowerCase());

      for (const kw of kwList) {
        if (qLower.includes(kw)) {
          score += 6;
        }
      }

      for (const tok of tokens) {
        if (tok.length < 2) continue;
        if (sectionLower.includes(tok)) score += 3;
        if (chapterLower.includes(tok)) score += 2;
        if (summaryLower.includes(tok)) score += 1.5;
      }

      return { ...item, score };
    });

    return scored
      .filter((item) => item.score > 0)
      .sort((a, b) => b.score - a.score)
      .slice(0, topK);
  }

  function findTextbookLinks(queryText, matchedEvidence) {
    const combined = `${queryText} ${matchedEvidence.map((e) => e.section).join(" ")}`.toLowerCase();
    return (kbData.textbook_concepts || []).filter((concept) => {
      const kws = (concept.keywords || []).map((k) => k.toLowerCase());
      return kws.some((kw) => combined.includes(kw)) || combined.includes(concept.name.toLowerCase());
    });
  }

  function renderSubQuestions(subQs) {
    if (subQs.length <= 1) {
      els.subQuestionsSection.classList.add("hidden");
      return;
    }
    els.subQuestionsList.innerHTML = subQs
      .map(
        (q, i) => `
        <div class="subq-card">
          <div class="subq-tag">分问 ${i + 1}</div>
          <div class="subq-text">${escapeHtml(q)}</div>
        </div>
      `
      )
      .join("");
    els.subQuestionsSection.classList.remove("hidden");
  }

  function renderEvidence(items, claimMap = {}, headingText = "📍 检索到的讲义证据") {
    els.evidenceHeading.textContent = headingText;
    if (!items || items.length === 0) {
      els.evidenceList.innerHTML = `<div class="status-banner status-warn">未在当前公开知识库中匹配到直接相关的讲义片段，请尝试换用教材核心术语重新提问。</div>`;
      els.evidenceSection.classList.remove("hidden");
      return;
    }

    els.evidenceList.innerHTML = items
      .map((item, idx) => {
        const claims = claimMap[item.evidence_id] || [];
        const claimHtml =
          claims.length > 0
            ? `<div class="ev-claim"><strong>支持结论：</strong>${escapeHtml(claims.join("；"))}</div>`
            : "";
        return `
        <details class="evidence-card" ${idx < 2 ? "open" : ""}>
          <summary>[${escapeHtml(item.evidence_id)}] ${escapeHtml(item.chapter)} · PDF 第 ${escapeHtml(String(item.page))} 页 — ${escapeHtml(item.section)}</summary>
          <div class="ev-meta">
            <span class="ev-badge">${escapeHtml(item.chapter)}</span>
            <span>小节：${escapeHtml(item.section)}</span>
            <span>讲义页码：第 ${escapeHtml(String(item.page))} 页</span>
          </div>
          ${claimHtml}
          <div class="ev-summary">${escapeHtml(item.summary)}</div>
        </details>
      `;
      })
      .join("");
    els.evidenceSection.classList.remove("hidden");
  }

  function renderTextbookLinks(links) {
    if (!links || links.length === 0) {
      els.textbookSection.classList.add("hidden");
      return;
    }
    els.textbookList.innerHTML = links
      .map(
        (c) => `<li><strong>${escapeHtml(c.name)}</strong> · ${escapeHtml(c.section)} · 教材 PDF 第 ${escapeHtml(String(c.pdf_page))} 页</li>`
      )
      .join("");
    els.textbookSection.classList.remove("hidden");
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function formatAnswerHtml(text) {
    return escapeHtml(text)
      .replace(/\[(E\d+)\]/g, '<span class="cite-pill">$1</span>')
      .split(/\n{2,}/)
      .map((p) => `<p>${p.replace(/\n/g, "<br/>")}</p>`)
      .join("");
  }

  // 仅查看讲义证据（完全无需调用模型）
  function handleEvidenceOnly() {
    clearResults();
    const q = els.questionInput.value.trim();
    if (!q) {
      showStatus("请输入课程问题后再进行检索。", "warn");
      return;
    }
    const subQs = splitSubQuestions(q);
    renderSubQuestions(subQs);

    const matched = searchEvidence(q, 5);
    renderEvidence(matched, {}, "📍 检索到的讲义证据（纯前端本地检索）");
    renderTextbookLinks(findTextbookLinks(q, matched));
  }

  // 调用受控服务端接口生成带引用的 AI 回答
  async function handleAskAI(event) {
    event.preventDefault();
    clearResults();
    const q = els.questionInput.value.trim();
    if (!q) {
      showStatus("请输入课程问题。", "warn");
      return;
    }

    const subQs = splitSubQuestions(q);
    renderSubQuestions(subQs);

    const matched = searchEvidence(q, 5);
    const tbLinks = findTextbookLinks(q, matched);

    // 若服务端接口尚未就绪，降级提供可用证据检索并明确提示
    if (!API_ENDPOINT) {
      showStatus(
        "AI 托管问答接口尚未配置或暂不可用，已自动为您展示本地检索到的讲义证据与页码定位。",
        "warn"
      );
      renderEvidence(matched, {}, "📍 检索到的讲义证据");
      renderTextbookLinks(tbLinks);
      return;
    }

    els.btnAskAI.disabled = true;
    els.btnSearchOnly.disabled = true;
    showStatus("正在检索讲义知识点并请求课程助教生成带引用的解答…", "info");

    try {
      const resp = await fetch(API_ENDPOINT, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: q,
          sub_questions: subQs,
          evidence: matched
        })
      });

      if (resp.status === 429) {
        throw new Error("当前访问频率或模型日用量已达上限（429 限流），请稍后再试；下方已为您保留讲义证据。");
      }
      if (resp.status === 401 || resp.status === 403) {
        throw new Error("当前会话未获得课程访问授权（403），请通过 README 授权入口访问；下方仍可查阅讲义证据。");
      }
      if (!resp.ok) {
        throw new Error(`AI 服务暂时异常（HTTP ${resp.status}），已自动降级为讲义证据查阅。`);
      }

      const data = await resp.json();
      hideStatus();

      if (data.status === "insufficient_evidence") {
        showStatus("讲义证据不足：" + (data.reason || "当前知识库未覆盖该问题细节。"), "warn");
      } else if (data.status === "missing_conditions") {
        showStatus("需要补充题设条件：" + (data.reason || ""), "warn");
      } else if (data.answer) {
        els.answerPanel.innerHTML = formatAnswerHtml(data.answer);
        els.answerSection.classList.remove("hidden");
      }

      const claimMap = {};
      if (Array.isArray(data.citations)) {
        for (const c of data.citations) {
          if (!claimMap[c.evidence_id]) claimMap[c.evidence_id] = [];
          claimMap[c.evidence_id].push(c.claim);
        }
      }

      renderEvidence(matched, claimMap, "📍 讲义引用与证据");
      renderTextbookLinks(tbLinks);
    } catch (err) {
      showStatus(err.message || "AI 接口暂时不可用，仍可查阅下方讲义证据。", "error");
      renderEvidence(matched, {}, "📍 检索到的讲义证据（降级模式）");
      renderTextbookLinks(tbLinks);
    } finally {
      els.btnAskAI.disabled = false;
      els.btnSearchOnly.disabled = false;
    }
  }

  // 事件绑定
  document.querySelectorAll(".sample-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      els.questionInput.value = btn.getAttribute("data-q") || "";
      els.questionInput.focus();
    });
  });

  els.btnSearchOnly.addEventListener("click", handleEvidenceOnly);
  els.questionForm.addEventListener("submit", handleAskAI);
  els.btnClear.addEventListener("click", () => {
    els.questionInput.value = "";
    clearResults();
  });

  initKnowledgeBase().then(updateServiceBadge);
})();
