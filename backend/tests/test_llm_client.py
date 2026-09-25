"""Kiểm thử phần gọi LLM bằng LLM giả, không gọi dịch vụ thật."""

import httpx
import pytest

from app import config, llm_client
from tests.llm_fakes import install_fake_llm


def test_mac_dinh_trong_kiem_thu_llm_chua_duoc_cau_hinh():
    assert llm_client.is_configured() is False


def test_thieu_key_thi_chua_cau_hinh(monkeypatch):
    monkeypatch.setattr(config, "LLM_ENABLED", True)
    monkeypatch.setattr(config, "LLM_API_KEY", "")

    assert llm_client.is_configured() is False


def test_chua_cau_hinh_thi_bao_loi_khong_goi_mang():
    with pytest.raises(llm_client.LLMError):
        llm_client.generate_text("he thong", "noi dung")


def test_gui_dung_dia_chi_key_va_mo_hinh(monkeypatch):
    fake = install_fake_llm(monkeypatch, reply="  Loi giai thich.  ")

    text = llm_client.generate_text("he thong", "noi dung")

    assert text == "Loi giai thich."
    call = fake.calls[0]
    assert call["url"] == "https://llm.example.com/v1/chat/completions"
    assert call["headers"]["Authorization"] == "Bearer test-key"
    assert call["payload"]["model"] == "fake-model"
    assert call["payload"]["messages"][0] == {
        "role": "system",
        "content": "he thong",
    }
    assert "reasoning_effort" not in call["payload"]


def test_gui_muc_suy_luan_khi_duoc_cau_hinh(monkeypatch):
    fake = install_fake_llm(monkeypatch)
    monkeypatch.setattr(config, "LLM_REASONING_EFFORT", "low")

    llm_client.generate_text("he thong", "noi dung")

    assert fake.calls[0]["payload"]["reasoning_effort"] == "low"


@pytest.mark.parametrize(
    "data",
    [
        {},
        {"choices": []},
        {"choices": [{"message": {}}]},
        {"choices": [{"message": {"content": "   "}}]},
    ],
)
def test_cau_tra_loi_sai_dang_thi_bao_loi(data):
    with pytest.raises(llm_client.LLMError):
        llm_client.read_content(data)


def make_http_error(status_code: int) -> httpx.HTTPStatusError:
    request = httpx.Request("POST", "https://llm.example.com")
    response = httpx.Response(status_code, request=request)

    return httpx.HTTPStatusError("loi", request=request, response=response)


@pytest.mark.parametrize(
    "error",
    [
        httpx.ReadTimeout("het gio"),
        httpx.ConnectError("mat ket noi"),
        make_http_error(429),
        make_http_error(401),
    ],
)
def test_loi_mang_hoac_loi_http_deu_thanh_llm_error(monkeypatch, error):
    fake = install_fake_llm(monkeypatch)
    fake.error = error

    with pytest.raises(llm_client.LLMError):
        llm_client.generate_text("he thong", "noi dung")
