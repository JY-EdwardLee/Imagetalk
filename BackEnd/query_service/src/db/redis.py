import redis
from config import REDIS_DB, REDIS_HOST, REDIS_PORT

client = redis.Redis(
    host=REDIS_HOST,  # Redis 서버 주소
    port=REDIS_PORT,         # Redis 포트 (기본: 6379)
    db=REDIS_DB,              # 사용할 DB 번호 (0~15 기본)
    decode_responses=True  # 문자열 응답을 자동으로 디코딩 (UTF-8)
)

