import json
import os

from openai import OpenAI

MODEL = "deepseek-flash"
BASE_URL = "https://api.deepseek.com"
MAX_TOKENS = 1600


class ModelError(RuntimeError):
    pass


def create_client(api_key=None):
    key = (api_key or os.environ.get("DEEPSEEK_API_KEY", "")).strip()
    if not key:
        raise ModelError("请在页面输入 DeepSeek API Key，或设置 DEEPSEEK_API_KEY。")
    return OpenAI(
        api_key=key, base_url=BASE_URL, timeout=45, max_retries=2,
    )


class DeepSeek:
    def __init__(self, api_key=None):
        self.client = create_client(api_key)

    def generate(self, system_prompt, payload, max_tokens=MAX_TOKENS):
        from openai import APIConnectionError, APIStatusError

        try:
            response = self.client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                ],
                response_format={"type": "json_object"},
                extra_body={"thinking": {"type": "disabled"}},
                stream=False,
                max_tokens=max_tokens,
            )
        except APIConnectionError as exc:
            raise ModelError("连接 DeepSeek 失败或超时，请检查网络后重试。") from exc
        except APIStatusError as exc:
            messages = {
                400: "DeepSeek 拒绝了请求参数。",
                401: "DeepSeek API Key 无效。",
                402: "DeepSeek 账户余额不足。",
                403: "DeepSeek 拒绝了此账号或网络的访问。",
                429: "DeepSeek 请求过于频繁，请稍后重试。",
            }
            raise ModelError(messages.get(exc.status_code, f"DeepSeek 服务返回 HTTP {exc.status_code}。")) from exc
        if not response.choices:
            return "", None, response.model, None
        choice = response.choices[0]
        usage = response.usage.model_dump() if response.usage is not None else None
        return choice.message.content or "", choice.finish_reason, response.model, usage
