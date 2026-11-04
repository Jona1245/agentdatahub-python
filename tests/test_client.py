"""Offline tests: the HTTP layer is replaced, so they run without network."""

import io
import json
import urllib.error

import pytest

import agentdatahub.client as client_module
from agentdatahub import AgentDataHub, AgentDataHubError
from agentdatahub.tools import TOOL_NAMES, make_tool_functions


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@pytest.fixture
def calls(monkeypatch):
    seen = []

    def fake_urlopen(request, timeout=None):
        seen.append(request)
        url = request.full_url
        if "/call/missing" in url:
            raise urllib.error.HTTPError(url, 404, "Not Found", {}, io.BytesIO(b'{"error":"API \'missing\' not found"}'))
        if "format=csv" in url:
            return FakeResponse(b"t,value\n2024,2.2\n")
        if "/api/v1/series/" in url:
            return FakeResponse(json.dumps({"title": "CPI", "unit": "%", "attribution": {"license": "CC BY 4.0"}, "points": []}).encode())
        if "/api/v1/series" in url:
            return FakeResponse(json.dumps({"series": [{"id": "wb.X.DE", "title": "X", "unit": "%", "frequency": "A", "from": "1960", "to": "2025", "points": 66}]}).encode())
        if "/api/v1/catalog" in url:
            return FakeResponse(json.dumps({"apis": [{"id": "fx-currency-convert"}]}).encode())
        return FakeResponse(json.dumps({"status": "ok", "data": {"value": 1}}).encode())

    monkeypatch.setattr(client_module.urllib.request, "urlopen", fake_urlopen)
    return seen


def test_ask_builds_query_and_user_agent(calls):
    hub = AgentDataHub(integration="test")
    assert hub.ask("inflation germany")["data"]["value"] == 1
    request = calls[0]
    assert request.full_url == "https://api.agentdatahub.de/api/v1/ask?q=inflation+germany"
    assert request.get_header("User-agent").startswith("agentdatahub-python/") and "(test)" in request.get_header("User-agent")


def test_call_encodes_params_and_skips_empty(calls):
    AgentDataHub().call("fx-currency-convert", {"from": "USD", "to": "EUR", "amount": 250, "x": None}, fields="converted_amount")
    url = calls[0].full_url
    assert url.startswith("https://api.agentdatahub.de/api/v1/call/fx-currency-convert?")
    assert "from=USD" in url and "amount=250" in url and "fields=converted_amount" in url and "x=" not in url


def test_series_end_and_csv(calls):
    text = AgentDataHub().get_series_csv("wb.FP.CPI.TOTL.ZG.DE", start="2015", end="2025", resample="A")
    assert text.startswith("t,value")
    assert "_from=2015" in calls[0].full_url and "_to=2025" in calls[0].full_url and "format=csv" in calls[0].full_url


def test_http_error_carries_reason(calls):
    with pytest.raises(AgentDataHubError) as err:
        AgentDataHub().call("missing")
    assert err.value.status == 404 and "not found" in err.value.message


def test_custom_headers_and_base_url(calls):
    AgentDataHub(base_url="http://localhost:3000/", headers={"X-Test": "1"}).search("weather")
    assert calls[0].full_url.startswith("http://localhost:3000/api/v1/catalog?")
    assert calls[0].get_header("X-test") == "1"


def test_tool_functions_return_text_and_errors_as_text(calls):
    tools = make_tool_functions(AgentDataHub())
    assert list(tools) == TOOL_NAMES
    assert json.loads(tools["agentdatahub_ask"]("gdp france"))["data"]["value"] == 1
    assert json.loads(tools["agentdatahub_call"]("missing"))["status"] == 404
    series = tools["agentdatahub_series"](series_id="wb.FP.CPI.TOTL.ZG.DE")
    assert series.startswith("CPI [%] (CC BY 4.0):\nt,value")
    assert json.loads(tools["agentdatahub_series"](query="cpi germany"))[0]["id"] == "wb.X.DE"
    assert "error" in json.loads(tools["agentdatahub_series"]())
