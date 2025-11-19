"""Dairy Agent.

This module defines a custom reasoning and action agent graph.
It invokes tools in a simple loop.
"""

from src.agents.dairy_agent.graph_parallel import parallel_graph as graph

__all__ = ["graph"]
