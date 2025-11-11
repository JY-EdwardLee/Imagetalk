from config import settings
import anthropic
import requests

client = anthropic.Anthropic(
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
    1. 먼저 회의록을 분석
    2. 구조화된 일정 데이터 생성
    3. 각 일정에 대해 MCP 서버를 통한 스케줄 시스템에 등록
    """
            }
        ]
    }

    return payload

async def make_schedule(payload):
    """
    MCP 서버를 통한 일정 생성
    """
    try:
        response = client.beta.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1000,
            messages=payload.get("messages"),
            mcp_servers=[
                {
                    "type": "url",
                    "url": "https://dev.ssafy-playcon.co.kr/api/mcp/call",
                    "name": "schedule_agent"
                }
            ],
            extra_headers={
                "anthropic-beta": "mcp-client-2025-04-04"
            }
        )
        result = response.json()
    except requests.exceptions.RequestException as e:
        print(f"요청 실패: {e}")
        result = None

    # 테스트용 로그
    # if result:
    #     print("응답:", result)
    # else:
    #     print("요청 처리 실패")