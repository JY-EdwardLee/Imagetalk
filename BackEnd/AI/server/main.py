from fastmcp import FastMCP
import re
import json
import requests
from datetime import datetime
from typing import Dict, List, Optional

mcp = FastMCP(name="schedule_agent")

@mcp.tool
def analyze_meeting_transcript(transcript: str, project_id: int, user_id: int) -> Dict:
    """
    회의 대화/녹취록을 분석하여 일정 관련 정보를 추출합니다.
    
    Args:
        transcript: 회의 대화 내용 (텍스트)
        project_id: 프로젝트 ID
        user_id: 사용자 ID
    
    Returns:
        추출된 일정 정보들의 리스트
    """
    print(f"회의록 분석 시작 - Project: {project_id}, User: {user_id}")
    
    # 일정 관련 키워드 패턴
    schedule_patterns = {
        'date': r'(\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}월\s*\d{1,2}일|다음주|이번주|내일|모레)',
        'time': r'(\d{1,2}:\d{2}|\d{1,2}시|\d{1,2}시\s*\d{1,2}분)',
        'meeting': r'(회의|미팅|만남|논의|검토|발표|프레젠테이션)',
        'deadline': r'(마감|완료|제출|납기|데드라인)',
        'task': r'(작업|업무|개발|구현|설계|테스트|배포)'
    }
    
    extracted_schedules = []
    lines = transcript.split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
            
        # 날짜 패턴 찾기
        date_matches = re.findall(schedule_patterns['date'], line, re.IGNORECASE)
        time_matches = re.findall(schedule_patterns['time'], line, re.IGNORECASE)
        
        # 일정 관련 내용이 있는 경우
        if date_matches or any(re.search(pattern, line, re.IGNORECASE) for pattern in schedule_patterns.values()):
            schedule_item = {
                'content': line,
                'dates': date_matches,
                'times': time_matches,
                'type': 'meeting' if re.search(schedule_patterns['meeting'], line, re.IGNORECASE) else 'task'
            }
            extracted_schedules.append(schedule_item)
    
    result = {
        'project_id': project_id,
        'user_id': user_id,
        'extracted_count': len(extracted_schedules),
        'schedules': extracted_schedules
    }
    
    print(f"분석 완료 - {len(extracted_schedules)}개의 일정 항목 발견")
    return result

@mcp.tool
def extract_schedule_items(meeting_analysis: Dict) -> List[Dict]:
    """
    분석된 회의 내용에서 구조화된 일정 데이터를 생성합니다.
    
    Args:
        meeting_analysis: analyze_meeting_transcript의 결과
    
    Returns:
        구조화된 일정 데이터 리스트
    """
    print("일정 항목 구조화 시작")
    
    structured_schedules = []
    
    for item in meeting_analysis.get('schedules', []):
        # 기본 일정 구조 생성
        schedule = {
            'project_id': meeting_analysis['project_id'],
            'user_id': meeting_analysis['user_id'],
            'name': '',
            'description': item['content'],
            'start_date': None,
            'end_date': None,
            'type': item['type']
        }
        
        # 제목 추출 (첫 10단어 또는 첫 문장)
        content_words = item['content'].split()
        if len(content_words) > 10:
            schedule['name'] = ' '.join(content_words[:10]) + '...'
        else:
            schedule['name'] = item['content']
        
        # 날짜 정보 처리 (간단한 예시)
        if item['dates']:
            # 실제로는 더 정교한 날짜 파싱이 필요
            schedule['start_date'] = datetime.now().isoformat()
            schedule['end_date'] = datetime.now().isoformat()
        
        structured_schedules.append(schedule)
    
    print(f"구조화 완료 - {len(structured_schedules)}개의 일정 생성")
    return structured_schedules

@mcp.tool
def create_schedule_from_meeting(schedule_data: Dict, kafka_producer_url: str = "http://localhost:8001") -> Dict:
    """
    회의에서 추출된 일정 정보를 스케줄 시스템에 생성합니다.
    
    Args:
        schedule_data: 일정 데이터 (project_id, user_id, name, description, start_date, end_date)
        kafka_producer_url: 스케줄 프로듀서 서비스 URL
    
    Returns:
        생성 결과
    """
    print(f"일정 생성 요청 - {schedule_data.get('name', 'Unknown')}")
    
    try:
        # 스케줄 프로듀서 API 호출
        response = requests.post(
            f"{kafka_producer_url}/schedule/create",
            json=schedule_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            result = {
                'success': True,
                'message': f"일정 '{schedule_data.get('name')}' 생성 요청 완료",
                'schedule_data': schedule_data
            }
            print(f"일정 생성 성공: {schedule_data.get('name')}")
        else:
            result = {
                'success': False,
                'message': f"일정 생성 실패: {response.status_code}",
                'error': response.text
            }
            print(f"일정 생성 실패: {response.status_code}")
        
        return result
        
    except Exception as e:
        error_result = {
            'success': False,
            'message': f"일정 생성 중 오류 발생: {str(e)}",
            'schedule_data': schedule_data
        }
        print(f"일정 생성 오류: {str(e)}")
        return error_result

if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=8000,
        path="/",
        log_level="debug",
    )
