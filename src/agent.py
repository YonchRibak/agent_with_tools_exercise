# src/agent.py
from langchain_core.prompts import ChatPromptTemplate
from langchain.agents import create_react_agent, AgentExecutor
from langchain_tavily import TavilySearch
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents.output_parsers.react_single_input import ReActSingleInputOutputParser

from src.tools.exchange_rate import exchange_rate_tool
from src.prompts.system import SYSTEM_PROMPT
from src.config import GOOGLE_API_KEY, TAVILY_API_KEY


def make_agent() -> AgentExecutor:
    # LLM: deterministic + stop at Observation to keep ReAct tidy
    base_llm = ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        google_api_key=GOOGLE_API_KEY,
        temperature=0.0,
    )
    llm = base_llm.bind(stop=["\nObservation:"])

    # Tools
    tavily = TavilySearch(max_results=5, api_key=TAVILY_API_KEY)
    tools = [exchange_rate_tool, tavily]

    # Prompt contains {tools}, {tool_names}, {format_instructions}
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            ("human", "{input}"),
            # Scratchpad string injected by AgentExecutor
            ("assistant", "{agent_scratchpad}"),
        ]
    )

    # Pre-fill official format instructions so prompt no longer expects this var at runtime
    parser = ReActSingleInputOutputParser()
    prompt = prompt.partial(format_instructions=parser.get_format_instructions())

    # Build runnable ReAct agent
    agent_runnable = create_react_agent(llm=llm, tools=tools, prompt=prompt)

    # Executor with graceful parse recovery + a few extra iterations
    return AgentExecutor(
        agent=agent_runnable,
        tools=tools,
        verbose=False,
        handle_parsing_errors=True,
        max_iterations=8,
    )


def run_agent(user_input: str) -> str:
    agent = make_agent()
    result = agent.invoke({"input": user_input})
    return result["output"]
