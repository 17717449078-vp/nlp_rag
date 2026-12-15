// 受控服务端代理示例（Cloudflare Worker / Vercel Serverless）
// 环境变量 / Secrets 配置项：
// - DEEPSEEK_API_KEY（必填，严禁写入代码或日志）
// - ALLOWED_ORIGIN（例如 "https://your-org.github.io" 或 Cloudflare Pages 域名）
// - DAILY_MAX_REQUESTS（例如 "300"）

const RATE_WINDOW_MS = 60 * 1000;
const MAX_REQ_PER_MIN = 10;
const ipBuckets = new Map();

let dailyCount = 0;
let dailyDate = new Date().toISOString().slice(0, 10);

export default {
  async fetch(request, env) {
    const allowedOrigin = env.ALLOWED_ORIGIN || "*";
    const corsHeaders = {
      "Access-Control-Allow-Origin": allowedOrigin,
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type"
    };

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders });
    }
    if (request.method !== "POST") {
      return new Response(JSON.stringify({ error: "Method Not Allowed" }), {
        status: 405,
        headers: { ...corsHeaders, "Content-Type": "application/json" }
      });
    }

    // 1. 来源校验
    const origin = request.headers.get("Origin") || "";
    if (allowedOrigin !== "*" && origin !== allowedOrigin) {
      return new Response(JSON.stringify({ error: "Forbidden Origin" }), {
        status: 403,
        headers: { ...corsHeaders, "Content-Type": "application/json" }
      });
    }

    // 2. 每日总配额保护
    const today = new Date().toISOString().slice(0, 10);
    if (today !== dailyDate) {
      dailyDate = today;
      dailyCount = 0;
    }
    const dailyCap = Number(env.DAILY_MAX_REQUESTS || 300);
    if (dailyCount >= dailyCap) {
      return new Response(JSON.stringify({ error: "Daily quota exceeded" }), {
        status: 429,
        headers: { ...corsHeaders, "Content-Type": "application/json" }
      });
    }

    // 3. 单 IP 速率限制
    const clientIp = request.headers.get("CF-Connecting-IP") || "unknown";
    const now = Date.now();
    const record = ipBuckets.get(clientIp) || { count: 0, start: now };
    if (now - record.start > RATE_WINDOW_MS) {
      record.count = 0;
      record.start = now;
    }
    record.count += 1;
    ipBuckets.set(clientIp, record);
    if (record.count > MAX_REQ_PER_MIN) {
      return new Response(JSON.stringify({ error: "Too many requests" }), {
        status: 429,
        headers: { ...corsHeaders, "Content-Type": "application/json" }
      });
    }

    if (!env.DEEPSEEK_API_KEY) {
      return new Response(JSON.stringify({ error: "Server API key not configured" }), {
        status: 503,
        headers: { ...corsHeaders, "Content-Type": "application/json" }
      });
    }

    try {
      const body = await request.json();
      const question = String(body.question || "").slice(0, 800);
      const evidence = Array.isArray(body.evidence) ? body.evidence.slice(0, 5) : [];

      if (!question.trim()) {
        return new Response(JSON.stringify({ error: "Empty question" }), {
          status: 400,
          headers: { ...corsHeaders, "Content-Type": "application/json" }
        });
      }

      if (evidence.length === 0) {
        return new Response(
          JSON.stringify({
            status: "insufficient_evidence",
            reason: "当前公开讲义知识库未检索到与该问题直接相关的依据。"
          }),
          { status: 200, headers: { ...corsHeaders, "Content-Type": "application/json" } }
        );
      }

      dailyCount += 1;

      const contextLines = evidence
        .map((e) => `[${e.evidence_id}] (${e.chapter} 第${e.page}页 - ${e.section}): ${e.summary}`)
        .join("\n");

      const systemPrompt = [
        "你是《光电材料》课程智能助教。请严格依据提供的讲义知识点摘要回答学生问题。",
        "若包含多个分问，请分条清晰作答，并在句末使用 [E041] 等编号标注引用的证据。",
        "严禁编造讲义未提及的结论。输出 JSON 格式：{\"status\":\"answered\",\"answer\":\"...\",\"citations\":[{\"evidence_id\":\"E041\",\"claim\":\"...\"}]}"
      ].join("\n");

      const dsResp = await fetch("https://api.deepseek.com/chat/completions", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${env.DEEPSEEK_API_KEY}`
        },
        body: JSON.stringify({
          model: "deepseek-chat",
          temperature: 0.2,
          max_tokens: 1000,
          response_format: { type: "json_object" },
          messages: [
            { role: "system", content: systemPrompt },
            { role: "user", content: `讲义证据：\n${contextLines}\n\n学生问题：\n${question}` }
          ]
        })
      });

      if (!dsResp.ok) {
        throw new Error(`Upstream error: ${dsResp.status}`);
      }

      const dsData = await dsResp.json();
      const content = dsData.choices?.[0]?.message?.content || "{}";
      return new Response(content, {
        status: 200,
        headers: { ...corsHeaders, "Content-Type": "application/json" }
      });
    } catch (_) {
      // 注意：日志与响应中严禁打印请求头或密钥
      return new Response(JSON.stringify({ error: "Upstream generation failed" }), {
        status: 502,
        headers: { ...corsHeaders, "Content-Type": "application/json" }
      });
    }
  }
};
