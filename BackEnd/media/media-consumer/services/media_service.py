import sys
import os
import json

from db.database import get_db

def process_message(message):
    """
    메시지 처리 로직
    전달 받은 미디어 저장 메타 데이터를 데이터베이스에 저장
    """
    try:
        data = json.loads(message.value)
        msg_content = data.get("message", "")
        print(f"메시지 처리 - 토픽: {message.topic}, 키: {message.key}, 내용: {msg_content}")
        
        # 데이터베이스 저장 
        db = get_db()
        db.add(msg_content)
        db.commit()
        db.refresh(msg_content)

    except Exception as e:
        print(f"메시지 처리 중 오류: {e}")
