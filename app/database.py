import os 
from urllib.parse import quote_plus
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker 

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    db_host = os.getenv("DB_HOST") or os.getenv("DB_host") or "localhost"
    db_port = os.getenv("DB_PORT") or os.getenv("DB_port") or "5432"
    db_user = os.getenv("DB_USER") or os.getenv("DB_user") or "postgres"
    raw_password = os.getenv("DB_PASSWORD") or os.getenv("DB_password") or ""
    db_password = quote_plus(raw_password)
    db_name = os.getenv("DB_NAME") or os.getenv("DB_name") or "Inospire_todo"
    DATABASE_URL = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

