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
