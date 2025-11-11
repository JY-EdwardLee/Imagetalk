// Chat REST API module (axios-based)
// Uses shared axios instance configured in Baseapi.js
import api from './Baseapi';
import totalGetApi from './totalGetApi';

export async function translateText(text, source = 'ko', target = 'en') {
    try {
        const getUser = totalGetApi.user.getCurrentUser;
        const targetLanguage = getUser().data.language;
    } catch (error) {
        console.error('유저 정보 조회 실패:', error);
        throw error;
    }
    try {
        const response = await api.post('/papago/translate', { source, target, text });
        return response.data;
    } catch (error) {
        console.error('번역 API 호출 실패:', error);
        throw error;
    }
}
