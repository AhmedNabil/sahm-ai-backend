"""Prompt Renderer - Load YAML configs and render with Jinja2 template.

This utility provides a clean way to load agent configurations from YAML files
and render them using the unified Jinja2 template with CRITICAL RULES embedded.
"""

import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Dict

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape

# Get the prompts directory
PROMPTS_DIR = Path(__file__).parent


class PromptRenderer:
    """Renders agent prompts from YAML configs using Jinja2 templates."""

    def __init__(self, prompts_dir: Path = PROMPTS_DIR):
        """Initialize the prompt renderer.

        Args:
            prompts_dir: Directory containing YAML configs and templates
        """
        self.prompts_dir = prompts_dir

        # Setup Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(prompts_dir)),
            autoescape=select_autoescape(),
            trim_blocks=True,
            lstrip_blocks=True,
        )

    def load_agent_config(self, agent_name: str) -> Dict[str, Any]:
        """Load agent configuration from YAML file.

        Args:
            agent_name: Name of the agent (e.g., 'supervisor_agent', 'classifier_agent')

        Returns:
            Dictionary containing agent configuration

        Raises:
            FileNotFoundError: If YAML file doesn't exist
            yaml.YAMLError: If YAML is invalid
        """
        yaml_file = self.prompts_dir / f"{agent_name}.yaml"

        if not yaml_file.exists():
            raise FileNotFoundError(f"Agent config not found: {yaml_file}")

        with open(yaml_file, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        return config

    def render_prompt(
        self,
        agent_name: str,
        context: Dict[str, Any] | None = None,
        template_name: str = "template.j2",
    ) -> str:
        """Render agent prompt using YAML config and Jinja2 template.

        Args:
            agent_name: Name of the agent (e.g., 'supervisor', 'classifier')
            context: Additional context variables to pass to template
            template_name: Name of the Jinja2 template file

        Returns:
            Rendered prompt string ready for LLM

        Example:
            ```python
            renderer = PromptRenderer()
            prompt = renderer.render_prompt(
                "classifier",
                context={
                    "customer_info": {...},
                    "conversation_history": [...]
                }
            )
            ```
        """
        # Load agent configuration from YAML
        agent_config = self.load_agent_config(agent_name)

        # Convert context to dict if it's a dataclass (State object)
        from dataclasses import is_dataclass, asdict

        context_dict = {}
        if context:
            if is_dataclass(context):
                context_dict = asdict(context)
            elif isinstance(context, dict):
                context_dict = context

        # Merge agent config with additional context
        template_context = {
            **agent_config,
            "system_time": datetime.now(UTC).isoformat(),
            **context_dict,
        }

        # Load and render template
        template = self.jinja_env.get_template(template_name)
        rendered_prompt = template.render(**template_context)

        return rendered_prompt

    def get_agent_tools(self, agent_name: str) -> list[str]:
        """Get list of tools defined for an agent.

        Args:
            agent_name: Name of the agent

        Returns:
            List of tool names
        """
        config = self.load_agent_config(agent_name)
        return config.get("tools", [])

    def get_agent_examples(self, agent_name: str) -> list[Dict[str, Any]]:
        """Get examples defined for an agent.

        Args:
            agent_name: Name of the agent

        Returns:
            List of example scenarios
        """
        config = self.load_agent_config(agent_name)
        return config.get("examples", [])


# Singleton instance for easy importing
_renderer = PromptRenderer()


def render_prompt(
    agent_name: str,
    context: Dict[str, Any] | None = None,
    template_name: str = "template.j2",
) -> str:
    """Convenience function to render agent prompt.

    Args:
        agent_name: Name of the agent (e.g., 'supervisor', 'classifier')
        context: Additional context variables
        template_name: Name of Jinja2 template

    Returns:
        Rendered prompt string

    Example:
        ```python
        from src.agents.dairy_agent.prompts import render_prompt

        prompt = render_prompt("classifier", context={
            "customer_info": customer_data,
            "conversation_history": messages[-5:]
        })
        ```
    """
    return _renderer.render_prompt(agent_name, context, template_name)


def get_agent_tools(agent_name: str) -> list[str]:
    """Get tools for an agent.

    Args:
        agent_name: Name of the agent

    Returns:
        List of tool names
    """
    return _renderer.get_agent_tools(agent_name)


def get_agent_examples(agent_name: str) -> list[Dict[str, Any]]:
    """Get examples for an agent.

    Args:
        agent_name: Name of the agent

    Returns:
        List of example scenarios
    """
    return _renderer.get_agent_examples(agent_name)


__all__ = [
    "PromptRenderer",
    "render_prompt",
    "get_agent_tools",
    "get_agent_examples",
]
