#!/usr/bin/env python3
"""
Config 파일 테스트 스크립트
auth_service 폴더의 .env 파일을 제대로 읽을 수 있는지 확인
"""
import os
import sys
from pathlib import Path

# 현재 디렉토리를 Python path에 추가
current_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(current_dir))

print(f"현재 작업 디렉토리: {os.getcwd()}")
print(f"스크립트 위치: {current_dir}")

# .env 파일 존재 확인
env_file_path = current_dir / ".env"
print(f".env 파일 경로: {env_file_path}")
print(f".env 파일 존재: {env_file_path.exists()}")

if env_file_path.exists():
    print(f".env 파일 크기: {env_file_path.stat().st_size} bytes")

# config.py import 시도
try:
    print("\n=== Config import 시도 ===")
    from config import Settings
    print("✅ Settings 클래스 import 성공")
    
    # Settings 인스턴스 생성 시도
    print("\n=== Settings 인스턴스 생성 시도 ===")
    settings = Settings()
    print("✅ Settings 인스턴스 생성 성공")
    
    # 주요 설정값 확인
    print(f"\n=== 설정값 확인 ===")
    print(f"HOST: {getattr(settings, 'HOST', 'NOT_SET')}")
    print(f"PORT: {getattr(settings, 'PORT', 'NOT_SET')}")
    print(f"DB_HOST: {getattr(settings, 'DB_HOST', 'NOT_SET')}")
    print(f"DB_NAME: {getattr(settings, 'DB_NAME', 'NOT_SET')}")
    print(f"SECRET_KEY: {getattr(settings, 'SECRET_KEY', 'NOT_SET')[:10]}...")
    
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

# 환경변수 직접 확인
print(f"\n=== 환경변수 직접 확인 ===")
from dotenv import load_dotenv
load_dotenv(env_file_path)

test_vars = ['HOST', 'PORT', 'DB_HOST', 'DB_NAME', 'SECRET_KEY']
for var in test_vars:
    value = os.getenv(var)
    if value:
        display_value = value[:10] + "..." if var == 'SECRET_KEY' and len(value) > 10 else value
        print(f"{var}: {display_value}")
    else:
        print(f"{var}: NOT_FOUND")
