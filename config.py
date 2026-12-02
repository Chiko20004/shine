import os

from dotenv import load_dotenv

load_dotenv()

# API keys, read from the .env file
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY", "")
