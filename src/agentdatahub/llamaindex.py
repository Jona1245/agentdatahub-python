"""LlamaIndex tools for Agent Data Hub.

    from agentdatahub.llamaindex import get_tools
    agent = FunctionAgent(tools=get_tools(), llm=llm)

Requires ``pip install "agentdatahub[llamaindex]"``.
"""

from __future__ import annotations

from typing import List, Optional

try:
    from llama_index.core.tools import FunctionTool
except ImportError as err:  # pragma: no cover - only without the extra
    raise ImportError('LlamaIndex is not installed: pip install "agentdatahub[llamaindex]"') from err

from ._schemas import SCHEMAS
from .client import AgentDataHub
from .tools import DESCRIPTIONS, make_tool_functions


def get_tools(client: Optional[AgentDataHub] = None) -> List[FunctionTool]:
    """The five Agent Data Hub tools as LlamaIndex ``FunctionTool`` objects."""
    functions = make_tool_functions(client or AgentDataHub(integration="llamaindex"))
    return [
        FunctionTool.from_defaults(fn=fn, name=name, description=DESCRIPTIONS[name], fn_schema=SCHEMAS[name])
        for name, fn in functions.items()
    ]


__all__ = ["get_tools"]
