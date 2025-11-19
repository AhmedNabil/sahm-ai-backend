"""Tools for the Dairy Agent system.

All tools follow the best practice pattern:
- Separate file per tool
- Uses @tool decorator with parse_docstring=True
- Returns tuple[str, dict] for content_and_artifact
- Injects runtime: Runtime[Context] for access to configuration
- Async support for parallel execution
- Proper error handling
"""

from typing import Any, Callable, List

# Classifier Agent Tools
from .identify_customer import identify_customer
from .get_customer_segment import get_customer_segment
from .get_recent_orders import get_recent_orders
from .start_customer_registration import start_customer_registration

# Products Agent Tools
from .get_products_catalog import get_products_catalog
from .search_products import search_products
from .check_inventory import check_inventory
from .get_product_pricing import get_product_pricing
from .get_alternatives import get_alternatives

# Orders Agent Tools
from .add_to_cart import add_to_cart
from .remove_from_cart import remove_from_cart
from .update_cart_quantity import update_cart_quantity
from .create_order import create_order
from .track_order import track_order
from .get_order_details import get_order_details

# Promotions Agent Tools
from .get_active_promo import get_active_promo
from .check_promotions import check_promotions
from .apply_promo_code import apply_promo_code
from .calculate_discount import calculate_discount
from .calculate_total_savings import calculate_total_savings

# Routing Tool (used by all agents)
from .set_next_action import set_next_action


__all__ = [
    # Classifier (4 tools)
    "identify_customer",
    "get_customer_segment",
    "get_recent_orders",
    "start_customer_registration",
    # Products (5 tools)
    "get_products_catalog",
    "search_products",
    "check_inventory",
    "get_product_pricing",
    "get_alternatives",
    # Orders (6 tools)
    "add_to_cart",
    "remove_from_cart",
    "update_cart_quantity",
    "create_order",
    "track_order",
    "get_order_details",
    # Promotions (6 tools)
    "get_active_promo",
    "check_promotions",
    "apply_promo_code",
    "calculate_discount",
    "calculate_total_savings",
    # Routing (1 tool)
    "set_next_action",
    # List
    "TOOLS",
]

# List of all tools for easy import (22 tools total)
TOOLS: List[Callable[..., Any]] = [
    # Classifier
    identify_customer,
    get_customer_segment,
    get_recent_orders,
    start_customer_registration,
    # Products
    get_products_catalog,
    search_products,
    check_inventory,
    get_product_pricing,
    get_alternatives,
    # Orders
    add_to_cart,
    remove_from_cart,
    update_cart_quantity,
    create_order,
    track_order,
    get_order_details,
    # Promotions
    get_active_promo,
    check_promotions,
    apply_promo_code,
    calculate_discount,
    calculate_total_savings,
    # Routing
    set_next_action,
]
