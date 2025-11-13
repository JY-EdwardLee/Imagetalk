"""
Media Producer 업로드 서비스
===========================

이미지 업로드를 위해 media-producer에 직접 요청하는 서비스입니다.
"""

import httpx
import base64
import logging
from typing import Dict, Any, Optional
from core.config import settings

logger = logging.getLogger(__name__)

async def update_to_media_producer(
    message_id: int,
    file_name: str,
):
    try:
        # MEDIA_BASE_URL에 이미 /api가 포함되어 있는지 확인 (upload_to_media_producer와 동일한 로직)
        base_url = settings.MEDIA_BASE_URL.rstrip('/')
        
        if base_url.endswith('/api'):
            # 이미 /api로 끝나면 /media/producer/{file_name}만 추가
            upload_url = base_url + "/media/producer/{}".format(file_name)
        else:
            # /api가 없으면 /api/media/producer/{file_name} 추가
            upload_url = base_url + "/api/media/producer/{}".format(file_name)
        
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.put(upload_url, params={"message_id": message_id})
            resp.raise_for_status()
            response_data = resp.json()
            logger.info(f"📥 media-producer 응답: {response_data}")
            return response_data
    except Exception as e:
        logger.error(f"❌ media-producer 업로드 실패: {e}")
        logger.error(f"   요청 URL: {upload_url}")
        raise

async def upload_to_media_producer(
    project_id: int,
    user_id: int,
    image_data: str,
    file_name: Optional[str] = None,
    file_extension: Optional[str] = None
) -> Dict[str, Any]:
    """
    media-producer에 이미지 업로드 요청 (동기 호출)
    
    Args:
        project_id: 프로젝트 ID
        user_id: 업로더 ID
        image_data: base64 인코딩된 이미지 데이터 또는 이미지 URL
        file_name: 파일 이름
        file_extension: 파일 확장자
        
    Returns:
        Dict: {
            "media_id": int,
            "file_url": str,
            "file_name": str
        }
        
    Raises:
        Exception: 업로드 실패 시
    """
    try:
        if not settings.MEDIA_BASE_URL:
            # ⚠️ 로컬 개발 환경용 기본값 (배포 환경에서는 반드시 .env에 MEDIA_BASE_URL 설정 필요)
            # 로컬 개발 시 media-producer는 보통 8003 포트에서 실행
            # 주의: 8000 포트는 media-consumer가 사용 중일 수 있음
            default_url = "http://localhost:8003"
            logger.warning(f"⚠️ MEDIA_BASE_URL이 설정되지 않아 로컬 개발용 기본값 사용: {default_url}")
            logger.warning("📝 배포 환경에서는 반드시 .env 파일에 MEDIA_BASE_URL을 설정하세요")
            logger.warning("   예: MEDIA_BASE_URL=https://dev.ssafy-playcon.co.kr/api")
            upload_url = default_url.rstrip('/') + "/api/media/producer/message/"
        else:
            # media-producer 엔드포인트 경로 구성
            base_url = settings.MEDIA_BASE_URL.rstrip('/')
            
            # MEDIA_BASE_URL에 이미 /api가 포함되어 있는지 확인
            if base_url.endswith('/api'):
                # 이미 /api로 끝나면 /media/producer/message/만 추가
                upload_url = base_url + "/media/producer/message/"
            else:
                # /api가 없으면 /api/media/producer/message/ 추가
                upload_url = base_url + "/api/media/producer/message/"
        
        logger.info(f"📤 media-producer 업로드 요청: {upload_url}")
        
        # image_data 검증
        if not image_data:
            logger.error(f"❌ image_data가 None입니다.")
            raise ValueError("image_data가 필요합니다.")
        
        if not isinstance(image_data, str):
            logger.error(f"❌ image_data 타입 오류: {type(image_data)}")
            raise ValueError(f"image_data는 문자열이어야 합니다. 현재 타입: {type(image_data)}")
        
        # 파일 이름 설정
        if not file_name:
            from datetime import datetime
            ext = file_extension or "png"
            file_name = f"image_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{ext}"
        
        # base64 데이터 처리
        if image_data.startswith("data:") and "," in image_data:
            header, b64 = image_data.split(',', 1)
            mime = header.split(';')[0].replace('data:', '') or 'application/octet-stream'
            file_bytes = base64.b64decode(b64)
        elif image_data.startswith("http"):
            # 이미 URL인 경우 (테스트용)
            raise ValueError("이미지 URL은 직접 업로드할 수 없습니다. base64 데이터가 필요합니다.")
        else:
            # raw base64 데이터
            mime = 'application/octet-stream'
            file_bytes = base64.b64decode(image_data)
        
        files = {"media_file": (file_name, file_bytes, mime)}
        form = {
            "project_id": str(project_id),
            "message_id": "0",  # 아직 생성 전
            "uploader_id": str(user_id),
            "tag": "chat-image"
        }
        
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(upload_url, data=form, files=files)
            resp.raise_for_status()
            
            response_data = resp.json()
            
            # 응답 로깅 (디버깅용)
            logger.info(f"📥 media-producer 응답: {response_data}")
            
            # media-producer 응답 형식에 맞게 파싱
            # 응답 형식: {"message": "...", "file_id": "uuid", "file_url": "...", "file_name": "..."}
            file_id = response_data.get("file_id")
            file_url_response = response_data.get("file_url")
            file_name_response = response_data.get("file_name") or file_name
            
            # ⚠️ media-producer 응답을 그대로 사용 (절대 URL 변환하지 않음)
            # 프론트에서 필요한 경우 자체적으로 절대 URL로 변환 가능
            # DB에는 상대 경로 그대로 저장 (예: /media/1/xxx.png)
            
            if not file_id or not file_url_response:
                logger.error(f"❌ media-producer 응답에 필수 필드가 없습니다:")
                logger.error(f"   file_id: {file_id}")
                logger.error(f"   file_url: {file_url_response}")
                logger.error(f"   전체 응답: {response_data}")
                raise ValueError("media-producer 응답에 media_id 또는 file_url이 없습니다")
            
            return {
                "media_id": file_id,  # UUID 문자열
                "file_url": file_url_response,
                "file_name": file_name_response
            }
                
    except httpx.ConnectError as e:
        logger.error(f"❌ media-producer 연결 실패: {upload_url}")
        logger.error(f"   media-producer 서버가 실행 중인지 확인하세요. (기본 포트: 8003, 현재 요청 URL: {upload_url})")
        logger.error(f"   현재 설정된 MEDIA_BASE_URL: {settings.MEDIA_BASE_URL}")
        raise ConnectionError(f"media-producer 서버에 연결할 수 없습니다. URL: {upload_url}")
    except httpx.HTTPError as e:
        logger.error(f"❌ media-producer HTTP 오류: {e}")
        logger.error(f"   요청 URL: {upload_url}")
        raise
    except Exception as e:
        logger.error(f"❌ media-producer 업로드 실패: {e}")
        logger.error(f"   요청 URL: {upload_url}")
        raise

