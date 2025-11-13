// Chat REST API module (axios-based)
// Uses shared axios instance configured in Baseapi.js
import papagoApi from './Baseapi';
import { mapLanguageToCode } from '../utils/languageMapper.js';
import { useUserStore } from '../store/userStore.js';

export async function translateText(text, source = 'auto', target = 'en') {
    try {
        const response = await papagoApi.post('/ai/translate_ai', { source, target, text });
        return response.data;
    } catch (error) {
        console.error('번역 API 호출 실패:', error);
        throw error;
    }
}

export async function translateTexts(texts, source = 'auto', target = 'en', messageIds = []) {
   try {
      const response = await papagoApi.post('/ai/translate_batch', { source, target, texts, message_ids: messageIds });
      return response.data;
   } catch (error) {
      console.error('배치 번역 API 호출 실패:', error);
      throw error;
   }
}

export async function translateWithUserLanguage(text, source = 'auto') {
   const { me } = useUserStore.getState();
   const target = mapLanguageToCode(me?.language);
   return translateText(text, source, target);
}

export async function translateBatchWithUserLanguage(texts, source = 'auto', messageIds = []) {
   const { me } = useUserStore.getState();
   const target = mapLanguageToCode(me?.language);
   return translateTexts(texts, source, target, messageIds);
}
