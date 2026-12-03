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

## How Shine works

### Memory and system prompt

- The system prompt (Shine's personality and rules) is in `prompts/system.md`. It is never written in the code.
- The whole conversation is kept in a `ConversationAgent` object, stored in `st.session_state` so it survives Streamlit reruns.
- **Long conversations:** at each call we send the system prompt plus only the **last 20 messages**
  (10 exchanges, `MAX_HISTORY_MESSAGES` in `config.py`). The full history stays on screen.
- **Beyond this window**, the model has simply never seen the older messages: if the user said their name
  15 exchanges ago, Shine forgets it. We chose this "last N messages" strategy because it is simple, fast and
  keeps the cost of each call under control. A better (but more expensive) option would be to summarise
  the old messages and send the summary instead.

### Streaming

Answers are streamed with `st.write_stream`: the words appear as soon as the model writes them
(usually under 1 second), instead of waiting for the whole answer. When the stream ends, the full
text is saved in the history, so older answers are always shown in full.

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
