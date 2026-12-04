import json
from types import SimpleNamespace


class FakeApiError(Exception):
    def __init__(self, status_code):
        super().__init__(f"Fake error {status_code}")
        self.status_code = status_code


class APITimeoutError(Exception):
    pass


def make_chat_response(answer, prompt_tokens=10, completion_tokens=20):
    usage = SimpleNamespace(
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        total_tokens=prompt_tokens + completion_tokens,
    )
    message = SimpleNamespace(content=answer, tool_calls=None)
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
    def __init__(self, answer, dashboard_answer):
        self.answer = answer
        self.dashboard_answer = dashboard_answer
        self.calls = []
        self.error = None

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        if kwargs.get("stream"):
            return iter(make_stream_chunks(self.answer))
        last_message = str(kwargs["messages"][-1]["content"])
        if self.dashboard_answer is not None and "# Dashboard task" in last_message:
            return make_chat_response(self.dashboard_answer)
        return make_chat_response(self.answer)


class FakeGroqClient:
    def __init__(self, answer="Hello, I am Shine.", dashboard_answer=None):
        self.chat = SimpleNamespace(completions=FakeChatCompletions(answer, dashboard_answer))

    @property
    def calls(self):
        return self.chat.completions.calls


class FakeTranscriptions:
    def __init__(self, text):
        self.text = text
        self.calls = []
        self.error = None

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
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
        self.status_code = 200
        self.error = None

    def post(self, **kwargs):
        self.calls.append(kwargs)
        if self.error is not None:
            raise self.error
        audio_bytes = f"<audio {len(self.calls)}>".encode("utf-8")
        return SimpleNamespace(status_code=self.status_code, content=audio_bytes)


def make_rss(items):
    entries = ""
    for title, summary in items:
        entries += f"<item><title>{title}</title><description>{summary}</description>"
        entries += "<link>https://example.com/article</link><pubDate>Wed, 02 Dec 2026 08:00:00 GMT</pubDate></item>"
    return f"<?xml version='1.0'?><rss version='2.0'><channel><title>Feed</title>{entries}</channel></rss>".encode()


FAKE_COUNTRIES = {
    "FRA": {
        "name": "France",
        "flag": "🇫🇷",
        "outlets": [
            {"name": "Le Gauche", "url": "https://left.example/rss"},
            {"name": "Le Droit", "url": "https://right.example/rss"},
            {"name": "CNews", "url": "https://news.google.com/rss/search?q=site:cnews.fr"},
        ],
    },
    "RUS": {
        "name": "Russia",
        "flag": "🇷🇺",
        "outlets": [
            {"name": "State Agency", "url": "https://state.example/rss"},
        ],
    },
}

FAKE_RSS = {
    "https://left.example/rss": make_rss([
        ("Pension reform: unions call a new strike", "Unions say the reform is unfair to workers."),
        ("Elections: the left forms an alliance", "Left parties agree on a common list."),
    ]),
    "https://right.example/rss": make_rss([
        ("Pension reform is necessary, says the minister", "The government defends its reform."),
    ]),
    "https://news.google.com/rss/search?q=site:cnews.fr": make_rss([
        ("Strikes: travellers stuck again - CNews", "Another day of chaos in train stations."),
    ]),
    "https://state.example/rss": make_rss([
        ("The Duma votes the budget", "The Russian parliament adopts the 2027 budget."),
    ]),
}


def fake_downloader(url):
    return FAKE_RSS[url]


class FakeHttpResponse:
    def __init__(self, status_code=204):
        self.status_code = status_code


class FakeDiscordSender:
    def __init__(self, status_code=204):
        self.status_code = status_code
        self.calls = []

    def __call__(self, url, json, timeout):
        self.calls.append({"url": url, "json": json})
        return FakeHttpResponse(self.status_code)


def text_reply(text):
    return SimpleNamespace(content=text, tool_calls=None)


def tool_reply(tool_name, **arguments):
    tool_call = SimpleNamespace(
        id=f"call_{tool_name}",
        function=SimpleNamespace(name=tool_name, arguments=json.dumps(arguments)),
    )
    return SimpleNamespace(content=None, tool_calls=[tool_call])


class ScriptedCompletions:
    def __init__(self, replies, repeat_last):
        self.replies = list(replies)
        self.repeat_last = repeat_last
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if len(self.replies) > 1 or not self.repeat_last:
            reply = self.replies.pop(0)
        else:
            reply = self.replies[0]
        usage = SimpleNamespace(total_tokens=100)
        return SimpleNamespace(choices=[SimpleNamespace(message=reply)], usage=usage)


class ScriptedGroqClient:
    """Answers with the given replies, one per call, in order (for agent tests)."""

    def __init__(self, replies, repeat_last=False):
        self.chat = SimpleNamespace(completions=ScriptedCompletions(replies, repeat_last))

    @property
    def calls(self):
        return self.chat.completions.calls


FAKE_DASHBOARD_JSON = json.dumps({
    "topics": [
        {
            "title": "Elections",
            "summary": "Left parties form an alliance.",
            "article_ids": ["FRA-2"],
            "points_of_view": [{"outlet": "Le Gauche", "view": "A historic union."}],
        },
        {
            "title": "Pension reform and strikes",
            "summary": "Unions strike against the reform defended by the government.",
            "article_ids": ["FRA-1", "FRA-3", "#FRA-4", "FRA-99"],
            "points_of_view": [
                {"outlet": "Le Gauche", "view": "Unfair to workers."},
                {"outlet": "Le Droit", "view": "A necessary reform."},
                {"outlet": "CNews", "view": "Chaos for travellers."},
            ],
        },
    ]
})
