"""Framework-neutral tool functions. The LangChain, LlamaIndex and CrewAI modules wrap these.

Each tool returns compact text (JSON or CSV) because agents pay for every token of a tool result.
Errors come back as text too, so the agent can read the reason and try again.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Dict, List, Optional

from .client import AgentDataHub, AgentDataHubError

LIMITS = "Read-only, no API key. Free quota: 1,000 calls/day per IP."

DESCRIPTIONS: Dict[str, str] = {
    "agentdatahub_ask": (
        "Answer a plain-language data question with live public data: exchange rates, inflation, GDP, unemployment, "
        "interest rates, energy prices, weather, public holidays, statistics of 200+ countries. Returns compact JSON with "
        "the value, source, licence and data_freshness. Use first when you need a number or fact. " + LIMITS
    ),
    "agentdatahub_search": (
        "Search the Agent Data Hub catalog of data endpoints by keywords. Returns endpoint ids, what they hold, their "
        "parameters and a ready call. Use when agentdatahub_ask is unsure, then run the endpoint with agentdatahub_call."
    ),
    "agentdatahub_call": (
        "Run one Agent Data Hub endpoint by id with parameters, e.g. api_id='fx-currency-convert' with "
        "params={'from': 'USD', 'to': 'EUR', 'amount': 250}. Bundles answer whole tasks in one call: "
        "bundle-location-brief (weather, local time, holidays), bundle-country-brief, bundle-eurozone-brief. " + LIMITS
    ),
    "agentdatahub_series": (
        "Full official time series as compact CSV (t,value): World Bank indicators for every country since 1960, ECB "
        "exchange rates since 1999, Eurostat, ECB rates and bond yields, Statistics Canada, Destatis, German power prices. "
        "Pass query to find series ids, or series_id to get the data (optionally start, end, resample=A/Q/M/W/D). " + LIMITS
    ),
    "agentdatahub_history": (
        "Recorded history of an endpoint's answers over time (e.g. exchange rates, weather), as compact JSON. "
        "For long official histories use agentdatahub_series instead."
    ),
}


def _compact(value: Any) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _guard(fn: Callable[..., str]) -> Callable[..., str]:
    def wrapped(*args: Any, **kwargs: Any) -> str:
        try:
            return fn(*args, **kwargs)
        except AgentDataHubError as err:
            return _compact({"error": err.message, "status": err.status, "details": err.payload})

    wrapped.__name__ = fn.__name__
    wrapped.__doc__ = fn.__doc__
    return wrapped


def make_tool_functions(client: Optional[AgentDataHub] = None) -> Dict[str, Callable[..., str]]:
    """The five tools as plain Python functions (name -> function), bound to one client."""
    hub = client or AgentDataHub()

    @_guard
    def agentdatahub_ask(question: str) -> str:
        """Answer a plain-language data question with live public data."""
        return _compact(hub.ask(question))

    @_guard
    def agentdatahub_search(query: str, limit: int = 10) -> str:
        """Search the endpoint catalog by keywords."""
        return _compact(hub.search(query, limit=limit))

    @_guard
    def agentdatahub_call(api_id: str, params: Optional[Dict[str, Any]] = None, fields: Optional[str] = None) -> str:
        """Run one endpoint by id with parameters."""
        return _compact(hub.call(api_id, params or {}, fields=fields))

    @_guard
    def agentdatahub_series(
        query: Optional[str] = None,
        series_id: Optional[str] = None,
        start: Optional[str] = None,
        end: Optional[str] = None,
        resample: Optional[str] = None,
    ) -> str:
        """Find series (query) or get one full time series as CSV (series_id)."""
        if series_id:
            meta = hub.get_series(series_id, limit=1)
            csv = hub.get_series_csv(series_id, start=start, end=end, resample=resample)
            license_ = (meta.get("attribution") or {}).get("license", "") if isinstance(meta, dict) else ""
            title = meta.get("title", series_id) if isinstance(meta, dict) else series_id
            unit = meta.get("unit", "") if isinstance(meta, dict) else ""
            return f"{title} [{unit}] ({license_}):\n{csv}"
        if query:
            found = hub.search_series(query)
            return _compact([{k: s.get(k) for k in ("id", "title", "unit", "frequency", "from", "to")} for s in found])
        return _compact({"error": "Pass query to search series or series_id to get one."})

    @_guard
    def agentdatahub_history(api_id: str, params: Optional[Dict[str, Any]] = None, start: Optional[str] = None) -> str:
        """Recorded history of an endpoint's answers over time."""
        return _compact(hub.get_history(api_id, params or {}, start=start, limit=200))

    return {
        "agentdatahub_ask": agentdatahub_ask,
        "agentdatahub_search": agentdatahub_search,
        "agentdatahub_call": agentdatahub_call,
        "agentdatahub_series": agentdatahub_series,
        "agentdatahub_history": agentdatahub_history,
    }


TOOL_NAMES: List[str] = list(DESCRIPTIONS)
