"""The assistant, as a LangGraph graph:

START -> retrieve -> generate -> END
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass

from langchain_core.messages import (
    AIMessage,
    AIMessageChunk,
    AnyMessage,
    HumanMessage,
    SystemMessage,
)
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime

from agent.prompt import SYSTEM_PROMPT
from people import Employee
from rag.search import as_source, search
from settings import model

KEEP_MESSAGES = 10  # how much of the conversation the model gets back


# --- The graph ----------------------------------------------------------------
# The state is what the nodes share. MessagesState brings the list of messages,
# and we add the sources.
class State(MessagesState):
    sources: list[dict]


# What our own code passes to every node. It never changes during a question.
@dataclass(frozen=True)
class Context:
    employee: Employee


# Each node gets the state, and returns only what it changes.
def retrieve(state: State, runtime: Runtime[Context]) -> dict:
    question = state["messages"][-1].text
    return {"sources": [as_source(chunk) for chunk in search(question)]}


def generate(state: State, runtime: Runtime[Context]) -> dict:
    *earlier, question = state["messages"]
    sources = [
        format_source(number, source) for number, source in enumerate(state["sources"], start=1)
    ]
    prompt = "\n\n".join(
        [
            *sources,
            f"The employee: {runtime.context.employee.details()}",
            f"The question: {question.text}",
        ]
    )
    answer = model.invoke([SystemMessage(SYSTEM_PROMPT), *earlier, HumanMessage(prompt)])
    usage = answer.usage_metadata or {}
    print(f"[{usage.get('input_tokens')} in, {usage.get('output_tokens')} out]", flush=True)
    return {"messages": [answer]}


def format_source(number: int, source: dict) -> str:
    site = f' site="{source["site"]} only"' if source["site"] else ""
    return (
        f'<source number="{number}" document="{source["title"]}" section="{source["heading"]}" '
        f'effective="{source["effective"]}" status="{source["status"]}"{site}>\n'
        f"{source['text']}\n</source>"
    )


builder = StateGraph(State, context_schema=Context)
builder.add_node("retrieve", retrieve)
builder.add_node("generate", generate)
builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "generate")
builder.add_edge("generate", END)
graph = builder.compile()


# --- Talking to the page --------------------------------------------------------
# The conversation so far, as LangChain messages. We take out source numbers like
# [2]: each question starts counting from 1 again, so an old one would be wrong.
def to_messages(history: list[dict]) -> list[AnyMessage]:
    messages = []
    for message in history[-KEEP_MESSAGES:]:
        text = re.sub(r"\s*\[\d+(?:, *\d+)*\]", "", message["text"])
        messages.append(HumanMessage(text) if message["role"] == "user" else AIMessage(text))
    return messages


# Runs the graph, and turns what happens in it into events for the page:
#   {"type": "source", "number": 1, "title": "...", ...}  a chunk it may cite
#   {"type": "token", "text": "..."}                     a piece of the answer
def answer(question: str, employee: Employee, history: list[dict]) -> Iterator[dict]:
    stream = graph.stream(
        {"messages": [*to_messages(history), HumanMessage(question)]},
        context=Context(employee),
        stream_mode=["messages", "updates"],
    )
    for mode, data in stream:
        if mode == "messages":  # the model's words, as they arrive
            message, _ = data
            if isinstance(message, AIMessageChunk) and message.text:
                yield {"type": "token", "text": message.text}
        elif "retrieve" in data:  # this node is finished: here is what it returned
            for number, source in enumerate(data["retrieve"]["sources"], start=1):
                yield {"type": "source", "number": number, **source}
