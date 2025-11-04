from config import settings
import anthropic
import requests

client = anthropic.Anthropic(
    api_key=settings.GMS_API_KEY,
    base_url=settings.ANTHROPIC_API_URL
)

def schedule_ai(payload):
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
                    "url": "https:///api/mcp/call",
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

    if result:
        print("응답:", result)
    else:
        print("요청 처리 실패")