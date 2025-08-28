# src/diagnostics.py
from __future__ import annotations
import os, requests, traceback
from typing import List, Dict, Any

# Optional imports wrapped so the whole file doesn't crash if one lib is missing
def _safe_import_langsmith():
    try:
        from langsmith import Client as LangSmithClient
        return LangSmithClient
    except Exception as e:
        return e

def _safe_import_gemini():
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI
    except Exception as e:
        return e

def _safe_import_tavily():
    try:
        from tavily import TavilyClient
        return TavilyClient
    except Exception as e:
        return e


def check_google() -> Dict[str, Any]:
    ChatGoogleGenerativeAI = _safe_import_gemini()
    if isinstance(ChatGoogleGenerativeAI, Exception):
        return {"service": "Google Gemini (LangChain)", "ok": False, "details": f"Import error: {ChatGoogleGenerativeAI}"}

    key = os.getenv("GOOGLE_API_KEY")
    if not key:
        return {"service": "Google Gemini (LangChain)", "ok": False, "details": "Missing GOOGLE_API_KEY"}

    try:
        llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash", google_api_key=key, temperature=0.0)
        msg = llm.invoke("Reply exactly with OK")
        text = (getattr(msg, "content", "") or "").strip().upper()
        return {"service": "Google Gemini (LangChain)", "ok": text == "OK", "details": text or "No response"}
    except Exception as e:
        return {"service": "Google Gemini (LangChain)", "ok": False, "details": f"{type(e).__name__}: {e}"}


def check_tavily() -> Dict[str, Any]:
    TavilyClient = _safe_import_tavily()
    if isinstance(TavilyClient, Exception):
        return {"service": "Tavily", "ok": False, "details": f"Import error: {TavilyClient}"}

    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return {"service": "Tavily", "ok": False, "details": "Missing TAVILY_API_KEY"}

    try:
        client = TavilyClient(api_key=key)
        res = client.search("ping", max_results=1)
        ok = bool(res) and isinstance(res, dict) and len(res.get("results", [])) >= 0
        return {"service": "Tavily", "ok": ok, "details": f"keys: {list(res.keys()) if isinstance(res, dict) else type(res)}"}
    except Exception as e:
        return {"service": "Tavily", "ok": False, "details": f"{type(e).__name__}: {e}"}


def check_exchangerate() -> Dict[str, Any]:
    key = os.getenv("EXCHANGERATE_API_KEY")
    if not key:
        return {"service": "ExchangeRate-API", "ok": False, "details": "Missing EXCHANGERATE_API_KEY"}

    url = f"https://v6.exchangerate-api.com/v6/{key}/latest/USD"
    try:
        resp = requests.get(url, timeout=12)
        resp.raise_for_status()
        data = resp.json()
        ok = data.get("result") == "success" and "conversion_rates" in data
        det = data.get("error-type") or (f"rates: {len(data.get('conversion_rates', {}))}" if ok else "unexpected payload")
        return {"service": "ExchangeRate-API", "ok": ok, "details": det}
    except Exception as e:
        return {"service": "ExchangeRate-API", "ok": False, "details": f"{type(e).__name__}: {e}"}


def check_langsmith() -> Dict[str, Any]:
    LangSmithClient = _safe_import_langsmith()
    if isinstance(LangSmithClient, Exception):
        return {"service": "LangSmith", "ok": False, "details": f"Import error: {LangSmithClient}"}

    if not os.getenv("LANGCHAIN_API_KEY"):
        return {"service": "LangSmith", "ok": False, "details": "Missing LANGCHAIN_API_KEY"}
    # LANGCHAIN_TRACING_V2 can be true/false; we just test connectivity
    try:
        client = LangSmithClient()
        # any lightweight call:
        projects = list(client.list_projects())  # triggers auth; response content not critical
        return {"service": "LangSmith", "ok": True, "details": f"projects: {len(projects)}"}
    except Exception as e:
        return {"service": "LangSmith", "ok": False, "details": f"{type(e).__name__}: {e}"}


def run_all_checks() -> List[Dict[str, Any]]:
    return [
        check_google(),
        check_tavily(),
        check_exchangerate(),
        check_langsmith(),
    ]
