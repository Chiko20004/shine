import os

from dotenv import load_dotenv

load_dotenv()

# API keys, read from the .env file
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")

# Text model (check the names in https://console.groq.com/docs/models)
TEXT_MODEL = "openai/gpt-oss-120b"

# Smaller and faster model, used when the voice answer is on (to answer quickly)
VOICE_MODEL = "openai/gpt-oss-20b"

# Generation settings
TEMPERATURE = 0.7
MAX_TOKENS = 1024
VOICE_MAX_TOKENS = 200
# The voice model thinks before answering, and the thinking counts in VOICE_MAX_TOKENS:
# with less thinking, the short answer always fits
VOICE_REASONING_EFFORT = "low"

# Memory: only the last messages are sent to the model (10 exchanges = 20 messages)
MAX_HISTORY_MESSAGES = 20

# Prompts
SYSTEM_PROMPT_PATH = "prompts/system.md"
VOICE_PROMPT_PATH = "prompts/voice.md"

# Vision model, used only when the conversation contains an image
VISION_MODEL = "qwen/qwen3.8-27b"
# Models that "think" before answering: we ask Groq to hide the thinking
REASONING_MODELS = ["qwen/qwen3.8-27b", "openai/gpt-oss-120b", "openai/gpt-oss-20b"]

# Images: resized so that the longest side is at most IMAGE_MAX_SIZE pixels, then saved as JPEG
IMAGE_TYPES = ["jpg", "jpeg", "png", "webp"]
IMAGE_MAX_SIZE = 1600
IMAGE_JPEG_QUALITY = 85

# Speech to text (Groq Whisper)
STT_MODEL = "whisper-large-v3-turbo"

# Text to speech (ElevenLabs REST API, called with requests)
TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech"
TTS_MODEL = "eleven_flash_v2_5"
TTS_FORMAT = "mp3_44100_128"
# Long answers are cut into pieces of whole sentences, each one at most this long
TTS_MAX_CHARS = 400

# Languages offered in the app: only languages where speech to text (Whisper),
# the LLM and the ElevenLabs voice all work.
# code = language given to Whisper and to the voice, voice = ElevenLabs voice id
# ("Sarah", a default voice: the flash model reads both languages with it)
# name = how we name the language in the prompts (dashboards and briefs are written in it)
LANGUAGES = {
    "English": {"code": "en", "voice": "EXAVITQu4vr4xnSDxMaL", "name": "English"},
    "Français": {"code": "fr", "voice": "EXAVITQu4vr4xnSDxMaL", "name": "French"},
}
DEFAULT_LANGUAGE = "English"

# Robustness: how long we wait for a provider, and how many times we retry
REQUEST_TIMEOUT = 30
MAX_RETRIES = 1

# ---------------------------------------------------------------------------
# Part 2: country news dashboard
# ---------------------------------------------------------------------------

# Outlets native to each country, read with RSS. Shine only shows the name of the source:
# it never labels an outlet (left, right...) and gives no opinion.
# A "news.google.com/rss/search?q=site:..." URL is used for outlets without a working RSS feed:
# it lists the latest articles of that website only.
# Run `python check_feeds.py` to check that every feed works from your network.


def google_news(site, language="en", region="US"):
    return f"https://news.google.com/rss/search?q=site:{site}&hl={language}&gl={region}&ceid={region}:{language}"


COUNTRIES = {
    "USA": {
        "name": "United States",
        "flag": "🇺🇸",
        "outlets": [
            {"name": "The New York Times", "url": "https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml"},
            {"name": "The Washington Post", "url": "https://feeds.washingtonpost.com/rss/national"},
            {"name": "CNN", "url": google_news("cnn.com")},
            {"name": "NPR", "url": "https://feeds.npr.org/1001/rss.xml"},
            {"name": "Associated Press", "url": google_news("apnews.com")},
            {"name": "The Wall Street Journal", "url": google_news("wsj.com")},
            {"name": "Fox News", "url": "https://moxie.foxnews.com/google-publisher/latest.xml"},
            {"name": "New York Post", "url": "https://nypost.com/feed/"},
            {"name": "Breitbart", "url": google_news("breitbart.com")},
        ],
    },
    "FRA": {
        "name": "France",
        "flag": "🇫🇷",
        "outlets": [
            {"name": "Le Monde", "url": "https://www.lemonde.fr/rss/une.xml"},
            {"name": "Le Figaro", "url": "https://www.lefigaro.fr/rss/figaro_actualites.xml"},
            {"name": "Libération", "url": "https://www.liberation.fr/arc/outboundfeeds/rss/?outputType=xml"},
            {"name": "Les Échos", "url": google_news("lesechos.fr", "fr", "FR")},
            {"name": "Le Parisien", "url": google_news("leparisien.fr", "fr", "FR")},
            {"name": "franceinfo", "url": "https://www.francetvinfo.fr/titres.rss"},
            {"name": "BFMTV", "url": google_news("bfmtv.com", "fr", "FR")},
            {"name": "CNews", "url": google_news("cnews.fr", "fr", "FR")},
            {"name": "L'Humanité", "url": "https://www.humanite.fr/feed"},
            {"name": "Mediapart", "url": "https://www.mediapart.fr/articles/feed"},
        ],
    },
    "CHN": {
        "name": "China",
        "flag": "🇨🇳",
        "outlets": [
            {"name": "Xinhua", "url": google_news("news.cn")},
            {"name": "People's Daily", "url": google_news("en.people.cn")},
            {"name": "China Daily", "url": google_news("chinadaily.com.cn")},
            {"name": "Global Times", "url": "https://www.globaltimes.cn/rss/outbrain.xml"},
            {"name": "CGTN", "url": google_news("cgtn.com")},
            {"name": "Sixth Tone", "url": google_news("sixthtone.com")},
            {"name": "Caixin", "url": google_news("caixinglobal.com")},
            {"name": "South China Morning Post", "url": "https://www.scmp.com/rss/4/feed"},
        ],
    },
    "RUS": {
        "name": "Russia",
        "flag": "🇷🇺",
        "outlets": [
            {"name": "TASS", "url": "https://tass.com/rss/v2.xml"},
            {"name": "RIA Novosti", "url": "https://ria.ru/export/rss2/archive/index.xml"},
            {"name": "RT", "url": "https://www.rt.com/rss/news/"},
            {"name": "Interfax", "url": "https://www.interfax.ru/rss.asp"},
            {"name": "Kommersant", "url": "https://www.kommersant.ru/RSS/news.xml"},
            {"name": "Meduza", "url": "https://meduza.io/rss/en/all"},
            {"name": "Novaya Gazeta Europe", "url": "https://novayagazeta.eu/feed/rss"},
            {"name": "The Moscow Times", "url": "https://www.themoscowtimes.com/rss/news"},
        ],
    },
}
DEFAULT_COUNTRY = "FRA"

# Where each country is on the globe (the globe turns to it when it is selected)
COUNTRY_POSITIONS = {
    "USA": {"lat": 39, "lon": -98},
    "FRA": {"lat": 46, "lon": 2},
    "CHN": {"lat": 35, "lon": 104},
    "RUS": {"lat": 60, "lon": 90},
}

# 5 articles per outlet keeps one dashboard under Groq's free limit of 8,000 tokens per minute
MAX_ARTICLES_PER_OUTLET = 5
ARTICLE_SUMMARY_CHARS = 150
# News feeds are downloaded again when they are older than this (in seconds)
NEWS_REFRESH_SECONDS = 15 * 60
NEWS_TIMEOUT = 10

# Discord (the only action that needs the user's confirmation)
DISCORD_CHANNEL_NAME = "#shine-briefs"
DISCORD_MAX_CHARS = 1900

# Agents (the model must support tool calling)
AGENT_MODEL = "openai/gpt-oss-120b"
AGENT_TEMPERATURE = 0.3
AGENT_MAX_TOKENS = 3000
# gpt-oss thinks before answering and the thinking counts in AGENT_MAX_TOKENS:
# "low" keeps it short so the dashboard JSON (about 1,500 tokens) always fits
AGENT_REASONING_EFFORT = "low"
# The agent loop stops after this many model calls, even if the work is not finished
MAX_AGENT_TURNS = 6
AGENT_PROMPTS_FOLDER = "prompts/agents"

# Dashboard: how many main topics the analyst keeps for a country
DASHBOARD_MAX_TOPICS = 6
DASHBOARD_PROMPT_PATH = "prompts/dashboard.md"
