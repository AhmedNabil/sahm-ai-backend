"""Tests for parallel execution in the dairy agent system.

These tests verify that parallel execution patterns provide
the expected 2-3x speedup as described in the architecture.
"""

import asyncio
import time

import pytest

from src.services import mock_apis, mock_cache, mock_database


class TestParallelExecution:
    """Test parallel execution patterns."""

    @pytest.mark.asyncio
    async def test_sequential_vs_parallel_customer_lookup(self):
        """Verify parallel execution is faster than sequential."""

        phone = "01012345678"

        # Sequential execution
        start_seq = time.perf_counter()
        customer = await mock_database.get_customer(phone)
        history = await mock_database.get_order_history(phone)
        segment = await mock_database.get_segment(phone)
        sequential_time = time.perf_counter() - start_seq

        # Parallel execution
        start_par = time.perf_counter()
        async with asyncio.TaskGroup() as group:
            t1 = group.create_task(mock_database.get_customer(phone))
            t2 = group.create_task(mock_database.get_order_history(phone))
            t3 = group.create_task(mock_database.get_segment(phone))

        customer_p = await t1
        history_p = await t2
        segment_p = await t3
        parallel_time = time.perf_counter() - start_par

        # Verify speedup (should be ~2-2.5x faster)
        speedup = sequential_time / parallel_time

        print(f"\n📊 Performance Results:")
        print(f"   Sequential: {sequential_time*1000:.0f}ms")
        print(f"   Parallel: {parallel_time*1000:.0f}ms")
        print(f"   Speedup: {speedup:.2f}x")

        assert speedup > 1.8, f"Expected >1.8x speedup, got {speedup:.2f}x"
        assert customer_p == customer
        assert len(history_p) == len(history)

    @pytest.mark.asyncio
    async def test_products_agent_parallel_calls(self):
        """Test products agent makes parallel API calls."""

        start = time.perf_counter()

        # Simulate products agent workflow
        async with asyncio.TaskGroup() as group:
            catalog_task = group.create_task(mock_database.get_product_catalog())
            inventory_task = group.create_task(mock_database.check_inventory("PROD001"))
            pricing_task = group.create_task(
                mock_database.get_pricing("CUST001", ["PROD001", "PROD002"])
            )

        catalog = await catalog_task
        inventory = await inventory_task
        pricing = await pricing_task

        elapsed = time.perf_counter() - start

        print(f"\n📦 Products Agent Parallel Execution:")
        print(f"   Total time: {elapsed*1000:.0f}ms")
        print(f"   Catalog: {len(catalog)} products")
        print(f"   Inventory: {inventory['available']}")
        print(f"   Pricing: {len(pricing)} prices")

        # Should complete in ~140ms (longest task) not ~320ms (sum)
        assert elapsed < 0.2, f"Took {elapsed*1000:.0f}ms, expected <200ms"
        assert len(catalog) > 0
        assert pricing is not None

    @pytest.mark.asyncio
    async def test_cache_faster_than_db(self):
        """Verify cache lookup is faster than database."""

        phone = "01012345678"

        # First call (database)
        start_db = time.perf_counter()
        customer_db = await mock_database.get_customer(phone)
        db_time = time.perf_counter() - start_db

        # Cache the customer
        await mock_cache.set_customer(phone, customer_db)

        # Second call (cache)
        start_cache = time.perf_counter()
        customer_cache = await mock_cache.get_customer(phone)
        cache_time = time.perf_counter() - start_cache

        speedup = db_time / cache_time

        print(f"\n💾 Cache Performance:")
        print(f"   Database: {db_time*1000:.1f}ms")
        print(f"   Cache: {cache_time*1000:.1f}ms")
        print(f"   Speedup: {speedup:.1f}x")

        assert cache_time < db_time, "Cache should be faster than DB"
        assert speedup > 5, f"Expected >5x speedup, got {speedup:.1f}x"
        assert customer_cache == customer_db


class TestMockServices:
    """Test mock services return correct data."""

    @pytest.mark.asyncio
    async def test_mock_database_customers(self):
        """Test customer lookup returns valid data."""

        customer = await mock_database.get_customer("01012345678")

        assert customer is not None
        assert customer["customer_id"] == "CUST001"
        assert customer["name"] == "أحمد محمد"
        assert customer["customer_type"] == "متجر"

    @pytest.mark.asyncio
    async def test_mock_database_order_history(self):
        """Test order history returns valid data."""

        history = await mock_database.get_order_history("01012345678")

        assert len(history) >= 1
        assert "order_id" in history[0]
        assert "total" in history[0]
        assert "items" in history[0]

    @pytest.mark.asyncio
    async def test_mock_apis_promotions(self):
        """Test promotions API returns valid data."""

        promotions = await mock_apis.get_active_promotions("CUST001")

        # May or may not have promotions
        assert isinstance(promotions, list)

        if promotions:
            assert "promo_id" in promotions[0]
            assert "discount_type" in promotions[0]

    @pytest.mark.asyncio
    async def test_mock_apis_credit_verification(self):
        """Test credit verification API."""

        result = await mock_apis.verify_credit_limit("CUST001", 5000)

        assert "approved" in result
        assert "credit_limit" in result
        assert "available_credit" in result
        assert isinstance(result["approved"], bool)


class TestStreamingHelper:
    """Test streaming helper for TTS."""

    @pytest.mark.asyncio
    async def test_streaming_helper_basic(self):
        """Test basic streaming functionality."""
        from src.streaming import StreamingHelper

        helper = StreamingHelper(enable_tts=False)

        await helper.stream("تمام...")
        await helper.stream("خليني أشوف...")

        assert helper.stream_count == 2
        assert helper.is_streaming is True

        # Check queue has messages
        queue = helper.get_queue()
        message1 = await queue.get()
        message2 = await queue.get()

        assert message1["type"] == "text"
        assert message1["content"] == "تمام..."
        assert message2["content"] == "خليني أشوف..."

    @pytest.mark.asyncio
    async def test_streaming_with_priority(self):
        """Test streaming with different priorities."""
        from src.streaming import StreamingHelper

        helper = StreamingHelper(enable_tts=False)

        await helper.stream("عادي", priority="normal")
        await helper.stream_success("تم بنجاح!")
        await helper.stream_error("خطأ!")

        queue = helper.get_queue()

        msg1 = await queue.get()
        msg2 = await queue.get()
        msg3 = await queue.get()

        assert msg1["priority"] == "normal"
        assert msg2["priority"] == "high"
        assert "✅" in msg2["content"]
        assert msg3["priority"] == "high"
        assert "❌" in msg3["content"]


class TestGraphIntegration:
    """Test graph creation and execution."""

    @pytest.mark.asyncio
    async def test_create_graph(self):
        """Test graph creation succeeds."""
        from src.agents.context import Context
        from src.agents.graph import create_graph

        context = Context(model="anthropic/claude-sonnet-4-20250514", temperature=0.5)

        graph = create_graph(context)

        assert graph is not None
        # Graph should be compiled and ready to use

    @pytest.mark.asyncio
    async def test_graph_state_initialization(self):
        """Test initial state creation."""
        from src.agents.state import ConversationState

        state: ConversationState = {
            "conversation_id": "test-123",
            "customer_id": "",
            "phone_number": "01012345678",
            "customer_type": "new",
            "customer_name": "",
            "customer_segment": "",
            "last_order": {},
            "total_orders": 0,
            "messages": [],
            "transcription": "السلام عليكم",
            "current_intent": "",
            "cart_items": [],
            "subtotal": 0.0,
            "discount": 0.0,
            "total": 0.0,
            "promotions_applied": [],
            "current_agent": "supervisor",
            "next_action": "classify",
            "agent_history": [],
            "timestamp": "2024-11-10T12:00:00",
            "latency_breakdown": {},
            "turn_count": 0,
            "error_count": 0,
            "last_error": None,
            "is_streaming": False,
            "stream_queue": None,
        }

        assert state["phone_number"] == "01012345678"
        assert state["current_agent"] == "supervisor"
        assert len(state["messages"]) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-s"])
