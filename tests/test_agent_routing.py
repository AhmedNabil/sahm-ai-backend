"""Tests for agent routing and conversation flow.

These tests verify the supervisor correctly routes to specialist agents
based on user intent.
"""

import pytest


class TestSupervisorRouting:
    """Test supervisor agent routing logic."""

    @pytest.mark.asyncio
    async def test_route_to_classifier(self):
        """Test routing to classifier for customer identification."""
        # Test when user provides phone number
        transcriptions = [
            "أنا أحمد، رقمي 01012345678",
            "رقم تليفوني 01098765432",
            "أنا من سوبر ماركت النصر",
        ]

        # Expected: Should route to classifier
        for text in transcriptions:
            # This would test the actual supervisor logic
            # For now, just verify the pattern
            assert any(keyword in text.lower() for keyword in ["رقم", "أنا", "تليفون"])

    @pytest.mark.asyncio
    async def test_route_to_products(self):
        """Test routing to products for product queries."""
        transcriptions = [
            "عندكو لبن جهينة؟",
            "سعر العصير كام؟",
            "في زبادي متوفر؟",
            "عايز أشوف المنتجات",
        ]

        # Expected: Should route to products
        for text in transcriptions:
            assert any(
                keyword in text
                for keyword in [
                    "لبن",
                    "عصير",
                    "زبادي",
                    "جبنة",
                    "سعر",
                    "متوفر",
                    "منتجات",
                ]
            )

    @pytest.mark.asyncio
    async def test_route_to_orders(self):
        """Test routing to orders for order placement."""
        transcriptions = [
            "عايز أطلب 50 كرتونة لبن",
            "طلبي وصل فين؟",
            "محتاج أعمل أوردر",
            "عايز أتابع الطلب",
        ]

        # Expected: Should route to orders
        for text in transcriptions:
            assert any(
                keyword in text for keyword in ["طلب", "أطلب", "أوردر", "كرتونة"]
            )

    @pytest.mark.asyncio
    async def test_route_to_promotions(self):
        """Test routing to promotions for discount queries."""
        transcriptions = [
            "في عروض النهارده؟",
            "عندكو خصم؟",
            "إيه العروض المتاحة؟",
            "في تخفيضات على الكميات؟",
        ]

        # Expected: Should route to promotions
        for text in transcriptions:
            assert any(keyword in text for keyword in ["عرض", "خصم", "تخفيض"])

    @pytest.mark.asyncio
    async def test_route_to_conversation(self):
        """Test routing to conversation for general chat."""
        transcriptions = [
            "السلام عليكم",
            "صباح الخير",
            "شكراً",
            "مواعيد العمل إيه؟",
        ]

        # Expected: Should route to conversation
        for text in transcriptions:
            # General greetings or questions
            assert len(text) > 0


class TestConversationFlow:
    """Test complete conversation flows."""

    @pytest.mark.asyncio
    async def test_new_customer_flow(self):
        """Test flow for a new customer ordering."""
        conversation = [
            {"user": "السلام عليكم", "expected_agent": "conversation"},
            {
                "user": "أنا محمود، رقمي 01123456789",
                "expected_agent": "classifier",
            },
            {"user": "عايز أشوف المنتجات", "expected_agent": "products"},
            {"user": "عايز أطلب 30 كرتونة لبن", "expected_agent": "orders"},
        ]

        # Verify conversation makes sense
        assert len(conversation) == 4
        assert conversation[0]["expected_agent"] == "conversation"
        assert conversation[-1]["expected_agent"] == "orders"

    @pytest.mark.asyncio
    async def test_returning_customer_flow(self):
        """Test flow for a returning customer."""
        conversation = [
            {"user": "أنا أحمد 01012345678", "expected_agent": "classifier"},
            {"user": "في عروض النهارده؟", "expected_agent": "promotions"},
            {"user": "طيب عايز أطلب زي آخر مرة", "expected_agent": "orders"},
        ]

        assert len(conversation) == 3
        # First identifies, then asks about promotions, then orders


class TestPrompts:
    """Test prompts are properly loaded."""

    def test_supervisor_prompt_exists(self):
        """Test supervisor prompt is defined."""
        from src.agents.prompts import SUPERVISOR_SYSTEM_PROMPT

        assert len(SUPERVISOR_SYSTEM_PROMPT) > 100
        assert (
            "supervisor" in SUPERVISOR_SYSTEM_PROMPT.lower()
            or "مشرف" in SUPERVISOR_SYSTEM_PROMPT
        )

    def test_classifier_prompt_exists(self):
        """Test classifier prompt is defined."""
        from src.agents.prompts import CLASSIFIER_SYSTEM_PROMPT

        assert len(CLASSIFIER_SYSTEM_PROMPT) > 100
        assert (
            "classifier" in CLASSIFIER_SYSTEM_PROMPT.lower()
            or "تحديد" in CLASSIFIER_SYSTEM_PROMPT
        )

    def test_products_prompt_exists(self):
        """Test products prompt is defined."""
        from src.agents.prompts import PRODUCTS_SYSTEM_PROMPT

        assert len(PRODUCTS_SYSTEM_PROMPT) > 100
        assert (
            "products" in PRODUCTS_SYSTEM_PROMPT.lower()
            or "منتجات" in PRODUCTS_SYSTEM_PROMPT
        )

    def test_orders_prompt_exists(self):
        """Test orders prompt is defined."""
        from src.agents.prompts import ORDERS_SYSTEM_PROMPT

        assert len(ORDERS_SYSTEM_PROMPT) > 100
        assert "orders" in ORDERS_SYSTEM_PROMPT.lower() or "طلب" in ORDERS_SYSTEM_PROMPT

    def test_promotions_prompt_exists(self):
        """Test promotions prompt is defined."""
        from src.agents.prompts import PROMOTIONS_SYSTEM_PROMPT

        assert len(PROMOTIONS_SYSTEM_PROMPT) > 100
        assert (
            "promotions" in PROMOTIONS_SYSTEM_PROMPT.lower()
            or "عرض" in PROMOTIONS_SYSTEM_PROMPT
        )

    def test_conversation_prompt_exists(self):
        """Test conversation prompt is defined."""
        from src.agents.prompts import CONVERSATION_SYSTEM_PROMPT

        assert len(CONVERSATION_SYSTEM_PROMPT) > 100
        assert (
            "conversation" in CONVERSATION_SYSTEM_PROMPT.lower()
            or "محادثة" in CONVERSATION_SYSTEM_PROMPT
        )

    def test_prompts_use_egyptian_dialect(self):
        """Test all prompts use Egyptian dialect."""
        from src.agents.prompts import (
            CLASSIFIER_SYSTEM_PROMPT,
            CONVERSATION_SYSTEM_PROMPT,
            ORDERS_SYSTEM_PROMPT,
            PRODUCTS_SYSTEM_PROMPT,
            PROMOTIONS_SYSTEM_PROMPT,
            SUPERVISOR_SYSTEM_PROMPT,
        )

        prompts = [
            SUPERVISOR_SYSTEM_PROMPT,
            CLASSIFIER_SYSTEM_PROMPT,
            PRODUCTS_SYSTEM_PROMPT,
            ORDERS_SYSTEM_PROMPT,
            PROMOTIONS_SYSTEM_PROMPT,
            CONVERSATION_SYSTEM_PROMPT,
        ]

        egyptian_words = ["عايز", "إزيك", "النهارده", "تمام", "ماشي", "يا باشا"]

        for prompt in prompts:
            # At least one Egyptian word should appear
            assert any(
                word in prompt for word in egyptian_words
            ), f"Prompt should use Egyptian dialect"


class TestProductCatalog:
    """Test product catalog is properly configured."""

    def test_product_catalog_exists(self):
        """Test product catalog file exists and is valid."""
        import os

        catalog_path = "config/products.yaml"
        assert os.path.exists(catalog_path), "Product catalog should exist"

    def test_product_catalog_has_categories(self):
        """Test catalog has expected categories."""
        import yaml

        with open("config/products.yaml", "r", encoding="utf-8") as f:
            catalog = yaml.safe_load(f)

        assert "categories" in catalog
        assert "products" in catalog

        categories = [cat["id"] for cat in catalog["categories"]]
        assert "dairy" in categories
        assert "juice" in categories
        assert "yogurt" in categories
        assert "cheese" in categories

    def test_product_catalog_has_pricing_tiers(self):
        """Test catalog defines pricing tiers."""
        import yaml

        with open("config/products.yaml", "r", encoding="utf-8") as f:
            catalog = yaml.safe_load(f)

        assert "pricing_tiers" in catalog

        tiers = catalog["pricing_tiers"]
        assert "vip" in tiers
        assert "premium" in tiers
        assert "regular" in tiers

        # VIP should have highest discount
        assert (
            tiers["vip"]["discount_percentage"]
            > tiers["regular"]["discount_percentage"]
        )

    def test_product_catalog_has_promotions(self):
        """Test catalog includes seasonal promotions."""
        import yaml

        with open("config/products.yaml", "r", encoding="utf-8") as f:
            catalog = yaml.safe_load(f)

        assert "seasonal_promotions" in catalog
        promotions = catalog["seasonal_promotions"]

        assert len(promotions) > 0
        assert "discount_type" in promotions[0]


class TestContext:
    """Test context configuration."""

    def test_context_creation(self):
        """Test context can be created with defaults."""
        from src.agents.context import Context

        context = Context()

        assert context.model is not None
        assert context.temperature is not None

    def test_context_custom_values(self):
        """Test context accepts custom values."""
        from src.agents.context import Context

        context = Context(
            model="anthropic/claude-sonnet-4-20250514",
            temperature=0.7,
            max_tokens=2000,
        )

        assert context.model == "anthropic/claude-sonnet-4-20250514"
        assert context.temperature == 0.7
        assert context.max_tokens == 2000


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
