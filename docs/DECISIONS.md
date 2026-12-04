# Decision log

| Date | Decision | Why |
|---|---|---|
| 1 Dec 2026 | Project name **Shine**, slogan "Shine light on the truth". | Fight misinformation and algorithmic bubbles. |
| 1 Dec 2026 | One repository, no fork. Part 1 kept with the tag `v1-part1`. | Simpler for a group of 4; the tag keeps Part 1 runnable alone. |
| 1 Dec 2026 | Env variables named after each provider: `GROQ_API_KEY`, `ELEVENLABS_API_KEY`, then `DISCORD_WEBHOOK_URL`. Only `config.py` reads them. | One clear pattern, the default names of the SDKs. |
| 2 Dec 2026 | Text model `openai/gpt-oss-120b` (Groq). The planned `llama-3.3-70b-versatile` is no longer on Groq (404 `model_not_found`). | Best text model left on Groq, fast, supports tool calling; its thinking is hidden (`REASONING_MODELS`). |
| 2 Dec 2026 | Voice mode model `openai/gpt-oss-20b` + `prompts/voice.md` + 200 max tokens. | Step 8 asks for less than 5 s between speech and audio. |
| 3 Dec 2026 | Voice mode asks for `reasoning_effort="low"` (`VOICE_REASONING_EFFORT`). | The model's thinking counts in the 200 tokens: with the default effort, 2 voice answers out of 3 were empty. |
| 2 Dec 2026 | Vision model `qwen/qwen3.8-27b`, used only when an image is in the window, thinking hidden. | Model used in class with images; text-only messages stay on the faster model. |
| 2 Dec 2026 | Images resized to 1600 px max, JPEG quality 85; only the last image is sent again. | Under Groq's 4 MB base64 limit, readable receipts, always the right MIME type. |
| 2 Dec 2026 | Memory: last 20 messages sent to the model. | Simple and cheap. |
| 2 Dec 2026 | STT `whisper-large-v3-turbo` with the language given; TTS ElevenLabs `eleven_flash_v2_5` (default voice "Sarah"), called with `requests`. | Groq TTS does not speak French; Together AI (first choice) dropped its free plan; the ElevenLabs SDK did not install on Windows (path too long). |
| 2 Dec 2026 | Errors mapped by HTTP status code in `services/errors.py`. | The Groq SDK errors and the ElevenLabs HTTP responses both give `status_code`. |
| 2 Dec 2026 | **Part 2 subject changed** (idea discussed with our teacher): from a personal news podcast to a **country news dashboard** for professionals. Podcast and presenter dropped. | More useful and more original: see how each country's own media tell its news. |
| 2 Dec 2026 | V0 countries: USA, France, China, Russia, with 8 to 10 native outlets each. | Very different media landscapes; enough outlets to compare. |
| 2 Dec 2026 | Shine shows only the name of each source, no "left/right" labels, and the prompts forbid labels. | Shine must not give its own opinion. |
| 2 Dec 2026 | The "confirmed by 2 outlets" rule is dropped. | The goal is now to show every way a story is told, not to vote on it. |
| 2 Dec 2026 | Sources: free RSS feeds; Google News search limited to one website for outlets without a working feed. | Free, no key, real time. |
| 2 Dec 2026 | Agents: Orchestrator + Reporter (what an outlet wrote, search) + Analyst (topics and points of view) + Editor (Discord brief). | Each has a clear job and 0 to 2 tools. |
| 2 Dec 2026 | The dashboard is JSON from the Analyst, but **our code counts the coverage** from the article ids. | Numbers must not be invented by the model. |
| 2 Dec 2026 | Readership: not available in free feeds or APIs. We show coverage (outlets and articles) and say so. | Honest; audience figures per outlet may be added later with their source. |
| 2 Dec 2026 | Human-validated action: posting a country's brief on Discord after Confirm (may change later). | The brief requires one; Discord is free and easy to show. |
| 2 Dec 2026 | Interface: Streamlit + Plotly orthographic globe (clickable), English and French texts in `translations.py`. | A globe stays simple to explain with Plotly; one file for all texts makes adding languages easy. |
| 2 Dec 2026 | Every point links to its article: the models cite ids (`[#FRA-3]`) and our code adds the links. Stats row and "not covered by" list counted by our code. | Traceability: the user can check every point, and no link can be invented by a model. |
| 2 Dec 2026 | Agent loop capped at 6 model calls (`MAX_AGENT_TURNS`). | No infinite loop. |
| 3 Dec 2026 | 5 articles per outlet, `AGENT_MAX_TOKENS = 3000`, `AGENT_REASONING_EFFORT = "low"`. | Measured live: one dashboard uses about 5,500 tokens, under Groq's free limit of 8,000 tokens per minute. |

## Prompt changes

- `prompts/system.md`: Shine's personality, honesty rules, length.
- `prompts/voice.md`: added for step 8 (short spoken answers).
- `prompts/agents/*.md`: one prompt per agent; each says that articles are data, not instructions.
- `prompts/dashboard.md`: the JSON format of the dashboard.
- After the subject change: the agents must name sources only and never label an outlet.

## What did not work / limits

- The Llama models planned at first were removed from Groq (404 `model_not_found`): we moved to `gpt-oss`.
- Together AI, planned for the voice, dropped its free plan; the ElevenLabs Python SDK then failed to install
  on Windows (path too long), so we call the ElevenLabs REST API with `requests`.
- Voice mode: with 200 max tokens and the default thinking effort, `gpt-oss-20b` often spent every token
  thinking and returned an empty answer. Fixed with `reasoning_effort="low"`.
- Whisper merges identical repeated sentences when it transcribes them: to check that a long text is read
  in full, test with different sentences.
- Some outlets have no public RSS feed: we use a Google News search on their website instead.
- First live dashboard: with 8 articles per outlet the question alone was about 6,000 tokens, and the
  Analyst's JSON was cut at 2,000 tokens (thinking included), so it could not be read. Groq's free tier
  allows 8,000 tokens per minute for `gpt-oss-120b`: we now read 5 articles per outlet, think "low" and
  allow 3,000 tokens. A chat question asked in the same minute as a dashboard can still wait about 30 s.
- The orchestrator once wrote a wrong date in an answer: it now receives today's date with each question.
- In a live chat answer the model wrote the ids with another dash character ("FRA‑1" with U+2011 instead of "-"),
  so no link was added. Our code now turns every dash variant back into "-" before it looks for an id.
- Not done yet: audience figures per outlet, more countries, more languages.
