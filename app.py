import time

import streamlit as st

import config
from services.errors import ServiceError
from services.llm import ConversationAgent
from services.stt import SpeechToText
from services.tts import TextToSpeech
from translations import get_texts
from views.dashboard_view import DashboardView


class UserInterface:
    def __init__(self):
        st.set_page_config(page_title="Shine", page_icon="✨", layout="wide")
        self.conversation_agent = self.get_persistent_object(name="conversation_agent", create=ConversationAgent)
        self.speech_to_text = self.get_persistent_object(name="speech_to_text", create=SpeechToText)
        self.text_to_speech = self.get_persistent_object(name="text_to_speech", create=TextToSpeech)
        self.language = config.LANGUAGES[config.DEFAULT_LANGUAGE]
        self.texts = get_texts(self.language["code"])
        self.voice_answer = False
        self.newsroom_mode = True

    @staticmethod
    def get_persistent_object(name, create):
        if name not in st.session_state:
            st.session_state[name] = create()
        return st.session_state[name]

    def show_sidebar(self):
        with st.sidebar:
            language_names = list(config.LANGUAGES.keys())
            language_name = st.selectbox(
                "Language / Langue",
                language_names,
                index=language_names.index(config.DEFAULT_LANGUAGE),
            )
            self.language = config.LANGUAGES[language_name]
            self.texts = get_texts(self.language["code"])
            self.voice_answer = st.toggle(self.texts["voice_answer"])
            self.newsroom_mode = st.toggle(self.texts["newsroom_agents"], value=True)
            if st.button(self.texts["new_conversation"]):
                self.conversation_agent.reset()
                st.rerun()
            st.caption(self.texts["privacy"])

    @staticmethod
    def show_tool_calls(tool_calls, title):
        with st.expander(title):
            for tool_call in tool_calls:
                arguments = ", ".join(f"{name}={value}" for name, value in tool_call["arguments"].items())
                if len(arguments) > 150:
                    arguments = arguments[:150] + "..."
                st.markdown(f"**{tool_call['agent']}** → `{tool_call['tool']}` ({arguments})")

    def display_message(self, role, text, image=None, tool_calls=None):
        with st.chat_message(role):
            if image is not None:
                st.image(image, width=200)
            if tool_calls:
                self.show_tool_calls(tool_calls, self.texts["newsroom_activity"].format(count=len(tool_calls)))
            st.markdown(text)

    def show_discussion_history(self):
        for message in self.conversation_agent.get_conversation_history():
            self.display_message(
                role=message["role"],
                text=message["text"],
                image=message["image"],
                tool_calls=message["tool_calls"],
            )

    @staticmethod
    def show_stats(timings, total_tokens):
        parts = [f"{name} {seconds:.1f} s" for name, seconds in timings.items()]
        total = sum(timings.values())
        stats = " · ".join(parts) + f" · total {total:.1f} s"
        if total_tokens is not None:
            stats += f" · {total_tokens} tokens"
        st.caption(stats)

    def ask_newsroom(self, text_interaction):
        with st.spinner(self.texts["newsroom_working"]):
            answer = self.conversation_agent.ask_newsroom(
                text_interaction=text_interaction,
                country_code=DashboardView.get_country_code(),
                language_name=self.language["name"],
            )
        tool_calls = self.conversation_agent.get_conversation_history()[-1]["tool_calls"]
        if tool_calls:
            self.show_tool_calls(tool_calls, self.texts["newsroom_activity"].format(count=len(tool_calls)))
        st.markdown(answer)
        return answer

    def handle_user_input(self, user_input):
        timings = {}
        text_interaction = user_input.text
        if user_input.audio is not None:
            start_time = time.perf_counter()
            text_interaction = self.speech_to_text.transcribe(
                audio_bytes=user_input.audio.getvalue(),
                language_code=self.language["code"],
            )
            timings["STT"] = time.perf_counter() - start_time
        image = None
        if user_input.files:
            image = ConversationAgent.prepare_image(image_bytes=user_input.files[0].getvalue())
            if not text_interaction:
                text_interaction = self.texts["describe_image"]
        if not text_interaction:
            return
        self.display_message(role="user", text=text_interaction, image=image)
        with st.chat_message("assistant"):
            start_time = time.perf_counter()
            if self.newsroom_mode and image is None:
                answer = self.ask_newsroom(text_interaction=text_interaction)
            else:
                answer = st.write_stream(
                    self.conversation_agent.ask_llm_stream(
                        text_interaction=text_interaction,
                        image=image,
                        voice_mode=self.voice_answer,
                    )
                )
            timings["LLM"] = time.perf_counter() - start_time
            if self.voice_answer:
                start_time = time.perf_counter()
                audio_bytes = self.text_to_speech.synthesize(text=answer, language=self.language)
                timings["TTS"] = time.perf_counter() - start_time
                st.audio(audio_bytes, format="audio/mpeg", autoplay=True)
            self.show_stats(timings=timings, total_tokens=self.conversation_agent.last_total_tokens)

    def show_chat(self):
        messages_area = st.container()
        country = config.COUNTRIES[DashboardView.get_country_code()]
        user_input = st.chat_input(
            self.texts["chat_placeholder"].format(country=country["name"]),
            accept_file=True,
            accept_audio=True,
            file_type=config.IMAGE_TYPES,
        )
        with messages_area:
            self.show_discussion_history()
            if user_input:
                self.handle_user_input(user_input)

    def show_confirmation_card(self):
        pending_post = self.conversation_agent.get_pending_post()
        if pending_post is None:
            return
        country = config.COUNTRIES[pending_post["country_code"]]
        with st.container(border=True):
            st.markdown(self.texts["confirm_title"].format(
                country=f"{country['flag']} {country['name']}",
                channel=config.DISCORD_CHANNEL_NAME,
            ))
            st.code(pending_post["text"], language="markdown", wrap_lines=True)
            confirm_column, cancel_column = st.columns(2)
            if confirm_column.button(self.texts["confirm_button"], type="primary"):
                self.conversation_agent.confirm_pending_post()
                st.session_state.notice = self.texts["posted"].format(channel=config.DISCORD_CHANNEL_NAME)
                st.rerun()
            if cancel_column.button(self.texts["cancel_button"]):
                self.conversation_agent.cancel_pending_post()
                st.session_state.notice = self.texts["cancelled"]
                st.rerun()

    @staticmethod
    def show_notice():
        if "notice" in st.session_state:
            st.success(st.session_state.pop("notice"))

    def run(self):
        self.show_sidebar()
        st.title("✨ Shine")
        st.caption(self.texts["tagline"])
        self.show_notice()
        card_area = st.container()
        dashboard_tab, chat_tab = st.tabs([self.texts["tab_dashboard"], self.texts["tab_chat"]])
        with dashboard_tab:
            DashboardView(conversation_agent=self.conversation_agent, language=self.language, texts=self.texts).show()
        with chat_tab:
            self.show_chat()
        with card_area:
            self.show_confirmation_card()


if __name__ == "__main__":
    try:
        user_interface = UserInterface()
        user_interface.run()
    except ServiceError as error:
        st.error(str(error))
