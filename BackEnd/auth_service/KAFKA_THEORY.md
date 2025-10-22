# Kafka 이론 및 구조 설명

## 🎯 핵심 개념 - 우체국 비유

Kafka를 **우체국 시스템**에 비유하면 이해하기 쉽습니다:

```
Producer (발신자)
    ↓ 편지 발송
Kafka Broker (우체국)
    ↓ Topic (우편함/분류함)
    ↓ 편지 보관
Consumer (수신자)
    ↓ 편지 수령
```

---

## 1️⃣ Kafka (Broker) - 우체국 🏢

### 역할
- **메시지 저장소** (Message Broker)
- 메시지를 안전하게 보관
- 여러 발신자와 수신자 연결

### 특징
```
📦 메시지 보관
  - 디스크에 영구 저장 (설정 기간만큼)
  - 전원 꺼져도 메시지 유지
  - 여러 번 읽기 가능

⚡ 고성능
  - 초당 수백만 개 메시지 처리
  - 수평 확장 가능 (서버 추가)

🔒 안정성
  - 메시지 복제본 유지
  - 서버 하나 죽어도 데이터 안전
```

### 실제 구조
```
Kafka Cluster (여러 서버로 구성)
├── Broker 1 (서버 1)
│   ├── Topic A
│   └── Topic B
├── Broker 2 (서버 2)
│   ├── Topic A (복제본)
│   └── Topic C
└── Broker 3 (서버 3)
    └── Topic B (복제본)
```

---

## 2️⃣ Topic - 우편함/분류함 📬

### 역할
- **메시지 분류 단위**
- 같은 종류의 메시지를 모아두는 곳
- 우편함처럼 여러 개 존재 가능

### 비유
```
우체국에 여러 우편함이 있듯이:

우체국 (Kafka)
├── 📬 일반 우편함 (topic: user-events)
├── 📬 택배 보관함 (topic: friend-requests)
├── 📬 등기 우편함 (topic: order-events)
└── 📬 광고 우편함 (topic: notifications)

각 우편함은 독립적으로 운영됩니다!
```

### 인증 서비스 예시
```
Kafka Cluster
├── Topic: "friend-request"
│   - 친구 추가 관련 메시지만
│
├── Topic: "user-registered"
│   - 회원가입 완료 메시지만
│
├── Topic: "login-events"
│   - 로그인 이벤트 로그만
│
└── Topic: "email-notifications"
    - 이메일 발송 요청만
```

### Topic의 구조 (Partition)
```
Topic: "friend-request"
├── Partition 0: [메시지1] [메시지2] [메시지3] ...
├── Partition 1: [메시지4] [메시지5] [메시지6] ...
└── Partition 2: [메시지7] [메시지8] [메시지9] ...

왜 나누나요?
- 병렬 처리 (여러 Consumer가 동시에 읽기)
- 성능 향상
- 부하 분산
```

---

## 3️⃣ Producer - 발신자 ✉️

### 역할
- **메시지를 Kafka에 발행(전송)**
- 특정 Topic에 메시지 보냄
- "난 이 우편함에 편지 넣을래!" 하는 역할

### 동작 방식
```python
# Producer의 일

# 1단계: 메시지 생성
message = {
    "event_type": "friend_request",
    "user_id": "user123",
    "friend_id": "user456",
    "timestamp": "2024-10-22T12:00:00"
}

# 2단계: Topic 지정
topic = "friend-request"

# 3단계: Kafka로 전송
kafka.send(topic, message)

# 4단계: 확인 (선택)
# "메시지가 잘 전달됐나요?" 확인 가능
```

### 인증 서비스에서 Producer
```python
# 친구 요청 API
@router.post("/friend/request")
async def send_friend_request(user_id, friend_id):
    # Producer 역할 시작 📤
    
    # 1. 메시지 만들기
    message = {
        "event_type": "friend_request",
        "user_id": user_id,
        "friend_id": friend_id
    }
    
    # 2. Kafka Topic에 발행
    await producer.send(
        topic="friend-request",  # 이 우편함에
        value=message            # 이 편지를 넣어줘
    )
    
    # 3. 즉시 응답 (편지만 넣고 끝!)
    return {"status": "pending"}  # "접수했어요!"
```

### Producer의 책임
```
✅ 해야 할 것:
- 메시지 생성
- Topic 지정
- Kafka로 전송
- 전송 실패 시 재시도

❌ 하지 않는 것:
- 메시지 처리 (그건 Consumer가 함)
- 결과 기다리기 (Fire and Forget)
- 비즈니스 로직
```

---

## 4️⃣ Consumer - 수신자 📨

### 역할
- **Topic에서 메시지를 읽어서 처리**
- "이 우편함에서 편지 꺼내서 읽을래!" 하는 역할
- 실제 일을 하는 곳

### 동작 방식
```python
# Consumer의 일

# 1단계: 구독할 Topic 지정
consumer.subscribe(["friend-request"])

# 2단계: 계속 메시지 듣기 (무한 루프)
while True:
    # 3단계: 메시지 도착하면 읽기
    message = consumer.poll()
    
    # 4단계: 메시지 처리
    if message:
        process_friend_request(message)
        
    # 5단계: "이 메시지 처리했어요" 확인
    consumer.commit()
```

### 인증 서비스에서 Consumer
```python
# Consumer 설정
consumer = KafkaConsumer(
    "friend-request",  # 이 우편함을 계속 확인할게!
    group_id="auth-service-group"
)

# 메시지 처리 루프
async def start_consumer():
    while True:
        # 메시지 기다리기
        messages = await consumer.poll()
        
        for message in messages:
            # 📨 메시지 도착!
            data = message.value
            
            # 실제 처리
            user_id = data["user_id"]
            friend_id = data["friend_id"]
            
            # 1. DB에 저장
            await db.create_friend_request(user_id, friend_id)
            
            # 2. 알림 발송
            await send_notification(friend_id, "친구 요청이 왔어요")
            
            # 3. 추천 알고리즘 업데이트
            await update_recommendations(user_id, friend_id)
```

### Consumer의 책임
```
✅ 해야 할 것:
- Topic 구독
- 메시지 읽기
- 메시지 처리 (비즈니스 로직)
- 처리 완료 확인 (Commit)

❌ 하지 않는 것:
- 메시지 생성 (그건 Producer가 함)
- 다른 Topic에 간섭
```

---

## 5️⃣ Consumer Group - 팀으로 일하기 👥

### 개념
- **같은 일을 하는 Consumer들의 그룹**
- 팀으로 일하면 빠르게 처리 가능

### 작동 방식
```
Topic: "friend-request"
├── Partition 0 → Consumer 1 담당
├── Partition 1 → Consumer 2 담당
└── Partition 2 → Consumer 3 담당

같은 Group의 Consumer들이 분업!
```

### 예시
```python
# Consumer Group: "auth-service-group"

# Consumer 1 (서버 1)
consumer1 = KafkaConsumer(
    "friend-request",
    group_id="auth-service-group"  # 같은 그룹!
)

# Consumer 2 (서버 2)
consumer2 = KafkaConsumer(
    "friend-request",
    group_id="auth-service-group"  # 같은 그룹!
)

# Consumer 3 (서버 3)
consumer3 = KafkaConsumer(
    "friend-request",
    group_id="auth-service-group"  # 같은 그룹!
)

# 결과:
# - 메시지가 3명에게 분산됨
# - 3배 빠르게 처리!
# - 한 명이 죽으면 다른 사람이 대신 처리
```

---

## 🔄 전체 흐름 예시: 친구 추가

### 시나리오
사용자 A가 사용자 B에게 친구 추가 요청

```
┌─────────────────────────────────────────────────────────────┐
│ 1️⃣ Client Request                                           │
│    POST /api/auth/friend/request                            │
│    { "user_id": "A", "friend_id": "B" }                     │
└─────────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────────┐
│ 2️⃣ Producer (Auth Service)                                  │
│                                                             │
│    message = {                                              │
│        "event_type": "friend_request",                      │
│        "user_id": "A",                                      │
│        "friend_id": "B",                                    │
│        "timestamp": "2024-10-22T12:00:00"                   │
│    }                                                        │
│                                                             │
│    producer.send(                                           │
│        topic="friend-request",  ← Topic 지정                │
│        value=message                                        │
│    )                                                        │
│                                                             │
│    return {"status": "pending"}  ← 즉시 응답!               │
└─────────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────────┐
│ 3️⃣ Kafka Broker                                             │
│                                                             │
│    Topic: "friend-request"                                  │
│    ├── Partition 0: [메시지1] [메시지2]                      │
│    ├── Partition 1: [우리 메시지] ← 여기 저장됨              │
│    └── Partition 2: [메시지3]                               │
│                                                             │
│    💾 디스크에 안전하게 저장                                  │
│    ⏰ 7일간 보관 (설정 가능)                                 │
└─────────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────────┐
│ 4️⃣ Consumer (Friend Service - 백그라운드 실행 중)            │
│                                                             │
│    while True:  # 계속 대기 중                               │
│        messages = consumer.poll()                           │
│                                                             │
│        for message in messages:                             │
│            # 📨 메시지 도착!                                 │
│            data = message.value                             │
│            # {                                              │
│            #   "event_type": "friend_request",              │
│            #   "user_id": "A",                              │
│            #   "friend_id": "B"                             │
│            # }                                              │
│                                                             │
│            # 처리 시작                                       │
│            await handle_friend_request(data)                │
└─────────────────────────────────────────────────────────────┘
                    ↓
┌─────────────────────────────────────────────────────────────┐
│ 5️⃣ 실제 처리 (Service Layer)                                │
│                                                             │
│    async def handle_friend_request(data):                   │
│        # 1. 유효성 검증                                      │
│        user = await db.get_user("A")                        │
│        friend = await db.get_user("B")                      │
│                                                             │
│        # 2. DB에 저장                                        │
│        await db.create_friend_request(                      │
│            from_user="A",                                   │
│            to_user="B",                                     │
│            status="pending"                                 │
│        )                                                    │
│                                                             │
│        # 3. 알림 발송                                        │
│        await notification_service.send_push(                │
│            user_id="B",                                     │
│            message="A님이 친구 요청을 보냈습니다"             │
│        )                                                    │
│                                                             │
│        # 4. 추천 알고리즘 업데이트                            │
│        await recommendation_service.update("A", "B")        │
│                                                             │
│        # 5. 분석 데이터 수집                                 │
│        await analytics_service.track({                      │
│            "event": "friend_request_sent",                  │
│            "user_id": "A",                                  │
│            "friend_id": "B"                                 │
│        })                                                   │
│                                                             │
│        logger.info("친구 요청 처리 완료!")                    │
└─────────────────────────────────────────────────────────────┘
```

---

## 🤔 왜 이렇게 복잡하게 하나요?

### ❌ Kafka 없이 (동기 처리)
```python
@router.post("/friend/request")
async def send_friend_request(user_id, friend_id):
    # 1. DB 저장 (0.5초)
    await db.create_request(user_id, friend_id)
    
    # 2. 알림 발송 (1초) - 외부 API 느림
    await send_notification(friend_id)
    
    # 3. 추천 업데이트 (2초) - 복잡한 계산
    await update_recommendations(user_id, friend_id)
    
    # 4. 분석 데이터 (0.5초)
    await track_analytics(user_id, friend_id)
    
    # 총 4초 후에 응답! 😱
    return {"status": "success"}

# 문제점:
# - 사용자가 4초 동안 대기
# - 알림 발송 실패 시 전체 실패
# - 서버에 부하 집중
```

### ✅ Kafka 사용 (비동기 처리)
```python
@router.post("/friend/request")
async def send_friend_request(user_id, friend_id):
    # Kafka에 메시지만 발행
    await producer.send("friend-request", {
        "user_id": user_id,
        "friend_id": friend_id
    })
    
    # 0.05초 만에 즉시 응답! 🚀
    return {"status": "pending"}

# 백그라운드에서 Consumer가 처리
# - 사용자는 즉시 응답 받음
# - 알림 발송 실패해도 재시도 가능
# - 부하 분산
# - 실패한 메시지만 재처리 가능

# 장점:
# 🚀 빠른 응답 (40ms vs 4초)
# 🔄 재시도 가능
# 📊 부하 분산
# 🛡️ 장애 격리
```

---

## 📊 비교표: 동기 vs 비동기 (Kafka)

| 항목 | 동기 처리 | Kafka 비동기 |
|------|----------|-------------|
| **응답 속도** | 느림 (모든 작업 완료 후) | 빠름 (즉시) |
| **장애 처리** | 하나 실패 시 전체 실패 | 격리됨 |
| **재시도** | 어려움 | 쉬움 |
| **부하** | 한 곳에 집중 | 분산 |
| **확장성** | 제한적 | 높음 |
| **구현 복잡도** | 단순 | 복잡 |

---

## 🎯 Kafka 용어 정리

### 필수 용어
```
🏢 Kafka Broker
   → 메시지 저장소 서버

📬 Topic
   → 메시지 분류 단위 (우편함)

📤 Producer
   → 메시지 발행자

📥 Consumer
   → 메시지 수신자

👥 Consumer Group
   → 같은 일 하는 Consumer들의 팀

📂 Partition
   → Topic을 나눈 단위 (병렬 처리용)

📍 Offset
   → 메시지 위치 번호 (0, 1, 2, 3...)
   → "나 지금 5번까지 읽었어!"
```

### 추가 용어
```
💾 Log
   → 메시지가 저장되는 파일

🔄 Replication
   → 메시지 복제본 (백업)

🎯 Leader/Follower
   → Partition의 주 서버/백업 서버

⏰ Retention
   → 메시지 보관 기간 (예: 7일)

🔑 Key
   → 같은 Key는 같은 Partition으로 (순서 보장)
```

---

## 🚀 실전 예시: 인증 서비스

### Topic 설계
```
인증 서비스에서 사용할 Topic들:

1. friend-request          # 친구 요청
2. user-registered         # 회원가입 완료
3. login-events           # 로그인 이벤트
4. password-reset         # 비밀번호 재설정
5. email-verification     # 이메일 인증
```

### Producer 위치
```python
# api/routes.py에서 Producer 사용

# 친구 요청 → Kafka
@router.post("/friend/request")
async def friend_request(user_id, friend_id):
    await producer.send("friend-request", {...})
    return {"status": "pending"}

# 회원가입 → 일부 Kafka (하이브리드)
@router.post("/register")
async def register(user_data):
    # 즉시: DB 저장 (동기)
    user = await db.create_user(user_data)
    
    # 나중에: 환영 이메일, 추천 친구 (비동기)
    await producer.send("user-registered", {"user_id": user.id})
    
    return {"user_id": user.id}
```

### Consumer 위치
```python
# consumer/friend_consumer.py

class FriendRequestConsumer:
    def __init__(self):
        self.consumer = KafkaConsumer(
            "friend-request",
            group_id="auth-service-group"
        )
    
    async def start(self):
        while True:
            messages = await self.consumer.poll()
            for message in messages:
                await self.process(message)
    
    async def process(self, message):
        # Service 호출
        await friend_service.process_friend_request(
            message["user_id"],
            message["friend_id"]
        )
```

---

## 💡 핵심 요약

### Kafka = 메시지 중개소
```
Producer (발신자)
    ↓ 메시지 발행
Kafka (우체국)
    ↓ Topic (우편함)에 보관
Consumer (수신자)
    ↓ 메시지 읽고 처리
```

### 각자의 역할
```
🏢 Kafka: 메시지 안전하게 보관
📬 Topic: 메시지 종류별로 분류
📤 Producer: 메시지 만들어서 발행
📥 Consumer: 메시지 읽어서 처리
```

### 왜 사용?
```
⚡ 빠른 응답
🔄 재시도 가능
📊 부하 분산
🛡️ 장애 격리
📈 확장 쉬움
```

---

## 📚 다음 학습 추천

1. **Kafka 설치 및 실습**
   - Docker로 Kafka 띄우기
   - Topic 생성해보기
   
2. **메시지 스키마 설계**
   - Pydantic으로 메시지 정의
   - 버전 관리
   
3. **고급 기능**
   - Transaction (원자성)
   - Exactly-Once Semantics
   - Stream Processing (실시간 처리)

