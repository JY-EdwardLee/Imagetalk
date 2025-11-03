"""
Kafka 설정
==========

Kafka 관련 모든 설정을 정의합니다.
"""

from dotenv import load_dotenv
import os
from pathlib import Path

# 이 서비스 루트(.env) 명시적으로 로드
load_dotenv(Path(__file__).parent.parent / ".env")

# Kafka 브로커 설정
# - 기본값: 로컬 Kafka (localhost:9093)
# - .env로 오버라이드 가능
# - 배포 환경: infra_kafka:9092 (Jenkins Credentials에서 환경 변수로 설정)
KAFKA_BROKER_URL = os.getenv('KAFKA_BROKER_URL', 'localhost:9093')

# Kafka 토픽 설정
# ================
# 인프라팀 참고: 각 토픽의 역할과 사용 목적

# 1. 채팅 메시지 토픽
# - 용도: 실제 채팅 메시지 저장 (DB 영구 보존용)
# - 소비자: chat-consumer (MySQL messages 테이블에 저장)
# - 예시: "안녕하세요", "좋은 하루 되세요" 등
KAFKA_TOPIC_CHAT = 'chat-messages'

# 2. 사용자 이벤트 토픽  
# - 용도: 사용자 행동 이벤트 (실시간 알림용)
# - 소비자: 알림 서비스, 실시간 상태 업데이트
# - 이벤트 타입:
#   * user_joined: "??님이 입장했습니다"
#   * user_left: "??님이 나갔습니다" 
#   * user_invited: "??님이 초대되었습니다"
#   * user_kicked: "??님이 강퇴되었습니다"
KAFKA_TOPIC_USER_EVENTS = 'user-events'

# 3. 캔버스 이벤트 토픽
# - 용도: 캔버스 객체 생성/수정/삭제, 레이어 토글 등
# - 소비자: chat-consumer (MySQL canvas 테이블에 저장)
# - 이벤트 타입:
#   * canvas_object_created: "객체 생성"
#   * canvas_object_updated: "객체 수정"
#   * canvas_object_deleted: "객체 삭제"
#   * canvas_layer_toggled: "레이어 표시/숨김"
KAFKA_TOPIC_CANVAS = 'canvas-events'

# Kafka Admin Client 설정
KAFKA_ADMIN_CLIENT_ID = 'chat_admin_client'

# 4. 미디어 업로드 완료 토픽 (media-producer 발행)
# - 용도: 파일 저장 완료 및 file_url 통지
# - 소비자: chat-producer (캔버스 생성 및 최종 브로드캐스트)
KAFKA_TOPIC_MEDIA = os.getenv('KAFKA_TOPIC_MEDIA', 'media-producer-topic')

# 5. 채팅 메시지 처리 완료 응답 토픽 (chat-consumer 발행)
# - 용도: chat-consumer가 메시지 저장 완료 후 chat-producer로 응답
# - 소비자: chat-producer (최종 Socket.IO 브로드캐스트)
KAFKA_TOPIC_CHAT_REPLY = os.getenv('KAFKA_TOPIC_CHAT_REPLY', 'chat-messages-reply')

# Kafka Producer 설정
KAFKA_PRODUCER_CLIENT_ID = 'chat_producer'
KAFKA_PRODUCER_RETRIES = 3
KAFKA_PRODUCER_BATCH_SIZE = 16384
KAFKA_PRODUCER_LINGER_MS = 10
KAFKA_PRODUCER_BUFFER_MEMORY = 33554432
KAFKA_PRODUCER_RETRY_BACKOFF_MS = 100
KAFKA_PRODUCER_REQUEST_TIMEOUT_MS = 30000
KAFKA_PRODUCER_MAX_BLOCK_MS = 10000

# Mock 모드 설정 (Kafka가 없을 때 사용)
USE_MOCK_KAFKA = False  # False로 설정하면 실제 Kafka 사용
