"""Agent Data Hub: free, no-key public data for AI agents (official statistics, rates, FX, energy, weather).

Core client (standard library only)::

    from agentdatahub import AgentDataHub
    hub = AgentDataHub()
    hub.ask("inflation germany 2024")

Framework tools: ``agentdatahub.langchain``, ``agentdatahub.llamaindex``, ``agentdatahub.crewai``
(each has ``get_tools()``). Plain functions for any other framework: ``agentdatahub.tools.make_tool_functions()``.
"""

from ._version import __version__
from .client import DEFAULT_BASE_URL, AgentDataHub, AgentDataHubError

__all__ = ["AgentDataHub", "AgentDataHubError", "DEFAULT_BASE_URL", "__version__"]
