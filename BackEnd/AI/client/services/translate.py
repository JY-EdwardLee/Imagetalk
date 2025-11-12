from config import settings
import requests

def translate_text(text, source='ko', target='en'):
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
        
        response = requests.post(settings.PAPAGO_API_URL, headers=headers, data=data)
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
        result_json = response.json()
        result = result_json['message']['result']
        return result
    except requests.exceptions.RequestException as e:
        print(f"번역 API 호출 실패: {e}")
        return None
