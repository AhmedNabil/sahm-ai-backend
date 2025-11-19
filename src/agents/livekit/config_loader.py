"""Configuration loader for prompt system."""

import os
import logging
from jinja2 import Environment, FileSystemLoader
import yaml

logger = logging.getLogger(__name__)


def load_prompt_config():
    """
    Load YAML configuration and Jinja2 template.

    Returns:
        tuple: (config_dict, jinja2_template)
    """
    # Point to dairy_agent/prompts directory
    agents_dir = os.path.dirname(os.path.dirname(__file__))
    dairy_agent_dir = os.path.join(agents_dir, "dairy_agent")
    prompts_dir = os.path.join(dairy_agent_dir, "prompts")

    config_path = os.path.join(prompts_dir, "temp.yaml")

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    env = Environment(loader=FileSystemLoader(prompts_dir))
    template = env.get_template("temp.j2")

    logger.info(f"✅ Loaded prompt config from {config_path}")
    logger.info(f"✅ Loaded template from {prompts_dir}/temp.j2")

    return config, template
