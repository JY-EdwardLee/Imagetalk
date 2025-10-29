import sys
import os
import json
import asyncio

from db.database import get_db, async_session_factory
from models.mediafile import MediaFile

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
            
            media_file = MediaFile(
                project_id=message_data.get("project_id", 1),  # 기본값 1
                user_id=message_data.get("user_id", 1),  # 기본값 1  
                name=message_data.get("name", "None"),
                description=message_data.get("description", "None"),
                start_date=message_data.get("start_date", "None"),
                end_date=message_data.get("end_date", "None"),
                created_at=message_data.get("created_at", "None"),
                updated_at=message_data.get("updated_at", "None")
            )
            
            print(f"MediaFile 객체 생성 완료:")
            print(f"  - name: {media_file.name}")
            print(f"  - description: {media_file.description}")
            print(f"  - start_date: {media_file.start_date}")
            print(f"  - end_date: {media_file.end_date}")
            print(f"  - project_id: {media_file.project_id}")
            print(f"  - user_id: {media_file.user_id}")
            print(f"  - created_at: {media_file.created_at}")
            print(f"  - updated_at: {media_file.updated_at}")
            
            session.add(media_file)
            await session.commit()
            await session.refresh(media_file)
            print(f"데이터베이스 저장 완료: {media_file.id}")
            
        except Exception as e:
            print(f"데이터베이스 저장 중 오류: {e}")
            await session.rollback()
            raise  # 에러를 다시 발생시켜서 상위에서 처리할 수 있도록
