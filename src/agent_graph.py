# src/agent_graph.py
from __future__ import annotations
import inspect
import re
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage
from langchain_tavily import TavilySearch

from src.tools.exchange_rate import exchange_rate_tool
from src.prompts.system import SYSTEM_PROMPT
from src.config import GOOGLE_API_KEY, TAVILY_API_KEY


def make_graph_agent():
    model = ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=GOOGLE_API_KEY,
        temperature=0.0,
    )

    # Tools (standard LangChain tools work with LangGraph prebuilt)
    tavily = TavilySearch(max_results=5, api_key=TAVILY_API_KEY)
    tools = [exchange_rate_tool, tavily]

    # Build args adaptively depending on your installed langgraph version
    kwargs = {"model": model, "tools": tools}
    params = inspect.signature(create_react_agent).parameters

    # Prefer the most recent names first, fall back to older ones.
    # Some versions: instructions=... ; others: state_modifier=... ; some: neither
    if "state_modifier" in params:
        kwargs["state_modifier"] = SYSTEM_PROMPT
    elif "instructions" in params:
        kwargs["instructions"] = SYSTEM_PROMPT
    elif "prompt" in params:
        # Some older builds accept a string prompt; if it errors, we'll fall back below.
        kwargs["prompt"] = SYSTEM_PROMPT

    try:
        graph = create_react_agent(**kwargs)
    except TypeError:
        # If our guess about the parameter name was wrong, try without custom instructions.
        graph = create_react_agent(model=model, tools=tools)

    return graph


def extract_final_answer(agent_output: str) -> str:
    """
    Extract just the final answer from ReAct agent output.

    The ReAct format includes:
    Thought: ...
    Action: ...
    Action Input: ...
    Observation: ...
    Thought: ...
    Final Answer: <the actual answer>

    We want to return only the content after "Final Answer:"
    """
    # Look for "Final Answer:" and extract everything after it
    final_answer_match = re.search(r"Final Answer:\s*(.*?)(?:\n|$)", agent_output, re.DOTALL)

    if final_answer_match:
        return final_answer_match.group(1).strip()

    # Fallback: if no "Final Answer:" found, look for the last meaningful line
    lines = agent_output.strip().split('\n')
    for line in reversed(lines):
        line = line.strip()
        if line and not line.startswith(('Thought:', 'Action:', 'Action Input:', 'Observation:')):
            return line

    # If all else fails, return the original output
    return agent_output


def run_graph_agent(user_input: str) -> str:
    graph = make_graph_agent()
    state = graph.invoke(
        {"messages": [HumanMessage(content=user_input)]},
        config={
            "run_name": "LangGraph ReAct Agent",
            "tags": ["school-exercise", "langgraph"],
            "metadata": {"model": "gemini-1.5-flash"},
        },
    )
    msgs = state["messages"]

    # Get the raw agent output
    raw_output = ""
    for m in reversed(msgs):
        if getattr(m, "type", "") in ("ai", "assistant"):
            raw_output = m.content
            break

    if not raw_output and msgs:
        raw_output = msgs[-1].content

    # Extract just the final answer
    clean_answer = extract_final_answer(raw_output)

    return clean_answer