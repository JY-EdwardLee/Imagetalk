## 미디어파일 저장 로직 설계

### FastAPI RESTapi 서버
1. 미디어파일 저장 로직 (EC2)
2. Producer
    - 저장 메타데이터 message를 Kafka로 전송
    - job pending 상태로 DB에 메타데이터 저장

### Kafka Consumer
1. Kafka에서 메시지 수신
2. 메시지 처리
    - job processing 상태로 DB에 메타데이터 업데이트
    - 미디어파일 처리 로직
    - job success 상태로 DB에 메타데이터 업데이트
        ※ 실패하면 job failed 상태로 DB에 메타데이터 업데이트