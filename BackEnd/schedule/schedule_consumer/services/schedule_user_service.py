from core.logger import logger
from db.database import async_session_factory
from models.schedule import ScheduleAttendee
from sqlalchemy import select, delete

async def process_user_event(message):
    """
    메시지 처리 로직
    전달 받은 유저 이벤트에 따라 처리
    """
    if message is None:
        logger.warning("메시지가 없습니다.")
        return
    logger.info("메시지 처리 시작")
    try:
        event = message.get("event")
        if event is None:
            logger.warning("이벤트가 없습니다.")
            return
        elif event == "user_deleted":
            await delete_shedule_attendee(message)
            return
        elif event == "user_updated":
            logger.info("스케쥴 서비스는 유저 업데이트 이벤트를 처리하지 않습니다.")
            return
        else:
            logger.warning("지원하지 않는 이벤트입니다.")
            return 

    except Exception as e:
        logger.error(f"메시지 처리 중 오류: {e}")

async def delete_shedule_attendee(message):
    """
    유저 삭제 이벤트 처리
    """
    async with async_session_factory() as session:
        logger.info("유저 삭제 이벤트 처리 시작")
        try:
            user_id = message.get("user_id")
            if user_id is None:
                logger.warning("유저 ID가 없습니다.")
                return
            try:
                stmt = delete(ScheduleAttendee).where(ScheduleAttendee.user_id == user_id)
                await session.execute(stmt)
                await session.commit()
            except Exception as e:
                logger.error(f"스케줄 참석자 삭제 중 오류: {e}")
                await session.rollback()
                raise
            logger.info(f"스케줄 참석자 삭제 완료 - User ID: {user_id}")
        except Exception as e:
            logger.error(f"유저 삭제 이벤트 처리 중 오류: {e}")
            await session.rollback()
            raise