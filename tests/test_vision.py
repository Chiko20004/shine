import io
import os

from PIL import Image

import config
from services.llm import OLD_IMAGE_NOTE, ConversationAgent
from tests.fakes import FakeGroqClient

GROQ_BASE64_LIMIT = 4 * 1024 * 1024


def make_big_png():
    width, height = 2500, 2500
    noise = os.urandom(width * height * 3)
    image = Image.frombytes("RGB", (width, height), noise)
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def make_small_png():
    image = Image.new("RGBA", (50, 50), (255, 0, 0, 128))
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def test_a_photo_over_5_mb_is_resized_under_the_groq_limit():
    big_png = make_big_png()
    assert len(big_png) > 5 * 1024 * 1024

    prepared_image = ConversationAgent.prepare_image(image_bytes=big_png)
    data_url = ConversationAgent.encode_image(image_bytes=prepared_image)

    assert len(data_url) < GROQ_BASE64_LIMIT
    resized = Image.open(io.BytesIO(prepared_image))
    assert max(resized.size) == config.IMAGE_MAX_SIZE


def test_every_image_becomes_a_jpeg_with_the_right_mime_type():
    prepared_image = ConversationAgent.prepare_image(image_bytes=make_small_png())

    assert Image.open(io.BytesIO(prepared_image)).format == "JPEG"
    assert ConversationAgent.encode_image(prepared_image).startswith("data:image/jpeg;base64,")


def test_the_vision_model_is_used_only_with_an_image():
    fake_client = FakeGroqClient()
    conversation_agent = ConversationAgent(client=fake_client)
    image = ConversationAgent.prepare_image(image_bytes=make_small_png())

    conversation_agent.ask_llm(text_interaction="Hello")
    conversation_agent.ask_llm(text_interaction="What is the total?", image=image)

    assert fake_client.calls[0]["model"] == config.TEXT_MODEL
    assert fake_client.calls[1]["model"] == config.VISION_MODEL


def test_a_follow_up_question_uses_the_same_image_without_sending_it_again():
    fake_client = FakeGroqClient(answer="The total is 12.50 euros.")
    conversation_agent = ConversationAgent(client=fake_client)
    image = ConversationAgent.prepare_image(image_bytes=make_small_png())

    conversation_agent.ask_llm(text_interaction="What is the total?", image=image)
    conversation_agent.ask_llm(text_interaction="And the date?")

    follow_up_call = fake_client.calls[1]
    assert follow_up_call["model"] == config.VISION_MODEL
    image_message = follow_up_call["messages"][1]
    assert image_message["content"][1]["type"] == "image_url"


def test_only_the_last_image_is_sent_and_older_ones_become_a_note():
    fake_client = FakeGroqClient()
    conversation_agent = ConversationAgent(client=fake_client)
    image = ConversationAgent.prepare_image(image_bytes=make_small_png())

    conversation_agent.ask_llm(text_interaction="First image", image=image)
    conversation_agent.ask_llm(text_interaction="Second image", image=image)

    messages = fake_client.calls[1]["messages"]
    assert messages[1]["content"] == f"First image\n{OLD_IMAGE_NOTE}"
    assert messages[3]["content"][0]["text"] == "Second image"
