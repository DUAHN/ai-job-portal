from fastapi import APIRouter

from app.job_options import EMPLOYMENT_TYPES, JOB_LOCATIONS
from app.schemas import JobOptionsResponse


router = APIRouter(tags=["Job Options"])


# Trả về danh sách giá trị cho dropdown địa điểm và loại hình khi đăng tin.
@router.get(
    "/job-options",
    response_model=JobOptionsResponse,
)
def read_job_options() -> JobOptionsResponse:
    return JobOptionsResponse(
        locations=list(JOB_LOCATIONS),
        employment_types=list(EMPLOYMENT_TYPES),
    )
