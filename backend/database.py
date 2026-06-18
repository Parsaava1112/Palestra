import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# مسیر پوشه و فایل دیتابیس
DB_DIR = "./db"
DB_FILE = "palestera.db"
os.makedirs(DB_DIR, exist_ok=True)  # ایجاد پوشه در صورت عدم وجود

SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_DIR}/{DB_FILE}"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()