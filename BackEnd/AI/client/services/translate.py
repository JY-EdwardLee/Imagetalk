from config import settings
import requests
import httpx

client = httpx.AsyncClient(
    base_url=settings.PAPAGO_API_URL,
    headers={
        "x-ncp-apigw-api-key-id": settings.PAPAGO_CLIENT_ID,
        "x-ncp-apigw-api-key": settings.PAPAGO_SECRET_KEY,
        "Content-Type": "application/json"
    }
)
async def translate_text(text, source='ko', target='en'):
    try:
        response = client.post('', data={
            'source': source,
            'target': target,
            'text': text
        })
        response.raise_for_status()
        """
        {
            "message": {
                "result": {
                    "srcLangType": "ko",
                    "tarLangType": "vi",
                    "translatedText": "Xin chào."
                }
            }
        }
        """
        result = response.json().message.result
        return result
    except requests.exceptions.RequestException as e:
        print(f"번역 API 호출 실패: {e}")
        return None
