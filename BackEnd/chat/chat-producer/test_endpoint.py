"""
media-producer 엔드포인트 테스트
"""

import httpx
import asyncio

async def test_endpoint():
    """가능한 모든 엔드포인트를 테스트"""
    base_url = "http://localhost:8000"
    endpoints = [
        "/",
        "/health",
        "/api/media/",
        "/api/media/producer/message/",
        "/api/media/docs",
        "/openapi.json"
    ]
    
    async with httpx.AsyncClient(timeout=5) as client:
        for endpoint in endpoints:
            try:
                url = base_url + endpoint
                if endpoint == "/api/media/producer/message/":
                    # POST 요청 (파일 필요)
                    print(f"테스트: {url} (POST - 파일 필요)")
                else:
                    resp = await client.get(url)
                    print(f"✅ {url}: {resp.status_code}")
                    if resp.status_code == 200:
                        print(f"   응답: {resp.text[:100]}")
            except Exception as e:
                print(f"❌ {url}: {e}")

if __name__ == "__main__":
    asyncio.run(test_endpoint())

