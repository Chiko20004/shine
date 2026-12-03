import config
from services.stt import SpeechToText
from tests.fakes import FakeWhisperClient


def test_transcribe_returns_the_text():
    speech_to_text = SpeechToText(client=FakeWhisperClient(text=" Bonjour Shine. "))

    text = speech_to_text.transcribe(audio_bytes=b"fake audio", language_code="fr")

    assert text == "Bonjour Shine."


def test_the_language_and_the_model_are_given_to_whisper():
    fake_client = FakeWhisperClient()
    speech_to_text = SpeechToText(client=fake_client)

    speech_to_text.transcribe(audio_bytes=b"fake audio", language_code="fr")

    call = fake_client.calls[0]
    assert call["language"] == "fr"
    assert call["model"] == config.STT_MODEL
    assert call["file"] == ("audio.wav", b"fake audio")


def test_every_language_of_the_menu_has_a_code():
    for language in config.LANGUAGES.values():
        assert len(language["code"]) == 2
