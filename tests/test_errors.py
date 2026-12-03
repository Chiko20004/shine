import pytest
import requests

import config
from services.errors import ServiceError, explain_error
from services.llm import ConversationAgent
from services.stt import SpeechToText
from services.tts import TextToSpeech
from tests.fakes import (
    APITimeoutError,
    FakeApiError,
    FakeElevenLabsSession,
    FakeGroqClient,
    FakeWhisperClient,
)


def test_a_wrong_key_gives_a_clear_message():
    assert "API key was refused" in explain_error(FakeApiError(status_code=401))


def test_a_quota_error_gives_a_clear_message():
    assert "quota" in explain_error(FakeApiError(status_code=429))


def test_a_refused_image_gives_a_clear_message():
    assert "refused" in explain_error(FakeApiError(status_code=400))


def test_a_timeout_gives_a_clear_message():
    assert "too long" in explain_error(APITimeoutError())


def test_the_llm_raises_a_service_error_and_forgets_the_failed_message():
    fake_client = FakeGroqClient()
    fake_client.chat.completions.error = FakeApiError(status_code=429)
    conversation_agent = ConversationAgent(client=fake_client)

    with pytest.raises(ServiceError):
        list(conversation_agent.ask_llm_stream(text_interaction="Salut"))

    assert conversation_agent.get_conversation_history() == []


def test_the_llm_without_key_gives_a_clear_message(monkeypatch):
    monkeypatch.setattr(config, "GROQ_API_KEY", "")

    with pytest.raises(ServiceError, match="GROQ_API_KEY is missing"):
        ConversationAgent()


def test_a_file_that_is_not_an_image_gives_a_clear_message():
    with pytest.raises(ServiceError, match="cannot read this file"):
        ConversationAgent.prepare_image(image_bytes=b"this is not an image")


def test_stt_errors_become_service_errors():
    fake_client = FakeWhisperClient()
    fake_client.audio.transcriptions.error = APITimeoutError()
    speech_to_text = SpeechToText(client=fake_client)

    with pytest.raises(ServiceError, match="too long"):
        speech_to_text.transcribe(audio_bytes=b"audio", language_code="fr")


def test_tts_errors_become_service_errors():
    fake_session = FakeElevenLabsSession()
    fake_session.status_code = 401
    text_to_speech = TextToSpeech(session=fake_session)

    with pytest.raises(ServiceError, match="API key"):
        text_to_speech.synthesize(text="Bonjour.", language=config.LANGUAGES["Français"])


def test_tts_without_key_gives_a_clear_message(monkeypatch):
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "")
    text_to_speech = TextToSpeech()

    with pytest.raises(ServiceError, match="ELEVENLABS_API_KEY is missing"):
        text_to_speech.synthesize(text="Bonjour.", language=config.LANGUAGES["Français"])


def test_a_tts_timeout_gives_a_clear_message():
    fake_session = FakeElevenLabsSession()
    fake_session.error = requests.Timeout()
    text_to_speech = TextToSpeech(session=fake_session)

    with pytest.raises(ServiceError, match="too long"):
        text_to_speech.synthesize(text="Bonjour.", language=config.LANGUAGES["Français"])
