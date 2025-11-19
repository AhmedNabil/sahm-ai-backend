"""Prompt loading and rendering for Al-Mara'i sales agent."""

import os
import yaml
from pathlib import Path
from typing import Optional, Dict, Any, List
from jinja2 import Environment, FileSystemLoader, TemplateNotFound
from datetime import datetime


class AlmaraeiPromptLoader:
    """
    Load and render Al-Mara'i sales prompts using YAML configs and Jinja2 templates.

    Replaces old DairyPromptLoader with new YAML/Jinja2 system.
    """

    def __init__(self, prompts_dir: Optional[str] = None):
        """
        Initialize prompt loader.

        Args:
            prompts_dir: Directory containing YAML configs and Jinja2 templates.
                        If None, uses default: src/agents/dairy_agent/prompts/
        """
        if prompts_dir is None:
            prompts_dir = os.path.dirname(__file__)

            # Fallback: if prompts/ doesn't exist, try same directory
            if not os.path.exists(prompts_dir):
                prompts_dir = os.path.dirname(__file__)

        self.prompts_dir = Path(prompts_dir)

        # Ensure directory exists
        if not self.prompts_dir.exists():
            raise FileNotFoundError(
                f"Prompts directory not found: {self.prompts_dir}\n"
                f"Please create it and add your YAML configs and Jinja2 templates.\n"
                f"Expected structure:\n"
                f"  {self.prompts_dir}/\n"
                f"    ├── temp.yaml\n"
                f"    └── temp.j2"
            )

        # Setup Jinja2 environment
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.prompts_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
        )

        print(
            f"✅ AlmaraeiPromptLoader initialized with prompts_dir: {self.prompts_dir}"
        )

    def load_yaml_config(self, config_name: str) -> Dict[str, Any]:
        """
        Load YAML configuration file.

        Args:
            config_name: Name of YAML file (without .yaml extension)

        Returns:
            Parsed YAML config as dict
        """
        config_path = self.prompts_dir / f"{config_name}.yaml"

        if not config_path.exists():
            raise FileNotFoundError(
                f"YAML config not found: {config_path}\n"
                f"Expected: {config_name}.yaml in {self.prompts_dir}\n"
                f"Available files: {list(self.prompts_dir.glob('*.yaml'))}"
            )

        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        print(f"✅ Loaded YAML config: {config_name}.yaml ({len(config)} keys)")
        return config

    def render_prompt(
        self,
        config_name: str,
        template_name: str,
        customer: Any,
        sales: Any,
        customer_status: Optional[Any] = None,
        call_purpose: str = "",
        conversation_history: Optional[List[Dict]] = None,
        agent_mode: str = "hybrid_adaptive",
        **extra_vars,
    ) -> str:
        """
        Render system prompt using YAML config and Jinja2 template.

        Args:
            config_name: Name of YAML config file (e.g., 'almaraei_sales_agent')
            template_name: Name of Jinja2 template (e.g., 'almaraei_sales_template.j2')
            customer: CustomerInfo object
            sales: SalesContext object
            customer_status: CustomerStatus object (for proactive features)
            call_purpose: Purpose of the call
            conversation_history: List of previous messages
            agent_mode: 'reactive', 'proactive', or 'hybrid_adaptive'
            **extra_vars: Additional variables to pass to template

        Returns:
            Rendered system prompt as string
        """
        # Load YAML config
        config = self.load_yaml_config(config_name)

        # Load Jinja2 template
        try:
            template = self.jinja_env.get_template(template_name)
        except TemplateNotFound:
            available_templates = list(self.prompts_dir.glob("*.j2"))
            raise FileNotFoundError(
                f"Jinja2 template not found: {template_name}\n"
                f"Expected in: {self.prompts_dir}\n"
                f"Available templates: {available_templates}"
            )

        # Prepare context for template rendering
        context_items = self._prepare_context_items(
            customer, sales, customer_status, call_purpose
        )

        # Convert dataclass objects to dicts for Jinja2
        customer_dict = self._dataclass_to_dict(customer)
        sales_dict = self._dataclass_to_dict(sales)
        customer_status_dict = (
            self._dataclass_to_dict(customer_status) if customer_status else {}
        )

        # Extract previous orders
        previous_orders = []
        if hasattr(customer, "orders") and customer.orders:
            previous_orders = [
                self._dataclass_to_dict(order) for order in customer.orders
            ]

        # Extract products and promotions
        product_catalog = []
        if hasattr(sales, "available_products") and sales.available_products:
            product_catalog = [
                self._dataclass_to_dict(p) for p in sales.available_products
            ]

        active_promotions = []
        if hasattr(sales, "active_promotions") and sales.active_promotions:
            active_promotions = [
                self._dataclass_to_dict(p) for p in sales.active_promotions
            ]

        # Render template
        rendered = template.render(
            # From YAML config
            persona=config.get("persona", ""),
            goal=config.get("goal", ""),
            agent_mode=config.get("agent_mode", agent_mode),
            proactive_settings=config.get("proactive_settings", {}),
            instructions=config.get("instructions", []),
            context=context_items,
            steps=config.get("steps", []),
            tools=config.get("tools", []),
            sales_psychology=config.get("sales_psychology", {}),
            workflow_logic=config.get("workflow_logic", ""),
            guardrails=config.get("guardrails", []),
            # Customer data
            customer_info=customer_dict,
            previous_orders=previous_orders,
            # Sales data
            product_catalog=product_catalog,
            active_promotions=active_promotions,
            # Proactive intelligence
            customer_status=customer_status_dict,
            days_since_last_order=customer_status_dict.get("days_since_last_order"),
            calculated_stock_level=customer_status_dict.get("calculated_stock_level"),
            customer_tier=customer_status_dict.get("customer_tier"),
            # Conversation context
            conversation_history=conversation_history or [],
            call_purpose=call_purpose,
            # Extra variables
            **extra_vars,
        )

        print(f"✅ Rendered prompt: {len(rendered)} characters")
        return rendered

    def _prepare_context_items(
        self,
        customer: Any,
        sales: Any,
        customer_status: Optional[Any],
        call_purpose: str,
    ) -> List[str]:
        """
        Prepare context items list for template.

        Returns list of context strings to display in prompt.
        """
        items = []

        # Customer context
        if customer:
            items.append(f"العميل: {customer.name} - {customer.type}")
            items.append(f"الأوردرات السابقة: {customer.total_orders_count} طلبات")
            if customer.last_order_date:
                items.append(f"آخر طلب: {customer.last_order_date}")

        # Customer status (proactive)
        if customer_status:
            items.append(
                f"حالة المخزون المتوقع: {customer_status.calculated_stock_level}%"
            )
            if customer_status.days_since_last_order:
                items.append(
                    f"آخر طلب كان من: {customer_status.days_since_last_order} يوم"
                )

        # Sales context
        if sales:
            if hasattr(sales, "available_products"):
                items.append(f"المنتجات المتاحة: {len(sales.available_products)} منتج")
            if hasattr(sales, "active_promotions"):
                items.append(f"العروض النشطة: {len(sales.active_promotions)} عرض")

        # Call context
        items.append(f"غرض المكالمة: {call_purpose}")
        items.append(f"الوقت: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

        return items

    def _dataclass_to_dict(self, obj: Any) -> Dict[str, Any]:
        """
        Convert dataclass to dict, handling nested objects.

        Args:
            obj: Dataclass instance or None

        Returns:
            Dict representation
        """
        if obj is None:
            return {}

        if hasattr(obj, "__dataclass_fields__"):
            # It's a dataclass
            result = {}
            for field_name in obj.__dataclass_fields__:
                value = getattr(obj, field_name)

                # Recursively convert nested dataclasses
                if hasattr(value, "__dataclass_fields__"):
                    result[field_name] = self._dataclass_to_dict(value)
                elif isinstance(value, list):
                    result[field_name] = [
                        (
                            self._dataclass_to_dict(item)
                            if hasattr(item, "__dataclass_fields__")
                            else item
                        )
                        for item in value
                    ]
                else:
                    result[field_name] = value

            return result
        else:
            # Not a dataclass, return as-is
            return obj if isinstance(obj, dict) else {}


# Legacy compatibility - alias for old code
DairyPromptLoader = AlmaraeiPromptLoader
