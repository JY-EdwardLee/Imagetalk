// Chat REST API module (axios-based)
// Uses shared axios instance configured in Baseapi.js
import papagoApi from './Baseapi';
import totalGetApi from './totalGetApi';

export async function translateText(text, source = 'ko', target = 'en') {
    try {
        const response = await papagoApi.post('', { source, target, text });
        return response.data;
    } catch (error) {
        console.error('번역 API 호출 실패:', error);
        throw error;
    }
}
