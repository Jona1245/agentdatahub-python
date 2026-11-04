"""Argument schemas shared by the LangChain and CrewAI tools (both use pydantic)."""

from __future__ import annotations

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class AskArgs(BaseModel):
    question: str = Field(..., description="Data question in plain language, e.g. 'inflation germany 2024' or '250 usd to eur'")


class SearchArgs(BaseModel):
    query: str = Field(..., description="Keywords, e.g. 'electricity price germany'")
    limit: int = Field(10, description="Number of endpoints to return (1-50)")


class CallArgs(BaseModel):
    api_id: str = Field(..., description="Endpoint id, e.g. 'fx-currency-convert' or 'bundle-location-brief'")
    params: Optional[Dict[str, Any]] = Field(None, description="Query parameters, e.g. {'from': 'USD', 'to': 'EUR', 'amount': 250}")
    fields: Optional[str] = Field(None, description="Optional comma-separated data fields to return (dot paths), saves tokens")


class SeriesArgs(BaseModel):
    query: Optional[str] = Field(None, description="Keywords to find series ids, e.g. 'gdp per capita france'")
    series_id: Optional[str] = Field(None, description="Series id to fetch, e.g. 'fx.EUR.USD' or 'wb.FP.CPI.TOTL.ZG.DE'")
    start: Optional[str] = Field(None, description="Start: year (2010), month (2010-06) or date")
    end: Optional[str] = Field(None, description="End, inclusive: year, month or date")
    resample: Optional[str] = Field(None, description="Aggregate to D, W, M, Q or A (year)")


class HistoryArgs(BaseModel):
    api_id: str = Field(..., description="Endpoint id whose recorded answers you want")
    params: Optional[Dict[str, Any]] = Field(None, description="Same parameters as the live call")
    start: Optional[str] = Field(None, description="Start date, e.g. 2026-01-01")


SCHEMAS = {
    "agentdatahub_ask": AskArgs,
    "agentdatahub_search": SearchArgs,
    "agentdatahub_call": CallArgs,
    "agentdatahub_series": SeriesArgs,
    "agentdatahub_history": HistoryArgs,
}
