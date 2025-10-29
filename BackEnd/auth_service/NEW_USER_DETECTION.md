# 신규 회원 감지 기능

## 개요
소셜 로그인 시 첫 로그인(회원가입)인지 기존 회원의 로그인인지 구분하는 기능이 구현되었습니다.

## 백엔드 구현

### 1. UserService 수정
`get_or_create_*` 메서드가 `(User, bool)` 튜플을 반환하도록 수정:

```python
@staticmethod
def get_or_create_google_user(db: Session, google_user_info: Dict) -> Tuple[User, bool]:
    """
    Returns:
        Tuple[User, bool]: (사용자 객체, 신규 생성 여부)
    """
    user = UserRepository.get_by_email(db, email)
    
    if user:
        return user, False  # 기존 회원
    
    # 신규 회원 생성
    new_user = User(...)
    db.add(new_user)
    db.commit()
    
    return new_user, True  # 신규 회원
```

### 2. LoginResponse 스키마 수정
`is_new_user` 필드 추가:

```python
class LoginResponse(BaseModel):
    """로그인 응답 (HttpOnly Cookie 사용)"""
    user: UserResponse
    is_new_user: bool = False  # 신규 회원 여부
    message: str = "로그인 성공"
```

### 3. API 엔드포인트 수정
Google과 Kakao 로그인 엔드포인트에서 `is_new_user` 플래그 반환:

```python
@router.post("/google/token", response_model=LoginResponse)
async def google_token(...):
    # 사용자 조회 또는 생성
    user, is_new_user = UserService.get_or_create_google_user(db, google_user_info)
    
    # 응답에 is_new_user 포함
    return LoginResponse(
        user=UserResponse(...),
        is_new_user=is_new_user
    )
```

## 프론트엔드 활용

### SocialCallback.jsx
백엔드 응답의 `is_new_user` 필드를 확인하여 분기 처리:

```javascript
const data = await response.json();

// 사용자 정보 저장
setUser(data.user);
setAuthenticated(true);

// 신규 회원이면 이메일 설정 페이지로 이동
if (data.is_new_user) {
   setStatus('new_user');
} else {
   setStatus('ok');
}
```

### 플로우

#### 신규 회원 (is_new_user: true)
1. 소셜 로그인 완료
2. 백엔드에서 DB에 신규 사용자 생성
3. `is_new_user: true` 응답
4. 프론트엔드에서 `/setup-email` 페이지로 이동
5. 추가 정보 입력 (선택사항)

#### 기존 회원 (is_new_user: false)
1. 소셜 로그인 완료
2. 백엔드에서 DB에서 기존 사용자 조회
3. `is_new_user: false` 응답
4. 프론트엔드에서 `/chatlist` 페이지로 바로 이동

## API 응답 예시

### 신규 회원
```json
{
  "user": {
    "user_id": 123,
    "email": "newuser@example.com",
    "name": "홍길동",
    "nickname": "홍길동",
    "language": "Korean",
    "profile_image": "https://...",
    "social_provider": "kakao"
  },
  "is_new_user": true,
  "message": "로그인 성공"
}
```

### 기존 회원
```json
{
  "user": {
    "user_id": 45,
    "email": "existinguser@example.com",
    "name": "김철수",
    "nickname": "철수",
    "language": "Korean",
    "profile_image": "https://...",
    "social_provider": "google"
  },
  "is_new_user": false,
  "message": "로그인 성공"
}
```

## 활용 사례

### 1. 웰컴 메시지
신규 회원에게만 환영 메시지 표시

### 2. 온보딩 플로우
신규 회원에게 서비스 사용법 안내

### 3. 추가 정보 수집
신규 회원에게만 프로필 설정 페이지 표시

### 4. 분석
신규 가입자와 재방문자 통계 수집

## 주의사항

1. **이메일 기준**: 동일한 이메일로 다른 소셜 로그인 사용 시 기존 회원으로 처리
2. **타이밍**: DB 조회 시점에 결정되므로 동시 요청 시 경합 조건 가능성 있음
3. **캐싱**: 사용자 정보는 캐싱하지 않으므로 매번 DB 조회
