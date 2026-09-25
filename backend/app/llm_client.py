"""Gọi LLM theo chuẩn OpenAI chat completions.

Module chỉ lo việc gửi yêu cầu và đọc câu trả lời. Nội dung gửi đi do
app/match_explanation.py dựng. Mọi lỗi mạng, lỗi key hay câu trả lời sai
dạng đều được gom về LLMError để phía gọi xử lý một chỗ.
"""

import httpx

from app import config


class LLMError(Exception):
    """Gọi LLM không thành công."""


# LLM đã được cấu hình đủ để gọi hay chưa.
def is_configured() -> bool:
    return bool(
        config.LLM_ENABLED
        and config.LLM_API_KEY
        and config.LLM_BASE_URL
        and config.LLM_MODEL
    )


# Tên mô hình đang dùng, ghi vào tài liệu và kết quả đánh giá.
def model_label() -> str:
    return config.LLM_MODEL


# Gửi yêu cầu HTTP. Tách riêng để kiểm thử thay bằng hàm giả, không bao
# giờ gọi dịch vụ thật trong test.
def post_chat(
    url: str,
    headers: dict[str, str],
    payload: dict[str, object],
    timeout: float,
) -> dict[str, object]:
    response = httpx.post(url, headers=headers, json=payload, timeout=timeout)
    response.raise_for_status()

    return response.json()


# Dựng nội dung yêu cầu gửi cho LLM.
def build_payload(system_prompt: str, user_prompt: str) -> dict[str, object]:
    payload: dict[str, object] = {
        "model": config.LLM_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": config.LLM_TEMPERATURE,
        "max_tokens": config.LLM_MAX_TOKENS,
    }

    if config.LLM_REASONING_EFFORT:
        payload["reasoning_effort"] = config.LLM_REASONING_EFFORT

    return payload


# Lấy phần văn bản trả lời trong kết quả trả về.
def read_content(data: dict[str, object]) -> str:
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as error:
        raise LLMError("Câu trả lời của LLM không đúng dạng") from error

    if not isinstance(content, str) or not content.strip():
        raise LLMError("LLM trả về nội dung rỗng")

    return content.strip()


# Gửi câu lệnh cho LLM và trả về văn bản trả lời.
def generate_text(system_prompt: str, user_prompt: str) -> str:
    if not is_configured():
        raise LLMError("LLM chưa được cấu hình")

    url = f"{config.LLM_BASE_URL}/chat/completions"
    headers = {"Authorization": f"Bearer {config.LLM_API_KEY}"}
    payload = build_payload(system_prompt, user_prompt)

    try:
        data = post_chat(url, headers, payload, config.LLM_TIMEOUT_SECONDS)
    except httpx.TimeoutException as error:
        raise LLMError("LLM phản hồi quá thời gian chờ") from error
    except httpx.HTTPStatusError as error:
        raise LLMError(
            f"LLM trả về lỗi HTTP {error.response.status_code}"
        ) from error
    except (httpx.HTTPError, ValueError) as error:
        raise LLMError("Không kết nối được tới LLM") from error

    return read_content(data)
