"""The assistant: one question goes in, and events for the page come out."""

import re
from collections.abc import Iterator

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage, SystemMessage

from agent.prompt import SYSTEM_PROMPT
from people import Employee
from settings import model

KEEP_MESSAGES = 10  # how much of the conversation the model gets back


# The conversation so far, as LangChain messages. We take out source numbers like
# [2]: each question starts counting from 1 again, so an old one would be wrong.
def to_messages(history: list[dict]) -> list[AnyMessage]:
    messages = []
    for message in history[-KEEP_MESSAGES:]:
        text = re.sub(r"\s*\[\d+(?:, *\d+)*\]", "", message["text"])
        messages.append(HumanMessage(text) if message["role"] == "user" else AIMessage(text))
    return messages


# Sends the messages to the model, and passes on the answer in pieces, as they
# arrive. Each piece is an event for the page.
def stream_model(messages: list[AnyMessage]) -> Iterator[dict]:
    tokens_in = 0
    for chunk in model.stream(messages):
        if chunk.usage_metadata:
            tokens_in = max(tokens_in, chunk.usage_metadata["input_tokens"])
        if chunk.text:
            yield {"type": "token", "text": chunk.text}
    print(f"[{tokens_in} tokens in]", flush=True)


def answer(question: str, employee: Employee, history: list[dict]) -> Iterator[dict]:
    return stream_model(
        [SystemMessage(SYSTEM_PROMPT), *to_messages(history), HumanMessage(question)]
    )
