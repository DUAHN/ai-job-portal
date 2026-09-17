from pathlib import Path
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config, cv_storage
from app.cv_text import (
    STATUS_ENCRYPTED,
    STATUS_FAILED,
    extract_text_from_pdf,
)
from app.database import get_db
from app.dependencies import candidate_required
from app.models import CV, CandidateProfile, User
from app.schemas import CVDetailResponse, CVResponse


router = APIRouter(
    prefix="/candidate",
    tags=["Candidate CV"],
)


# Ứng viên phải có hồ sơ trước khi làm việc với CV.
def get_candidate_profile(
    current_user: User,
    database_session: Session,
) -> CandidateProfile:
    profile = database_session.scalar(
        select(CandidateProfile).where(
            CandidateProfile.user_id == current_user.id
        )
    )

    if not profile:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cần tạo hồ sơ ứng viên trước khi tải CV",
        )

    return profile


# Mỗi ứng viên chỉ giữ một CV, nên luôn lấy bản ghi của hồ sơ đang đăng nhập.
def get_current_cv(
    profile: CandidateProfile,
    database_session: Session,
) -> CV:
    cv = database_session.scalar(
        select(CV).where(CV.candidate_profile_id == profile.id)
    )

    if not cv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chưa có CV nào được tải lên",
        )

    return cv


# Kiểm tra file người dùng gửi lên và trả về nội dung file.
def read_uploaded_pdf(upload_file: UploadFile) -> bytes:
    if not cv_storage.is_allowed_extension(upload_file.filename):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Chỉ chấp nhận file PDF",
        )

    if not cv_storage.is_allowed_content_type(upload_file.content_type):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Định dạng file không hợp lệ, chỉ chấp nhận PDF",
        )

    # Đọc dư một byte để phát hiện file vượt quá dung lượng cho phép.
    content = upload_file.file.read(config.CV_MAX_SIZE_BYTES + 1)

    if len(content) > config.CV_MAX_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=(
                f"File vượt quá dung lượng cho phép "
                f"({config.CV_MAX_SIZE_MB} MB)"
            ),
        )

    if not cv_storage.is_allowed_size(len(content)):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="File rỗng, vui lòng chọn file khác",
        )

    # Chặn trường hợp đổi tên đuôi file thành .pdf.
    if not cv_storage.looks_like_pdf(content):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Nội dung file không phải PDF",
        )

    return content


# Tải lên CV mới. Ứng viên chỉ giữ một CV nên bản cũ sẽ bị thay thế.
@router.post(
    "/cv",
    response_model=CVResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_cv(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
    file: Annotated[UploadFile, File()],
) -> CV:
    profile = get_candidate_profile(current_user, database_session)
    content = read_uploaded_pdf(file)

    extracted_text, processing_status = extract_text_from_pdf(content)

    if processing_status == STATUS_ENCRYPTED:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="File PDF đang đặt mật khẩu, không đọc được nội dung",
        )

    if processing_status == STATUS_FAILED:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Không đọc được file PDF, file có thể đã hỏng",
        )

    # Xóa CV cũ cùng file trên đĩa trước khi lưu CV mới.
    previous_cv = database_session.scalar(
        select(CV).where(CV.candidate_profile_id == profile.id)
    )

    if previous_cv:
        cv_storage.delete_cv_file(previous_cv.file_path)
        database_session.delete(previous_cv)
        database_session.flush()

    file_path = cv_storage.save_cv_file(content)

    cv = CV(
        candidate_profile_id=profile.id,
        original_filename=cv_storage.clean_original_filename(file.filename),
        file_path=file_path,
        extracted_text=extracted_text or None,
        processing_status=processing_status,
    )

    database_session.add(cv)
    database_session.commit()
    database_session.refresh(cv)

    return cv


# Xem CV hiện tại kèm nội dung văn bản đã đọc được.
@router.get(
    "/cv",
    response_model=CVDetailResponse,
)
def read_cv(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> CV:
    profile = get_candidate_profile(current_user, database_session)

    return get_current_cv(profile, database_session)


# Tải lại đúng file PDF gốc đã tải lên.
@router.get("/cv/file")
def download_cv_file(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> FileResponse:
    profile = get_candidate_profile(current_user, database_session)
    cv = get_current_cv(profile, database_session)

    if not Path(cv.file_path).is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy file CV trên máy chủ",
        )

    return FileResponse(
        cv.file_path,
        media_type="application/pdf",
        filename=cv.original_filename,
    )


# Xóa CV hiện tại cùng file trên đĩa.
@router.delete(
    "/cv",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_cv(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> Response:
    profile = get_candidate_profile(current_user, database_session)
    cv = get_current_cv(profile, database_session)

    cv_storage.delete_cv_file(cv.file_path)
    database_session.delete(cv)
    database_session.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)
