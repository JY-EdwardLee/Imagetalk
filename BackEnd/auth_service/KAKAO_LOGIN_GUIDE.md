# 카카오 소셜 로그인 구현 가이드

## 개요
카카오 OAuth 2.0을 사용한 소셜 로그인 기능이 구현되었습니다.

## 백엔드 구현

### 1. 파일 구조
```
auth_service/
├── service/
│   └── kakao_oauth_service.py      # Kakao OAuth 서비스
├── api/
│   └── auth.py                      # /kakao/token 엔드포인트
├── database/
│   └── orm.py                       # SocialProvider enum에 kakao 추가
└── schema/
    └── request.py                   # KakaoCallbackRequest 스키마
```

### 2. API 엔드포인트

#### POST /auth/kakao/token
카카오 OAuth 콜백 처리

**Request Body:**
```json
{
  "code": "authorization_code_from_kakao"
}
```

**Response:**
```json
{
  "user": {
    "user_id": 1,
    "email": "user@example.com",
    "name": "홍길동",
    "nickname": "홍길동",
    "language": "Korean",
    "profile_image": "https://...",
    "social_provider": "kakao"
  }
}
```

**쿠키 설정:**
- `access_token`: JWT Access Token (HttpOnly, 24시간)
- `refresh_token`: JWT Refresh Token (HttpOnly, 7일)

### 3. OAuth 플로우

1. **프론트엔드**: 카카오 로그인 버튼 클릭
2. **프론트엔드**: 카카오 인증 페이지로 리다이렉트
3. **카카오**: 사용자 인증 후 authorization code와 함께 콜백
4. **프론트엔드**: `/kakao/redirect`로 이동
5. **프론트엔드**: `POST /auth/kakao/token`에 code 전송
6. **백엔드**: 
   - Code를 Kakao Access Token으로 교환
   - Access Token으로 사용자 정보 조회
   - DB에서 사용자 조회 또는 생성
   - JWT 토큰 발급 및 HttpOnly Cookie 설정
7. **프론트엔드**: 채팅 리스트 페이지로 이동

### 4. 환경변수 설정

`.env` 파일에 다음 변수 추가:
```
KAKAO_CLIENT_ID=your-kakao-rest-api-key
KAKAO_CLIENT_SECRET=your-kakao-client-secret
KAKAO_REDIRECT_URI=http://localhost:5173/kakao/redirect
```

### 5. 카카오 개발자 콘솔 설정

1. [Kakao Developers](https://developers.kakao.com/) 접속
2. 애플리케이션 추가
3. **REST API 키** 확인 (KAKAO_CLIENT_ID)
4. **앱 설정 > 보안** 에서 Client Secret 발급 (KAKAO_CLIENT_SECRET)
5. **제품 설정 > 카카오 로그인** 활성화
6. **Redirect URI** 등록:
   - 개발: `http://localhost:5173/kakao/redirect`
   - 운영: `https://your-domain.com/kakao/redirect`
7. **동의항목** 설정:
   - 프로필 정보 (닉네임, 프로필 사진): 필수 동의
   - 카카오계정 (이메일): 선택 동의

## 프론트엔드 구현

### 1. 로그인 버튼 (`Login.jsx`)

```javascript
const handleKakao = () => {
   const clientId = import.meta.env.VITE_KAKAO_REST_API_KEY;
   const redirectUri = import.meta.env.VITE_KAKAO_REDIRECT_URI;
   
   const params = new URLSearchParams({
      client_id: clientId,
      redirect_uri: redirectUri,
      response_type: 'code',
   });
   
   window.location.href = `https://kauth.kakao.com/oauth/authorize?${params.toString()}`;
};
```

### 2. 콜백 처리 (`SocialCallback.jsx`)

```javascript
const response = await fetch(`${apiBaseUrl}/auth/kakao/token`, {
   method: 'POST',
   credentials: 'include',
   headers: {
      'Content-Type': 'application/json',
   },
   body: JSON.stringify({ code }),
});
```

### 3. 환경변수 설정

`.env` 파일:
```
VITE_KAKAO_REST_API_KEY=your-kakao-rest-api-key
VITE_KAKAO_REDIRECT_URI=http://localhost:5173/kakao/redirect
VITE_API_BASE_URL=https://dev.ssafy-playcon.co.kr
```

## 데이터베이스

### SocialProvider Enum
```sql
ENUM('google', 'kakao', 'naver')
```

### 사용자 테이블
```sql
CREATE TABLE users (
    user_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    email VARCHAR(100) NOT NULL UNIQUE,
    name VARCHAR(50) NOT NULL,
    nickname VARCHAR(50) NOT NULL,
    language VARCHAR(50) NOT NULL,
    profile_image VARCHAR(255),
    social_provider ENUM('google', 'kakao', 'naver') NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    is_deleted BOOLEAN DEFAULT FALSE
);
```

## 주의사항

1. **이메일 수집**: 카카오는 이메일이 선택 동의 항목이므로, 이메일이 없는 경우 `kakao_{kakao_id}@kakao.user` 형식으로 임시 이메일 생성
2. **Client Secret**: 카카오는 Client Secret이 선택사항이지만, 보안을 위해 사용 권장
3. **HTTPS**: 운영 환경에서는 반드시 HTTPS 사용
4. **쿠키 설정**: HttpOnly Cookie로 XSS 공격 방어

## 테스트

1. 프론트엔드 실행: `npm run dev`
2. 백엔드 실행: `uvicorn main:app --reload`
3. `http://localhost:5173/login` 접속
4. 카카오 로그인 버튼 클릭
5. 카카오 계정으로 로그인
6. 채팅 리스트 페이지로 자동 이동 확인

## 트러블슈팅

### 401 Unauthorized
- Client ID, Client Secret 확인
- Redirect URI가 카카오 콘솔과 일치하는지 확인

### 이메일 정보 없음
- 카카오 콘솔에서 이메일 동의항목 설정 확인
- 사용자가 이메일 제공에 동의했는지 확인

### CORS 에러
- 백엔드 ALLOWED_ORIGINS에 프론트엔드 URL 추가
- credentials: 'include' 설정 확인
