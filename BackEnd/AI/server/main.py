from fastmcp import FastMCP
import re
import json
import requests
import asyncio 
from datetime import datetime
from typing import Dict, List, Optional
import os
from dotenv import load_dotenv
from starlette.responses import JSONResponse

load_dotenv()
KAFKA_PRODUCER_URL = os.getenv("KAFKA_PRODUCER_URL")
QUERY_URL = os.getenv("QUERY_URL")
DEBUG = os.getenv("DEBUG", "True")
if DEBUG == "True":
    GET_PROJECT_MEMBER_URL = "https://dev.ssafy-playcon.co.kr/api/query/projects/{project_id}/members"
    GET_PROJECT_SCHEDULE_URL = "https://dev.ssafy-playcon.co.kr/api/query/projects/{project_id}/schedules"
else:
    GET_PROJECT_MEMBER_URL = "https://ssafy-playcon.co.kr/api/query/projects/{project_id}/members"
    GET_PROJECT_SCHEDULE_URL = "https://ssafy-playcon.co.kr/api/query/projects/{project_id}/schedules"

mcp = FastMCP(name="schedule_agent", stateless_http=True)

@mcp.tool
async def get_project_member(
    project_id: int,
    GET_PROJECT_MEMBER_URL: str = GET_PROJECT_MEMBER_URL
) -> List[Optional[Dict]]:
    """
    프로젝트의 멤버를 조회합니다.
    해당 프로젝트의 멤버의 이름과 user_id를 통해서, agent가 참석자 목록을 생성할 수 있도록 합니다.
    참석자 목록은 create_schedule, update_schedule의 attendees 파라미터에 사용됩니다.
    대화에서 언급된 이름 또는 닉네임에 기반해 참석자 목록을 생성할 수 있도록 합니다.

    Args:
        project_id: 프로젝트 ID
        GET_PROJECT_MEMBER_URL: 프로젝트 멤버 조회 URL
    
    Returns:
        프로젝트 멤버 정보 리스트 (사용자 객체들)
    """
    try:
        url = GET_PROJECT_MEMBER_URL.format(project_id=project_id)
        response = requests.get(url)
        if response.status_code in [200, 201]:
            project_members = response.json().get("project_members")
            return [member.get("user") if member.get("user") else None for member in project_members]
        else:
            return response.json()
    except Exception as e:
        return e

@mcp.tool
async def get_today() -> str:
    """
    오늘의 날짜를 반환합니다.
    오늘 날짜 조회를 기반으로 일정 생성 시 start_date와 end_date를 설정합니다.
    Returns:
        오늘의 날짜 (ISO 8601 형식: YYYY-MM-DD)
    """
    return datetime.now().strftime("%Y-%m-%d")

@mcp.tool
async def get_project_schedule(
    project_id : int,
    GET_PROJECT_SCHEDULE_URL : str = GET_PROJECT_SCHEDULE_URL
) -> list[dict]:
    """
    프로젝트의 일정을 조회합니다.
    조회한 프로젝트의 일정을 기반으로 생성할 일정의 중복 여부를 검사합니다.

    Args:
        project_id: 프로젝트 ID
        GET_PROJECT_SCHEDULE_URL: 프로젝트 일정 조회 URL
    Returns:
        프로젝트 일정 정보 리스트
    """ 
    try:
        url = GET_PROJECT_SCHEDULE_URL.format(project_id=project_id)
        response = requests.get(url)
        if response.status_code in [200, 201]:
            project_schedules = response.json().get("project_schedules")
            return project_schedules
        else:
            return response.json()
    except Exception as e:
        return e

@mcp.tool
async def create_schedule(
    user_id: int,
    name: str,
    description: str,
    color: str,
    start_date: str,
    project_id: int = None,
    end_date: str = None,
    schedule_type: str = "task",
    attendees: List[int] = None,
    kafka_producer_url: str = KAFKA_PRODUCER_URL
) -> Dict:
    """
    일정을 생성합니다.
    Claude가 회의록을 분석하여 적절한 파라미터를 제공합니다.
    
    Args:
        user_id: 사용자 ID
        name: 일정 제목
        description: 일정 설명
        color: 일정 색상 (HEX, 필수)
        start_date: 시작일 (ISO 8601 형식: YYYY-MM-DDTHH:MM:SS)
        project_id: 프로젝트 ID (선택)
        end_date: 종료일 (선택, ISO 8601 형식)
        schedule_type: 일정 유형 ("meeting" 또는 "task")
        attendees: 참석자 목록 (선택)
        kafka_producer_url: 스케줄 프로듀서 서비스 URL
    
    Returns:
        생성 결과
    """
    print(f"일정 생성 요청 - {name}")
    
    schedule_data = {
        "project_id": project_id,
        "user_id": user_id,
        "name": name,
        "description": description,
        "color": color,
        "start_date": start_date,
        "end_date": end_date or start_date,
        "type": schedule_type,
        "attendees": attendees
    }
    
    try:
        response = requests.post(
            f"{kafka_producer_url}",
            json=schedule_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code in [200, 201]:
            result = {
                'success': True,
                'message': f"일정 '{name}' 생성 완료",
                'schedule_id': response.json().get('schedule_id'),
                'schedule_data': schedule_data
            }
            print(f"일정 생성 성공: {name}")
        else:
            result = {
                'success': False,
                'message': f"일정 생성 실패 (HTTP {response.status_code})",
                'error': response.text
            }
            print(f"일정 생성 실패: {response.status_code}")
        
        return result
        
    except Exception as e:
        error_result = {
            'success': False,
            'message': f"일정 생성 중 오류: {str(e)}",
            'schedule_data': schedule_data
        }
        print(f"오류 발생: {str(e)}")
        return error_result


@mcp.tool
async def create_multiple_schedules(
    schedules: List[Dict],
    kafka_producer_url: str = KAFKA_PRODUCER_URL
) -> Dict:
    """
    여러 개의 일정을 한 번에 생성합니다.
    Claude가 회의록에서 여러 일정을 추출한 경우 사용합니다.
    
    Args:
        schedules: 일정 데이터 리스트. 각 항목은 다음 필드 포함:
            - project_id: 프로젝트 ID (선택)
            - user_id: 사용자 ID  
            - name: 일정 제목
            - description: 일정 설명
            - color: 일정 색상 (HEX)
            - start_date: 시작일 (ISO 8601)
            - end_date: 종료일 (선택)
            - type: 일정 유형 ("meeting" 또는 "task")
            - attendees: 참석자 목록 (선택)
        kafka_producer_url: 스케줄 프로듀서 서비스 URL
    
    Returns:
        각 일정의 생성 결과
    """
    print(f"다중 일정 생성 요청 - {len(schedules)}개")
    
    results = {
        'total': len(schedules),
        'success_count': 0,
        'failed_count': 0,
        'details': []
    }
    
    for schedule in schedules:
        try:
            response = requests.post(
                f"{kafka_producer_url}",
                json=schedule,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code in [200, 201]:
                results['success_count'] += 1
                results['details'].append({
                    'name': schedule.get('name'),
                    'success': True,
                    'schedule_id': response.json().get('schedule_id')
                })
                print(f"{schedule.get('name')} 생성 성공")
            else:
                results['failed_count'] += 1
                results['details'].append({
                    'name': schedule.get('name'),
                    'success': False,
                    'error': response.text
                })
                print(f"{schedule.get('name')} 생성 실패")
                
        except Exception as e:
            results['failed_count'] += 1
            results['details'].append({
                'name': schedule.get('name'),
                'success': False,
                'error': str(e)
            })
            print(f"{schedule.get('name')} 오류: {str(e)}")
    
    results['message'] = f"{results['success_count']}개 성공, {results['failed_count']}개 실패"
    print(f"다중 일정 생성 완료 - {results['message']}")
    
    return results


@mcp.tool
async def update_schedule(
    schedule_id: int,
    user_id: int,
    color: str,
    project_id: int = None,
    name: str = None,
    description: str = None,
    start_date: str = None,
    end_date: str = None,
    attendees: List[str] = None,
    kafka_producer_url: str = KAFKA_PRODUCER_URL
) -> Dict:
    """
    일정을 수정합니다.
    
    Args:
        schedule_id: 일정 ID (필수)
        user_id: 사용자 ID (필수)
        color: 일정 색상 (HEX, 필수)
        project_id: 프로젝트 ID (선택)
        name: 일정 제목 (선택)
        description: 일정 설명 (선택)
        start_date: 시작일 (선택)
        end_date: 종료일 (선택)
        attendees: 참석자 목록 (선택)
        kafka_producer_url: 스케줄 프로듀서 서비스 URL
    
    Returns:
        일정 목록
    """
    print(f"일정 수정 요청 - Project: {project_id}, User: {user_id}")
    
    data = {}
    data['project_id'] = project_id
    data['user_id'] = user_id
    if start_date:
        data['start_date'] = start_date
    if end_date:
        data['end_date'] = end_date
    if name:
        data['name'] = name
    if description:
        data['description'] = description
    if color:
        data['color'] = color
    if attendees:
        data['attendees'] = attendees

    try:
        response = requests.put(
            f"{kafka_producer_url}/{schedule_id}",
            json=data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code in [200, 201]:
            schedules = response.json()
            print(f"일정 수정 성공: {len(schedules)}개")
            return {
                'success': True,
                'count': len(schedules),
                'schedules': schedules
            }
        else:
            print(f"일정 수정 실패: {response.status_code}")
            return {
                'success': False,
                'message': f"일정 수정 실패 (HTTP {response.status_code})",
                'error': response.text
            }
            
    except Exception as e:
        print(f"일정 수정 오류: {str(e)}")
        return {
            'success': False,
            'message': f"일정 수정 중 오류: {str(e)}"
        }

@mcp.tool
async def delete_schedule(
    schedule_id: int,
    kafka_producer_url: str = KAFKA_PRODUCER_URL
) -> Dict:
    """
        일정을 삭제합니다.
        
        Args:
            schedule_id: 일정 ID (필수)
            kafka_producer_url: 스케줄 프로듀서 서비스 URL    
        Returns:
            일정 목록
    """
    try:
        response = requests.delete(
            f"{kafka_producer_url}/{schedule_id}",
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code in [200, 201]:
            schedules = response.json()
            print(f"일정 삭제 성공: {len(schedules)}개")
            return {
                'success': True,
                'count': len(schedules),
                'schedules': schedules
            }
        else:
            print(f"일정 삭제 실패: {response.status_code}")
            return {
                'success': False,
                'message': f"일정 삭제 실패 (HTTP {response.status_code})",
                'error': response.text
            }
            
    except Exception as e:
        print(f"일정 삭제 오류: {str(e)}")
        return {
            'success': False,
            'message': f"일정 삭제 중 오류: {str(e)}"
        }

@mcp.custom_route("/api/mcp/health_check", methods=["GET"])
def health_check(request):
    return JSONResponse({"status": "healthy", "service": "mcp-server"})

@mcp.custom_route("/api/mcp/status", methods=["GET"])
def status(request):
    data = {
        "DEBUG": DEBUG,
        "GET_PROJECT_MEMBER_URL": GET_PROJECT_MEMBER_URL,
        "GET_PROJECT_SCHEDULE_URL": GET_PROJECT_SCHEDULE_URL,
        "KAFKA_PRODUCER_URL": KAFKA_PRODUCER_URL,
        "QUERY_URL": QUERY_URL
    }
    return JSONResponse(data)

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8080,
        path="/api/mcp/call",
        log_level="debug",
    )