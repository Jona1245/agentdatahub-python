"""Each framework module builds five tools with the right names and argument schemas (skipped if not installed)."""

import pytest

from agentdatahub.tools import TOOL_NAMES


def test_langchain_tools():
    pytest.importorskip("langchain_core")
    from agentdatahub.langchain import get_tools

    tools = get_tools()
    assert [t.name for t in tools] == TOOL_NAMES
    ask = tools[0]
    assert "question" in ask.args and ask.description.startswith("Answer a plain-language")


def test_llamaindex_tools():
    pytest.importorskip("llama_index.core")
    from agentdatahub.llamaindex import get_tools

    tools = get_tools()
    assert [t.metadata.name for t in tools] == TOOL_NAMES
    params = tools[3].metadata.get_parameters_dict()["properties"]
    assert {"query", "series_id", "start", "end", "resample"} <= set(params)


def test_crewai_tools():
    pytest.importorskip("crewai")
    from agentdatahub.crewai import get_tools

    tools = get_tools()
    assert [t.name for t in tools] == TOOL_NAMES
    assert set(tools[2].args_schema.model_fields) == {"api_id", "params", "fields"}
