# Shine

> Shine light on the truth

Shine is a multimodal conversational assistant built with Streamlit, Groq and ElevenLabs
(HETIC DIA3 project). You can talk to it by text or by voice, send it images, and hear its answers.

Flow: audio → `stt.py` → text added to the history → `llm.py` → answer → `tts.py` (if "Voice answer" is on).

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

### Images (vision)

- Add an image with the paperclip in the chat bar (JPG, PNG or WEBP), with or without a question.
- **Image size:** before sending, every image is resized with Pillow so its longest side is at most
  **1600 px** (`IMAGE_MAX_SIZE`) and saved as JPEG (quality 85). Groq refuses images above about 4 MB in base64.
  1600 px keeps the small text of a receipt readable, and even a very detailed photo stays around 2 MB in base64
  (a normal photo is a few hundred KB), so a 5 MB+ phone photo is always accepted.
  Converting everything to JPEG also means the MIME type sent (`image/jpeg`) is always the right one.
- **The vision model** (`VISION_MODEL`) is used only when the conversation window contains an image.
  Otherwise Shine uses the normal text model, which is faster.
- **Old images in the history:** only the **last image** is sent again with each request, so you can ask
  follow-up questions ("and the date?") without uploading it again. Older images are replaced by a short
  note (`[The user sent an image here earlier...]`), which keeps requests small and avoids sending
  personal photos more often than needed.
- A vision model can misread a number: double check important values (a total, a date) yourself.

### Voice input (speech to text)

- Click the microphone in the chat bar, speak, then send. The audio is transcribed by Groq Whisper
  (`STT_MODEL`), shown in your message bubble, and answered like a typed message.
- The language chosen in the sidebar is given to Whisper (`language="fr"` for French), which makes the
  transcription more accurate. Whisper can still misspell names: check the text in your bubble.

### Voice output (text to speech)

- Turn on **Voice answer** in the sidebar: each answer is also read aloud by an ElevenLabs voice
  (`TTS_MODEL` = `eleven_flash_v2_5`, their low-latency model). Groq's own voices only speak English and Arabic,
  so we use ElevenLabs for French.
- ElevenLabs is called through its REST API with `requests` (one POST per piece of text, the key in the
  `xi-api-key` header). Their Python SDK did not install on our Windows PCs (path too long).
- Before reading, the text is cleaned: Markdown symbols (`*`, `#`, `` ` ``...), list bullets, links and emojis are
  removed, so no asterisks are read aloud.
- The text is split into sentences, and the sentences are grouped into pieces of at most 400 characters
  (`TTS_MAX_CHARS`). Each piece is synthesised, and the MP3 pieces are joined, so even a long answer is read in full.
- The **Language** menu in the sidebar only lists languages where Whisper, the LLM and the voice all work
  (`LANGUAGES` in `config.py`): French and English, both read by the default ElevenLabs voice "Sarah".
- The free ElevenLabs plan has a monthly character quota: leave **Voice answer** off when you do not need it.

### Fully vocal conversation

With **Voice answer** on, speak with the microphone and listen to the answer. After each exchange, Shine shows
how long each part took and how many tokens the answer used:
`STT 0.4 s · LLM 0.7 s · TTS 1.1 s · total 2.2 s · 850 tokens`. The token count helps keep an eye on the cost and the free quota.
The goal is **under 5 seconds** between the end of your speech and the start of the audio. To get there:

- **Smaller model:** in voice mode Shine uses `VOICE_MODEL` (`openai/gpt-oss-20b`), much faster than the main model.
- **Short answers:** the extra prompt `prompts/voice.md` asks for 1 to 3 spoken sentences, and the answer is
  capped at `VOICE_MAX_TOKENS` tokens. Less text to write also means less text to synthesise.
- **Little thinking:** `gpt-oss-20b` thinks before it answers, and that thinking counts in the 200 tokens.
  In our tests 2 voice answers out of 3 came back empty; with `VOICE_REASONING_EFFORT = "low"` none did
  (6 questions out of 6 answered, in under 0.5 s).
- **Not done yet:** synthesising the first sentence while the rest is still being written. With short answers
  we did not need it to stay under 5 s.

### Errors

Shine never shows a Python error trace to the user. Every call to a provider is wrapped, and the error
becomes a clear message (`services/errors.py`):

| Problem | Message shown |
|---|---|
| Missing key in `.env` | "GROQ_API_KEY is missing. Copy .env.example to .env..." |
| Wrong key (401) | "The API key was refused..." |
| Quota reached (429) | "Too many requests: the free quota is used up for now..." |
| Timeout | "The provider took too long to answer..." |
| Refused image or audio (400) | "The provider refused this request..." |
| File that is not an image | "Shine cannot read this file as an image..." |
| No internet | "Cannot reach the provider..." |

### Settings

Every setting is in `config.py`: model names, temperature, answer length, history size, image size,
voices, languages, timeout. `app.py` never calls a provider: it only uses the classes in `services/`.

| Setting | Value | Why |
|---|---|---|
| `TEXT_MODEL` | `openai/gpt-oss-120b` | Good quality for written answers |
| `VOICE_MODEL` | `openai/gpt-oss-20b` | Very fast, for voice mode |
| `VISION_MODEL` | `qwen/qwen3.8-27b` | Reads images (only used when there is one) |
| `STT_MODEL` | `whisper-large-v3-turbo` | Fast and cheap transcription |
| `TTS_MODEL` | `eleven_flash_v2_5` | Speaks French, low latency for the voice loop, free plan |

Model names change often: check them in the [Groq](https://console.groq.com/docs/models) and
[ElevenLabs](https://elevenlabs.io/docs/models) catalogues before a demo.

### Privacy

A voice or a face photo is personal data. Shine keeps the conversation only in memory (it disappears when you
close the tab or click "New conversation"), saves nothing on disk and does not log the content. The sidebar
reminds the user that their data is sent to Groq and ElevenLabs.

## Run the tests

```bash
pytest
```

The tests never call the real APIs: the API clients are replaced by small fake clients (`tests/fakes.py`),
so the tests work without keys and use no quota. There is one test file per module, plus `test_app.py`,
which runs the Streamlit page with `AppTest`.

## Project structure

```
shine/
├── app.py              # Streamlit interface only
├── config.py           # keys, model names and settings
├── first_call.py       # step 1: one call from the terminal
├── services/
│   ├── llm.py          # ConversationAgent: history, text and image answers, streaming
│   ├── stt.py          # SpeechToText: audio -> text (Groq Whisper)
│   ├── tts.py          # TextToSpeech: text -> audio (ElevenLabs)
│   └── errors.py       # clear error messages
├── prompts/
│   ├── system.md       # Shine's personality and rules
│   └── voice.md        # extra rules when the answer is read aloud
└── tests/              # all the tests (pytest), APIs replaced by fakes
```
