from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session

DATABASE_URL = "mysql+pymysql://root:cKXBB57OSG@dev.ssafy-playcon.co.kr:3306/s101"
engine = create_engine(DATABASE_URL, echo=True)

SessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db() -> Session:
    session = SessionFactory()
    try:
        yield session
    finally:
        session.close()