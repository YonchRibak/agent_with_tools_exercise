# src/tools/exchange_rate.py
from typing import Annotated, Any, Dict, Union
import json
import requests
from langchain_core.tools import tool
from src.config import EXCHANGERATE_API_KEY

def _normalize_fx_payload(payload: Union[str, Dict[str, Any]]) -> Dict[str, str]:
    """
    Accepts:
      - dict: {"from_currency":"JPY","to_currency":"USD"}
      - str:  '{"from_currency":"JPY","to_currency":"USD"}'
      - dict with a JSON-string field, e.g. {"from_currency": '{"from_currency":"JPY","to_currency":"USD"}'}
    Returns:
      {"from_currency": "JPY", "to_currency": "USD"}  (uppercased)
    Raises:
      ValueError on irrecoverable formats.
    """
    data: Dict[str, Any] = {}
    # Case 1: already a dict
    if isinstance(payload, dict):
        data = payload
        # Special recovery: nested JSON in a field
        for k, v in list(data.items()):
            if isinstance(v, str) and "from_currency" in v and "to_currency" in v and "{" in v:
                try:
                    nested = json.loads(v)
                    data.update(nested)
                except Exception:
                    pass
    # Case 2: JSON string
    elif isinstance(payload, str):
        try:
            data = json.loads(payload)
        except Exception:
            raise ValueError("Action Input must be valid JSON with keys 'from_currency' and 'to_currency'.")

    from_ccy = str(data.get("from_currency", "")).strip().upper()
    to_ccy = str(data.get("to_currency", "")).strip().upper()
    if len(from_ccy) != 3 or len(to_ccy) != 3:
        raise ValueError("Both 'from_currency' and 'to_currency' must be 3-letter codes (e.g., 'JPY', 'USD').")
    return {"from_currency": from_ccy, "to_currency": to_ccy}


@tool("exchange_rate_tool")
def exchange_rate_tool(
    payload: Annotated[Union[str, Dict[str, Any]], "JSON object with 'from_currency' and 'to_currency' (dict or JSON string)"]
):
    """
    Get the current exchange rate FROM one currency TO another using ExchangeRate-API.

    Use when the user asks for a current/precise FX rate or conversion.

    Action Input (either form is acceptable):
      - Dict: {"from_currency": "JPY", "to_currency": "USD"}
      - String: "{\"from_currency\":\"JPY\",\"to_currency\":\"USD\"}"

    Returns:
      {"from": "JPY", "to": "USD", "rate": 0.0069}
      or {"error": "..."} on failure.
    """
    try:
        norm = _normalize_fx_payload(payload)
        base = norm["from_currency"]
        target = norm["to_currency"]

        url = f"https://v6.exchangerate-api.com/v6/{EXCHANGERATE_API_KEY}/latest/{base}"
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        data = resp.json()

        if data.get("result") != "success":
            return {"error": f"API error: {data.get('error-type', 'Unknown error')}"}

        rates = data.get("conversion_rates") or {}
        if target not in rates:
            return {"error": f"Currency '{target}' not found in response."}

        return {"from": base, "to": target, "rate": rates[target]}

    except requests.exceptions.Timeout:
        return {"error": "Request to ExchangeRate-API timed out."}
    except requests.exceptions.HTTPError as e:
        # NOTE: resp may not exist if the error occurred earlier, so guard it just in case
        status = getattr(e.response, "status_code", "HTTP")
        return {"error": f"HTTP error {status}: {e}"}
    except Exception as e:
        return {"error": f"Exchange rate tool failed: {e}"}
