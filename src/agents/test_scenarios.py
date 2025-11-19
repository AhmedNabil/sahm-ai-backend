"""
Test Scenarios for Al-Mara'i Voice Agent
========================================

This file contains different customer profiles and call scenarios
to test the agent with various combinations of:
- Call Type: Inbound vs Outbound
- Customer Type: New vs Returning
- Customer Tier: Bronze, Silver, Gold, Platinum
- Stock Levels: High, Medium, Low, Critical

Usage:
------
Modify the `get_test_scenario()` function in livekit_agent.py
to use one of these scenarios instead of the default data.
"""

from datetime import datetime, timedelta
from src.agents.dairy_agent.context import (
    CustomerInfo,
    CustomerOrder,
    CustomerStatus,
    SalesContext,
    Product,
    Promotion,
)


# ============= SHARED PRODUCT & PROMOTION DATA =============

STANDARD_PRODUCTS = [
    Product(
        id="1",
        name="لبن كامل الدسم",
        category="ألبان",
        price=25.0,
        unit="كرتونة",
        stock=100,
    ),
    Product(
        id="2",
        name="لبن قليل الدسم",
        category="ألبان",
        price=23.0,
        unit="كرتونة",
        stock=80,
    ),
    Product(
        id="3",
        name="زبادي فراولة",
        category="زبادي",
        price=15.0,
        unit="كرتونة",
        stock=150,
    ),
    Product(
        id="4",
        name="عصير برتقال",
        category="عصائر",
        price=20.0,
        unit="كرتونة",
        stock=120,
    ),
    Product(
        id="5",
        name="جبنة بيضاء",
        category="جبن",
        price=45.0,
        unit="كيلو",
        stock=60,
    ),
]

STANDARD_PROMOTIONS = [
    Promotion(
        id="promo1",
        name="عرض الكميات الكبيرة",
        discount_percent=15.0,
        min_order=30,
        valid_until="2025-11-30",
        description="خصم 15% على الطلبات فوق 30 كرتونة",
    ),
    Promotion(
        id="promo2",
        name="عرض العملاء الدائمين",
        discount_percent=12.0,
        min_order=20,
        valid_until="2025-12-31",
        description="خصم 12% للعملاء الدائمين على طلبات فوق 20 كرتونة",
    ),
]


# ============= SCENARIO 1: OUTBOUND + RETURNING CUSTOMER (PROACTIVE REORDER) =============


def scenario_1_outbound_returning_proactive():
    """
    Scenario: Outbound call to returning customer (18 days since last order)
    - Call Type: Outbound (agent initiates)
    - Customer Type: Returning (5 orders, Gold tier)
    - Status: Stock running low (10%), proactive reorder needed
    - Expected Behavior: Agent should use proactive stock alert opening
    """
    sample_order = CustomerOrder(
        id="ord001",
        date=(datetime.now() - timedelta(days=18)).strftime("%Y-%m-%d"),
        total=625.0,
        items=[
            {"product": "لبن كامل الدسم", "quantity": 15},
            {"product": "عصير برتقال", "quantity": 10},
        ],
        status="delivered",
    )

    customer_info = CustomerInfo(
        name="أستاذ محمد",
        id="cust_12345",
        phone="+201234567890",
        type="returning",
        previous_interaction="Last ordered 18 days ago (625 EGP, 25 boxes)",
        orders=[sample_order],
        total_orders_count=5,  # Gold tier
        last_order_date=sample_order.date,
        last_order_total=625.0,
    )

    sales_context = SalesContext(
        available_products=STANDARD_PRODUCTS,
        product_categories=["ألبان", "عصائر", "زبادي", "جبن", "قشطة"],
        active_promotions=STANDARD_PROMOTIONS,
        customer_eligible_offers=STANDARD_PROMOTIONS,
    )

    call_type = "outbound"
    expected_opening = "stock_alert"  # Proactive opening due to 18 days gap

    return {
        "scenario_name": "Outbound + Returning (Gold) - Proactive Reorder",
        "customer_info": customer_info,
        "sales_context": sales_context,
        "call_type": call_type,
        "expected_opening": expected_opening,
        "test_notes": "Should trigger proactive stock alert opening. Agent should mention 18 days gap and suggest reorder.",
    }


# ============= SCENARIO 2: OUTBOUND + NEW CUSTOMER =============


def scenario_2_outbound_new_customer():
    """
    Scenario: Outbound call to new customer (first contact)
    - Call Type: Outbound (agent initiates)
    - Customer Type: New (0 orders, Bronze tier)
    - Status: First time contact
    - Expected Behavior: Agent should use new customer welcome opening
    """
    customer_info = CustomerInfo(
        name="أستاذ أحمد",
        id="cust_99999",
        phone="+201111111111",
        type="new",
        previous_interaction="First time contact",
        orders=[],
        total_orders_count=0,  # Bronze tier (new)
        last_order_date=None,
        last_order_total=0.0,
    )

    sales_context = SalesContext(
        available_products=STANDARD_PRODUCTS,
        product_categories=["ألبان", "عصائر", "زبادي", "جبن", "قشطة"],
        active_promotions=STANDARD_PROMOTIONS,
        customer_eligible_offers=STANDARD_PROMOTIONS,
    )

    call_type = "outbound"
    expected_opening = "new_customer_welcome"

    return {
        "scenario_name": "Outbound + New Customer (Bronze) - First Contact",
        "customer_info": customer_info,
        "sales_context": sales_context,
        "call_type": call_type,
        "expected_opening": expected_opening,
        "test_notes": "Should use new customer welcome message. Focus on introducing products and special offers for new customers.",
    }


# ============= SCENARIO 3: INBOUND + RETURNING CUSTOMER =============


def scenario_3_inbound_returning_regular():
    """
    Scenario: Inbound call from returning customer (customer calls us)
    - Call Type: Inbound (customer initiates)
    - Customer Type: Returning (3 orders, Silver tier)
    - Status: Regular reorder (7 days since last order - still has stock)
    - Expected Behavior: Agent should use friendly inbound greeting
    """
    sample_order = CustomerOrder(
        id="ord002",
        date=(datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
        total=450.0,
        items=[
            {"product": "لبن كامل الدسم", "quantity": 10},
            {"product": "زبادي فراولة", "quantity": 8},
        ],
        status="delivered",
    )

    customer_info = CustomerInfo(
        name="أستاذ خالد",
        id="cust_54321",
        phone="+201555555555",
        type="returning",
        previous_interaction="Regular customer - orders weekly",
        orders=[sample_order],
        total_orders_count=3,  # Silver tier
        last_order_date=sample_order.date,
        last_order_total=450.0,
    )

    sales_context = SalesContext(
        available_products=STANDARD_PRODUCTS,
        product_categories=["ألبان", "عصائر", "زبادي", "جبن", "قشطة"],
        active_promotions=STANDARD_PROMOTIONS,
        customer_eligible_offers=STANDARD_PROMOTIONS,
    )

    call_type = "inbound"
    expected_opening = "friendly_inbound"

    return {
        "scenario_name": "Inbound + Returning (Silver) - Regular Reorder",
        "customer_info": customer_info,
        "sales_context": sales_context,
        "call_type": call_type,
        "expected_opening": expected_opening,
        "test_notes": "Customer initiated call. Should respond with friendly greeting, ask what they need, and suggest upsell opportunities.",
    }


# ============= SCENARIO 4: INBOUND + NEW CUSTOMER =============


def scenario_4_inbound_new_customer():
    """
    Scenario: Inbound call from new customer (customer calls us first time)
    - Call Type: Inbound (customer initiates)
    - Customer Type: New (0 orders, Bronze tier)
    - Status: First inquiry
    - Expected Behavior: Agent should welcome and ask about their needs
    """
    customer_info = CustomerInfo(
        name="أستاذ علي",
        id="cust_88888",
        phone="+201222222222",
        type="new",
        previous_interaction="First inquiry call",
        orders=[],
        total_orders_count=0,  # Bronze tier (new)
        last_order_date=None,
        last_order_total=0.0,
    )

    sales_context = SalesContext(
        available_products=STANDARD_PRODUCTS,
        product_categories=["ألبان", "عصائر", "زبادي", "جبن", "قشطة"],
        active_promotions=STANDARD_PROMOTIONS,
        customer_eligible_offers=STANDARD_PROMOTIONS,
    )

    call_type = "inbound"
    expected_opening = "inbound_new_customer"

    return {
        "scenario_name": "Inbound + New Customer (Bronze) - First Inquiry",
        "customer_info": customer_info,
        "sales_context": sales_context,
        "call_type": call_type,
        "expected_opening": expected_opening,
        "test_notes": "New customer calling for first time. Should welcome warmly, ask what they need, explain products and special new customer offers.",
    }


# ============= SCENARIO 5: OUTBOUND + VIP CUSTOMER (PLATINUM) =============


def scenario_5_outbound_vip_platinum():
    """
    Scenario: Outbound call to VIP customer (30+ days, needs VIP campaign)
    - Call Type: Outbound (agent initiates)
    - Customer Type: Returning (15 orders, Platinum tier)
    - Status: Haven't ordered in 35 days - VIP re-engagement needed
    - Expected Behavior: Agent should use VIP campaign approach
    """
    sample_order = CustomerOrder(
        id="ord003",
        date=(datetime.now() - timedelta(days=35)).strftime("%Y-%m-%d"),
        total=1250.0,
        items=[
            {"product": "لبن كامل الدسم", "quantity": 30},
            {"product": "عصير برتقال", "quantity": 20},
        ],
        status="delivered",
    )

    customer_info = CustomerInfo(
        name="أستاذ حسن",
        id="cust_11111",
        phone="+201333333333",
        type="returning",
        previous_interaction="VIP customer - high volume orders",
        orders=[sample_order],
        total_orders_count=15,  # Platinum tier
        last_order_date=sample_order.date,
        last_order_total=1250.0,
    )

    sales_context = SalesContext(
        available_products=STANDARD_PRODUCTS,
        product_categories=["ألبان", "عصائر", "زبادي", "جبن", "قشطة"],
        active_promotions=STANDARD_PROMOTIONS,
        customer_eligible_offers=STANDARD_PROMOTIONS,
    )

    call_type = "outbound"
    expected_opening = "vip_campaign"

    return {
        "scenario_name": "Outbound + VIP (Platinum) - Re-engagement Campaign",
        "customer_info": customer_info,
        "sales_context": sales_context,
        "call_type": call_type,
        "expected_opening": expected_opening,
        "test_notes": "VIP customer who hasn't ordered in 35 days. Should use special VIP approach with exclusive offers.",
    }


# ============= SCENARIO 6: INBOUND + HIGH VOLUME CUSTOMER =============


def scenario_6_inbound_high_volume_gold():
    """
    Scenario: Inbound call from high-volume customer wanting to increase order
    - Call Type: Inbound (customer initiates)
    - Customer Type: Returning (8 orders, Gold tier)
    - Status: Looking to expand business
    - Expected Behavior: Agent should focus on volume discounts and upsell
    """
    sample_order = CustomerOrder(
        id="ord004",
        date=(datetime.now() - timedelta(days=10)).strftime("%Y-%m-%d"),
        total=800.0,
        items=[
            {"product": "لبن كامل الدسم", "quantity": 20},
            {"product": "زبادي فراولة", "quantity": 15},
        ],
        status="delivered",
    )

    customer_info = CustomerInfo(
        name="أستاذ يوسف",
        id="cust_22222",
        phone="+201444444444",
        type="returning",
        previous_interaction="Growing business - increasing volumes",
        orders=[sample_order],
        total_orders_count=8,  # Gold tier
        last_order_date=sample_order.date,
        last_order_total=800.0,
    )

    sales_context = SalesContext(
        available_products=STANDARD_PRODUCTS,
        product_categories=["ألبان", "عصائر", "زبادي", "جبن", "قشطة"],
        active_promotions=STANDARD_PROMOTIONS,
        customer_eligible_offers=STANDARD_PROMOTIONS,
    )

    call_type = "inbound"
    expected_opening = "inbound_returning"

    return {
        "scenario_name": "Inbound + High Volume (Gold) - Business Expansion",
        "customer_info": customer_info,
        "sales_context": sales_context,
        "call_type": call_type,
        "expected_opening": expected_opening,
        "test_notes": "Customer wants to increase order size. Should focus on volume discounts (15% for 30+ boxes) and profit calculations.",
    }


# ============= ALL SCENARIOS REGISTRY =============

ALL_SCENARIOS = {
    1: scenario_1_outbound_returning_proactive,
    2: scenario_2_outbound_new_customer,
    3: scenario_3_inbound_returning_regular,
    4: scenario_4_inbound_new_customer,
    5: scenario_5_outbound_vip_platinum,
    6: scenario_6_inbound_high_volume_gold,
}


def get_scenario(scenario_number: int):
    """
    Get a test scenario by number.

    Args:
        scenario_number: 1-6 for predefined scenarios

    Returns:
        dict with customer_info, sales_context, call_type, and test notes
    """
    if scenario_number not in ALL_SCENARIOS:
        raise ValueError(f"Invalid scenario number. Choose from 1-{len(ALL_SCENARIOS)}")

    return ALL_SCENARIOS[scenario_number]()


def list_all_scenarios():
    """Print all available test scenarios."""
    print("\n" + "=" * 80)
    print("AVAILABLE TEST SCENARIOS")
    print("=" * 80 + "\n")

    for num, scenario_func in ALL_SCENARIOS.items():
        scenario = scenario_func()
        print(f"Scenario {num}: {scenario['scenario_name']}")
        print(f"  Call Type: {scenario['call_type'].upper()}")
        print(
            f"  Customer: {scenario['customer_info'].name} ({scenario['customer_info'].type})"
        )
        print(
            f"  Orders: {scenario['customer_info'].total_orders_count} | Last Order: {scenario['customer_info'].last_order_date or 'N/A'}"
        )
        print(f"  Expected: {scenario['expected_opening']}")
        print(f"  Notes: {scenario['test_notes']}")
        print()


if __name__ == "__main__":
    # Print all scenarios when run directly
    list_all_scenarios()
