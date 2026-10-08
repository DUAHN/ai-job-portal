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
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app import (
    classification_service,
    config,
    cv_storage,
    industry_classifier,
    match_service,
)
from app.cv_extract import extract_from_text
from app.cv_text import (
    STATUS_ENCRYPTED,
    STATUS_FAILED,
    extract_text_from_pdf,
)
from app.database import get_db
from app.dependencies import candidate_required
from app.industry_labels import label_display_name
from app.models import (
    CV,
    CVClassification,
    CVExtraction,
    CandidateProfile,
    User,
)
from app.schemas import (
    CVClassificationResponse,
    CVDetailResponse,
    CVExtractionResponse,
    CVResponse,
    IndustryScoreResponse,
)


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


# Xóa kết quả trích xuất cũ của một CV, dùng khi trích xuất lại hoặc xóa CV.
def delete_extraction(cv_id: int, database_session: Session) -> None:
    database_session.execute(
        delete(CVExtraction).where(CVExtraction.cv_id == cv_id)
    )
    database_session.flush()


# Chạy trích xuất cho một CV và lưu lại kết quả mới nhất.
# Mỗi CV chỉ giữ một bản ghi nên bản cũ luôn bị thay thế.
def run_extraction(cv: CV, database_session: Session) -> CVExtraction:
    delete_extraction(cv.id, database_session)

    result = extract_from_text(cv.extracted_text)

    extraction = CVExtraction(
        cv_id=cv.id,
        skills=result["skills"],
        education=result["education"],
        experience=result["experience"],
        professional_summary=result["professional_summary"],
        model_name=result["model_name"],
    )

    database_session.add(extraction)

    return extraction


# Lấy kết quả trích xuất của CV đang xét.
def get_current_extraction(
    cv: CV,
    database_session: Session,
) -> CVExtraction:
    extraction = database_session.scalar(
        select(CVExtraction).where(CVExtraction.cv_id == cv.id)
    )

    if not extraction:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="CV chưa được trích xuất thông tin",
        )

    return extraction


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
        match_service.delete_matches(previous_cv.id, database_session)
        classification_service.delete_classification(
            previous_cv.id,
            database_session,
        )
        delete_extraction(previous_cv.id, database_session)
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
    database_session.flush()

    # Trích xuất ngay trong request giống như bước đọc văn bản ở trên.
    extraction = run_extraction(cv, database_session)

    # Đoán nhóm ngành của CV. Giống bước chấm điểm bên dưới, lỗi ở đây
    # không được làm hỏng việc tải CV lên.
    try:
        with database_session.begin_nested():
            classification_service.run_classification(cv, database_session)
    except Exception:
        pass

    # Chấm luôn với các tin đang tuyển để ứng viên có ngay danh sách việc
    # làm gợi ý. Bước này không được làm hỏng việc tải CV lên, nên nếu có
    # trục trặc thì bỏ qua, ứng viên vẫn xem gợi ý được sau đó.
    try:
        # Điểm lưu trong một savepoint riêng: có lỗi thì chỉ bỏ phần chấm
        # điểm, bản ghi CV vừa tạo vẫn được giữ nguyên.
        with database_session.begin_nested():
            match_service.run_matches_for_open_jobs(
                cv,
                database_session,
                list(extraction.skills or []),
            )
    except Exception:
        pass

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
    match_service.delete_matches(cv.id, database_session)
    classification_service.delete_classification(cv.id, database_session)
    delete_extraction(cv.id, database_session)
    database_session.delete(cv)
    database_session.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


# Xem kết quả trích xuất thông tin của CV hiện tại.
@router.get(
    "/cv/extraction",
    response_model=CVExtractionResponse,
)
def read_cv_extraction(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> CVExtraction:
    profile = get_candidate_profile(current_user, database_session)
    cv = get_current_cv(profile, database_session)

    return get_current_extraction(cv, database_session)


# Trích xuất lại cho CV hiện tại, kết quả mới đè lên kết quả cũ.
@router.post(
    "/cv/extraction",
    response_model=CVExtractionResponse,
)
def rerun_cv_extraction(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> CVExtraction:
    profile = get_candidate_profile(current_user, database_session)
    cv = get_current_cv(profile, database_session)

    # Kỹ năng thay đổi thì điểm phù hợp đã lưu không còn đúng nữa.
    match_service.delete_matches(cv.id, database_session)

    extraction = run_extraction(cv, database_session)

    database_session.commit()
    database_session.refresh(extraction)

    return extraction


# Chuyển bản ghi phân loại thành dữ liệu trả về, kèm tên ngành tiếng Việt.
def create_classification_response(
    classification: CVClassification,
) -> CVClassificationResponse:
    return CVClassificationResponse(
        id=classification.id,
        cv_id=classification.cv_id,
        label=classification.label,
        label_name=label_display_name(classification.label),
        confidence=classification.confidence,
        top_labels=[
            IndustryScoreResponse(
                label=str(item["label"]),
                label_name=label_display_name(str(item["label"])),
                confidence=float(item["confidence"]),
            )
            # Chỉ hiển thị vài ngành đầu, phần còn lại lưu cho bộ lọc.
            for item in (classification.top_labels or [])[
                :industry_classifier.DISPLAY_LABEL_COUNT
            ]
        ],
        is_confident=classification_service.is_confident(classification),
        min_confidence=config.INDUSTRY_FILTER_MIN_CONFIDENCE,
        model_name=classification.model_name,
        classified_at=classification.classified_at,
    )


# Xem nhóm ngành đã dự đoán cho CV hiện tại.
@router.get(
    "/cv/classification",
    response_model=CVClassificationResponse,
)
def read_cv_classification(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> CVClassificationResponse:
    profile = get_candidate_profile(current_user, database_session)
    cv = get_current_cv(profile, database_session)

    classification = classification_service.get_classification(
        cv.id,
        database_session,
    )

    if not classification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="CV chưa được phân loại nhóm ngành",
        )

    return create_classification_response(classification)


# Phân loại lại CV hiện tại, kết quả mới đè lên kết quả cũ.
@router.post(
    "/cv/classification",
    response_model=CVClassificationResponse,
)
def rerun_cv_classification(
    current_user: Annotated[User, Depends(candidate_required)],
    database_session: Annotated[Session, Depends(get_db)],
) -> CVClassificationResponse:
    profile = get_candidate_profile(current_user, database_session)
    cv = get_current_cv(profile, database_session)

    if not industry_classifier.has_enough_text(cv.extracted_text):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="CV có quá ít chữ để phân loại nhóm ngành",
        )

    if not industry_classifier.is_available():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Mô hình phân loại nhóm ngành chưa sẵn sàng",
        )

    classification = classification_service.run_classification(
        cv,
        database_session,
    )

    if classification is None:
        database_session.rollback()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Không phân loại được CV, vui lòng thử lại sau",
        )

    database_session.commit()
    database_session.refresh(classification)

    return create_classification_response(classification)
