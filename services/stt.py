from groq import Groq

import config


class SpeechToText:
    def __init__(self, client=None):
        if client is None:
            client = Groq(api_key=config.GROQ_API_KEY)
        self.client = client

    def transcribe(self, audio_bytes, language_code):
        transcription = self.client.audio.transcriptions.create(
            file=("audio.wav", audio_bytes),
            model=config.STT_MODEL,
            language=language_code,
            temperature=0.0,
        )
        return transcription.text.strip()
