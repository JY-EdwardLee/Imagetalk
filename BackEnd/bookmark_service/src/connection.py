from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

from config import DB_HOST, DB_NAME, DB_USER, DB_PASSWORD, DB_PORT, DB_SSL

DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}{DB_SSL}"
engine = create_engine(DATABASE_URL)

SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Session:
    session = SessionFactory()
    try:
        yield session
    finally:
        session.close()