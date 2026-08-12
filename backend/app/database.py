from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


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


# Tạo tất cả bảng đã khai báo trong models.py.
def create_database_tables() -> None:
    # Import tại đây để tránh lỗi import vòng giữa database.py và models.py.
    import app.models 

    Base.metadata.create_all(bind=engine)