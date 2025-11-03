# ⚠️ media-producer 포트 확인 필요

## 현재 상황

포트 **8000**에서 실행 중인 서버는 **media-consumer**입니다.
**media-producer**는 별도로 실행해야 합니다.

## 해결 방법

### 방법 1: media-producer를 8003 포트로 실행

```bash
cd BackEnd/media/media-producer
uvicorn main:app --host 0.0.0.0 --port 8003 --reload
```

### 방법 2: .env 파일에 포트 설정

`BackEnd/chat/chat-producer/.env` 파일에 추가:
```bash
MEDIA_BASE_URL=http://localhost:8003
```

## 확인 방법

media-producer가 실행 중인지 확인:
```bash
# 브라우저에서 접속
http://localhost:8003/api/media/docs
```

또는:
```bash
curl http://localhost:8003/api/media/
# 응답: {"status": "ok"}
```

## 참고

- **8000 포트**: media-consumer (현재 실행 중)
- **8001 포트**: chat-producer (현재 실행 중)
- **8003 포트**: media-producer (실행 필요)

