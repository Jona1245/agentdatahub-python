"""Small, dependency-free client for the Agent Data Hub API (https://api.agentdatahub.de).

No API key or signup: current free limits: https://api.agentdatahub.de/plans. Every answer names its source,
licence and data freshness. Uses only the Python standard library.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Mapping, Optional

from ._version import __version__

DEFAULT_BASE_URL = "https://api.agentdatahub.de"


class AgentDataHubError(Exception):
    """Raised for an error answer of the API. ``status`` is the HTTP status, ``payload`` the parsed body."""

    def __init__(self, status: int, message: str, payload: Any = None):
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.message = message
        self.payload = payload


class AgentDataHub:
    """Client for Agent Data Hub.

    >>> hub = AgentDataHub()
    >>> hub.ask("inflation germany 2024")["data"]["inflation_rate_pct"]
    """

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 30.0,
        headers: Optional[Mapping[str, str]] = None,
        integration: str = "core",
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.headers = {
            "Accept": "application/json",
            # Framework name in the user agent: shows which integrations are used (no personal data)
            "User-Agent": f"agentdatahub-python/{__version__} ({integration})",
            **dict(headers or {}),
        }

    # ------------------------------------------------------------------------------------------ http

    def _get(self, path: str, params: Optional[Mapping[str, Any]] = None, *, text: bool = False) -> Any:
        query = {k: _param(v) for k, v in (params or {}).items() if v is not None and v != ""}
        url = f"{self.base_url}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        request = urllib.request.Request(url, headers=self.headers, method="GET")
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", "replace")
            payload = _maybe_json(body)
            message = (
                (payload.get("error") or payload.get("message")) if isinstance(payload, dict) else None
            ) or body[:300] or err.reason
            raise AgentDataHubError(err.code, str(message), payload) from None
        except urllib.error.URLError as err:
            raise AgentDataHubError(0, f"Connection failed: {err.reason}") from None
        return body if text else _maybe_json(body)

    # ------------------------------------------------------------------------------------------ api

    def ask(self, question: str, **options: Any) -> Dict[str, Any]:
        """Answer a plain-language data question with live data (best matching endpoint is picked and run).

        The answer contains ``data``, ``source``, ``license``, ``data_freshness`` and, where helpful,
        ``confidence``, ``alternatives`` and ``catalog_choices`` (ready calls for related tables).
        """
        return self._get("/api/v1/ask", {"q": question[:200], **options})

    def search(self, query: str, limit: int = 10, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search the endpoint catalog. Returns entries with ``id``, ``description``, ``params`` and a ready ``call`` path."""
        result = self._get("/api/v1/catalog", {"q": query, "limit": limit, "category": category, "compact": 1})
        return list(result.get("apis", [])) if isinstance(result, dict) else []

    def call(
        self,
        api_id: str,
        params: Optional[Mapping[str, Any]] = None,
        *,
        fields: Optional[str] = None,
        verbose: bool = False,
    ) -> Dict[str, Any]:
        """Run one endpoint, e.g. ``call("fx-currency-convert", {"from": "USD", "to": "EUR", "amount": 250})``."""
        options: Dict[str, Any] = dict(params or {})
        if fields:
            options["fields"] = fields
        if verbose:
            options["verbose"] = 1
        return self._get(f"/api/v1/call/{urllib.parse.quote(api_id, safe='')}", options)

    def search_series(self, query: str, limit: int = 15) -> List[Dict[str, Any]]:
        """Search the time-series archive (World Bank since 1960, ECB FX since 1999, Eurostat, StatCan, Destatis ...)."""
        result = self._get("/api/v1/series", {"q": query, "limit": limit})
        return list(result.get("series", [])) if isinstance(result, dict) else []

    def get_series(
        self,
        series_id: str,
        *,
        start: Optional[str] = None,
        end: Optional[str] = None,
        resample: Optional[str] = None,
        agg: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Full history of one series as ``points`` [{t, v}] plus title, unit and attribution.

        ``start``/``end``: year (2010), month (2010-06) or date; ``end`` includes the whole period.
        ``resample``: D, W, M, Q or A with ``agg`` mean, last, first, min, max or sum.
        """
        return self._get(f"/api/v1/series/{urllib.parse.quote(series_id, safe='')}", _series_params(start, end, resample, agg, limit))

    def get_series_csv(
        self,
        series_id: str,
        *,
        start: Optional[str] = None,
        end: Optional[str] = None,
        resample: Optional[str] = None,
        agg: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> str:
        """Like :meth:`get_series`, as compact CSV text (``t,value``)."""
        params = {**_series_params(start, end, resample, agg, limit), "format": "csv"}
        return self._get(f"/api/v1/series/{urllib.parse.quote(series_id, safe='')}", params, text=True)

    def get_history(
        self,
        api_id: str,
        params: Optional[Mapping[str, Any]] = None,
        *,
        start: Optional[str] = None,
        end: Optional[str] = None,
        fields: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Change points the service recorded for an endpoint over time (same params as the live call)."""
        options: Dict[str, Any] = {**dict(params or {}), "_from": start, "_to": end, "fields": fields, "_limit": limit}
        return self._get(f"/api/v1/history/{urllib.parse.quote(api_id, safe='')}", options)


def _series_params(start, end, resample, agg, limit) -> Dict[str, Any]:
    return {"_from": start, "_to": end, "resample": resample, "agg": agg, "_limit": limit}


def _param(value: Any) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (list, tuple)):
        return ",".join(str(v) for v in value)
    return str(value)


def _maybe_json(body: str) -> Any:
    try:
        return json.loads(body)
    except ValueError:
        return body
