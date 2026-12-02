# Shine

> Shine light on the truth

Shine is a multimodal conversational assistant built with Streamlit, Groq and ElevenLabs
(HETIC DIA3 project). You can talk to it by text or by voice, send it images, and hear its answers.

## Requirements

- Python 3.11 or newer
- A Groq API key: https://console.groq.com/keys
- An ElevenLabs API key: https://elevenlabs.io/app/settings/api-keys

## Installation

```bash
git clone <repo-url>
cd shine

python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows
.venv\Scripts\activate

pip install -r requirements.txt
```

Create your `.env` file from the example and add your keys:

```bash
cp .env.example .env
```

## First call (without Streamlit)

```bash
python first_call.py
```

It asks the same question at temperature 0 and at temperature 1, and prints each answer
with the number of tokens used. At 0 the answer is stable and plain; at 1 it is more varied.

## Run the app

```bash
streamlit run app.py
```

## Run the tests

```bash
pytest
```

The tests never call the real APIs (the API clients are replaced by fakes), so they work without keys.

## Project structure

```
shine/
├── app.py              # Streamlit interface only
├── config.py           # keys, model names and settings
├── first_call.py       # step 1: one call from the terminal
├── services/           # calls to the providers
├── prompts/            # system prompt
└── tests/              # all the tests (pytest)
```
