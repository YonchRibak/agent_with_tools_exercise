import os
from dotenv import load_dotenv

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# LangSmith
os.environ.setdefault("LANGCHAIN_TRACING_V2", "true")
LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY")
LANGCHAIN_PROJECT = os.getenv("LANGCHAIN_PROJECT", "AI-Experts-Agent-Exercise")

# Tools
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
EXCHANGERATE_API_KEY = os.getenv("EXCHANGERATE_API_KEY")

# Basic validation (keep minimal)
def require(var_name: str, value: str | None):
    if not value:
        raise RuntimeError(f"Missing environment variable: {var_name}")
    return value

require("GOOGLE_API_KEY", GOOGLE_API_KEY)
require("LANGCHAIN_API_KEY", LANGCHAIN_API_KEY)
require("TAVILY_API_KEY", TAVILY_API_KEY)
require("EXCHANGERATE_API_KEY", EXCHANGERATE_API_KEY)
