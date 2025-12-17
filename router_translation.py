from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import logging
import google.generativeai as genai
from config import settings

router = APIRouter(prefix="/translate", tags=["translation"])

class TranslationRequest(BaseModel):
    text: str
    source_lang: str = "en"
    target_lang: str = "ur"  # Default to Urdu

class TranslationResponse(BaseModel):
    original_text: str
    translated_text: str
    source_lang: str
    target_lang: str

# Configure Gemini API
genai.configure(api_key=settings.GEMINI_API_KEY)

async def gemini_translate(text: str, source_lang: str, target_lang: str) -> str:
    """
    Translate text using Google Gemini API
    """
    try:
        # Construct the translation prompt
        prompt = f"""
        Translate the following text from {source_lang} to {target_lang}.
        Only return the translated text, nothing else.

        Text to translate: {text}
        """

        # Initialize the model
        model = genai.GenerativeModel('gemini-2.5-flash')

        # Generate the translation
        response = model.generate_content(prompt)

        # Extract the translated text
        if hasattr(response, 'text'):
            return response.text.strip()
        elif hasattr(response, 'candidates') and response.candidates:
            candidate = response.candidates[0]
            if hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
                parts = []
                for part in candidate.content.parts:
                    if hasattr(part, 'text'):
                        parts.append(part.text)
                return " ".join(parts).strip()
            elif hasattr(candidate, 'output'):
                return candidate.output.strip()
        elif hasattr(response, '__dict__'):
            resp_dict = response.__dict__
            if 'text' in resp_dict:
                return resp_dict['text'].strip()
            elif 'candidates' in resp_dict and resp_dict['candidates']:
                candidate = resp_dict['candidates'][0]
                if hasattr(candidate, 'content') and hasattr(candidate.content, 'parts'):
                    parts = []
                    for part in candidate.content.parts:
                        if hasattr(part, 'text'):
                            parts.append(part.text)
                    return " ".join(parts).strip()

        # Fallback
        return text
    except Exception as e:
        logging.error(f"Error in Gemini translation: {e}")
        # Return original text as fallback
        return text

@router.post("/", response_model=TranslationResponse)
async def translate_text(request: TranslationRequest):
    """
    Translate text from source language to target language using Gemini
    """
    try:
        # Validate language codes
        supported_languages = ["en", "ur", "es", "fr", "de", "it", "pt", "zh", "ja", "ko", "ar", "hi"]  # Extended support
        if request.source_lang not in supported_languages or request.target_lang not in supported_languages:
            raise HTTPException(status_code=400, detail=f"Unsupported language code. Supported: {', '.join(supported_languages)}")

        # Perform translation using Gemini
        translated_text = await gemini_translate(
            request.text,
            request.source_lang,
            request.target_lang
        )

        return TranslationResponse(
            original_text=request.text,
            translated_text=translated_text,
            source_lang=request.source_lang,
            target_lang=request.target_lang
        )
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error in translation: {e}")
        raise HTTPException(status_code=500, detail="Translation service error")

# Alternative endpoint for batch translation
class BatchTranslationRequest(BaseModel):
    texts: list[str]
    source_lang: str = "en"
    target_lang: str = "ur"

class BatchTranslationResponse(BaseModel):
    translations: list[TranslationResponse]

@router.post("/batch", response_model=BatchTranslationResponse)
async def translate_batch(request: BatchTranslationRequest):
    """
    Translate multiple texts from source language to target language using Gemini
    """
    try:
        translations = []
        for text in request.texts:
            translated_text = await gemini_translate(text, request.source_lang, request.target_lang)
            translations.append(
                TranslationResponse(
                    original_text=text,
                    translated_text=translated_text,
                    source_lang=request.source_lang,
                    target_lang=request.target_lang
                )
            )

        return BatchTranslationResponse(translations=translations)
    except Exception as e:
        logging.error(f"Error in batch translation: {e}")
        raise HTTPException(status_code=500, detail="Batch translation service error")