import sys
import os
import json
import asyncio

from db.database import get_db, async_session_factory
from models.mediafile import MediaFile

async def process_message(message):
    """
    메시지 처리 로직
    전달 받은 미디어 저장 메타 데이터를 데이터베이스에 저장
    """
    if message is None:
        print("메시지가 없습니다.")
        return
    print("메시지가 있습니다.")
    try:
        data = json.loads(message.value)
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
            # 실제 데이터 구조에 맞게 수정 필요
            media_file = MediaFile(
                project_id=data.get("project_id", 1),
                message_id=data.get("message_id", 1),
                uploader_id=data.get("uploader_id", 1),
                file_name=data.get("file_name", "unknown"),
                file_url=data.get("file_url", ""),
                version=data.get("version", 1)
            )
            
            session.add(media_file)
            await session.commit()
            await session.refresh(media_file)
            print(f"데이터베이스 저장 완료: {media_file.id}")
            
        except Exception as e:
            print(f"데이터베이스 저장 중 오류: {e}")
            await session.rollback()
            raise  # 에러를 다시 발생시켜서 상위에서 처리할 수 있도록
