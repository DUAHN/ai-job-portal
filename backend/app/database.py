from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


DATABASE_URL = "sqlite:///./job_portal.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


# Lớp nền để các model SQLAlchemy kế thừa.
class Base(DeclarativeBase):
    pass


# Cấp một phiên database cho mỗi API request và đóng sau khi xử lý xong.
def get_db() -> Generator[Session, None, None]:
    database_session = SessionLocal()

    try:
        yield database_session
    finally:
        database_session.close()


# Tạo tất cả bảng đã khai báo trong models.py.
def create_database_tables() -> None:
    # Import tại đây để tránh lỗi import vòng.
    import app.models  # noqa: F401

    Base.metadata.create_all(bind=engine)