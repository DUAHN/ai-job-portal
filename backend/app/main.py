from fastapi import FastAPI

app = FastAPI(
    title="AI Job Portal API",
    description="Backend API cho website tuyển dụng tích hợp AI",
    version="0.1.0",
)


@app.get("/")
def read_root():
    return {
        "message": "AI Job Portal API is running",
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "backend",
    }