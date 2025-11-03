"""
이미지 메시지 테스트 스크립트
============================

Socket.IO를 통해 이미지 메시지를 전송하고 전체 플로우를 테스트합니다.

사용법:
    python test_image_message.py --project_id 1 --user_id 23 --media_url http://localhost:8003
"""

import asyncio
import socketio
import base64
import argparse
import sys
from pathlib import Path
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Socket.IO 클라이언트 생성
sio = socketio.AsyncClient(logger=False, engineio_logger=False)


@sio.event
async def connect():
    logger.info("✅ Socket.IO 연결 성공")


@sio.event
async def disconnect():
    logger.info("❌ Socket.IO 연결 종료")


@sio.event
async def image_processing(data):
    logger.info(f"📸 이미지 처리 중: {data}")


@sio.event
async def image_error(data):
    logger.error(f"❌ 이미지 처리 오류: {data}")


@sio.event
async def new_message(data):
    logger.info(f"✅ 새 메시지 수신: {data}")
    logger.info(f"   - message_id: {data.get('message_id')}")
    logger.info(f"   - canvas_id: {data.get('canvas_id')}")
    logger.info(f"   - file_url: {data.get('content')}")


async def send_test_image(project_id: int, user_id: int, chat_producer_url: str):
    """
    테스트 이미지를 전송합니다.
    
    Args:
        project_id: 프로젝트 ID
        user_id: 사용자 ID
        chat_producer_url: chat-producer 서버 URL (예: http://localhost:8001)
    """
    try:
        # Socket.IO 서버에 연결
        await sio.connect(
            chat_producer_url,
            socketio_path='/socket.io/',
            wait_timeout=10
        )
        logger.info(f"✅ Socket.IO 서버 연결: {chat_producer_url}")
        
        # 프로젝트 방에 입장 (user_info 포함)
        await sio.emit('join_room', {
            'room': str(project_id),
            'user_info': {'user_id': user_id}  # user_id를 user_info에 포함
        })
        logger.info(f"✅ 프로젝트 방 입장: project_id={project_id}, user_id={user_id}")
        
        # 간단한 테스트 이미지 생성 (1x1 빨간 픽셀 PNG)
        # 실제 테스트에서는 실제 이미지 파일을 사용하세요
        test_image_base64 = (
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        )
        
        # 이미지 메시지 전송
        image_message = {
            'content': f'data:image/png;base64,{test_image_base64}',
            'file_name': 'test_image.png',
            'file_extension': 'png',
            'message_type': 'IMAGE'
        }
        
        logger.info(f"📤 이미지 메시지 전송 중...")
        logger.info(f"   - project_id: {project_id}")
        logger.info(f"   - user_id: {user_id}")
        
        await sio.emit('send_message', {
            'room': str(project_id),
            'message_data': image_message
        })
        
        # 응답 대기 (5초)
        logger.info("⏳ 응답 대기 중... (최대 5초)")
        await asyncio.sleep(5)
        
        # 연결 종료
        await sio.disconnect()
        logger.info("✅ 테스트 완료")
        
    except Exception as e:
        logger.error(f"❌ 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        await sio.disconnect()
        sys.exit(1)


def load_image_file(file_path: str) -> str:
    """
    이미지 파일을 base64로 인코딩합니다.
    
    Args:
        file_path: 이미지 파일 경로
        
    Returns:
        str: base64 인코딩된 이미지 데이터 (data URI 형식)
    """
    with open(file_path, 'rb') as f:
        image_bytes = f.read()
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        
        # 파일 확장자로 MIME 타입 결정
        ext = Path(file_path).suffix.lower()
        mime_types = {
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.webp': 'image/webp'
        }
        mime_type = mime_types.get(ext, 'image/png')
        
        return f'data:{mime_type};base64,{image_base64}'


async def send_image_file(project_id: int, user_id: int, chat_producer_url: str, image_path: str):
    """
    실제 이미지 파일을 전송합니다.
    
    Args:
        project_id: 프로젝트 ID
        user_id: 사용자 ID
        chat_producer_url: chat-producer 서버 URL
        image_path: 이미지 파일 경로
    """
    try:
        # Socket.IO 서버에 연결
        await sio.connect(
            chat_producer_url,
            socketio_path='/socket.io/',
            wait_timeout=10
        )
        logger.info(f"✅ Socket.IO 서버 연결: {chat_producer_url}")
        
        # 프로젝트 방에 입장 (user_info 포함)
        await sio.emit('join_room', {
            'room': str(project_id),
            'user_info': {'user_id': user_id}  # user_id를 user_info에 포함
        })
        logger.info(f"✅ 프로젝트 방 입장: project_id={project_id}, user_id={user_id}")
        
        # 이미지 파일 로드
        logger.info(f"📂 이미지 파일 로드 중: {image_path}")
        image_base64 = load_image_file(image_path)
        file_name = Path(image_path).name
        file_ext = Path(image_path).suffix[1:]  # .png -> png
        
        # 이미지 메시지 전송
        image_message = {
            'content': image_base64,
            'file_name': file_name,
            'file_extension': file_ext,
            'message_type': 'IMAGE'
        }
        
        logger.info(f"📤 이미지 메시지 전송 중...")
        logger.info(f"   - project_id: {project_id}")
        logger.info(f"   - user_id: {user_id}")
        logger.info(f"   - file_name: {file_name}")
        
        await sio.emit('send_message', {
            'room': str(project_id),
            'message_data': image_message
        })
        
        # 응답 대기 (10초 - 이미지가 크면 시간이 더 걸릴 수 있음)
        logger.info("⏳ 응답 대기 중... (최대 10초)")
        await asyncio.sleep(10)
        
        # 연결 종료
        await sio.disconnect()
        logger.info("✅ 테스트 완료")
        
    except Exception as e:
        logger.error(f"❌ 테스트 실패: {e}")
        import traceback
        traceback.print_exc()
        await sio.disconnect()
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description='이미지 메시지 테스트 스크립트')
    parser.add_argument('--project_id', type=int, required=True, help='프로젝트 ID')
    parser.add_argument('--user_id', type=int, required=True, help='사용자 ID')
    parser.add_argument('--chat_url', type=str, default='http://localhost:8001', help='chat-producer 서버 URL')
    parser.add_argument('--image', type=str, help='전송할 이미지 파일 경로 (선택사항)')
    
    args = parser.parse_args()
    
    if args.image:
        # 실제 이미지 파일 전송
        logger.info("=" * 50)
        logger.info("이미지 파일 테스트 시작")
        logger.info("=" * 50)
        asyncio.run(send_image_file(args.project_id, args.user_id, args.chat_url, args.image))
    else:
        # 테스트 이미지 전송
        logger.info("=" * 50)
        logger.info("테스트 이미지 전송 시작")
        logger.info("=" * 50)
        asyncio.run(send_test_image(args.project_id, args.user_id, args.chat_url))


if __name__ == '__main__':
    main()

