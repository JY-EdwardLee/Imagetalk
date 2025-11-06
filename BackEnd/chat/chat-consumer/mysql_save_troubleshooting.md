# MySQL 저장 실패 문제 해결 가이드

## 1. MySQL 테이블 상태 확인

### 현재 테이블 구조 확인
```sql
SHOW CREATE TABLE canvas_layer_objects;
```

**확인 사항:**
- `AUTO_INCREMENT`가 있는지 확인
- 있으면 제거 필요!

### AUTO_INCREMENT 제거
```sql
ALTER TABLE canvas_layer_objects 
MODIFY COLUMN canvas_layer_object_id BIGINT NOT NULL;
```

**확인:**
```sql
SHOW CREATE TABLE canvas_layer_objects;
-- "AUTO_INCREMENT"가 없어야 함
```

## 2. 기존 데이터 확인

### 최대 ID 확인
```sql
SELECT MAX(canvas_layer_object_id) as max_id 
FROM canvas_layer_objects;
```

### Redis 초기값 확인
Redis에서 해당 레이어의 next_id 확인:
```bash
# Redis CLI
GET canvas:{canvas_id}:layers:{layer_id}:next_id
```

**문제:** Redis next_id가 MySQL 최대값보다 작으면 ID 충돌 발생!

**해결:** Redis 값 조정하거나 MySQL 최대값으로 Redis 초기화

## 3. Kafka Consumer 로그 확인

다음 로그를 확인하세요:

### 성공 로그
```
🔍 MySQL 저장 시도: canvas_id=X, layer_id=Y, object_id=Z
✅ 캔버스 객체 MySQL 저장 완료
```

### 실패 로그
```
❌ 캔버스 객체 MySQL 저장 실패: [에러 메시지]
❌ 저장 시도한 데이터: canvas_id=X, layer_id=Y, object_id=Z
```

### 주요 에러 유형

#### A. AUTO_INCREMENT 에러
```
❌ AUTO_INCREMENT 또는 ID 충돌 문제 가능성!
```
**해결:** 위의 ALTER TABLE 실행

#### B. Duplicate Entry 에러
```
Duplicate entry 'X' for key 'PRIMARY'
```
**원인:** 이미 같은 ID가 존재
**해결:** Redis next_id를 MySQL 최대값보다 크게 설정

#### C. ID 누락 에러
```
⚠️ canvas_layer_object_id가 없음
```
**원인:** Kafka 메시지에 ID가 전달되지 않음
**확인:** Kafka producer 로그 확인

## 4. 테스트 방법

### 1. 직접 MySQL에 INSERT 테스트
```sql
INSERT INTO canvas_layer_objects 
(canvas_layer_object_id, canvas_layer_id, object_type, x, y, z_index)
VALUES (999999, 1, 'PEN', 100, 200, 0);
```

**성공하면:** 테이블 구조는 정상
**실패하면:** 에러 메시지 확인

### 2. Kafka 메시지 확인
Kafka consumer 로그에서:
- `canvas_object_created` 이벤트 수신 여부
- `canvas_layer_object_id` 포함 여부

## 5. 즉시 확인할 것

1. **테이블 AUTO_INCREMENT 제거 여부**
   ```sql
   SHOW CREATE TABLE canvas_layer_objects;
   ```

2. **Kafka Consumer 로그 확인**
   - 에러 메시지 전체 확인
   - `❌ 캔버스 객체 MySQL 저장 실패` 뒤의 상세 에러

3. **MySQL 직접 저장 테스트**
   - 위의 INSERT 쿼리로 테스트

