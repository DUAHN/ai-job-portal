"""Chấm mức độ phù hợp giữa một CV và một tin tuyển dụng.

Kết quả gồm ba điểm số, đều nằm trong khoảng 0 đến 100:

  semantic_score  văn bản CV giống nội dung tin tuyển dụng đến đâu,
                  tính bằng độ tương đồng vector (app/embedding.py)
  skill_score     bao nhiêu phần trăm kỹ năng tin yêu cầu có trong CV,
                  tính từ cv_extractions.skills và kỹ năng của tin
  overall_score   điểm tổng hợp từ hai điểm trên

Kèm theo là matched_skills (kỹ năng ứng viên đã có) và missing_skills
(kỹ năng tin yêu cầu nhưng CV chưa thể hiện).

Module chỉ làm việc với dữ liệu truyền vào, không đụng tới database, để
phần API và phần kiểm thử dùng lại được mà không cần dựng sẵn dữ liệu.
"""

from app import embedding, score_weights
from app.cv_extract import normalize_for_match
from app.job_skills import build_job_text, extract_job_skills

# Số kỹ năng tối đa lưu lại cho mỗi kết quả, tránh bản ghi quá lớn.
MAX_LISTED_SKILLS = 30


# Đưa một số trong khoảng 0 đến 1 về thang điểm 0 đến 100.
def to_percentage(value: float) -> float:
    bounded = min(1.0, max(0.0, value))

    return round(bounded * 100, 1)


# So danh sách kỹ năng của tin với danh sách kỹ năng của CV.
# Trả về (điểm kỹ năng 0-1, kỹ năng khớp, kỹ năng còn thiếu).
def compare_skills(
    job_skills: list[str],
    cv_skills: list[str],
) -> tuple[float, list[str], list[str]]:
    if not job_skills:
        return 0.0, [], []

    # So bằng dạng không dấu và viết thường để "C#" hay "c sharp" hay
    # "Machine Learning" viết hoa thường khác nhau vẫn khớp được.
    cv_keys = {normalize_for_match(skill) for skill in cv_skills}

    matched: list[str] = []
    missing: list[str] = []

    for skill in job_skills:
        if normalize_for_match(skill) in cv_keys:
            matched.append(skill)
        else:
            missing.append(skill)

    score = len(matched) / len(job_skills)

    return (
        score,
        matched[:MAX_LISTED_SKILLS],
        missing[:MAX_LISTED_SKILLS],
    )


# Gộp hai điểm thành điểm tổng hợp, theo trọng số ở app/score_weights.py.
# Tin tuyển dụng không nhận ra được kỹ năng nào thì điểm kỹ năng không
# có ý nghĩa, khi đó điểm tổng hợp lấy hoàn toàn theo điểm ngữ nghĩa.
def combine_scores(
    semantic_score: float,
    skill_score: float,
    has_job_skills: bool,
    weights: tuple[float, float] | None = None,
) -> float:
    if not has_job_skills:
        return semantic_score

    semantic_weight, skill_weight = weights or score_weights.get_weights()

    return semantic_score * semantic_weight + skill_score * skill_weight


# Kết quả rỗng, dùng khi CV chưa có văn bản và chưa có kỹ năng nào.
def empty_result(job_skills: list[str]) -> dict[str, object]:
    return {
        "semantic_score": 0.0,
        "skill_score": 0.0,
        "overall_score": 0.0,
        "matched_skills": [],
        "missing_skills": job_skills[:MAX_LISTED_SKILLS],
        "model_name": embedding.get_model_name(),
    }


# Văn bản đại diện cho CV khi so với tin tuyển dụng. CV không có chữ nhưng
# vẫn có danh sách kỹ năng thì dùng chính danh sách kỹ năng.
def build_source_text(cv_text: str | None, cv_skills: list[str] | None) -> str:
    return (cv_text or "").strip() or ", ".join(cv_skills or [])


# Chấm một CV với nhiều tin tuyển dụng cùng lúc.
#
# jobs là danh sách từ điển có các khóa: title, description, requirements.
# Trả về danh sách kết quả cùng thứ tự với jobs.
#
# Làm theo lô vì mô hình sinh vector cho nhiều văn bản một lần nhanh hơn
# nhiều so với gọi từng lần, phần đề xuất việc làm sẽ cần tới điều này.
#
# semantic_values là độ tương đồng (0 đến 1) đã tính sẵn từ vector lưu trong
# database (app/job_embeddings.py), kèm model_name của cách tính đó. Không
# truyền thì module tự tính bằng app/embedding.py như trước.
#
# job_skill_lists là kỹ năng của từng tin đã đọc và lưu sẵn (app/job_skill_cache.py),
# cùng thứ tự với jobs. Không truyền thì module tự đọc từ văn bản của tin.
def match_cv_with_jobs(
    cv_text: str | None,
    cv_skills: list[str] | None,
    jobs: list[dict[str, str | None]],
    semantic_values: list[float] | None = None,
    model_name: str | None = None,
    job_skill_lists: list[list[str]] | None = None,
) -> list[dict[str, object]]:
    if not jobs:
        return []

    if semantic_values is not None and len(semantic_values) != len(jobs):
        raise ValueError("semantic_values phải có cùng số phần tử với jobs")

    if job_skill_lists is not None and len(job_skill_lists) != len(jobs):
        raise ValueError("job_skill_lists phải có cùng số phần tử với jobs")

    skills = cv_skills or []

    if job_skill_lists is None:
        job_skill_lists = [
            extract_job_skills(job.get("requirements"), job.get("description"))
            for job in jobs
        ]

    # CV không có chữ (ví dụ CV dạng ảnh scan) và cũng chưa trích xuất
    # được kỹ năng nào thì không có gì để so, trả về kết quả rỗng.
    if not (cv_text or "").strip() and not skills:
        return [empty_result(job_skills) for job_skills in job_skill_lists]

    # Trọng số học từ dữ liệu chỉ đúng với điểm ngữ nghĩa tính từ vector lưu
    # sẵn của tin. Điểm tự tính ở nhánh dưới dùng cách khác nên giữ tỉ lệ mặc định.
    weights = score_weights.get_weights() if semantic_values is not None else (
        score_weights.DEFAULT_SEMANTIC_WEIGHT,
        score_weights.DEFAULT_SKILL_WEIGHT,
    )

    if semantic_values is None:
        job_texts = [
            build_job_text(
                job.get("title"),
                job.get("description"),
                job.get("requirements"),
            )
            for job in jobs
        ]
        semantic_values = embedding.similarity_scores(
            build_source_text(cv_text, skills),
            job_texts,
        )
        model_name = None

    used_model_name = model_name or embedding.get_model_name()

    results: list[dict[str, object]] = []

    for job_skills, semantic_value in zip(job_skill_lists, semantic_values):
        skill_value, matched, missing = compare_skills(job_skills, skills)
        overall_value = combine_scores(
            semantic_value,
            skill_value,
            bool(job_skills),
            weights,
        )

        results.append(
            {
                "semantic_score": to_percentage(semantic_value),
                "skill_score": to_percentage(skill_value),
                "overall_score": to_percentage(overall_value),
                "matched_skills": matched,
                "missing_skills": missing,
                "model_name": used_model_name,
            }
        )

    return results


# Chấm một CV với đúng một tin tuyển dụng.
def match_cv_with_job(
    cv_text: str | None,
    cv_skills: list[str] | None,
    title: str | None,
    description: str | None,
    requirements: str | None,
) -> dict[str, object]:
    results = match_cv_with_jobs(
        cv_text,
        cv_skills,
        [
            {
                "title": title,
                "description": description,
                "requirements": requirements,
            }
        ],
    )

    return results[0]
