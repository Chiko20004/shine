# Shine: architecture

## Who delegates to whom, with which tools

```mermaid
flowchart TD
    U([User]) -->|clicks a country| GLOBE[views/dashboard_view.py<br/>globe + dashboard]
    U -->|text, voice or image| CHAT[app.py<br/>chat]
    CHAT -->|audio| STT[services/stt.py<br/>Groq Whisper]
    CHAT --> LLM[services/llm.py<br/>ConversationAgent]
    GLOBE --> LLM
    LLM -->|image, or agents off| VLM[Groq text / vision model]
    LLM -->|chat question| O
    LLM -->|dashboard| DB[services/dashboard.py<br/>DashboardBuilder]

    subgraph Newsroom [agents/ : the newsroom]
        O[Orchestrator]
        R[Reporter]
        A[Analyst]
        E[Editor]
        O -->|tool: reporter| R
        O -->|tool: analyst| A
        O -->|tool: prepare_discord_brief| E
    end

    DB -->|task + JSON answer| A
    E --> P[(Pending brief<br/>nothing sent)]
    R -->|tools: read_outlet, search_articles| N[tools/news.py<br/>NewsDesk]
    A -->|tool: get_country_headlines| N
    N -->|HTTP, in parallel| RSS[(RSS feeds<br/>8 to 10 outlets per country)]

    P --> CARD{{Confirmation card in app.py<br/>country + exact text}}
    CARD -->|Confirm and post| D[tools/discord.py<br/>DiscordPublisher]
    CARD -->|Cancel| X[Nothing is posted]
    D -->|webhook| DISCORD[(Discord channel)]

    CHAT -->|Voice answer on| TTS[services/tts.py<br/>ElevenLabs]
```

## The 3 layers

| Layer | Files | Rule |
|---|---|---|
| Interface | `app.py`, `views/`, `translations.py` | Shows things and reads the user's input. Never calls a provider. |
| Services and agents | `services/`, `agents/`, `tools/` | All the logic: history, agent loop, dashboard, tools, error messages. |
| Providers | Groq, ElevenLabs, RSS feeds, Discord | Only reached through the services and tools. |

## Opening a country's dashboard

1. The user clicks France on the globe. `DashboardView` calls `ConversationAgent.get_dashboard("FRA", "English")`.
2. `NewsDesk` downloads the feeds of the 10 French outlets at the same time and gives each article an id.
3. `DashboardBuilder` sends all the articles to the **Analyst** with `prompts/dashboard.md`. The Analyst answers in JSON:
   topics, summaries, article ids, one point of view per outlet.
4. Our code counts the coverage of each topic (outlets, articles per outlet), links each point of view to its
   outlet's articles, lists the outlets that did not cover the topic, and sorts the topics.
5. The dashboard is kept in memory until the user clicks Refresh.

## A chat question: "What did CNews write today?"

1. `ConversationAgent.ask_newsroom` sends the question to the **Orchestrator**, with the country selected on the globe.
2. The Orchestrator calls the `reporter` tool. The **Reporter** calls `read_outlet("France", "CNews")`.
3. The Orchestrator answers with the outlet's name and cites each article with its id, like `[#FRA-3]`.
4. Our code (`NewsDesk.add_source_links`) turns each id into a link (outlet, date, article). The tool calls are shown in the chat.

## Sending a brief to Discord (human validation)

1. The user clicks **Brief to Discord** (or asks for it in the chat: the Orchestrator calls `prepare_discord_brief`).
2. The **Editor** writes the brief from the dashboard. The text is stored as `pending_post`: nothing is sent.
3. `app.py` shows a card with the country, the channel and the exact text.
4. Only a click on **Confirm and post** calls `DiscordPublisher.post`. Cancel throws the brief away.

Each agent loop stops after `MAX_AGENT_TURNS` model calls.
