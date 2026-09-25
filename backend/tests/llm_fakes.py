"""LLM giả dùng trong kiểm thử, không gọi dịch vụ thật."""

from app import config, llm_client


FAKE_EXPLANATION = (
    "CV của bạn khớp tốt với tin này nhờ Python và FastAPI. "
    "Bạn còn thiếu Docker. "
    "Hãy bổ sung một dự án dùng Docker vào CV để tăng mức phù hợp."
)


class FakeLLM:
    """Ghi lại các yêu cầu đã gửi và trả về câu trả lời định sẵn."""

    def __init__(self, reply: str = FAKE_EXPLANATION):
        self.reply = reply
        self.calls: list[dict[str, object]] = []
        self.error: Exception | None = None

    def __call__(self, url, headers, payload, timeout):
        self.calls.append(
            {
                "url": url,
                "headers": headers,
                "payload": payload,
                "timeout": timeout,
            }
        )

        if self.error:
            raise self.error

        return {"choices": [{"message": {"content": self.reply}}]}

    # Toàn bộ nội dung đã gửi cho LLM trong lần gọi cuối.
    def last_prompt_text(self) -> str:
        messages = self.calls[-1]["payload"]["messages"]

        return "\n".join(message["content"] for message in messages)


# Bật cấu hình LLM và thay lời gọi mạng bằng LLM giả.
def install_fake_llm(monkeypatch, reply: str = FAKE_EXPLANATION) -> FakeLLM:
    fake = FakeLLM(reply)

    monkeypatch.setattr(config, "LLM_ENABLED", True)
    monkeypatch.setattr(config, "LLM_API_KEY", "test-key")
    monkeypatch.setattr(config, "LLM_BASE_URL", "https://llm.example.com/v1")
    monkeypatch.setattr(config, "LLM_MODEL", "fake-model")
    monkeypatch.setattr(config, "LLM_REASONING_EFFORT", "")
    monkeypatch.setattr(llm_client, "post_chat", fake)

    return fake
