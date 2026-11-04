"""CrewAI tools for Agent Data Hub.

    from agentdatahub.crewai import get_tools
    analyst = Agent(role="Analyst", goal="...", backstory="...", tools=get_tools())

Requires ``pip install "agentdatahub[crewai]"``.
"""

from __future__ import annotations

from typing import Any, Callable, List, Optional, Type

try:
    from crewai.tools import BaseTool
except ImportError as err:  # pragma: no cover - only without the extra
    raise ImportError('CrewAI is not installed: pip install "agentdatahub[crewai]"') from err

from pydantic import BaseModel, PrivateAttr

from ._schemas import SCHEMAS
from .client import AgentDataHub
from .tools import DESCRIPTIONS, make_tool_functions


class AgentDataHubTool(BaseTool):
    """One Agent Data Hub tool for CrewAI. Build them with :func:`get_tools`."""

    name: str
    description: str
    args_schema: Type[BaseModel]
    _fn: Callable[..., str] = PrivateAttr()

    def __init__(self, fn: Callable[..., str], **data: Any):
        super().__init__(**data)
        self._fn = fn

    def _run(self, **kwargs: Any) -> str:
        return self._fn(**kwargs)


def get_tools(client: Optional[AgentDataHub] = None) -> List[AgentDataHubTool]:
    """The five Agent Data Hub tools as CrewAI tools."""
    functions = make_tool_functions(client or AgentDataHub(integration="crewai"))
    return [
        AgentDataHubTool(fn, name=name, description=DESCRIPTIONS[name], args_schema=SCHEMAS[name])
        for name, fn in functions.items()
    ]


__all__ = ["AgentDataHubTool", "get_tools"]
