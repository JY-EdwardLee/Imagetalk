import sys
import os
import json
import asyncio

from db.database import get_db, async_session_factory
from models.mediafile import MediaFile
from core.logger import logger

async def process_message(message):
    """
    메시지 처리 로직
    전달 받은 미디어 저장 메타 데이터를 데이터베이스에 저장
    """
    if message is None:
        logger.info("메시지가 없습니다.")
        return
    try:
        # message.value 타입 확인 및 처리
        logger.info(f"message.value 내용: {message.value}")
        
        if isinstance(message.value, dict):
            # 이미 dict 타입인 경우
            data = message.value
        elif isinstance(message.value, (str, bytes)):
            # 문자열이나 바이트인 경우 JSON 파싱
            data = json.loads(message.value)
        else:
            logger.info(f"지원하지 않는 message.value 타입: {type(message.value)}")
            return
            
        msg_content = data.get("message", "")
        if msg_content == "test":
            logger.info("test 메시지입니다.")
            return
        
        # 데이터베이스 저장
        if msg_content.get("type") == "update_message_id":
            await update_message_id(data)
        else:
            await save_to_database(data)

    except Exception as e:
        logger.error(f"메시지 처리 중 오류: {e}")

async def save_to_database(data):
    """
    데이터베이스에 미디어 파일 정보 저장
    """
    async with async_session_factory() as session:
        logger.info(f"데이터베이스 저장 - {data}")
        try:
            # 메시지 데이터에서 필요한 정보 추출
            # data 구조: {'message': {'file_id': '247de04e-db0e-4...', 'uploader_id': 333, ...}}
            message_data = data.get("message", {})
            
            media_file = MediaFile(
                project_id=message_data.get("project_id", 1),  # 기본값 1
                message_id=message_data.get("message_id", None),  # 기본값 None
                uploader_id=message_data.get("uploader_id"),
                tag=message_data.get("tag", ""),
                file_name=message_data.get("file_name", "unknown"),
                file_url=message_data.get("file_url", ""),
                version=message_data.get("version", 1)
            )
            
            logger.info(f"MediaFile 객체 생성 완료:")
            logger.info(f"  - file_name: {media_file.file_name}")
            logger.info(f"  - uploader_id: {media_file.uploader_id}")
            logger.info(f"  - file_url: {media_file.file_url}")
            logger.info(f"  - project_id: {media_file.project_id}")
            logger.info(f"  - message_id: {media_file.message_id}")
            
            session.add(media_file)
            await session.commit()
            await session.refresh(media_file)
            logger.info(f"데이터베이스 저장 완료: {media_file.id}")
            
        except Exception as e:
            logger.error(f"데이터베이스 저장 중 오류: {e}")
            await session.rollback()
            raise  # 에러를 다시 발생시켜서 상위에서 처리할 수 있도록

async def update_message_id(data):
    """
    데이터베이스에 filename 동일한 미디어 파일의 message_id 업데이트
    """
    from sqlalchemy import select
    
    async with async_session_factory() as session:
        logger.info(f"데이터베이스 업데이트 - {data}")
        try:
            message_data = data.get("message", {})
            # 데이터베이스에서 filename 동일한 미디어 파일 조회 (첫 번째만)
            result = await session.execute(select(MediaFile).where(MediaFile.file_name == message_data.get("file_name")))
            media_file = result.scalars().first()
        
            if media_file:
                media_file.message_id = message_data.get("message_id")
                await session.commit()
                logger.info(f"데이터베이스 업데이트 완료: {media_file.id}")
            else:
                logger.info(f"데이터베이스 업데이트 실패: {message_data.get('file_name')} 파일이 없습니다.")
        except Exception as e:
            logger.error(f"데이터베이스 업데이트 중 오류: {e}")
            await session.rollback()
            raise  # 에러를 다시 발생시켜서 상위에서 처리할 수 있도록