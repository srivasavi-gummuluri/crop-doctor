
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Database file name
DATABASE_URL = "sqlite:///./crop_doctor.db"

# Create database connection
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)

# Create database sessions
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# Base class for database tables
Base = declarative_base()


# Function to get database connection
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
