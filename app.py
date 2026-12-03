import time

import streamlit as st

import config
from services.errors import ServiceError
from services.llm import ConversationAgent
from services.stt import SpeechToText
from services.tts import TextToSpeech

DEFAULT_IMAGE_QUESTION = "Describe this image."


class UserInterface:
    def __init__(self):
        st.set_page_config(page_title="Shine", page_icon="✨")
        st.title("✨ Shine")
        st.caption("Shine light on the truth")
        self.conversation_agent = self.get_persistent_object(name="conversation_agent", create=ConversationAgent)
        self.speech_to_text = self.get_persistent_object(name="speech_to_text", create=SpeechToText)
        self.text_to_speech = self.get_persistent_object(name="text_to_speech", create=TextToSpeech)
        self.language = config.LANGUAGES[config.DEFAULT_LANGUAGE]
        self.voice_answer = False

    @staticmethod
    def get_persistent_object(name, create):
        if name not in st.session_state:
            st.session_state[name] = create()
        return st.session_state[name]

    def show_sidebar(self):
        with st.sidebar:
            language_names = list(config.LANGUAGES.keys())
            language_name = st.selectbox(
                "Language",
                language_names,
                index=language_names.index(config.DEFAULT_LANGUAGE),
            )
            self.language = config.LANGUAGES[language_name]
            self.voice_answer = st.toggle("Voice answer")
            if st.button("New conversation"):
                self.conversation_agent.reset()
                st.rerun()
            st.caption(
                "Your messages, images and voice are sent to Groq and ElevenLabs to be processed. "
                "Shine does not save them on disk."
            )

    @staticmethod
    def display_message(role, text, image=None):
        with st.chat_message(role):
            if image is not None:
                st.image(image, width=200)
            st.markdown(text)

    def show_discussion_history(self):
        for message in self.conversation_agent.get_conversation_history():
            self.display_message(role=message["role"], text=message["text"], image=message["image"])

    @staticmethod
    def show_stats(timings, total_tokens):
        parts = [f"{name} {seconds:.1f} s" for name, seconds in timings.items()]
        total = sum(timings.values())
        stats = " · ".join(parts) + f" · total {total:.1f} s"
        if total_tokens is not None:
            stats += f" · {total_tokens} tokens"
        st.caption(stats)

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
                text_interaction = DEFAULT_IMAGE_QUESTION
        if not text_interaction:
            return
        self.display_message(role="user", text=text_interaction, image=image)
        with st.chat_message("assistant"):
            start_time = time.perf_counter()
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

    def run(self):
        self.show_sidebar()
        self.show_discussion_history()
        user_input = st.chat_input(
            "Ask Shine anything, add an image or use the microphone...",
            accept_file=True,
            accept_audio=True,
            file_type=config.IMAGE_TYPES,
        )
        if user_input:
            self.handle_user_input(user_input)


if __name__ == "__main__":
    try:
        user_interface = UserInterface()
        user_interface.run()
    except ServiceError as error:
        st.error(str(error))
