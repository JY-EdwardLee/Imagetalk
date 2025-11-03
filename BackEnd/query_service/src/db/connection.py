from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from config import DB_HOST, DB_NAME, DB_USER, DB_PASSWORD, DB_PORT

DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(DATABASE_URL, echo=True)

SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Session:
    session = SessionFactory()
    try:
        yield session
    finally:
        session.close()