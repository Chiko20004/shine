import os

from dotenv import load_dotenv

load_dotenv()

# API keys, read from the .env file
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")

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
LANGUAGES = {
    "Français": {"code": "fr", "voice": "EXAVITQu4vr4xnSDxMaL"},
    "English": {"code": "en", "voice": "EXAVITQu4vr4xnSDxMaL"},
}
DEFAULT_LANGUAGE = "Français"

# Robustness: how long we wait for a provider, and how many times we retry
REQUEST_TIMEOUT = 30
MAX_RETRIES = 1
