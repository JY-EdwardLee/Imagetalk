import sys
import os
import json
import asyncio
from datetime import datetime
from dateutil import parser

from db import async_session_factory
from models.schedule import Schedule

def parse_datetime(datetime_str):
    """
    ISO 8601 형식의 datetime 문자열을 Python datetime 객체로 변환
    """
    if not datetime_str or datetime_str == "None":
        return None
    
    try:
        # dateutil.parser를 사용하여 ISO 8601 형식 파싱
        return parser.isoparse(datetime_str)
    except (ValueError, TypeError) as e:
        print(f"datetime 파싱 오류: {datetime_str}, 오류: {e}")
        return None

async def process_message(message):
    """
    메시지 처리 로직
    전달 받은 일정 정보를 데이터베이스에 저장
    """
    if message is None:
        print("메시지가 없습니다.")
        return
    print("메시지가 있습니다.")
    try:
        # message.value 타입 확인 및 처리
        print(f"message.value 타입: {type(message.value)}")
        print(f"message.value 내용: {message.value}")
        
        if isinstance(message.value, dict):
            # 이미 dict 타입인 경우
            data = message.value
        elif isinstance(message.value, (str, bytes)):
            # 문자열이나 바이트인 경우 JSON 파싱
            data = json.loads(message.value)
        else:
            print(f"지원하지 않는 message.value 타입: {type(message.value)}")
            return
            
        msg_content = data.get("message", "")
        print(f"메시지 처리 - 토픽: {message.topic}, 키: {message.key}, 내용: {msg_content}")
        if msg_content == "test":
            print("test 메시지입니다.")
            return
        
        # 데이터베이스 저장
        await save_to_database(data)

    except Exception as e:
        print(f"메시지 처리 중 오류: {e}")

async def save_to_database(data):
    """
    데이터베이스에 미디어 파일 정보 저장
    """
    async with async_session_factory() as session:
        print(f"데이터베이스 저장 - {data}")
        try:
            # 메시지 데이터에서 필요한 정보 추출
            # data 구조: {'message': {'file_id': '247de04e-db0e-4...', 'uploader_id': 333, ...}}
            message_data = data.get("message", {})
            
            # 받은 데이터 로깅
            print(f"추출된 message_data: {message_data}")
            
            # datetime 필드들을 파싱
            start_date = parse_datetime(message_data.get("start_date"))
            end_date = parse_datetime(message_data.get("end_date"))
            created_at = parse_datetime(message_data.get("created_at"))
            updated_at = parse_datetime(message_data.get("updated_at"))
            
            # 현재 시간을 기본값으로 사용 (created_at, updated_at이 None인 경우)
            current_time = datetime.now()
            if created_at is None:
                created_at = current_time
            if updated_at is None:
                updated_at = current_time
            
            schedule = Schedule(
                project_id=message_data.get("project_id", 0),  # 기본값 0
                user_id=message_data.get("user_id", 0),  # 기본값 0  
                name=message_data.get("name", "string"),
                description=message_data.get("description", "string"),
                start_date=start_date,
                end_date=end_date,
                created_at=created_at,
                updated_at=updated_at
            )
            
            print(f"Schedule 객체 생성 완료:")
            print(f"  - name: {schedule.name}")
            print(f"  - description: {schedule.description}")
            print(f"  - start_date: {schedule.start_date}")
            print(f"  - end_date: {schedule.end_date}")
            print(f"  - project_id: {schedule.project_id}")
            print(f"  - user_id: {schedule.user_id}")
            print(f"  - created_at: {schedule.created_at}")
            print(f"  - updated_at: {schedule.updated_at}")
            
            session.add(schedule)
            await session.commit()
            await session.refresh(schedule)
            print(f"데이터베이스 저장 완료: {schedule.id}")
            
        except Exception as e:
            print(f"데이터베이스 저장 중 오류: {e}")
            await session.rollback()
            raise  # 에러를 다시 발생시켜서 상위에서 처리할 수 있도록
