import re

from requests import Session

import config

EMOJI_PATTERN = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]")


class TextToSpeech:
    def __init__(self, session=None):
        if session is None:
            session = Session()
            session.headers["xi-api-key"] = config.ELEVENLABS_API_KEY
        self.session = session

    @staticmethod
    def clean_text(text):
        text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        text = re.sub(r"^\s*([-*+]|\d+\.)\s+", "", text, flags=re.MULTILINE)
        text = re.sub(r"[*_#`>~|]", "", text)
        text = EMOJI_PATTERN.sub("", text)
        text = re.sub(r"\s+", " ", text)
        text = re.sub(r"\s+([.,])", r"\1", text)
        return text.strip()

    @staticmethod
    def split_sentences(text):
        sentences = re.split(r"(?<=[.!?…])\s+", text)
        return [sentence for sentence in sentences if sentence.strip()]

    @staticmethod
    def group_sentences(sentences, max_chars):
        pieces = []
        current_piece = ""
        for sentence in sentences:
            if current_piece and len(current_piece) + len(sentence) + 1 > max_chars:
                pieces.append(current_piece)
                current_piece = sentence
            else:
                current_piece = f"{current_piece} {sentence}".strip()
        if current_piece:
            pieces.append(current_piece)
        return pieces

    def synthesize_piece(self, text, language):
        response = self.session.post(
            url=f"{config.TTS_URL}/{language['voice']}",
            params={"output_format": config.TTS_FORMAT},
            json={"text": text, "model_id": config.TTS_MODEL, "language_code": language["code"]},
            timeout=config.TTS_TIMEOUT,
        )
        response.raise_for_status()
        return response.content

    def synthesize(self, text, language):
        sentences = self.split_sentences(self.clean_text(text))
        pieces = self.group_sentences(sentences, max_chars=config.TTS_MAX_CHARS)
        audio_parts = []
        for piece in pieces:
            audio_parts.append(self.synthesize_piece(text=piece, language=language))
        return b"".join(audio_parts)
