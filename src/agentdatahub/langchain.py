"""LangChain tools for Agent Data Hub.

    from agentdatahub.langchain import get_tools
    agent = create_react_agent(llm, get_tools())

Requires ``pip install "agentdatahub[langchain]"``.
"""

from __future__ import annotations

from typing import List, Optional

try:
    from langchain_core.tools import BaseTool, StructuredTool
except ImportError as err:  # pragma: no cover - only without the extra
    raise ImportError('LangChain is not installed: pip install "agentdatahub[langchain]"') from err

from ._schemas import SCHEMAS
from .client import AgentDataHub
from .tools import DESCRIPTIONS, make_tool_functions


def get_tools(client: Optional[AgentDataHub] = None) -> List[BaseTool]:
    """The five Agent Data Hub tools as LangChain ``StructuredTool`` objects."""
    functions = make_tool_functions(client or AgentDataHub(integration="langchain"))
    return [
        StructuredTool.from_function(func=fn, name=name, description=DESCRIPTIONS[name], args_schema=SCHEMAS[name])
        for name, fn in functions.items()
    ]


__all__ = ["get_tools"]
