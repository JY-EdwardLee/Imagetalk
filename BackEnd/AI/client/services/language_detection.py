from lingua import Language, LanguageDetectorBuilder

async def detect_language(text):
    languages = [Language.KOREAN, Language.ENGLISH, Language.JAPANESE, Language.CHINESE, Language.VIETNAMESE, Language.TAGALOG]
    detector = LanguageDetectorBuilder.from_languages(*languages).build()
    language = detector.detect_language_of(text)
    # Language 객체를 문자열로 변환하여 반환
    if language == Language.KOREAN:
        return "ko"
    elif language == Language.ENGLISH:
        return "en"
    elif language == Language.JAPANESE:
        return "ja"
    elif language == Language.CHINESE:
        return "zh-CN"
    elif language == Language.VIETNAMESE:
        return "vi"
    elif language == Language.TAGALOG:
        return "tl"
    elif language == Language.FRENCH:
        return "fr"
    elif language == Language.SPANISH:
        return "es"
    elif language == Language.RUSSIAN:
        return "ru"
    elif language == Language.GERMAN:
        return "de"
    elif language == Language.ITALIAN:
        return "it"
    else:
        return "unknown"
