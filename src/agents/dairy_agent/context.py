"""Define the configurable parameters for the agent."""

from __future__ import annotations

import os
from dataclasses import dataclass, field, fields
from typing import Annotated, Optional, List, Dict, Any
from datetime import datetime

from langchain_core.runnables import RunnableConfig, ensure_config

# Updated import - new prompt loader
from src.agents.dairy_agent.prompts import AlmaraeiPromptLoader


@dataclass
class Product:
    """Product information."""

    id: str
    name: str
    category: str
    price: float
    unit: str
    stock: int


@dataclass
class Promotion:
    """Promotion/Offer information."""

    id: str
    name: str
    discount_percent: float
    min_order: float
    valid_until: str
    description: str


@dataclass
class CustomerOrder:
    """Customer order history."""

    id: str
    date: str
    total: float
    items: List[Dict[str, Any]]
    status: str


@dataclass
class CustomerInfo:
    """Customer information."""

    name: str
    id: Optional[str] = None
    phone: Optional[str] = None
    type: str = "new"  # new, returning, vip
    previous_interaction: str = "First time contact"

    # Order history
    orders: List[CustomerOrder] = field(default_factory=list)
    total_orders_count: int = 0
    last_order_date: Optional[str] = None
    last_order_total: float = 0.0


@dataclass
class SalesContext:
    """Sales-specific context (products, promotions)."""

    available_products: List[Product] = field(default_factory=list)
    product_categories: List[str] = field(
        default_factory=lambda: ["ألبان", "عصائر", "زبادي", "جبن", "قشطة"]
    )
    active_promotions: List[Promotion] = field(default_factory=list)
    customer_eligible_offers: List[Promotion] = field(default_factory=list)


@dataclass
class CustomerStatus:
    """Proactive customer analysis results."""

    days_since_last_order: Optional[int] = None
    calculated_stock_level: int = 100  # percentage
    customer_tier: str = "bronze"  # bronze, silver, gold, platinum
    is_new_customer: bool = True
    average_reorder_days: int = 14
    low_stock_items: List[str] = field(default_factory=list)
    should_trigger_proactive: bool = False
    proactive_message_type: str = "standard"  # standard, stock_alert, vip_campaign


def analyze_customer_status(customer_info: CustomerInfo) -> CustomerStatus:
    """
    Analyze customer for proactive triggers.

    Returns CustomerStatus with proactive intelligence.
    """
    # Handle both dict and CustomerInfo object
    if isinstance(customer_info, dict):
        last_order_date = customer_info.get("last_order_date")
        total_orders = customer_info.get("total_orders_count", 0)
    else:
        last_order_date = customer_info.last_order_date
        total_orders = customer_info.total_orders_count

    if not last_order_date:
        return CustomerStatus(
            is_new_customer=True,
            customer_tier="bronze",
            proactive_message_type="new_customer",
        )

    # Calculate days since last order
    try:
        last_order = datetime.strptime(last_order_date, "%Y-%m-%d")
        days_since = (datetime.now() - last_order).days
    except:
        days_since = 0

    # Determine customer tier
    total_orders = (
        total_orders
        if isinstance(customer_info, dict)
        else customer_info.total_orders_count
    )
    if total_orders >= 10:
        tier = "platinum"
    elif total_orders >= 5:
        tier = "gold"
    elif total_orders >= 2:
        tier = "silver"
    else:
        tier = "bronze"

    # Estimate stock level (simple heuristic)
    if days_since >= 20:
        stock_level = 0  # Likely out of stock
        low_stock = ["حليب كامل الدسم", "عصير برتقال"]
    elif days_since >= 14:
        stock_level = 10
        low_stock = ["حليب كامل الدسم", "عصير برتقال"]
    elif days_since >= 7:
        stock_level = 30
        low_stock = []
    else:
        stock_level = 70
        low_stock = []

    # Determine if proactive mode should trigger
    should_trigger = days_since >= 14 or stock_level <= 20

    # Determine message type
    if days_since >= 30 and tier in ["gold", "platinum"]:
        msg_type = "vip_campaign"
    elif days_since >= 14:
        msg_type = "stock_alert"
    else:
        msg_type = "standard"

    return CustomerStatus(
        days_since_last_order=days_since,
        calculated_stock_level=stock_level,
        customer_tier=tier,
        is_new_customer=False,
        average_reorder_days=14,
        low_stock_items=low_stock,
        should_trigger_proactive=should_trigger,
        proactive_message_type=msg_type,
    )


@dataclass(kw_only=True)
class Context:
    """The context for the agent."""

    model: Annotated[str, {"__template_metadata__": {"kind": "llm"}}] = field(
        default="openai/gpt-4o",  # Changed from gpt-4o-mini to gpt-4o for better intelligence
        metadata={
            "description": "The name of the language model to use for the agent's main interactions. "
            "Should be in the form: provider/model-name."
        },
    )

    max_search_results: int = field(
        default=10,
        metadata={
            "description": "The maximum number of search results to return for each search query."
        },
    )

    call_purpose: str = field(
        default="Proactive follow-up and upsell with personalized offers",
        metadata={"description": "Purpose of this sales call"},
    )

    # Nested context objects
    customer: Optional[CustomerInfo] = field(
        default=None,
        metadata={"description": "Customer information and order history"},
    )

    sales: Optional[SalesContext] = field(
        default=None,
        metadata={"description": "Products, promotions, and offers"},
    )

    # NEW: Customer status for proactive intelligence
    customer_status: Optional[CustomerStatus] = field(
        default=None,
        metadata={"description": "Proactive customer analysis results"},
    )

    system_prompt: str = field(
        default="",
        metadata={
            "description": "Pre-rendered system prompt (auto-generated if empty)"
        },
    )

    # NEW: Conversation history for continuity
    conversation_history: List[Dict[str, str]] = field(
        default_factory=list,
        metadata={"description": "Previous messages in this conversation"},
    )

    # NEW: Agent mode configuration
    agent_mode: str = field(
        default="hybrid_adaptive",
        metadata={"description": "Agent mode: reactive, proactive, or hybrid_adaptive"},
    )

    @classmethod
    def from_runnable_config(cls, config: Optional[RunnableConfig] = None) -> "Context":
        """Create a Context instance from a RunnableConfig object."""
        config = ensure_config(config)
        configurable = config.get("configurable") or {}
        _fields = {f.name for f in fields(cls) if f.init}
        return cls(**{k: v for k, v in configurable.items() if k in _fields})

    def __post_init__(self) -> None:
        """
        Initialize context with defaults and generate system prompt.

        Key changes:
        1. Analyze customer proactively
        2. Use new YAML/Jinja2 prompt system
        3. Generate intelligent system prompt
        """
        # Fetch env vars for attributes that were not passed as args
        for f in fields(self):
            if not f.init:
                continue

            if getattr(self, f.name) == f.default:
                setattr(self, f.name, os.environ.get(f.name.upper(), f.default))

        # Create default customer if not provided
        if self.customer is None:
            self.customer = CustomerInfo(
                name="أستاذ محمد", type="new", total_orders_count=0
            )

        # Create default sales context if not provided
        if self.sales is None:
            self.sales = SalesContext()

        # NEW: Analyze customer for proactive intelligence ONLY if not provided
        # This prevents overriding customer_status passed from livekit_agent.py
        if self.customer_status is None:
            self.customer_status = analyze_customer_status(self.customer)

        # Load system prompt from new YAML/Jinja2 system if not provided
        if not self.system_prompt:
            loader = AlmaraeiPromptLoader()
            self.system_prompt = loader.render_prompt(
                config_name="temp",  # NEW YAML file
                template_name="temp.j2",  # NEW template
                customer=self.customer,
                sales=self.sales,
                customer_status=self.customer_status,  # NEW
                call_purpose=self.call_purpose,
                conversation_history=self.conversation_history,  # NEW
                agent_mode=self.agent_mode,  # NEW
            )

    def update_conversation_history(self, role: str, content: str) -> None:
        """
        Update conversation history.

        Args:
            role: 'user' or 'assistant'
            content: Message content
        """
        self.conversation_history.append({"role": role, "content": content})

    def get_proactive_opening_message(self) -> str:
        """
        Generate smart opening message based on customer status.

        Returns:
            Contextual opening message
        """
        if not self.customer_status:
            return "السلام عليكم! محمود من المراعي. معاك دقيقة؟"

        customer_name = self.customer.name.replace("أستاذ ", "").replace("استاذ ", "")

        if self.customer_status.proactive_message_type == "stock_alert":
            return (
                f"السلام عليكم أستاذ {customer_name}! محمود من المراعي. "
                f"شفت أن آخر طلب لك كان من {self.customer_status.days_since_last_order} يوم، "
                f"ومخزونك من {', '.join(self.customer_status.low_stock_items[:2])} المفروض قرب يخلص. "
                f"جهزت لك عرض زين. معاك دقيقتين؟"
            )

        elif self.customer_status.proactive_message_type == "vip_campaign":
            return (
                f"السلام عليكم أستاذ {customer_name}! محمود من المراعي. "
                f"عندنا عروض حصرية للعملاء المميزين مثلك. "
                f"معاك دقيقة للعرض الخاص هذا؟"
            )

        elif self.customer_status.proactive_message_type == "new_customer":
            return (
                f"السلام عليكم أستاذ {customer_name}! محمود من المراعي. "
                f"يا أهلاً وسهلاً! عندنا عروض خاصة للعملاء الجدد. معاك دقيقة؟"
            )

        else:
            return (
                f"السلام عليكم استاذ {customer_name}! محمود من المراعي. "
                f"عامل ايه؟ فيه عروض جديدة جامدة النهاردة. معاك دقيقة؟"
            )
