"""Trích xuất thông tin có cấu trúc từ văn bản CV.

Module chỉ làm việc với chuỗi văn bản đã được cv_text.py đọc ra từ PDF,
không đụng tới database và không bao giờ báo lỗi ra ngoài: văn bản rỗng
hay không theo khuôn mẫu nào cũng trả về kết quả rỗng hợp lệ.

Phương pháp hiện tại là rule-based kết hợp từ điển kỹ năng. Tên phương
pháp được lưu vào cột model_name của bảng cv_extractions để sau này so
sánh với kết quả của mô hình học máy hoặc LLM.
"""

import re
import unicodedata

from app.skill_dictionary import (
    MAX_SHORT_ALIAS_LENGTH,
    SHORT_SKILLS,
    SKILL_ALIASES,
)


# Tên phương pháp trích xuất, lưu kèm mỗi kết quả.
EXTRACTION_MODEL_NAME = "rule-based-v1"

# Giới hạn để một CV bất thường không tạo ra bản ghi quá lớn.
MAX_SKILLS = 60
MAX_ENTRIES = 30
MAX_DETAILS_LENGTH = 1000
MAX_SUMMARY_LENGTH = 600
MAX_SKILL_LENGTH = 40

# Các nhóm mục thường gặp trong CV.
SECTION_SUMMARY = "summary"
SECTION_SKILLS = "skills"
SECTION_EDUCATION = "education"
SECTION_EXPERIENCE = "experience"
SECTION_OTHER = "other"
SECTION_PREAMBLE = "preamble"

# Tiêu đề mục, viết không dấu và viết thường để so khớp cả tiếng Việt
# lẫn tiếng Anh, có dấu hay không dấu đều nhận được.
SECTION_TITLES: dict[str, tuple[str, ...]] = {
    SECTION_SUMMARY: (
        "tom tat",
        "tom tat ban than",
        "gioi thieu",
        "gioi thieu ban than",
        "gioi thieu chung",
        "muc tieu",
        "muc tieu nghe nghiep",
        "summary",
        "professional summary",
        "career summary",
        "career objective",
        "objective",
        "profile",
        "about me",
        "about",
    ),
    SECTION_SKILLS: (
        "ky nang",
        "cac ky nang",
        "ky nang chuyen mon",
        "ky nang ca nhan",
        "ky nang mem",
        "chuyen mon",
        "skills",
        "skill",
        "technical skills",
        "core skills",
        "soft skills",
        "expertise",
        "technologies",
    ),
    SECTION_EDUCATION: (
        "hoc van",
        "qua trinh hoc tap",
        "trinh do hoc van",
        "hoc van va bang cap",
        "dao tao",
        "education",
        "educations",
        "education background",
        "academic background",
        "qualifications",
    ),
    SECTION_EXPERIENCE: (
        "kinh nghiem",
        "kinh nghiem lam viec",
        "kinh nghiem viec lam",
        "qua trinh lam viec",
        "kinh nghiem thuc tap",
        "experience",
        "work experience",
        "working experience",
        "professional experience",
        "employment history",
        "work history",
    ),
    SECTION_OTHER: (
        "thong tin ca nhan",
        "thong tin lien he",
        "lien he",
        "du an",
        "cac du an",
        "du an tieu bieu",
        "chung chi",
        "chung chi va giai thuong",
        "giai thuong",
        "hoat dong",
        "hoat dong ngoai khoa",
        "so thich",
        "nguoi tham chieu",
        "ngoai ngu",
        "contact",
        "personal information",
        "projects",
        "project",
        "certificates",
        "certifications",
        "awards",
        "activities",
        "interests",
        "hobbies",
        "references",
        "languages",
    ),
}

# Ký tự đầu dòng thường thấy trong CV.
BULLET_CHARACTERS = "-–—*+•·▪◦o>"

# Khoảng thời gian, ví dụ 2021 - 2025, 09/2023 – hiện tại.
MONTH_YEAR = r"(?:(?:0?[1-9]|1[0-2])[/\-.])?(?:19|20)\d{2}"
UNTIL_NOW = r"present|now|current|hien tai|hien nay|nay|den nay"
DATE_RANGE_PATTERN = re.compile(
    rf"{MONTH_YEAR}\s*(?:-|–|—|to|den)\s*(?:{MONTH_YEAR}|{UNTIL_NOW})",
    re.IGNORECASE,
)
SINGLE_YEAR_PATTERN = re.compile(r"(?:19|20)\d{2}")

# Tách một dòng tiêu đề thành các phần: "Công ty A | Lập trình viên".
HEADER_SPLIT_PATTERN = re.compile(r"\s*[|•·/]\s*|\s+[-–—]\s+|\s*,\s*|\s+at\s+")

# Dùng để loại các dòng thông tin liên hệ khi phải tự đoán phần tóm tắt.
EMAIL_PATTERN = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+")
PHONE_PATTERN = re.compile(r"(?:\+?\d[\d\s.\-()]{7,})")
LINK_PATTERN = re.compile(r"(?:https?://|www\.|github\.com|linkedin\.com)")

# Từ khóa nhận biết một mục học vấn.
EDUCATION_ORG_KEYWORDS = (
    "dai hoc",
    "truong dai hoc",
    "cao dang",
    "hoc vien",
    "trung cap",
    "thpt",
    "trung hoc pho thong",
    "university",
    "college",
    "institute",
    "academy",
    "school",
)
DEGREE_KEYWORDS = (
    "cu nhan",
    "ky su",
    "thac si",
    "tien si",
    "chuyen nganh",
    "nganh",
    "he chinh quy",
    "bachelor",
    "master",
    "phd",
    "doctor",
    "major",
    "degree",
    "diploma",
    "gpa",
)

# Từ khóa nhận biết tên công ty và tên vị trí công việc.
COMPANY_KEYWORDS = (
    "cong ty",
    "cty",
    "tnhh",
    "co phan",
    "tap doan",
    "ngan hang",
    "trung tam",
    "company",
    "corporation",
    "corp",
    "inc",
    "ltd",
    "jsc",
    "group",
    "solutions",
    "technology",
    "technologies",
    "software",
    "agency",
    "studio",
)
POSITION_KEYWORDS = (
    "thuc tap",
    "nhan vien",
    "chuyen vien",
    "ky su",
    "lap trinh vien",
    "truong nhom",
    "quan ly",
    "cong tac vien",
    "intern",
    "internship",
    "fresher",
    "junior",
    "senior",
    "developer",
    "engineer",
    "analyst",
    "manager",
    "designer",
    "tester",
    "consultant",
    "specialist",
    "assistant",
    "officer",
    "lead",
    "staff",
)


# Bỏ dấu tiếng Việt và đưa về chữ thường để so khớp từ khóa.
def normalize_for_match(text: str) -> str:
    lowered = text.lower().replace("đ", "d")
    decomposed = unicodedata.normalize("NFD", lowered)
    without_marks = "".join(
        character
        for character in decomposed
        if not unicodedata.combining(character)
    )

    return re.sub(r"\s+", " ", without_marks).strip()


# Bỏ ký tự đầu dòng và khoảng trắng thừa của một dòng.
def strip_bullet(line: str) -> str:
    return line.strip().lstrip(BULLET_CHARACTERS).strip()


# Dạng rút gọn của một dòng dùng để kiểm tra xem có phải tiêu đề mục không.
def header_key(line: str) -> str:
    cleaned = strip_bullet(line).strip(" :.-–—*")

    return normalize_for_match(cleaned)


# Trả về tên nhóm mục nếu dòng này là tiêu đề, ngược lại trả về None.
def match_section(line: str) -> str | None:
    stripped = line.strip()

    # Tiêu đề mục luôn ngắn và không kết thúc bằng dấu câu của một câu văn.
    if not stripped or len(stripped) > 60:
        return None

    key = header_key(line)

    if not key:
        return None

    for section, titles in SECTION_TITLES.items():
        if key in titles:
            return section

    return None


# Chia văn bản CV thành các mục theo tiêu đề tìm được.
# Phần nằm trước tiêu đề đầu tiên được giữ riêng trong SECTION_PREAMBLE.
def split_sections(text: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {}
    current = SECTION_PREAMBLE

    for line in text.splitlines():
        section = match_section(line)

        if section is not None:
            current = section
            sections.setdefault(current, [])
            continue

        sections.setdefault(current, []).append(line)

    return {
        name: "\n".join(lines).strip()
        for name, lines in sections.items()
    }


# Cắt một đoạn văn bản thành các khối, mỗi khối là một mục ứng viên liệt kê.
def split_blocks(text: str) -> list[list[str]]:
    blocks: list[list[str]] = []
    current: list[str] = []

    for line in text.splitlines():
        if line.strip():
            current.append(line)
            continue

        if current:
            blocks.append(current)
            current = []

    if current:
        blocks.append(current)

    # CV xuất từ PDF nhiều khi không có dòng trống, khi đó mỗi dòng có
    # khoảng thời gian được xem là bắt đầu một mục mới.
    result: list[list[str]] = []

    for block in blocks:
        result.extend(split_block_by_time(block))

    return result


# Tách một khối dài thành nhiều mục dựa vào các dòng có khoảng thời gian.
def split_block_by_time(block: list[str]) -> list[list[str]]:
    time_line_indexes = [
        index
        for index, line in enumerate(block)
        if find_time_period(line)
    ]

    if len(time_line_indexes) < 2:
        return [block]

    parts: list[list[str]] = []
    start = 0

    for index in time_line_indexes:
        if index > start:
            parts.append(block[start:index])
            start = index

    parts.append(block[start:])

    return [part for part in parts if part]


# Tìm khoảng thời gian trong một dòng, ví dụ "09/2023 - hiện tại".
def find_time_period(line: str) -> str:
    normalized = normalize_for_match(line)
    match = DATE_RANGE_PATTERN.search(normalized)

    if match:
        return match.group(0).strip()

    return ""


# Kiểm tra một đoạn văn bản có chứa từ khóa nào trong danh sách không.
def contains_keyword(text: str, keywords: tuple[str, ...]) -> bool:
    normalized = normalize_for_match(text)

    return any(keyword in normalized for keyword in keywords)


# Dòng chỉ ghi mỗi khoảng thời gian thì không đưa vào phần mô tả nữa,
# vì thời gian đã được tách ra thành trường riêng.
def is_time_only_line(line: str) -> bool:
    normalized = normalize_for_match(line)
    without_time = DATE_RANGE_PATTERN.sub(" ", normalized)
    without_time = SINGLE_YEAR_PATTERN.sub(" ", without_time)

    return not re.search(r"[a-z0-9]", without_time)


# Bỏ các dòng chỉ chứa thời gian khỏi danh sách dòng mô tả.
def drop_time_only_lines(lines: list[str]) -> list[str]:
    return [line for line in lines if not is_time_only_line(line)]


# Ghép các dòng mô tả còn lại của một mục thành một chuỗi ngắn gọn.
def join_details(lines: list[str]) -> str:
    details = " ".join(strip_bullet(line) for line in lines if line.strip())

    return re.sub(r"\s+", " ", details).strip()[:MAX_DETAILS_LENGTH]


# Tách dòng tiêu đề của một mục thành các thành phần nhỏ.
def split_header_parts(line: str, time_period: str) -> list[str]:
    cleaned = line

    # Bỏ phần thời gian khỏi tiêu đề để chỉ còn tên đơn vị và vị trí.
    if time_period:
        pattern = re.compile(re.escape(time_period), re.IGNORECASE)
        cleaned = pattern.sub(" ", cleaned)
        cleaned = re.sub(
            r"\(\s*\)|\[\s*\]",
            " ",
            cleaned,
        )

    parts = [
        part.strip(" :.,;|-–—()[]")
        for part in HEADER_SPLIT_PATTERN.split(cleaned)
    ]

    return [part for part in parts if part]


# Chọn phần đầu tiên chứa từ khóa mong muốn.
def pick_part(parts: list[str], keywords: tuple[str, ...]) -> str:
    for part in parts:
        if contains_keyword(part, keywords):
            return part

    return ""


# Dựng một mục học vấn từ khối văn bản.
def build_education_entry(block: list[str]) -> dict[str, str]:
    lines = [strip_bullet(line) for line in block if line.strip()]

    if not lines:
        return {}

    time_period = ""

    for line in lines:
        time_period = find_time_period(line)

        if time_period:
            break

    # Học vấn nhiều khi chỉ ghi một năm tốt nghiệp.
    if not time_period:
        years = SINGLE_YEAR_PATTERN.findall(" ".join(lines))

        if years:
            time_period = years[0]

    parts = split_header_parts(lines[0], time_period)
    institution = pick_part(parts, EDUCATION_ORG_KEYWORDS)
    degree = pick_part(parts, DEGREE_KEYWORDS)

    remaining = [part for part in parts if part not in (institution, degree)]

    if not institution and remaining:
        institution = remaining.pop(0)

    if not degree and remaining:
        degree = remaining.pop(0)

    # Các dòng còn lại cùng phần thừa của dòng đầu là mô tả thêm.
    details = join_details(remaining + drop_time_only_lines(lines[1:]))

    if not any((institution, degree, details)):
        return {}

    return {
        "institution": institution,
        "degree": degree,
        "time_period": time_period,
        "details": details,
    }


# Dựng một mục kinh nghiệm từ khối văn bản.
def build_experience_entry(block: list[str]) -> dict[str, str]:
    lines = [strip_bullet(line) for line in block if line.strip()]

    if not lines:
        return {}

    time_period = ""

    for line in lines:
        time_period = find_time_period(line)

        if time_period:
            break

    parts = split_header_parts(lines[0], time_period)
    company = pick_part(parts, COMPANY_KEYWORDS)
    position = pick_part(parts, POSITION_KEYWORDS)

    remaining = [part for part in parts if part not in (company, position)]

    if not position and remaining:
        position = remaining.pop(0)

    if not company and remaining:
        company = remaining.pop(0)

    details = join_details(remaining + drop_time_only_lines(lines[1:]))

    if not any((position, company, details)):
        return {}

    return {
        "position": position,
        "company": company,
        "time_period": time_period,
        "details": details,
    }


# Dựng danh sách mục từ một đoạn văn bản của mục học vấn hoặc kinh nghiệm.
def build_entries(text: str, kind: str) -> list[dict[str, str]]:
    if not text.strip():
        return []

    builder = (
        build_education_entry
        if kind == SECTION_EDUCATION
        else build_experience_entry
    )

    entries = []

    for block in split_blocks(text):
        entry = builder(block)

        if entry:
            entries.append(entry)

    return entries[:MAX_ENTRIES]


# Tạo biểu thức tìm một cách viết của kỹ năng, không dính vào từ khác.
def build_alias_pattern(alias: str) -> re.Pattern[str]:
    return re.compile(
        rf"(?<![a-z0-9+#.]){re.escape(alias)}(?![a-z0-9+#])(?!\.[a-z0-9])",
        re.IGNORECASE,
    )


ALIAS_PATTERNS: list[tuple[str, str, re.Pattern[str]]] = [
    (skill, alias, build_alias_pattern(alias))
    for skill, aliases in SKILL_ALIASES.items()
    for alias in aliases
]


# Tìm các kỹ năng có trong từ điển, sắp theo thứ tự xuất hiện.
def find_dictionary_skills(text: str, allow_short: bool) -> list[str]:
    if not text.strip():
        return []

    normalized = normalize_for_match(text)
    positions: dict[str, int] = {}

    for skill, alias, pattern in ALIAS_PATTERNS:
        is_short = (
            skill in SHORT_SKILLS
            or len(alias) <= MAX_SHORT_ALIAS_LENGTH
        )

        if is_short and not allow_short:
            continue

        match = pattern.search(normalized)

        if not match:
            continue

        if skill not in positions or match.start() < positions[skill]:
            positions[skill] = match.start()

    return sorted(positions, key=lambda skill: positions[skill])


# Tách các kỹ năng ứng viên tự liệt kê trong mục kỹ năng.
def find_listed_skills(text: str) -> list[str]:
    listed: list[str] = []

    for line in text.splitlines():
        cleaned = strip_bullet(line)

        if not cleaned:
            continue

        # Dòng dạng "Ngôn ngữ lập trình: Python, Java" chỉ lấy phần sau dấu hai chấm.
        if ":" in cleaned:
            cleaned = cleaned.split(":", 1)[1]

        for token in re.split(r"[,;|/•·]|\s{2,}", cleaned):
            candidate = token.strip(" .;:-–—()[]")

            if not is_skill_token(candidate):
                continue

            listed.append(candidate)

    return listed


# Một cụm chỉ được coi là kỹ năng khi đủ ngắn và không phải là câu văn.
def is_skill_token(token: str) -> bool:
    if len(token) < 2 or len(token) > MAX_SKILL_LENGTH:
        return False

    if len(token.split()) > 4:
        return False

    if not re.search(r"[A-Za-zÀ-ỹ]", token):
        return False

    if find_time_period(token) or EMAIL_PATTERN.search(token):
        return False

    return True


# Đưa một cụm kỹ năng về tên chuẩn nếu có trong từ điển.
def canonical_skill(token: str) -> str:
    normalized = normalize_for_match(token)

    for skill, alias, _pattern in ALIAS_PATTERNS:
        if normalized == alias:
            return skill

    return token.strip()


# Danh sách kỹ năng cuối cùng: ưu tiên mục kỹ năng, sau đó quét toàn CV.
def extract_skills(skills_text: str, full_text: str) -> list[str]:
    candidates: list[str] = []
    candidates.extend(find_dictionary_skills(skills_text, allow_short=True))
    candidates.extend(
        canonical_skill(token) for token in find_listed_skills(skills_text)
    )
    candidates.extend(find_dictionary_skills(full_text, allow_short=False))

    skills: list[str] = []
    seen: set[str] = set()

    for candidate in candidates:
        cleaned = re.sub(r"\s+", " ", candidate).strip()
        key = normalize_for_match(cleaned)

        if not cleaned or key in seen:
            continue

        seen.add(key)
        skills.append(cleaned)

    return skills[:MAX_SKILLS]


# Một dòng chỉ chứa thông tin liên hệ thì không dùng làm tóm tắt.
def is_contact_line(line: str) -> bool:
    if EMAIL_PATTERN.search(line) or LINK_PATTERN.search(line.lower()):
        return True

    digits = sum(character.isdigit() for character in line)

    return digits >= 8 and bool(PHONE_PATTERN.search(line))


# Lấy phần tóm tắt: ưu tiên mục tóm tắt, nếu không có thì đoán từ đầu CV.
def extract_summary(summary_text: str, preamble_text: str) -> str | None:
    if summary_text.strip():
        summary = re.sub(r"\s+", " ", summary_text).strip()

        return summary[:MAX_SUMMARY_LENGTH]

    for block in split_blocks(preamble_text):
        candidate = join_details(
            [line for line in block if not is_contact_line(line)]
        )

        # Chỉ nhận đoạn đủ dài để thực sự là một câu giới thiệu.
        if len(candidate) >= 60 and " " in candidate:
            return candidate[:MAX_SUMMARY_LENGTH]

    return None


# Khi CV không có tiêu đề mục, đoán các mục từ nội dung từng khối.
def guess_entries_without_sections(
    text: str,
    kind: str,
) -> list[dict[str, str]]:
    entries = []

    for block in split_blocks(text):
        content = " ".join(block)

        if kind == SECTION_EDUCATION:
            if not contains_keyword(content, EDUCATION_ORG_KEYWORDS):
                continue

            entry = build_education_entry(block)
        else:
            if contains_keyword(content, EDUCATION_ORG_KEYWORDS):
                continue

            has_time = bool(find_time_period(content))
            has_work_word = contains_keyword(
                content, COMPANY_KEYWORDS
            ) or contains_keyword(content, POSITION_KEYWORDS)

            if not (has_time and has_work_word):
                continue

            entry = build_experience_entry(block)

        if entry:
            entries.append(entry)

    return entries[:MAX_ENTRIES]


# Kết quả rỗng dùng cho CV không có chữ hoặc văn bản trống.
def empty_result() -> dict[str, object]:
    return {
        "skills": [],
        "education": [],
        "experience": [],
        "professional_summary": None,
        "model_name": EXTRACTION_MODEL_NAME,
    }


# Trích xuất thông tin có cấu trúc từ văn bản CV.
# Luôn trả về đủ các khóa: skills, education, experience,
# professional_summary, model_name.
def extract_from_text(text: str | None) -> dict[str, object]:
    if not text or not text.strip():
        return empty_result()

    sections = split_sections(text)

    skills = extract_skills(sections.get(SECTION_SKILLS, ""), text)

    education = build_entries(
        sections.get(SECTION_EDUCATION, ""),
        SECTION_EDUCATION,
    )
    experience = build_entries(
        sections.get(SECTION_EXPERIENCE, ""),
        SECTION_EXPERIENCE,
    )

    # CV không có tiêu đề mục vẫn cố gắng đoán được các mục chính.
    if not education:
        education = guess_entries_without_sections(text, SECTION_EDUCATION)

    if not experience:
        experience = guess_entries_without_sections(text, SECTION_EXPERIENCE)

    summary = extract_summary(
        sections.get(SECTION_SUMMARY, ""),
        sections.get(SECTION_PREAMBLE, ""),
    )

    return {
        "skills": skills,
        "education": education,
        "experience": experience,
        "professional_summary": summary,
        "model_name": EXTRACTION_MODEL_NAME,
    }
