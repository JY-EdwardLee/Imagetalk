# 네이버 소셜 로그인 구현 가이드

## 개요
네이버 OAuth 2.0을 사용한 소셜 로그인 기능이 구현되었습니다.

## 백엔드 구현

### 1. 파일 구조
```
auth_service/
├── service/
│   └── naver_oauth_service.py      # Naver OAuth 서비스
├── api/
│   └── auth.py                      # /naver/token 엔드포인트
├── database/
│   └── orm.py                       # SocialProvider enum에 naver 추가
└── schema/
    └── request.py                   # NaverCallbackRequest 스키마
```

### 2. API 엔드포인트

#### POST /auth/naver/token
네이버 OAuth 콜백 처리

**Request Body:**
```json
{
  "code": "authorization_code_from_naver",
  "state": "csrf_protection_state"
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
    "social_provider": "naver"
  },
  "is_new_user": true
}
```

**쿠키 설정:**
- `access_token`: JWT Access Token (HttpOnly, 24시간)
- `refresh_token`: JWT Refresh Token (HttpOnly, 7일)

### 3. OAuth 플로우

1. **프론트엔드**: 네이버 로그인 버튼 클릭
2. **프론트엔드**: 네이버 인증 페이지로 리다이렉트 (state 포함)
3. **네이버**: 사용자 인증 후 authorization code와 state와 함께 콜백
4. **프론트엔드**: `/naver/redirect`로 이동
5. **프론트엔드**: `POST /auth/naver/token`에 code와 state 전송
6. **백엔드**: 
   - Code와 State를 Naver Access Token으로 교환
   - Access Token으로 사용자 정보 조회
   - DB에서 사용자 조회 또는 생성
   - JWT 토큰 발급 및 HttpOnly Cookie 설정
7. **프론트엔드**: 채팅 리스트 페이지로 이동

### 4. 환경변수 설정

`.env` 파일에 다음 변수 추가:
```
NAVER_CLIENT_ID=your-naver-client-id
NAVER_CLIENT_SECRET=your-naver-client-secret
NAVER_REDIRECT_URI=http://localhost:5173/naver/redirect
```

### 5. 네이버 개발자 센터 설정

1. [네이버 개발자 센터](https://developers.naver.com/apps/) 접속
2. 애플리케이션 등록
3. **Client ID** 확인 (NAVER_CLIENT_ID)
4. **Client Secret** 확인 (NAVER_CLIENT_SECRET)
5. **API 설정**:
   - 사용 API: 네이버 로그인
   - 제공 정보: 이메일 주소, 닉네임, 프로필 사진
6. **서비스 URL** 등록:
   - 개발: `http://localhost:5173`
   - 운영: `https://your-domain.com`
7. **Callback URL** 등록:
   - 개발: `http://localhost:5173/naver/redirect`
   - 운영: `https://your-domain.com/naver/redirect`

## 네이버 OAuth 특징

### 1. State 파라미터 필수
- CSRF 공격 방지를 위해 state 파라미터가 **필수**
- 프론트엔드에서 생성한 state를 백엔드로 전달
- 백엔드에서 네이버 API 호출 시 동일한 state 사용

### 2. 이메일 제공 여부
- 사용자가 이메일 제공에 동의하지 않으면 이메일 없음
- 이메일이 없는 경우 `naver_{id}@naver.user` 형식으로 임시 이메일 생성

### 3. 사용자 정보 응답 구조
```json
{
  "resultcode": "00",
  "message": "success",
  "response": {
    "id": "naver_user_id",
    "email": "user@example.com",
    "name": "홍길동",
    "nickname": "홍길동",
    "profile_image": "https://..."
  }
}
```

## 프론트엔드 구현

### 1. 로그인 버튼 (`Login.jsx`)

```javascript
const handleNaver = () => {
   const clientId = import.meta.env.VITE_NAVER_CLIENT_ID;
   const redirectUri = import.meta.env.VITE_NAVER_REDIRECT_URI;
   
   // CSRF 방지를 위한 state 생성
   const stateArray = new Uint8Array(16);
   crypto.getRandomValues(stateArray);
   const state = Array.from(stateArray)
      .map(b => b.toString(16).padStart(2, '0'))
      .join('');
   
   sessionStorage.setItem('oauth_state_naver', state);
   setRedirectPath('/chatlist');
   setLoading(true);
   
   const params = new URLSearchParams({
      response_type: 'code',
      client_id: clientId,
      redirect_uri: redirectUri,
      state: state,
   });
   
   window.location.href = `https://nid.naver.com/oauth2.0/authorize?${params.toString()}`;
};
```

### 2. 콜백 처리 (`SocialCallback.jsx`)

```javascript
const response = await fetch(`${apiBaseUrl}/auth/naver/token`, {
   method: 'POST',
   credentials: 'include',
   headers: {
      'Content-Type': 'application/json',
   },
   body: JSON.stringify({ 
      code,
      state  // 네이버는 state도 함께 전송
   }),
});
```

### 3. 환경변수 설정

`.env` 파일:
```
VITE_NAVER_CLIENT_ID=your-naver-client-id
VITE_NAVER_REDIRECT_URI=http://localhost:5173/naver/redirect
VITE_API_BASE_URL=https://dev.ssafy-playcon.co.kr
```

## 데이터베이스

### SocialProvider Enum
```sql
ENUM('google', 'kakao', 'naver')
```

이미 마이그레이션 파일에 포함되어 있습니다.

## 보안 고려사항

### 1. State 파라미터
- **필수**: CSRF 공격 방지
- 프론트엔드에서 생성하여 sessionStorage에 저장
- 콜백 시 검증 후 백엔드로 전달

### 2. Client Secret
- 네이버는 Client Secret이 **필수**
- 환경변수로 관리하고 절대 노출 금지

### 3. HTTPS
- 운영 환경에서는 반드시 HTTPS 사용
- 네이버는 HTTP 환경에서도 개발 가능하지만 권장하지 않음

## 구글/카카오와의 차이점

| 항목 | Google | Kakao | Naver |
|------|--------|-------|-------|
| State 파라미터 | 선택 | 선택 | **필수** |
| Client Secret | 필수 | 선택 | **필수** |
| 이메일 제공 | 항상 | 선택 동의 | 선택 동의 |
| 토큰 URL | POST | POST | POST (params) |
| 사용자 정보 URL | GET | GET | GET |

## 테스트

1. 프론트엔드 실행: `npm run dev`
2. 백엔드 실행: `uvicorn main:app --reload`
3. `http://localhost:5173/login` 접속
4. 네이버 로그인 버튼 클릭
5. 네이버 계정으로 로그인
6. 채팅 리스트 페이지로 자동 이동 확인

## 트러블슈팅

### 401 Unauthorized
- Client ID, Client Secret 확인
- Redirect URI가 네이버 개발자 센터와 일치하는지 확인
- State 파라미터가 올바르게 전달되는지 확인

### State 불일치 에러
- 프론트엔드에서 생성한 state와 네이버에서 반환한 state 비교
- sessionStorage에 state가 올바르게 저장되었는지 확인

### 이메일 정보 없음
- 네이버 개발자 센터에서 이메일 제공 정보 설정 확인
- 사용자가 이메일 제공에 동의했는지 확인
- 임시 이메일 생성 로직 확인

### CORS 에러
- 백엔드 ALLOWED_ORIGINS에 프론트엔드 URL 추가
- credentials: 'include' 설정 확인

## 참고 자료

- [네이버 로그인 API 가이드](https://developers.naver.com/docs/login/api/)
- [네이버 개발자 센터](https://developers.naver.com/)
