from fastapi import APIRouter, BackgroundTasks, status, HTTPException, Depends, File, UploadFile
from services.media_producer import produce_media_producer_message, produce_update_message_id_message
from schema.message_schema import RequestMessage, ResponseMessage, ProduceMessage
import os
import uuid
from datetime import datetime

# router
router = APIRouter()

# endpoint
@router.post(
        "/api/media/producer/message/",
        summary="메시지 생성",
        response_model=ResponseMessage,
        status_code=status.HTTP_201_CREATED)
async def produce_message(
    messageRequest : RequestMessage = Depends(RequestMessage.as_form),
    media_file : UploadFile = File(..., description="media file"),
    background_tasks: BackgroundTasks = BackgroundTasks(),
):
    """
    EC2에 미디어 파일 저장 후
    메타데이터를 kafka로 전송
    """
    # EC2에 미디어 파일 저장
    try:
        # 미디어 파일 저장 디렉토리 설정
        media_dir = "/app/media"  # EC2 내 미디어 파일 저장 경로
        os.makedirs(media_dir, exist_ok=True)
        
        # 유저 별 미디어파일 관리 디렉토리 설정
        user_media_dir = os.path.join(media_dir, str(messageRequest.uploader_id))
        os.makedirs(user_media_dir, exist_ok=True)

        # 고유한 파일명 생성 (UUID + 원본 파일명)
        file_id = uuid.uuid4()
        file_extension = os.path.splitext(media_file.filename)[1]
        unique_filename = f"{file_id}{file_extension}"
        file_path = os.path.join(user_media_dir, unique_filename)
        
        # 파일 저장
        content = await media_file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 파일 포인터 리셋 (필요한 경우)
        await media_file.seek(0)
        
        # 저장된 파일의 URL 생성 (EC2 서버 기준)
        file_url = f"/media/{messageRequest.uploader_id}/{unique_filename}"
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"파일 저장 실패: {str(e)}")
    
    # 메타데이터 생성
    current_time = datetime.now()
    produce_message = ProduceMessage(
            file_id=file_id,
            project_id=messageRequest.project_id,
            message_id=messageRequest.message_id,
            uploader_id=messageRequest.uploader_id,
            tag=messageRequest.tag,
            file_name=unique_filename,
            file_url=file_url,
            version=1,
            file_created_at=current_time,
            file_updated_at=current_time
        )
    # 메타데이터를 kafka로 전송
    background_tasks.add_task(produce_media_producer_message, produce_message=produce_message)
    
    # 응답에 file_id, file_url, file_name 포함 (chat-producer에서 필요)
    return ResponseMessage(
        message="파일이 성공적으로 업로드 됐습니다.",
        file_id=str(file_id),  # UUID를 문자열로 변환
        file_url=file_url,
        file_name=unique_filename
    )

@router.put("/api/media/producer/{file_name}", summary="미디어에 message_id 업데이트")
async def update_media_handler(
        file_name: str,
        message_id: int,
        background_tasks: BackgroundTasks = BackgroundTasks(),
):
    # message_id 업데이트하는 kafka 메시지 전송
    background_tasks.add_task(produce_update_message_id_message, file_name=file_name, message_id=message_id)
    
    return {"message_id": message_id, "file_name": file_name}


@router.post("/api/media/producer/test/", summary="테스트")
async def test(background_tasks: BackgroundTasks = BackgroundTasks()):
    background_tasks.add_task(produce_media_producer_message, produce_message={"message" : "test"})
    return {"message": "test"}