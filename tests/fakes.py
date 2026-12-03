from types import SimpleNamespace


def make_chat_response(answer, prompt_tokens=10, completion_tokens=20):
    usage = SimpleNamespace(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
    )
    message = SimpleNamespace(content=answer)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)


def make_stream_chunks(answer):
    chunks = []
    for word in answer.split(" "):
        delta = SimpleNamespace(content=word + " ")
        chunks.append(SimpleNamespace(choices=[SimpleNamespace(delta=delta)], x_groq=None))
    usage = SimpleNamespace(prompt_tokens=10, completion_tokens=20, total_tokens=30)
    chunks.append(SimpleNamespace(choices=[], x_groq=SimpleNamespace(usage=usage)))
    return chunks


class FakeChatCompletions:
    def __init__(self, answer):
        self.answer = answer
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if kwargs.get("stream"):
            return iter(make_stream_chunks(self.answer))
        return make_chat_response(self.answer)


class FakeGroqClient:
    def __init__(self, answer="Hello, I am Shine."):
        self.chat = SimpleNamespace(completions=FakeChatCompletions(answer))

    @property
    def calls(self):
        return self.chat.completions.calls


class FakeTranscriptions:
    def __init__(self, text):
        self.text = text
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(text=self.text)


class FakeWhisperClient:
    def __init__(self, text=" Bonjour Shine. "):
        self.audio = SimpleNamespace(transcriptions=FakeTranscriptions(text))

    @property
    def calls(self):
        return self.audio.transcriptions.calls


class FakeElevenLabsSession:
    def __init__(self):
        self.headers = {}
        self.calls = []

    def post(self, **kwargs):
        self.calls.append(kwargs)
        audio_bytes = f"<audio {len(self.calls)}>".encode("utf-8")
        return SimpleNamespace(content=audio_bytes, raise_for_status=lambda: None)
