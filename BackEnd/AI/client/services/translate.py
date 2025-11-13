from config import settings
import requests
import httpx
import asyncio
from services.language_detection import detect_language

async def translate_text(text, source='ko', target='en'):
    # 언어 감지를 통해 실제 언어 확인
    detected_language = await detect_language(text)
    if detected_language != 'unknown' and detected_language == target:
        return {'translatedText': text}  # 감지된 언어가 target과 같으면 번역하지 않음
    try:
        headers = {
            "x-ncp-apigw-api-key-id": settings.PAPAGO_CLIENT_ID,
            "x-ncp-apigw-api-key": settings.PAPAGO_SECRET_KEY,
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"
        }
        
        data = {
            'source': source,
            'target': target,
            'text': text
        }
        
        response = requests.post(settings.PAPAGO_API_URL + '/translation', headers=headers, data=data)
        response.raise_for_status()
        
        result_json = response.json()
        result = result_json['message']['result']
        return result
    except requests.exceptions.RequestException as e:
        print(f"번역 API 호출 실패: {e}")
        return None

async def translate_text_async(text, source='ko', target='en'):
    async with httpx.AsyncClient() as client:
        # 언어 감지를 통해 실제 언어 확인
        detected_language = await detect_language(text)
        if detected_language != 'unknown' and detected_language == target:
            return {'translatedText': text}  # 감지된 언어가 target과 같으면 번역하지 않음

        try:
            headers = {
                "x-ncp-apigw-api-key-id": settings.PAPAGO_CLIENT_ID,
                "x-ncp-apigw-api-key": settings.PAPAGO_SECRET_KEY,
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"
            }
            
            data = {
                'source': source,
                'target': target,
                'text': text
            }
            
            response = await client.post(settings.PAPAGO_API_URL + '/translation', headers=headers, data=data)
            response.raise_for_status()
            
            result_json = response.json()
            result = result_json['message']['result']
            return result
        except httpx.RequestError as e:
            print(f"번역 API 호출 실패: {e}")
            return None
