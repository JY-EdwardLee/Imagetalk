from config import settings
import anthropic
import requests
import json
import re
import logging

client = anthropic.AsyncAnthropic(
    api_key=settings.GMS_API_KEY,
    base_url=settings.ANTHROPIC_API_URL
)


def transform_meeting_transcript(meeting_transcript, project_id, user_id):
    """
    회의록을 구조화된 데이터로 변환
    """
    payload = {
    "messages": [
        {
            "role": "user",
            "content": f"""
    다음 회의록을 분석해서 일정을 추출하고 스케줄 시스템에 등록해주세요.

    프로젝트 ID: {project_id}
    사용자 ID: {user_id}

    회의록:
    {meeting_transcript}

    단계별로 진행해주세요:
    1. 항상 get_today() 함수를 통해 오늘의 날짜를 확인해주세요. 오늘의 연-월-일을 기준으로 작업해주세요.
    2. 먼저 대화 내용을 분석
    3. 꼭 일정만이 아니라도, 일정이 될 수 있는 내용이 있다면 일정으로 생각해주세요. 
    4. 구조화된 일정 데이터 생성
    5. 각 일정에 대해 MCP 서버를 통한 스케줄 시스템에 등록

    생성할 일정이 있을 시 "일정 생성이 완료되었습니다."를 반환해주세요.
    생성할 일정이 없을 시 "일정과 관련된 데이터가 없습니다."를 반환해주세요.
    응답 형태는 다음 형식으로 반환해주세요.
    ```JSON
    {{
        "message": "일정 생성이 완료되었습니다."
    }}
    """
            }
        ]
    }

    return payload


def _extract_json_from_markdown(text: str):
    """Claude 응답에서 마지막 ```json ... ``` 블록만 파싱해서 dict로 반환"""
    if not text:
        return None

    try:
        pattern = r"```json\s*(\{.*?\})\s*```"
        matches = re.findall(pattern, text, flags=re.IGNORECASE | re.DOTALL)
        json_str = None
        if matches:
            json_str = matches[-1]
        else:
            start = text.find("{")
            end = text.rfind("}")
            if start != -1 and end != -1 and end > start:
                json_str = text[start:end + 1]

        if not json_str:
            return None

        return json.loads(json_str)
    except Exception:
        return None


async def make_schedule(payload):
    """
    MCP 서버를 통한 일정 생성
    """
    if settings.DEBUG:
        url = "https://dev.ssafy-playcon.co.kr/api/mcp/call"
    else:
        url = "https://ssafy-playcon.co.kr/api/mcp/call"
    try:
        logging.info("MCP 서버를 통한 일정 생성을 시작합니다.")
        response = await client.beta.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            messages=payload.get("messages"),
            mcp_servers=[
                {
                    "type": "url",
                    "url": url,
                    "name": "schedule_agent"
                }
            ],
            extra_headers={
                "anthropic-beta": "mcp-client-2025-04-04"
            }
        )
        logging.info("MCP 서버를 통한 일정 생성을 완료했습니다.")
        raw_text = response.content[0].text if response.content else None
        logging.info(response.content)
        try:
            parsed = _extract_json_from_markdown(raw_text) if raw_text else None
        except Exception as e:
            logging.error(f"JSON 파싱 실패: {e}")
            parsed = None
        return raw_text, parsed
    except requests.exceptions.RequestException as e:
        print(f"요청 실패: {e}")
        return None