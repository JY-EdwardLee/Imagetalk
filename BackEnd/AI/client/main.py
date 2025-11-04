from fastapi import FastAPI
from api.routes import ai
import requests
import json
from config import settings
from openai import OpenAI
import anthropic

app = FastAPI()

app.include_router(ai.router, prefix="/api/ai", tags=["ai"])


# access token (필요시 설정)
access_token = ""

# API 설정
api_key = settings.GMS_API_KEY
# Anthropic API URL
anthropic_api_url = settings.ANTHROPIC_API_URL

client = anthropic.Anthropic(
    api_key=api_key,
    base_url="https://gms.ssafy.io/gmsapi/api.anthropic.com/"
)
# 회의록 예시
meeting_transcript = """
작가:
어시, 작업물 확인했어요. 채색 퀄리티는 좋아졌는데 몇 군데 수정이 필요해요.

어시:
넵! 어떤 부분이 문제였을까요?

작가:
1화 12컷 배경 쪽, 인물 뒤의 벽 질감이 너무 균일해서 입체감이 좀 부족해요.
조명 방향이 오른쪽 위라서, 벽 왼쪽 아래 쪽만 살짝 어둡게 톤 보정해주면 좋겠어요.
그리고 14컷 인물 눈동자 반사광이 살짝 어색해 보여. 브러시를 조금 더 부드럽게 쓸 수 있을까?

어시:
확인했습니다. 벽 톤은 5% 정도 어둡게, 반사광은 브러시 흐림 강도 30%로 조정해볼게요.
혹시 인물 전체 톤도 조금 더 따뜻하게 잡을까요?

작가:
응, 전체적으로 살짝 따뜻한 느낌이면 좋아요.
색상 온도는 지금보다 한 단계 정도만 높여봐요.
그리고 혹시 이번 수정 언제까지 가능할까?

어시:
오늘 밤까지 1차 수정본 보내드리고, 내일 오전에 재확인받은 뒤 최종본 드리면 될 것 같아요.
혹시 다른 컷도 함께 검토해둘까요?

작가:
좋아, 그 일정대로 가자.
이번엔 배경 톤 중심으로 먼저 손봐줘. 다른 컷은 내일 오전에 같이 보자.

어시:
네! 수정 완료되면 톤 비교 캡처 같이 첨부해서 보내드릴게요.
"""

# MCP 서버를 통한 일정 분석 및 생성
# 요청 데이터 구성
payload = {
    "messages": [
        {
            "role": "user",
            "content": f"""
다음 회의록을 분석해서 일정을 추출하고 스케줄 시스템에 등록해주세요.

프로젝트 ID: 1
사용자 ID: 123

회의록:
{meeting_transcript}

단계별로 진행해주세요:
1. 먼저  회의록을 분석
2. 구조화된 일정 데이터 생성
3. 각 일정에 대해 MCP 서버를 통한 스케줄 시스템에 등록
"""
        }
    ]
}

# 사용자 정의 서버로 POST 요청
try:
    response = client.beta.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        messages=payload.get("messages"),
        mcp_servers=[
            {
                "type": "url",
                "url": "https://0d865da2fe31.ngrok-free.app/api/mcp/call",
                "name": "schedule_agent"
            }
        ],
        extra_headers={
            "anthropic-beta": "mcp-client-2025-04-04"
        }
    )
    # resp.raise_for_status()  # HTTP 에러 체크
    result = response.json()
except requests.exceptions.RequestException as e:
    print(f"요청 실패: {e}")
    result = None

if result:
    print("응답:", result)
else:
    print("요청 처리 실패")

