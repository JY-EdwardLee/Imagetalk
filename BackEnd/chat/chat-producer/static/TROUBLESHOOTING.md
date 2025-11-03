# 🔧 문제 해결 가이드

## ❌ "All connection attempts failed" 오류

이 오류는 **media-producer 서버에 연결할 수 없을 때** 발생합니다.

### 해결 방법

#### 1. .env 파일 확인 및 설정

`BackEnd/chat/chat-producer/.env` 파일에 다음을 추가:

```bash
MEDIA_BASE_URL=http://localhost:8003
```

#### 2. media-producer 서버 실행 확인

media-producer 서버가 실행 중인지 확인하세요:

```bash
# media-producer 디렉토리로 이동
cd BackEnd/media/media-producer

# 서버 실행 (보통 포트 8003)
# 예: python main.py 또는 uvicorn main:app --port 8003
```

#### 3. 포트 확인

media-producer 서버가 다른 포트에서 실행 중이라면 `.env` 파일의 포트를 수정:

```bash
# 예: 포트 8004에서 실행 중인 경우
MEDIA_BASE_URL=http://localhost:8004
```

#### 4. 서버 상태 확인

브라우저에서 접속하여 확인:
```
http://localhost:8003/api/media/
```

정상이면 `{"status": "ok"}` 응답이 와야 합니다.

---

## ✅ 체크리스트

- [ ] `.env` 파일에 `MEDIA_BASE_URL` 설정되어 있음
- [ ] media-producer 서버가 실행 중임
- [ ] 포트 번호가 일치함 (기본값: 8003)
- [ ] `http://localhost:8003/api/media/` 접속 시 응답이 옴
- [ ] 방화벽이 해당 포트를 차단하지 않음

