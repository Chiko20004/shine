import os

from dotenv import load_dotenv

load_dotenv()

# API keys, read from the .env file
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")

# Text model (check the names in https://console.groq.com/docs/models)
TEXT_MODEL = "openai/gpt-oss-120b"

# Generation settings
TEMPERATURE = 0.7
MAX_TOKENS = 1024

# Prompts
SYSTEM_PROMPT_PATH = "prompts/system.md"
