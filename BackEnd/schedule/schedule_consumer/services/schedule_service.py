import sys
import os
import json
import asyncio
from datetime import datetime
from dateutil import parser

from db import async_session_factory
from models.schedule import Schedule, ScheduleAttendee
from core.logger import logger
from sqlalchemy import delete

def parse_datetime(datetime_str):
    """
    ISO 8601 형식의 datetime 문자열을 Python datetime 객체로 변환
    """
    if not datetime_str or datetime_str == "None":
        return None
    
    try:
        # dateutil.parser를 사용하여 ISO 8601 형식 파싱
        parsed_dt = parser.isoparse(datetime_str)
        # timezone 정보 제거 (MySQL DateTime 컬럼은 timezone을 지원하지 않음)
        if parsed_dt.tzinfo is not None:
            parsed_dt = parsed_dt.replace(tzinfo=None)
        return parsed_dt
    except (ValueError, TypeError) as e:
        logger.error(f"datetime 파싱 오류: {datetime_str}, 오류: {e}")
        return None

async def process_message(message):
    """
    메시지 처리 로직
    전달 받은 일정 정보를 데이터베이스에 저장
    """
    if message is None:
        logger.warning("메시지가 없습니다.")
        return
    logger.info("메시지 처리 시작")
    try:
        # message.value 타입 확인 및 처리
        logger.debug(f"message.value 타입: {type(message.value)}")
        logger.debug(f"message.value 내용: {message.value}")
        
        if isinstance(message.value, dict):
            # 이미 dict 타입인 경우
            data = message.value
        elif isinstance(message.value, (str, bytes)):
            # 문자열이나 바이트인 경우 JSON 파싱
            data = json.loads(message.value)
        else:
            logger.error(f"지원하지 않는 message.value 타입: {type(message.value)}")
            return
            
        msg_content = data.get("message", {})
        logger.info(f"Kafka 메시지 수신 - Topic: {message.topic}, Partition: {message.partition}, Offset: {message.offset}, Key: {message.key}")
        logger.debug(f"메시지 내용: {msg_content}")
        if msg_content == "test":
            logger.info("test 메시지 수신 - 처리 스킵")
            return
        
        # action 값에 따른 분기 처리
        print(msg_content)
        action = msg_content.get("action", "create")  # 기본값은 create
        if not msg_content.get("action"):
            print("액션 값이 없습니다.")
        logger.info(f"처리할 액션: {action}")
        
        if action == "create":
            # 스케줄 생성
            await save_to_database(data)
        elif action == "update":
            # 스케줄 수정
            await update_to_database(data)
        elif action == "delete":
            # 스케줄 삭제
            await delete_to_database(data)
        else:
            logger.warning(f"지원하지 않는 액션: {action}")
            return

    except Exception as e:
        logger.error(f"메시지 처리 중 오류: {e}")

async def save_to_database(data):
    """
    데이터베이스에 미디어 파일 정보 저장
    """
    async with async_session_factory() as session:
        logger.info("데이터베이스 저장 시작")
        logger.debug(f"저장할 데이터: {data}")
        try:
            # 메시지 데이터에서 필요한 정보 추출
            message_data = data.get("message", {})
            
            # 받은 데이터 로깅
            logger.debug(f"추출된 message_data: {message_data}")
            
            # 참석자 데이터 추출
            attendees = message_data.get("attendees")

            # datetime 필드들을 파싱
            start_date = parse_datetime(message_data.get("start_date"))
            end_date = parse_datetime(message_data.get("end_date"))
            created_at = parse_datetime(message_data.get("created_at"))
            updated_at = parse_datetime(message_data.get("updated_at"))
            
            # 현재 시간을 기본값으로 사용
            current_time = datetime.now()
            
            # start_date가 없으면 현재 시간을 기본값으로 설정
            if start_date is None:
                start_date = current_time
                logger.warning(f"start_date가 없어서 현재 시간으로 설정: {start_date}")
            
            # end_date가 없으면 start_date와 동일하게 설정
            if end_date is None:
                end_date = start_date
                logger.warning(f"end_date가 없어서 start_date와 동일하게 설정: {end_date}")
            
            # created_at, updated_at 기본값 설정
            if created_at is None:
                created_at = current_time
            if updated_at is None:
                updated_at = current_time

            schedule = Schedule(
                project_id=message_data.get("project_id", None),  # 기본값 0
                user_id=message_data.get("user_id", 0),  # 기본값 0  
                name=message_data.get("name", "string"),
                color=message_data.get("color", "#000000"),  # 기본값 검정색
                description=message_data.get("description", "string"),
                start_date=start_date,
                end_date=end_date,
                created_at=created_at,
                updated_at=updated_at
            )
            
            # 객체 정상 생성 점검
            if schedule is None:
                logger.error("Schedule 객체 생성 실패")
                return

            session.add(schedule)
            await session.commit()
            await session.refresh(schedule)
            
            # attendees 처리 - Schedule 생성 후 ScheduleAttendee 레코드들 생성
            if attendees and isinstance(attendees, list):
                for user_id in attendees:
                    if user_id:  # user_id가 유효한 경우만
                        schedule_attendee = ScheduleAttendee(
                            schedule_id=schedule.id,
                            user_id=user_id
                        )
                        session.add(schedule_attendee)
                
                await session.commit()
                logger.info(f"ScheduleAttendee 생성 완료 - Schedule ID: {schedule.id}, Attendees: {attendees}")
            
            logger.info(f"Schedule 생성 완료 - ID: {schedule.id}, Name: {schedule.name}, Project: {schedule.project_id}, User: {schedule.user_id}")
            
        except Exception as e:
            logger.error(f"데이터베이스 저장 중 오류: {e}")
            await session.rollback()
            raise  # 에러를 다시 발생시켜서 상위에서 처리할 수 있도록

async def update_to_database(data):
    """
    데이터베이스에서 스케줄 정보 수정
    """
    async with async_session_factory() as session:
        logger.info("데이터베이스 수정 시작")
        logger.debug(f"수정할 데이터: {data}")
        try:
            # 메시지 데이터에서 필요한 정보 추출
            message_data = data.get("message", {})
            
            # 받은 데이터 로깅
            logger.debug(f"추출된 message_data: {message_data}")
            
            # schedule_id 확인
            schedule_id = message_data.get("schedule_id")
            if not schedule_id:
                logger.error("schedule_id가 없습니다.")
                return
            
            # 기존 스케줄 조회
            from sqlalchemy import select
            stmt = select(Schedule).where(Schedule.id == schedule_id)
            result = await session.execute(stmt)
            existing_schedule = result.scalar_one_or_none()
            
            if not existing_schedule:
                logger.error(f"ID {schedule_id}에 해당하는 스케줄을 찾을 수 없습니다.")
                return
            
            # 참석자 정보 업데이트
            attendees = message_data.get("attendees")
            if attendees:
                # 기존 참석자 정보 삭제
                await session.execute(delete(ScheduleAttendee).where(ScheduleAttendee.schedule_id == schedule_id))
                # 새로운 참석자 정보 추가
                for user_id in attendees:
                    schedule_attendee = ScheduleAttendee(
                        schedule_id=schedule_id,
                        user_id=user_id
                    )
                    session.add(schedule_attendee)
                await session.commit()

            # datetime 필드들을 파싱
            start_date = parse_datetime(message_data.get("start_date"))
            end_date = parse_datetime(message_data.get("end_date"))
            updated_at = parse_datetime(message_data.get("updated_at"))
            
            # 현재 시간을 기본값으로 사용 (updated_at이 None인 경우)
            if updated_at is None:
                updated_at = datetime.now()
            
            # 기존 스케줄 정보 업데이트
            existing_schedule.project_id = message_data.get("project_id", existing_schedule.project_id)
            existing_schedule.user_id = message_data.get("user_id", existing_schedule.user_id)
            existing_schedule.name = message_data.get("name", existing_schedule.name)
            existing_schedule.description = message_data.get("description", existing_schedule.description)
            
            if start_date is not None:
                existing_schedule.start_date = start_date
            if end_date is not None:
                existing_schedule.end_date = end_date
            
            existing_schedule.updated_at = updated_at
            
            await session.commit()
            await session.refresh(existing_schedule)
            
            logger.info(f"Schedule 수정 완료 - ID: {existing_schedule.id}, Name: {existing_schedule.name}, Project: {existing_schedule.project_id}, User: {existing_schedule.user_id}")
            
        except Exception as e:
            logger.error(f"데이터베이스 수정 중 오류: {e}")
            await session.rollback()
            raise  # 에러를 다시 발생시켜서 상위에서 처리할 수 있도록

async def delete_to_database(data):
    """
    데이터베이스에서 스케줄 정보 삭제
    """
    async with async_session_factory() as session:
        logger.info("데이터베이스 삭제 시작")
        logger.debug(f"삭제할 데이터: {data}")
        try:
            # 메시지 데이터에서 필요한 정보 추출
            message_data = data.get("message", {})
            
            # schedule_id 확인
            schedule_id = message_data.get("schedule_id")
            if not schedule_id:
                logger.error("schedule_id가 없습니다.")
                return
            
            # 기존 스케줄 조회
            from sqlalchemy import select
            stmt = select(Schedule).where(Schedule.id == schedule_id)
            result = await session.execute(stmt)
            existing_schedule = result.scalar_one_or_none()
            
            if not existing_schedule:
                logger.error(f"ID {schedule_id}에 해당하는 스케줄을 찾을 수 없습니다.")
                return
            
            # 스케줄 삭제
            await session.delete(existing_schedule)
            await session.commit()
            
            logger.info(f"Schedule 삭제 완료 - ID: {schedule_id}")
            
        except Exception as e:
            logger.error(f"데이터베이스 삭제 중 오류: {e}")
            await session.rollback()
            raise  # 에러를 다시 발생시켜서 상위에서 처리할 수 있도록