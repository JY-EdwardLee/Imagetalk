/**
 * 언어 이름 -> Papago API 언어 코드 매핑
 * @param {'한국어'|'English'|'日本語'|'中文'|string} languageName
 * @returns {string} Papago API 언어 코드 (ko, en, ja, zh-CN 등)
 */
export function mapLanguageToCode(languageName) {
   if (!languageName) return 'ko';
   switch (languageName) {
      case '한국어':
         return 'ko';
      case 'English':
         return 'en';
      case '日本語':
         return 'ja';
      case '中文(简体)':
         return 'zh-CN';
      case '中文(繁体)':
         return 'zh-TW';
      case 'Tiếng Việt':
         return 'vi';
      case 'Bahasa Indonesia':
         return 'id';
      case 'ภาษาไทย':
         return 'th';
      case 'Deutsch':
         return 'de';
      case 'Français':
         return 'fr';
      case 'Español':
         return 'es';
      default: {
         // fallback: 일부 코드가 그대로 올 수 있으므로 소문자로 정규화
         const lower = String(languageName).toLowerCase();
         if (lower === 'ko' || lower === 'en' || lower === 'ja') return lower;
         if (lower.startsWith('zh')) return 'zh-CN';
         if (lower.startsWith('vi')) return 'vi';
         if (lower.startsWith('id')) return 'id';
         if (lower.startsWith('th')) return 'th';
         if (lower.startsWith('de')) return 'de';
         if (lower.startsWith('fr')) return 'fr';
         if (lower.startsWith('es')) return 'es';
         return 'ko';
      }
   }
}
