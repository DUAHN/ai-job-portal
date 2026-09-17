"""Đọc yêu cầu kỹ năng từ một tin tuyển dụng.

Module dùng lại đúng từ điển kỹ năng của phần trích xuất CV
(app/skill_dictionary.py) nên tên kỹ năng lấy từ tin tuyển dụng và tên
kỹ năng lấy từ CV luôn viết giống nhau, so khớp mới chính xác.

Module chỉ làm việc với chuỗi văn bản, không đụng tới database.
"""

import re

from app.cv_extract import find_dictionary_skills, normalize_for_match


# Giới hạn để một tin tuyển dụng viết lan man không tạo ra danh sách quá dài.
MAX_JOB_SKILLS = 40


# Gom các phần văn bản của tin tuyển dụng thành một chuỗi.
# Dùng cho việc so sánh ngữ nghĩa với toàn văn CV.
def build_job_text(
    title: str | None,
    description: str | None,
    requirements: str | None,
) -> str:
    parts = [part for part in (title, description, requirements) if part]

    return "\n".join(parts).strip()


# Danh sách kỹ năng mà tin tuyển dụng yêu cầu.
# Ưu tiên phần yêu cầu, sau đó quét thêm phần mô tả.
#
# Chỉ nhận các kỹ năng có trong từ điển. Tin tuyển dụng là văn xuôi tự do
# nên nếu nhận cả những cụm lạ thì các câu như "chăm chỉ, trung thực" sẽ
# bị coi là kỹ năng và biến thành kỹ năng còn thiếu của ứng viên.
def extract_job_skills(
    requirements: str | None,
    description: str | None = None,
) -> list[str]:
    requirements_text = (requirements or "").strip()
    description_text = (description or "").strip()

    candidates: list[str] = []

    # Phần yêu cầu thường liệt kê thẳng tên công nghệ nên nhận cả các
    # tên viết tắt ngắn như JS hay SQL.
    candidates.extend(find_dictionary_skills(requirements_text, True))

    # Phần mô tả là văn xuôi, chỉ nhận các tên đủ dài để tránh nhầm.
    candidates.extend(find_dictionary_skills(description_text, False))

    return deduplicate_skills(candidates)


# Bỏ các kỹ năng trùng nhau, giữ nguyên thứ tự xuất hiện lần đầu.
def deduplicate_skills(skills: list[str]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()

    for skill in skills:
        cleaned = re.sub(r"\s+", " ", skill).strip()
        key = normalize_for_match(cleaned)

        if not cleaned or key in seen:
            continue

        seen.add(key)
        result.append(cleaned)

    return result[:MAX_JOB_SKILLS]
