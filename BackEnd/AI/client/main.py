from openai import OpenAI
from config import settings

# access token (필요시 설정)
access_token = ""

# openai client
client = OpenAI(api_key=settings.OPENAI_API_KEY)

# 회의록 예시
meeting_transcript = """
안녕하세요, 오늘 프로젝트 진행 상황을 논의해보겠습니다.

김철수: 다음주 월요일까지 API 개발을 완료해야 합니다.
이영희: 네, 그럼 이번 주 금요일 오후 2시에 중간 검토 회의를 진행하면 어떨까요?
박민수: 좋습니다. 그리고 11월 5일까지 테스트 코드 작성도 완료해야 합니다.
김철수: 데이터베이스 설계는 내일까지 마무리하겠습니다.
이영희: 프론트엔드 개발은 다음주 수요일부터 시작할 예정입니다.
"""

# MCP 서버를 통한 일정 분석 및 생성
response = client.responses.create(
    model="gpt-4o",
    tools=[
        {
            "type": "mcp",
            "server_label": "schedule_agent",
            "server_url": "http://localhost:8000",
            "required_approval": "never",
            "headers": {
                "Authorization": f"Bearer {access_token}"
            } if access_token else {}
        }
    ],
    input=f"""
다음 회의록을 분석해서 일정을 추출하고 스케줄 시스템에 등록해주세요.

프로젝트 ID: 1
사용자 ID: 123

회의록:
{meeting_transcript}

단계별로 진행해주세요:
1. 먼저 analyze_meeting_transcript로 회의록을 분석
2. extract_schedule_items로 구조화된 일정 데이터 생성
3. 각 일정에 대해 create_schedule_from_meeting으로 스케줄 시스템에 등록
"""
)

print("응답:", response)

