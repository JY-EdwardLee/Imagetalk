# 올바른 레이어 구조

## 📐 정확한 아키텍처 흐름

### 비동기 처리 전체 흐름

```
[Client 요청]
     ↓
┌─────────────────────────────────────────────────┐
│  1️⃣ Controller (API Router)                     │
│  - 요청 받기                                     │
│  - 유효성 검증 (간단한 것만)                      │
│  - 응답 반환                                     │
└─────────────────────────────────────────────────┘
     ↓ (비동기 처리 필요 시)
┌─────────────────────────────────────────────────┐
│  2️⃣ Producer (메시지 발행자)                     │
│  - Kafka로 메시지 발행만 담당                     │
│  - 비즈니스 로직 없음                            │
└─────────────────────────────────────────────────┘
     ↓ Kafka Topic
┌─────────────────────────────────────────────────┐
│  3️⃣ Consumer (메시지 수신자)                     │
│  - Kafka에서 메시지 수신                         │
│  - Service 레이어로 전달                         │
└─────────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────────────────┐
│  4️⃣ Service (비즈니스 로직)                      │
│  - 실제 비즈니스 로직 처리                       │
│  - DB 저장, 외부 API 호출 등                     │
└─────────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────────────────┐
│  5️⃣ Repository/Model (데이터 레이어)            │
│  - DB 접근                                      │
└─────────────────────────────────────────────────┘
```

## 🎯 각 레이어의 역할

### ✅ 올바른 책임 분리

```python
# ============================================
# 1️⃣ Controller (routes.py) - 요청/응답만
# ============================================
@router.post("/friend/request")
async def send_friend_request(user_id: str, friend_id: str):
    """
    역할:
    - 요청 받기
    - 간단한 유효성 검증 (형식, 필수값)
    - Producer에게 전달
    - 응답 반환
    
    ❌ 하지 않는 것:
    - 비즈니스 로직
    - DB 접근
    - 복잡한 검증
    """
    # 간단한 검증만
    if user_id == friend_id:
        raise HTTPException(400, "본인에게 요청 불가")
    
    # Producer에게 전달
    success = await friend_producer.send_friend_request(user_id, friend_id)
    
    if not success:
        raise HTTPException(500, "요청 전송 실패")
    
    return {"status": "pending", "message": "요청 처리 중"}


# ============================================
# 2️⃣ Producer (producer/friend_producer.py) - 메시지 발행만
# ============================================
class FriendRequestProducer:
    """
    역할:
    - Kafka로 메시지 발행만
    - 메시지 직렬화
    - 재시도 처리 (메시지 발행 실패 시)
    
    ❌ 하지 않는 것:
    - 비즈니스 로직
    - DB 접근
    - 데이터 검증
    """
    async def send_friend_request(self, user_id: str, friend_id: str):
        message = {
            "event_type": "friend_request",
            "user_id": user_id,
            "friend_id": friend_id,
            "timestamp": datetime.now().isoformat()
        }
        
        # 메시지 발행만!
        await self.producer.send_and_wait(self.topic, value=message)
        return True


# ============================================
# 3️⃣ Consumer (consumer/friend_consumer.py) - 메시지 수신 & 라우팅
# ============================================
class FriendRequestConsumer:
    """
    역할:
    - Kafka에서 메시지 수신
    - 메시지 역직렬화
    - 적절한 Service로 라우팅
    - 에러 처리 (재시도, DLQ)
    
    ❌ 하지 않는 것:
    - 비즈니스 로직 (최소한만)
    - 직접 DB 접근 (Service를 통해)
    """
    async def process_message(self, message):
        event_type = message.get("event_type")
        
        # 핸들러로 라우팅만
        handler = self.handlers.get(event_type)
        if handler:
            await handler(message)


# 핸들러 - Service 호출
async def handle_friend_request(message: Dict[str, Any]):
    """
    Consumer의 핸들러
    - Service를 호출하여 실제 비즈니스 로직 실행
    """
    user_id = message.get("user_id")
    friend_id = message.get("friend_id")
    
    # Service에 위임! ⭐
    await friend_service.process_friend_request(user_id, friend_id)


# ============================================
# 4️⃣ Service (service/friend_service.py) - 비즈니스 로직
# ============================================
class FriendService:
    """
    역할:
    - 실제 비즈니스 로직
    - 복잡한 검증
    - 여러 Repository 조합
    - 트랜잭션 관리
    - 외부 서비스 호출
    """
    def __init__(self, friend_repo, user_repo, notification_service):
        self.friend_repo = friend_repo
        self.user_repo = user_repo
        self.notification_service = notification_service
    
    async def process_friend_request(self, user_id: str, friend_id: str):
        """실제 비즈니스 로직"""
        
        # 1. 상세 검증
        user = await self.user_repo.get_by_id(user_id)
        friend = await self.user_repo.get_by_id(friend_id)
        
        if not user or not friend:
            raise ValueError("사용자를 찾을 수 없음")
        
        # 이미 친구인지 확인
        if await self.friend_repo.are_friends(user_id, friend_id):
            raise ValueError("이미 친구입니다")
        
        # 중복 요청 확인
        existing = await self.friend_repo.get_pending_request(user_id, friend_id)
        if existing:
            raise ValueError("이미 요청을 보냈습니다")
        
        # 2. DB에 저장
        request = await self.friend_repo.create_request(
            from_user_id=user_id,
            to_user_id=friend_id,
            status="pending"
        )
        
        # 3. 알림 발송
        await self.notification_service.send_friend_request_notification(
            to_user_id=friend_id,
            from_user_name=user.name,
            request_id=request.id
        )
        
        # 4. 추가 로직 (추천 알고리즘 업데이트 등)
        await self.update_recommendation_graph(user_id, friend_id)
        
        return request


# ============================================
# 5️⃣ Repository (repository/friend_repository.py) - DB 접근
# ============================================
class FriendRepository:
    """
    역할:
    - DB CRUD 작업만
    - 쿼리 실행
    
    ❌ 하지 않는 것:
    - 비즈니스 로직
    - 검증
    """
    async def create_request(self, from_user_id, to_user_id, status):
        query = """
            INSERT INTO friend_requests (from_user_id, to_user_id, status)
            VALUES (:from_user_id, :to_user_id, :status)
        """
        result = await self.db.execute(query, {
            "from_user_id": from_user_id,
            "to_user_id": to_user_id,
            "status": status
        })
        return result
    
    async def are_friends(self, user_id1, user_id2):
        query = """
            SELECT 1 FROM friendships
            WHERE (user_id1 = :uid1 AND user_id2 = :uid2)
               OR (user_id1 = :uid2 AND user_id2 = :uid1)
        """
        result = await self.db.fetch_one(query, {"uid1": user_id1, "uid2": user_id2})
        return result is not None
```

## ❌ 잘못된 예시 - Service 없이 Consumer에 비즈니스 로직

```python
# 🚫 나쁜 예: Consumer에 비즈니스 로직
async def handle_friend_request(message):
    user_id = message["user_id"]
    friend_id = message["friend_id"]
    
    # ❌ Consumer에서 직접 DB 접근
    user = await db.query("SELECT * FROM users WHERE id = ?", user_id)
    friend = await db.query("SELECT * FROM users WHERE id = ?", friend_id)
    
    # ❌ Consumer에서 비즈니스 로직
    if user and friend:
        # ❌ 복잡한 검증
        if await db.query("SELECT * FROM friendships WHERE ..."):
            return
        
        # ❌ 직접 DB 저장
        await db.execute("INSERT INTO friend_requests ...")
        
        # ❌ 알림 발송
        await send_push_notification(...)

# 문제점:
# 1. Consumer가 너무 많은 책임
# 2. 테스트 어려움
# 3. 재사용 불가 (다른 곳에서 같은 로직 필요 시 중복)
# 4. 동기 API에서 같은 로직 필요 시 복붙해야 함
```

## ✅ 올바른 예시 - Service 레이어 분리

```python
# ✅ 좋은 예: Consumer는 라우팅만
async def handle_friend_request(message):
    user_id = message["user_id"]
    friend_id = message["friend_id"]
    
    # Service에 위임 ⭐
    await friend_service.process_friend_request(user_id, friend_id)

# Service에 비즈니스 로직
class FriendService:
    async def process_friend_request(self, user_id, friend_id):
        # 모든 비즈니스 로직이 여기에
        # ...

# 장점:
# 1. Consumer는 메시지 처리만 집중
# 2. Service 로직 재사용 가능
# 3. 테스트 쉬움
# 4. 동기 API에서도 같은 Service 사용 가능!

# 예: 동기 API에서도 같은 Service 사용
@router.post("/friend/request/sync")  # 즉시 처리 버전
async def send_friend_request_sync(user_id: str, friend_id: str):
    # 같은 Service 재사용! ⭐
    request = await friend_service.process_friend_request(user_id, friend_id)
    return {"request_id": request.id}
```

## 📁 권장 디렉토리 구조

```
auth_service/
├── api/
│   ├── __init__.py
│   └── routes.py              # 1️⃣ Controller
│
├── producer/
│   ├── __init__.py
│   └── friend_producer.py     # 2️⃣ Producer (메시지 발행만)
│
├── consumer/
│   ├── __init__.py
│   └── friend_consumer.py     # 3️⃣ Consumer (메시지 수신 & 라우팅)
│
├── service/                   # ⭐ 이게 핵심!
│   ├── __init__.py
│   ├── auth_service.py        # 인증 비즈니스 로직
│   ├── friend_service.py      # 친구 비즈니스 로직
│   └── notification_service.py # 알림 비즈니스 로직
│
├── repository/                # 5️⃣ Repository (DB 접근)
│   ├── __init__.py
│   ├── user_repository.py
│   └── friend_repository.py
│
├── models/                    # 데이터 모델
│   ├── __init__.py
│   ├── user.py
│   └── friend_request.py
│
└── config.py
```

## 🔄 전체 흐름 예시 (친구 추가)

### 비동기 처리 흐름

```python
# ============================================
# Step 1: Client → Controller
# ============================================
POST /api/auth/friend/request
{
    "user_id": "user123",
    "friend_id": "user456"
}

# routes.py
@router.post("/friend/request")
async def send_friend_request(user_id: str, friend_id: str):
    # 간단한 검증만
    if user_id == friend_id:
        raise HTTPException(400, "본인에게 요청 불가")
    
    # Producer로 전달
    await friend_producer.send_friend_request(user_id, friend_id)
    
    return {"status": "pending"}  # 즉시 응답


# ============================================
# Step 2: Controller → Producer → Kafka
# ============================================
# producer/friend_producer.py
async def send_friend_request(self, user_id, friend_id):
    message = {
        "event_type": "friend_request",
        "user_id": user_id,
        "friend_id": friend_id
    }
    await self.producer.send_and_wait("friend-topic", value=message)


# ============================================
# Step 3: Kafka → Consumer
# ============================================
# consumer/friend_consumer.py
async def process_message(self, message):
    event_type = message["event_type"]
    
    if event_type == "friend_request":
        await handle_friend_request(message)


# ============================================
# Step 4: Consumer → Service
# ============================================
async def handle_friend_request(message):
    user_id = message["user_id"]
    friend_id = message["friend_id"]
    
    # Service 호출 ⭐
    await friend_service.process_friend_request(user_id, friend_id)


# ============================================
# Step 5: Service → Repository → DB
# ============================================
# service/friend_service.py
async def process_friend_request(self, user_id, friend_id):
    # 비즈니스 로직
    user = await self.user_repo.get_by_id(user_id)
    friend = await self.user_repo.get_by_id(friend_id)
    
    # 검증
    if await self.friend_repo.are_friends(user_id, friend_id):
        raise ValueError("이미 친구")
    
    # 저장
    request = await self.friend_repo.create_request(user_id, friend_id)
    
    # 알림
    await self.notification_service.notify(friend_id, "친구 요청")
    
    return request
```

## 🎯 핵심 정리

### ✅ 맞는 이해

> "컨트롤러에서 요청을 받고, 비동기 처리는 Producer/Consumer로 보낸다"

### ⭐ 보완 필요

> "컨트롤러 → Producer → Kafka → Consumer → **Service** → Repository"
> 
> **Service 레이어가 실제 비즈니스 로직을 담당합니다!**

### 각 레이어 한 줄 요약

1. **Controller**: 요청/응답 처리, 라우팅
2. **Producer**: Kafka 메시지 발행만
3. **Consumer**: Kafka 메시지 수신 & Service 호출
4. **Service**: 비즈니스 로직 (진짜 일하는 곳) ⭐
5. **Repository**: DB CRUD만

## 🤔 왜 Service를 분리하나요?

### Service 없이 Consumer에 다 넣으면?

```python
# ❌ 나쁜 구조
Consumer
  ├── Kafka 메시지 처리
  ├── 비즈니스 로직
  ├── DB 접근
  └── 알림 발송

# 문제:
# 1. Consumer가 너무 비대해짐
# 2. 동기 API에서 로직 재사용 불가
# 3. 테스트 어려움
# 4. 책임이 불명확
```

### Service 분리하면?

```python
# ✅ 좋은 구조
Consumer
  └── Service 호출만

Service
  ├── 비즈니스 로직
  ├── 검증
  └── Repository 조합

Repository
  └── DB 접근만

# 장점:
# 1. 각자 역할이 명확
# 2. Service 재사용 가능 (동기 API에서도 사용)
# 3. 테스트 쉬움 (Service만 테스트)
# 4. 유지보수 쉬움
```

## 실전 예시: 동기 vs 비동기에서 Service 재사용

```python
# ============================================
# Service (한 번만 작성)
# ============================================
class FriendService:
    async def process_friend_request(self, user_id, friend_id):
        # 비즈니스 로직
        # ...
        return request


# ============================================
# 비동기 API (Kafka 사용)
# ============================================
@router.post("/friend/request")
async def send_friend_request_async(user_id: str, friend_id: str):
    # Producer로 전달
    await friend_producer.send_friend_request(user_id, friend_id)
    return {"status": "pending"}

# Consumer에서
async def handle_friend_request(message):
    # Service 재사용 ⭐
    await friend_service.process_friend_request(
        message["user_id"],
        message["friend_id"]
    )


# ============================================
# 동기 API (즉시 처리)
# ============================================
@router.post("/friend/request/immediate")
async def send_friend_request_sync(user_id: str, friend_id: str):
    # 같은 Service 재사용! ⭐
    request = await friend_service.process_friend_request(user_id, friend_id)
    return {"request_id": request.id}


# ✅ 비즈니스 로직이 중복되지 않음!
# ✅ 동기/비동기 방식만 다를 뿐, 로직은 동일
```

## 결론

**정확한 이해:**

```
Controller (요청 받기)
    ↓
Producer (메시지 발행)
    ↓ Kafka
Consumer (메시지 수신)
    ↓
Service (비즈니스 로직) ⭐ 이게 핵심!
    ↓
Repository (DB 접근)
```

**핵심:**
- Producer/Consumer는 **메시지 전달자 역할**만
- Service가 **실제 일하는 곳**
- 이렇게 분리해야 재사용 가능하고 테스트 쉬움!

