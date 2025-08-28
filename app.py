# app.py
import os
import traceback
import streamlit as st

# Import both agent implementations
try:
    from src.agent_graph import run_graph_agent

    LANGGRAPH_AVAILABLE = True
except Exception as e:
    LANGGRAPH_AVAILABLE = False
    langgraph_error = str(e)

try:
    from src.agent import run_agent as run_executor_agent

    EXECUTOR_AVAILABLE = True
except Exception as e:
    EXECUTOR_AVAILABLE = False
    executor_error = str(e)

from src.diagnostics import run_all_checks
import pandas as pd

# -----------------------------
# Page config
# -----------------------------
st.set_page_config(page_title="AI Research & Data Agent", page_icon="🧪", layout="centered")

st.title("AI Research & Data Agent")
st.caption("Gemini + Tavily + ExchangeRate, traced with LangSmith")

# -----------------------------
# Session state (chat history)
# -----------------------------
if "history" not in st.session_state:
    # list of tuples: ("user" | "assistant", content)
    st.session_state.history = []


# -----------------------------
# Agent selection function
# -----------------------------
def run_selected_agent(user_input: str, agent_type: str) -> str:
    """Run the selected agent implementation"""
    if agent_type == "LangGraph" and LANGGRAPH_AVAILABLE:
        return run_graph_agent(user_input)
    elif agent_type == "AgentExecutor" and EXECUTOR_AVAILABLE:
        return run_executor_agent(user_input)
    else:
        return f"Error: {agent_type} is not available."


# -----------------------------
# Sidebar: Agent selection & health checks
# -----------------------------
with st.sidebar:
    st.subheader("🤖 Agent Selection")

    # Agent type selector
    agent_options = []
    if LANGGRAPH_AVAILABLE:
        agent_options.append("LangGraph")
    if EXECUTOR_AVAILABLE:
        agent_options.append("AgentExecutor")

    if not agent_options:
        st.error("❌ No agent implementations available!")
        st.write("LangGraph error:", langgraph_error if not LANGGRAPH_AVAILABLE else "N/A")
        st.write("AgentExecutor error:", executor_error if not EXECUTOR_AVAILABLE else "N/A")
        selected_agent = None
    else:
        selected_agent = st.radio(
            "Choose agent implementation:",
            agent_options,
            index=0,
            help="LangGraph: Modern graph-based agent\nAgentExecutor: Classic LangChain agent"
        )

        # Show status
        if selected_agent == "LangGraph":
            st.success("🔗 Using LangGraph ReAct Agent")
        else:
            st.success("⚡ Using AgentExecutor")

    st.divider()
    st.subheader("Health checks")

    if st.button("Run health checks", use_container_width=True):
        results = run_all_checks()
        # build a friendly view
        rows = []
        for r in results:
            emoji = "✅" if r["ok"] else "❌"
            rows.append({"Service": r["service"], "Status": emoji, "Details": r.get("details", "")})
        df = pd.DataFrame(rows, columns=["Service", "Status", "Details"])
        st.dataframe(df, use_container_width=True, hide_index=True)

with st.sidebar:
    st.subheader("Environment check")


    def ok(name: str) -> str:
        return "✅" if os.getenv(name) else "⚠️"


    st.write(f"{ok('GOOGLE_API_KEY')} GOOGLE_API_KEY")
    st.write(f"{ok('LANGCHAIN_API_KEY')} LANGCHAIN_API_KEY")
    st.write(f"{ok('TAVILY_API_KEY')} TAVILY_API_KEY")
    st.write(f"{ok('EXCHANGERATE_API_KEY')} EXCHANGERATE_API_KEY")

    st.divider()
    st.subheader("Examples")
    examples = {
        "FX rate (JPY → USD)": "What is the current exchange rate from Japanese Yen to U.S. Dollars?",
        "Future fact (search)": "Who won the FIFA World Cup in 2025?",
        "No tools (trivia)": "What is the capital of Australia?",
        "Multi-tool":
            "What is the current exchange rate from EUR to USD? "
            "Also, find out what the 2025 winner of the Nobel Peace Prize did to earn it.",
    }
    for label, prompt in examples.items():
        if st.button(label, use_container_width=True):
            if selected_agent:
                st.session_state.history.append(("user", prompt))
                try:
                    with st.spinner(f"Thinking with {selected_agent}..."):
                        output = run_selected_agent(prompt, selected_agent)
                    st.session_state.history.append(("assistant", output))
                except Exception as e:
                    st.session_state.history.append((
                        "assistant",
                        f"Error while running the {selected_agent} agent:\n\n```\n{e}\n```\n"
                        f"```\n{traceback.format_exc()}\n```"
                    ))
                st.rerun()

# -----------------------------
# Render chat history
# -----------------------------
for role, content in st.session_state.history:
    with st.chat_message(role):
        st.markdown(content)

# -----------------------------
# Chat input
# -----------------------------
if selected_agent:  # Only show input if an agent is available
    user_msg = st.chat_input("Ask me something…")
    if user_msg:
        st.session_state.history.append(("user", user_msg))

        with st.chat_message("user"):
            st.markdown(user_msg)

        with st.chat_message("assistant"):
            try:
                with st.spinner(f"Thinking with {selected_agent}..."):
                    output = run_selected_agent(user_msg, selected_agent)
            except Exception as e:
                output = (
                    f"Error while running the {selected_agent} agent:\n\n```\n{e}\n```\n"
                    f"```\n{traceback.format_exc()}\n```"
                )
            st.markdown(output)
            st.session_state.history.append(("assistant", output))
else:
    st.error("❌ No agent implementations are available. Please check your imports and dependencies.")