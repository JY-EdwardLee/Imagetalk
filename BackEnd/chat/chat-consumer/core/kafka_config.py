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
    #   * user_joined: "사용자가 입장했습니다"
    #   * user_left: "사용자가 나갔습니다"
    #   * user_invited: "사용자가 초대되었습니다"
    #   * user_kicked: "사용자가 강퇴되었습니다"
KAFKA_TOPIC_USER_EVENTS = 'user-events'

# 3. 캔버스 이벤트 토픽
# - 용도: 캔버스 객체 생성/수정/삭제, 레이어 토글 등
# - 소비자: chat-consumer (MySQL canvas_layer_objects 테이블에 저장)
KAFKA_TOPIC_CANVAS = 'canvas-events'

# Mock 모드 설정 (Kafka가 없을 때 사용)
USE_MOCK_KAFKA = False  # False로 설정하면 실제 Kafka 사용

# Kafka Consumer 설정
# Consumer Group ID를 변경하여 새로운 그룹으로 시작 (모든 파티션 할당 보장)
KAFKA_CONSUMER_GROUP_ID = 'chat_consumer_group_v2'  # 새로운 그룹 ID
KAFKA_CONSUMER_CLIENT_ID = 'chat_consumer'
KAFKA_CONSUMER_AUTO_OFFSET_RESET = 'earliest'
KAFKA_CONSUMER_ENABLE_AUTO_COMMIT = True
KAFKA_CONSUMER_SESSION_TIMEOUT_MS = 30000
KAFKA_CONSUMER_HEARTBEAT_INTERVAL_MS = 10000
