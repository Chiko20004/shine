from services.llm import ConversationAgent

QUESTION = "Describe a sunrise over Paris in two sentences."


def main():
    conversation_agent = ConversationAgent()
    for temperature in [0, 1]:
        conversation_agent.reset()
        answer = conversation_agent.ask_llm(text_interaction=QUESTION, temperature=temperature)
        usage = conversation_agent.last_usage
        print(f"--- temperature = {temperature} ---")
        print(answer)
        print(
            f"Tokens: {usage.prompt_tokens} in (prompt), "
            f"{usage.completion_tokens} out (answer), {usage.total_tokens} total"
        )
        print()


if __name__ == "__main__":
    main()
