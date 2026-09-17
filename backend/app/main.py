from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS
from app.database import create_database_tables
from app.routers.auth import router as auth_router
from app.routers.candidate_profiles import router as candidate_profiles_router
from app.routers.employer_profiles import router as employer_profiles_router
from app.routers.cvs import router as cvs_router
from app.routers.employer_jobs import router as employer_jobs_router
from app.routers.public_jobs import router as public_jobs_router
from app.routers.job_applications import router as job_applications_router
from app.routers.job_matches import router as job_matches_router
from app.routers.job_options import router as job_options_router
from app.routers.admin import router as admin_router

# Tạo các bảng còn thiếu khi backend khởi động.
@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    create_database_tables()
    yield


app = FastAPI(
    title="CV Job Matching API",
    description=(
        "Backend API cho hệ thống đánh giá CV "
        "và đề xuất việc làm phù hợp"
    ),
    version="0.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(candidate_profiles_router)
app.include_router(employer_profiles_router)
app.include_router(cvs_router)
app.include_router(employer_jobs_router)
app.include_router(public_jobs_router)
app.include_router(job_applications_router)
app.include_router(job_matches_router)
app.include_router(job_options_router)
app.include_router(admin_router)

@app.get("/")
def read_root():
    return {
        "message": "CV Job Matching API is running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "backend",
    }