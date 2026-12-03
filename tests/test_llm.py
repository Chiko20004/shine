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

