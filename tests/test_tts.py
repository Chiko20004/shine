import config
from services.tts import TextToSpeech
from tests.fakes import FakeElevenLabsSession

FRENCH = config.LANGUAGES["Français"]

FIVE_SENTENCES = (
    "**Bonjour** ! Je suis *Shine* ✨. "
    "Voici la météo du jour. Il fera beau à Paris 😀. "
    "Bonne journée à toi !"
)


def test_clean_text_removes_markdown_and_emojis():
    cleaned = TextToSpeech.clean_text(text=FIVE_SENTENCES)

    assert "*" not in cleaned
    assert "✨" not in cleaned
    assert "😀" not in cleaned
    assert cleaned.startswith("Bonjour ! Je suis Shine.")


def test_clean_text_keeps_the_words_of_lists_and_links():
    text = "# Titre\n- premier point\n- second point\nVoir [le site](https://example.com)."

    cleaned = TextToSpeech.clean_text(text=text)

    assert cleaned == "Titre premier point second point Voir le site."


def test_split_sentences_finds_the_five_sentences():
    sentences = TextToSpeech.split_sentences(text=TextToSpeech.clean_text(FIVE_SENTENCES))

    assert len(sentences) == 5


def test_long_text_is_cut_between_sentences():
    sentences = ["A" * 300 + ".", "B" * 300 + ".", "C" * 50 + "."]

    pieces = TextToSpeech.group_sentences(sentences=sentences, max_chars=400)

    assert len(pieces) == 2
    assert pieces[0] == sentences[0]
    assert pieces[1] == sentences[1] + " " + sentences[2]


def test_synthesize_reads_the_whole_answer_in_french():
    fake_session = FakeElevenLabsSession()
    text_to_speech = TextToSpeech(session=fake_session)
    long_answer = " ".join([f"Phrase numéro {number} avec quelques mots en plus." for number in range(20)])

    audio_bytes = text_to_speech.synthesize(text=long_answer, language=FRENCH)

    sent_text = " ".join(call["json"]["text"] for call in fake_session.calls)
    assert sent_text == long_answer
    assert len(fake_session.calls) > 1
    assert audio_bytes == b"".join(f"<audio {n}>".encode() for n in range(1, len(fake_session.calls) + 1))
    for call in fake_session.calls:
        assert call["json"]["model_id"] == config.TTS_MODEL
        assert call["url"].endswith(FRENCH["voice"])
        assert call["json"]["language_code"] == "fr"


def test_every_language_of_the_menu_has_a_voice():
    for language in config.LANGUAGES.values():
        assert language["voice"]


def test_the_key_is_sent_in_the_elevenlabs_header(monkeypatch):
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "test-key")

    text_to_speech = TextToSpeech()

    assert text_to_speech.session.headers["xi-api-key"] == "test-key"
