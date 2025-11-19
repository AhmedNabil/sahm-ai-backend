"""Tools for the Dairy Agent system.

All tools follow the pattern:
- Separate file per tool category
- Proper type hints
- Arabic docstrings for business logic
- Mock implementations ready for DB integration
"""

# Customer Analysis Tools
from .customer_tools import (
    analyze_customer_status,
    calculate_optimal_reorder,
)

# Order Management Tools
from .order_tools import (
    prepare_draft_order_from_history,
    add_complementary_product_tentatively,
)

# Create Order Tool
from .create_order import create_order

# Discount Tools
from .discount_tools import (
    get_all_applicable_discounts,
)

# Marketing Tools
from .marketing_tools import (
    get_social_proof,
)


__all__ = [
    # Customer Tools (2)
    "analyze_customer_status",
    "calculate_optimal_reorder",
    # Order Tools (3)
    "prepare_draft_order_from_history",
    "add_complementary_product_tentatively",
    "create_order",
    # Discount Tools (1)
    "get_all_applicable_discounts",
    # Marketing Tools (1)
    "get_social_proof",
]
