from groq import Groq

import config
from services.errors import ServiceError, explain_error


class SpeechToText:
    def __init__(self, client=None):
        if client is None:
            if not config.GROQ_API_KEY:
                raise ServiceError("GROQ_API_KEY is missing. Copy .env.example to .env and add your Groq key.")
            client = Groq(
                api_key=config.GROQ_API_KEY,
                timeout=config.REQUEST_TIMEOUT,
                max_retries=config.MAX_RETRIES,
            )
        self.client = client

    def transcribe(self, audio_bytes, language_code):
        try:
            transcription = self.client.audio.transcriptions.create(
                file=("audio.wav", audio_bytes),
                model=config.STT_MODEL,
                language=language_code,
                temperature=0.0,
            )
        except Exception as error:
            raise ServiceError(explain_error(error))
        return transcription.text.strip()
