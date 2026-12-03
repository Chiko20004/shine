import config
from services.llm import ConversationAgent
from tests.fakes import FakeGroqClient


def test_ask_llm_returns_the_answer_and_the_tokens():
    fake_client = FakeGroqClient(answer="Bonjour !")
    conversation_agent = ConversationAgent(client=fake_client)

    answer = conversation_agent.ask_llm(text_interaction="Salut")

    assert answer == "Bonjour !"
    assert conversation_agent.last_usage.total_tokens == 30


def test_ask_llm_uses_the_model_from_config():
    fake_client = FakeGroqClient()
    conversation_agent = ConversationAgent(client=fake_client)

    conversation_agent.ask_llm(text_interaction="Salut")

    assert fake_client.calls[0]["model"] == config.TEXT_MODEL
    assert fake_client.calls[0]["max_tokens"] == config.MAX_TOKENS


def test_temperature_is_sent_to_the_model():
    fake_client = FakeGroqClient()
    conversation_agent = ConversationAgent(client=fake_client)

    conversation_agent.ask_llm(text_interaction="Salut", temperature=0)
    conversation_agent.ask_llm(text_interaction="Salut", temperature=1)

    assert fake_client.calls[0]["temperature"] == 0
    assert fake_client.calls[1]["temperature"] == 1


def test_three_messages_stay_in_the_history():
    conversation_agent = ConversationAgent(client=FakeGroqClient(answer="OK"))

    conversation_agent.ask_llm(text_interaction="Message 1")
    conversation_agent.ask_llm(text_interaction="Message 2")
    conversation_agent.ask_llm(text_interaction="Message 3")

    history = conversation_agent.get_conversation_history()
    user_texts = [message["text"] for message in history if message["role"] == "user"]
    assert user_texts == ["Message 1", "Message 2", "Message 3"]
    assert len(history) == 6


def test_new_conversation_empties_the_history():
    conversation_agent = ConversationAgent(client=FakeGroqClient())
    conversation_agent.ask_llm(text_interaction="Salut")

    conversation_agent.reset()

    assert conversation_agent.get_conversation_history() == []


def test_system_prompt_is_loaded_from_the_file():
    fake_client = FakeGroqClient()
    conversation_agent = ConversationAgent(client=fake_client)

    conversation_agent.ask_llm(text_interaction="Salut")

    with open(config.SYSTEM_PROMPT_PATH, encoding="utf-8") as prompt_file:
        expected_prompt = prompt_file.read()
    first_message = fake_client.calls[0]["messages"][0]
    assert first_message == {"role": "system", "content": expected_prompt}


def test_the_system_prompt_is_not_shown_in_the_history():
    conversation_agent = ConversationAgent(client=FakeGroqClient())
    conversation_agent.ask_llm(text_interaction="Salut")

    roles = [message["role"] for message in conversation_agent.get_conversation_history()]
    assert "system" not in roles


def test_the_name_is_still_sent_three_messages_later():
    fake_client = FakeGroqClient(answer="OK")
    conversation_agent = ConversationAgent(client=fake_client)

    conversation_agent.ask_llm(text_interaction="Je m'appelle Léa")
    conversation_agent.ask_llm(text_interaction="Il fait beau")
    conversation_agent.ask_llm(text_interaction="J'aime le sport")
    conversation_agent.ask_llm(text_interaction="Comment je m'appelle ?")

    last_messages = fake_client.calls[-1]["messages"]
    sent_texts = [message["content"] for message in last_messages]
    assert "Je m'appelle Léa" in sent_texts


def test_only_the_last_messages_are_sent_in_long_conversations():
    fake_client = FakeGroqClient(answer="OK")
    conversation_agent = ConversationAgent(client=fake_client)

    for number in range(30):
        conversation_agent.ask_llm(text_interaction=f"Message {number}")

    last_messages = fake_client.calls[-1]["messages"]
    assert len(last_messages) == config.MAX_HISTORY_MESSAGES + 1
    assert last_messages[0]["role"] == "system"
    assert last_messages[-1]["content"] == "Message 29"
    assert len(conversation_agent.get_conversation_history()) == 60


def test_streaming_gives_the_answer_piece_by_piece():
    fake_client = FakeGroqClient(answer="Bonjour je suis Shine")
    conversation_agent = ConversationAgent(client=fake_client)

    pieces = list(conversation_agent.ask_llm_stream(text_interaction="Salut"))

    assert len(pieces) == 4
    assert fake_client.calls[0]["stream"] is True


def test_the_full_streamed_answer_is_stored_in_the_history():
    conversation_agent = ConversationAgent(client=FakeGroqClient(answer="Bonjour je suis Shine"))

    list(conversation_agent.ask_llm_stream(text_interaction="Salut"))

    last_message = conversation_agent.get_conversation_history()[-1]
    assert last_message["role"] == "assistant"
    assert last_message["text"].strip() == "Bonjour je suis Shine"


def test_voice_mode_uses_the_small_model_short_answers_and_the_voice_prompt():
    fake_client = FakeGroqClient()
    conversation_agent = ConversationAgent(client=fake_client)

    list(conversation_agent.ask_llm_stream(text_interaction="Salut", voice_mode=True))

    call = fake_client.calls[0]
    assert call["model"] == config.VOICE_MODEL
    assert call["max_tokens"] == config.VOICE_MAX_TOKENS
    assert call["reasoning_effort"] == config.VOICE_REASONING_EFFORT
    assert call["messages"][1] == {"role": "system", "content": conversation_agent.voice_prompt}


def test_text_mode_does_not_use_the_voice_prompt():
    fake_client = FakeGroqClient()
    conversation_agent = ConversationAgent(client=fake_client)

    list(conversation_agent.ask_llm_stream(text_interaction="Salut"))

    system_messages = [m for m in fake_client.calls[0]["messages"] if m["role"] == "system"]
    assert len(system_messages) == 1
    assert "reasoning_effort" not in fake_client.calls[0]


def test_streaming_keeps_the_number_of_tokens_used():
    conversation_agent = ConversationAgent(client=FakeGroqClient(answer="Bonjour"))

    list(conversation_agent.ask_llm_stream(text_interaction="Salut"))

    assert conversation_agent.last_total_tokens == 30
