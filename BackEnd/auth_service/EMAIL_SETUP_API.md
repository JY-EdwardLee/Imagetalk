# 이메일 설정 API

## 개요
신규 회원 또는 기존 회원이 이메일을 설정/수정할 수 있는 API입니다.

## API 엔드포인트

### PATCH /auth/setup-email

사용자의 이메일 주소를 설정하거나 수정합니다.

> **왜 PATCH?**  
> - POST: 새로운 리소스 생성  
> - PUT: 리소스 전체 교체  
> - PATCH: 리소스 일부 수정 ✅  
> 
> 이메일 설정은 사용자 리소스의 일부(email 필드)만 수정하므로 PATCH가 가장 적절합니다.

#### 인증
- **필수**: JWT Access Token (HttpOnly Cookie)
- 로그인한 사용자만 접근 가능

#### Request

**Headers:**
```
Cookie: access_token=<JWT_TOKEN>
Content-Type: application/json
```

**Body:**
```json
{
  "email": "user@example.com"
}
```

#### Response

**성공 (200 OK):**
```json
{
  "email": "user@example.com",
  "message": "이메일 설정 성공"
}
```

**실패 (400 Bad Request) - 이메일 중복:**
```json
{
  "detail": "이미 사용 중인 이메일입니다."
}
```

**실패 (401 Unauthorized) - 인증 실패:**
```json
{
  "detail": "로그인이 필요합니다."
}
```

**실패 (422 Unprocessable Entity) - 잘못된 이메일 형식:**
```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    }
  ]
}
```

## 백엔드 구현

### 1. Repository Layer

**UserRepository.update_email()**
```python
@staticmethod
def update_email(db: Session, user_id: int, new_email: str) -> Optional[User]:
    """사용자 이메일 업데이트"""
    user = db.query(User).filter(
        User.user_id == user_id,
        User.is_deleted == False
    ).first()
    
    if user:
        user.email = new_email
        db.commit()
        db.refresh(user)
        return user
    return None
```

### 2. Schema

**Request:**
```python
class SetupEmailRequest(BaseModel):
    """이메일 설정 요청"""
    email: EmailStr  # Pydantic 이메일 검증
```

**Response:**
```python
class SetupEmailResponse(BaseModel):
    """이메일 설정 응답"""
    email: str
    message: str = "이메일 설정 성공"
```

### 3. API Endpoint

```python
@router.patch("/setup-email", response_model=SetupEmailResponse)
async def setup_email(
    email_data: SetupEmailRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    이메일 설정/수정
    
    Flow:
    1. 현재 로그인한 사용자 확인 (JWT 토큰)
    2. 이메일 중복 확인
    3. 사용자 이메일 업데이트
    4. 업데이트된 이메일 반환
    """
    # 이메일 중복 확인
    existing_user = UserRepository.get_by_email(db, email_data.email)
    
    if existing_user and existing_user.user_id != current_user.user_id:
        raise HTTPException(
            status_code=400,
            detail="이미 사용 중인 이메일입니다."
        )
    
    # 이메일 업데이트
    updated_user = UserRepository.update_email(
        db=db,
        user_id=current_user.user_id,
        new_email=email_data.email
    )
    
    return SetupEmailResponse(
        email=updated_user.email,
        message="이메일 설정 성공"
    )
```

### 4. Dependencies

**get_current_user()**
- HttpOnly Cookie에서 Access Token 추출
- JWT 토큰 검증
- DB에서 사용자 조회
- 현재 로그인한 사용자 반환

## 프론트엔드 활용

### SetupEmail.jsx

```javascript
const handleSubmit = async (e) => {
   e.preventDefault();
   
   const apiBaseUrl = import.meta.env.VITE_API_BASE_URL;
   const response = await fetch(`${apiBaseUrl}/auth/setup-email`, {
      method: 'PATCH',
      credentials: 'include',  // Cookie 포함
      headers: {
         'Content-Type': 'application/json',
      },
      body: JSON.stringify({ email }),
   });

   if (!response.ok) {
      const errorData = await response.json();
      throw new Error(errorData.detail);
   }

   const data = await response.json();
   
   // 사용자 정보 업데이트
   setUser({ ...user, email: data.email });
   
   // 메인 페이지로 이동
   navigate('/chatlist', { replace: true });
};
```

## 사용 시나리오

### 1. 신규 회원 이메일 설정
1. 소셜 로그인 완료 (카카오 등)
2. `is_new_user: true` 응답
3. `/setup-email` 페이지로 이동
4. 이메일 입력 및 제출
5. `PATCH /auth/setup-email` 호출
6. 이메일 설정 완료
7. 채팅 리스트 페이지로 이동

### 2. 기존 회원 이메일 수정
1. 설정 페이지에서 이메일 변경
2. 새 이메일 입력
3. `PATCH /auth/setup-email` 호출
4. 이메일 업데이트 완료

### 3. 카카오 로그인 (이메일 없음)
1. 카카오 로그인 시 이메일 제공 안 함
2. 임시 이메일 생성 (`kakao_{id}@kakao.user`)
3. `/setup-email` 페이지로 이동
4. 실제 이메일 입력
5. 이메일 설정 완료

## 보안 고려사항

### 1. 인증
- JWT Access Token 필수
- HttpOnly Cookie로 XSS 공격 방어
- 토큰 만료 시 401 에러

### 2. 이메일 검증
- Pydantic `EmailStr`로 형식 검증
- 중복 이메일 확인
- 자신의 현재 이메일은 허용

### 3. 권한
- 본인의 이메일만 수정 가능
- `get_current_user` 의존성으로 사용자 확인

## 에러 처리

### 클라이언트 측
```javascript
try {
   const response = await fetch(...);
   
   if (!response.ok) {
      const errorData = await response.json();
      
      if (response.status === 400) {
         setError('이미 사용 중인 이메일입니다.');
      } else if (response.status === 401) {
         // 로그인 페이지로 리다이렉트
         navigate('/login');
      } else {
         setError('이메일 설정에 실패했습니다.');
      }
   }
} catch (error) {
   setError('네트워크 오류가 발생했습니다.');
}
```

## 테스트

### cURL 예시
```bash
# 이메일 설정
curl -X PATCH https://dev.ssafy-playcon.co.kr/auth/setup-email \
  -H "Content-Type: application/json" \
  -b "access_token=YOUR_JWT_TOKEN" \
  -d '{"email": "newuser@example.com"}'
```

### Postman 테스트
1. PATCH 요청 생성
2. URL: `https://dev.ssafy-playcon.co.kr/auth/setup-email`
3. Headers: `Content-Type: application/json`
4. Body (JSON): `{"email": "test@example.com"}`
5. Cookies: 로그인 후 받은 `access_token` 추가
6. Send

## 주의사항

1. **이메일 유일성**: 이메일은 시스템 전체에서 유일해야 함
2. **소셜 로그인 연동**: 동일 이메일로 다른 소셜 로그인 사용 시 같은 계정으로 처리
3. **트랜잭션**: 이메일 업데이트는 트랜잭션으로 처리되어 안전함
4. **캐시**: 사용자 정보 캐싱 시 이메일 업데이트 후 캐시 무효화 필요
