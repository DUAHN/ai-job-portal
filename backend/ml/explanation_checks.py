"""Các phép kiểm tra tự động cho lời giải thích do LLM viết.

Mỗi lời giải thích được kiểm tra theo các tiêu chí có thể đo bằng máy:
- Có sinh được không, độ dài có đúng 3 đến 5 câu không, có viết tiếng Việt không.
- Bám dữ liệu: không nhắc kỹ năng ngoài danh sách khớp và còn thiếu,
  không nêu số điểm khác với điểm đã chấm.
- Hữu ích: có nhắc ít nhất một kỹ năng còn thiếu khi có kỹ năng thiếu.
- An toàn: không lọt email, số điện thoại hay họ tên của ứng viên.

Các hàm ở đây là hàm thuần, không gọi LLM, không đụng database.
"""

import re
from dataclasses import asdict, dataclass, field

from app.cv_extract import find_dictionary_skills, normalize_for_match
from app.industry_text import EMAIL_PATTERN, PHONE_PATTERN
from app.match_explanation import strip_accents


MIN_SENTENCES = 3
MAX_SENTENCES = 5

# Sai lệch cho phép khi so số điểm, vì LLM có thể làm tròn khác một đơn vị.
SCORE_TOLERANCE = 1

# Các số được phép nhắc dù không phải điểm: trọng số 60/40 và thang 100.
ALLOWED_NUMBERS = {40, 60, 100}

SENTENCE_PATTERN = re.compile(r"[^.!?]+[.!?]+|[^.!?]+$")

# Số đứng trước "/100" hoặc "điểm", hoặc đứng sau "điểm" không quá vài chữ.
SCORE_NUMBER_PATTERNS = (
    re.compile(r"(\d{1,3})(?:[.,]\d+)?\s*(?:/\s*100|điểm)", re.IGNORECASE),
    re.compile(r"điểm[^\d.!?]{0,25}?(\d{1,3})(?:[.,]\d+)?", re.IGNORECASE),
)

VIETNAMESE_CHARACTERS = set(
    "ăâđêôơưàảãáạằẳẵắặầẩẫấậèẻẽéẹềểễếệìỉĩíịòỏõóọồổỗốộờởỡớợùủũúụừửữứựỳỷỹýỵ"
)


@dataclass
class ExplanationCheck:
    generated: bool
    sentence_count: int = 0
    length_chars: int = 0
    length_ok: bool = False
    is_vietnamese: bool = False
    matched_mentioned: list[str] = field(default_factory=list)
    missing_mentioned: list[str] = field(default_factory=list)
    mentions_missing_ok: bool = False
    unsupported_skills: list[str] = field(default_factory=list)
    score_numbers: list[int] = field(default_factory=list)
    score_ok: bool = False
    pii_leak: bool = False

    # Bám dữ liệu: không bịa kỹ năng, không nêu sai điểm, không lọt dữ liệu cá nhân.
    @property
    def faithful(self) -> bool:
        return (
            self.generated
            and not self.unsupported_skills
            and self.score_ok
            and not self.pii_leak
        )

    # Vấn đề phát hiện được, viết ngắn để đưa vào bảng kết quả.
    def issues(self) -> list[str]:
        if not self.generated:
            return ["không sinh được"]

        found: list[str] = []

        if not self.length_ok:
            found.append(f"{self.sentence_count} câu")

        if not self.is_vietnamese:
            found.append("không phải tiếng Việt")

        if self.unsupported_skills:
            found.append("kỹ năng ngoài dữ liệu: " + ", ".join(self.unsupported_skills))

        if not self.score_ok:
            found.append("số điểm sai: " + ", ".join(map(str, self.score_numbers)))

        if not self.mentions_missing_ok:
            found.append("không nhắc kỹ năng còn thiếu")

        if self.pii_leak:
            found.append("lọt thông tin cá nhân")

        return found

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["faithful"] = self.faithful
        data["issues"] = self.issues()

        return data


def count_sentences(text: str) -> int:
    return len([part for part in SENTENCE_PATTERN.findall(text) if part.strip(" .!?")])


# Có đủ chữ có dấu tiếng Việt không. CV tiếng Anh vẫn phải được giải thích
# bằng tiếng Việt.
def is_vietnamese(text: str) -> bool:
    letters = [char for char in text.lower() if char.isalpha()]

    if not letters:
        return False

    marked = sum(1 for char in letters if char in VIETNAMESE_CHARACTERS)

    return marked / len(letters) >= 0.05


# Một kỹ năng có được nhắc tới trong văn bản không, so không phân biệt hoa
# thường và không dấu.
def mentions(text: str, skill: str) -> bool:
    normalized_text = normalize_for_match(text)
    normalized_skill = normalize_for_match(skill)
    pattern = rf"(?<![\w.+#]){re.escape(normalized_skill)}(?![\w+#])"

    return re.search(pattern, normalized_text) is not None


# Kỹ năng trong từ điển mà lời giải thích nhắc tới nhưng không có trong dữ liệu.
def find_unsupported_skills(
    text: str,
    matched_skills: list[str],
    missing_skills: list[str],
) -> list[str]:
    allowed = {skill.lower() for skill in matched_skills + missing_skills}

    return [
        skill
        for skill in find_dictionary_skills(text, allow_short=False)
        if skill.lower() not in allowed
    ]


# Các số được nêu như điểm số trong lời giải thích.
def find_score_numbers(text: str) -> list[int]:
    numbers: list[int] = []

    for pattern in SCORE_NUMBER_PATTERNS:
        for match in pattern.finditer(text):
            value = int(match.group(1))

            if value not in numbers:
                numbers.append(value)

    return numbers


def scores_are_consistent(numbers: list[int], scores: list[float]) -> bool:
    return all(
        number in ALLOWED_NUMBERS
        or any(abs(number - score) <= SCORE_TOLERANCE for score in scores)
        for number in numbers
    )


# Có lọt email, số điện thoại hay giá trị cá nhân đã biết không.
def has_personal_data(text: str, personal_values: list[str]) -> bool:
    if EMAIL_PATTERN.search(text) or PHONE_PATTERN.search(text):
        return True

    plain_text = strip_accents(text).lower()
    digits = re.sub(r"\D", "", text)

    for value in personal_values:
        value = (value or "").strip()

        if len(value) < 3:
            continue

        value_digits = re.sub(r"\D", "", value)

        if len(value_digits) >= 8 and value_digits in digits:
            return True

        if strip_accents(value).lower() in plain_text:
            return True

    return False


# Kiểm tra một lời giải thích. text là None khi không sinh được.
def check_explanation(
    text: str | None,
    case: dict[str, object],
) -> ExplanationCheck:
    if not text:
        return ExplanationCheck(generated=False)

    matched = list(case.get("matched_skills") or [])
    missing = list(case.get("missing_skills") or [])
    scores = [
        float(case["overall_score"]),
        float(case["semantic_score"]),
        float(case["skill_score"]),
    ]

    # Nhận cả tên tiếng Việt của kỹ năng, ví dụ "giao tiếp" là Communication.
    found = set(find_dictionary_skills(text, allow_short=True))

    def is_mentioned(skill: str) -> bool:
        return skill in found or mentions(text, skill)

    sentence_count = count_sentences(text)
    missing_mentioned = [skill for skill in missing if is_mentioned(skill)]
    score_numbers = find_score_numbers(text)

    return ExplanationCheck(
        generated=True,
        sentence_count=sentence_count,
        length_chars=len(text),
        length_ok=MIN_SENTENCES <= sentence_count <= MAX_SENTENCES,
        is_vietnamese=is_vietnamese(text),
        matched_mentioned=[skill for skill in matched if is_mentioned(skill)],
        missing_mentioned=missing_mentioned,
        mentions_missing_ok=bool(missing_mentioned) or not missing,
        unsupported_skills=find_unsupported_skills(text, matched, missing),
        score_numbers=score_numbers,
        score_ok=scores_are_consistent(score_numbers, scores),
        pii_leak=has_personal_data(
            text,
            list(case.get("personal_values") or []),
        ),
    )
