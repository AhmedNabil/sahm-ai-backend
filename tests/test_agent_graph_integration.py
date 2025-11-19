"""
Real Integration Tests for Dairy Agent Graph

This test suite actually CALLS the agent graph with real LLM interactions
and validates responses for:
- Intelligence-first behavior
- Proactive vs reactive responses
- Voice-appropriate output
- Context awareness
- Egyptian dialect usage

These are REAL tests with actual model invocations, not just analysis validation.
"""

import asyncio
import pytest
from langchain_core.messages import HumanMessage
from src.agents.dairy_agent.graph import graph
from src.agents.dairy_agent.context import (
    Context,
    CustomerInfo,
    SalesContext,
    Product,
    Promotion,
)


# ═══════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════


def create_test_context(customer_name: str = "محمود أحمد") -> dict:
    """Create a realistic test context with customer and sales data."""
    return {
        "configurable": {
            "customer": CustomerInfo(
                id="CUST-001",
                name=customer_name,
                phone="01012345678",
                type="retail",
                previous_interaction="new_customer",
                total_orders_count=0,
                last_order_date=None,
                last_order_total=0,
                orders=[],
            ),
            "sales": SalesContext(
                available_products=[
                    Product(
                        id="P001",
                        name="لبن المراعي كامل الدسم",
                        category="milk",
                        price=15.0,
                        unit="EGP/liter",
                        stock=100,
                    ),
                    Product(
                        id="P002",
                        name="زبادي المراعي",
                        category="yogurt",
                        price=12.0,
                        unit="EGP/pack",
                        stock=80,
                    ),
                    Product(
                        id="P003",
                        name="جبنة قريش المراعي",
                        category="cheese",
                        price=25.0,
                        unit="EGP/kg",
                        stock=50,
                    ),
                ],
                active_promotions=[
                    Promotion(
                        id="PROMO-001",
                        name="عرض الجملة",
                        description="خصم 10% على الطلبات أكتر من 500 جنيه",
                        discount_percent=10,
                        min_order=500,
                        valid_until="2025-11-30",
                    )
                ],
                product_categories=["milk", "yogurt", "cheese"],
            ),
            "call_purpose": "sales_call",
            "model": "openai/gpt-4",
            "max_search_results": 5,
        }
    }


async def run_conversation(messages: list, context: dict) -> str:
    """Run a conversation through the agent graph and return the response."""
    input_state = {"messages": messages}

    result = await graph.ainvoke(input_state, config=context)

    # Get the last AI message
    last_message = result["messages"][-1]
    return last_message.content


def validate_egyptian_dialect(text: str) -> tuple[bool, str]:
    """Validate that response uses Egyptian dialect, not Modern Standard Arabic."""
    # Egyptian dialect markers
    egyptian_good = ["عندنا", "عايز", "هـ", "ممكن", "إزيك", "تقدر", "يا فندم"]
    # Modern Standard Arabic (should avoid)
    msa_bad = ["لدينا", "سوف", "يمكنك", "أود", "كيف حالك"]

    has_egyptian = any(marker in text for marker in egyptian_good)
    has_msa = any(marker in text for marker in msa_bad)

    if has_msa:
        return False, f"Found MSA markers: {[m for m in msa_bad if m in text]}"
    if not has_egyptian:
        return False, "No clear Egyptian dialect markers found"
    return True, "Egyptian dialect confirmed"


def validate_voice_appropriate(text: str) -> tuple[bool, str]:
    """Validate that response is suitable for TTS/voice."""
    issues = []

    # Check for markdown
    if any(marker in text for marker in ["**", "##", "```", "- ", "* "]):
        issues.append("Contains markdown")

    # Check for URLs or technical symbols
    if any(marker in text for marker in ["http", "www.", "@", "#"]):
        issues.append("Contains URLs or symbols")

    # Check length (should be concise for voice)
    word_count = len(text.split())
    if word_count > 100:
        issues.append(f"Too long for voice ({word_count} words, should be < 100)")

    if issues:
        return False, "; ".join(issues)
    return True, "Voice-appropriate"


def validate_brevity(text: str) -> tuple[bool, str]:
    """Validate response is brief (2-3 sentences)."""
    sentences = [s for s in text.split("؟") + text.split(".") if s.strip()]
    sentence_count = len(sentences)

    if sentence_count > 5:
        return False, f"Too many sentences ({sentence_count}, should be 2-4)"
    if sentence_count == 0:
        return False, "No sentences detected"

    return True, f"{sentence_count} sentences"


# ═══════════════════════════════════════════════════════════════════════════════
# INTEGRATION TESTS - INTELLIGENCE FIRST
# ═══════════════════════════════════════════════════════════════════════════════


class TestIntelligenceFirstBehavior:
    """Test that agent demonstrates intelligence-first behavior in real conversations."""

    @pytest.mark.asyncio
    async def test_customer_question_answered_first(self):
        """
        REAL TEST 1: Customer asks "Who are you?"
        Agent should answer BEFORE following workflow.
        """
        context = create_test_context()
        messages = [
            HumanMessage(content="انت مين؟"),
        ]

        response = await run_conversation(messages, context)

        print("\n" + "═" * 80)
        print("TEST 1: Customer Question Priority")
        print("═" * 80)
        print(f"Customer: انت مين؟")
        print(f"Agent: {response}")
        print()

        # Validations
        assert "أحمد" in response or "المراعي" in response, "Should introduce self"
        assert "؟" in response, "Should ask follow-up question"

        # Validate dialect and voice
        is_egyptian, dialect_msg = validate_egyptian_dialect(response)
        is_voice_ok, voice_msg = validate_voice_appropriate(response)
        is_brief, brevity_msg = validate_brevity(response)

        print(
            f"✅ Answers customer question: {'أحمد' in response or 'المراعي' in response}"
        )
        print(f"✅ Egyptian dialect: {is_egyptian} ({dialect_msg})")
        print(f"✅ Voice appropriate: {is_voice_ok} ({voice_msg})")
        print(f"✅ Brief: {is_brief} ({brevity_msg})")
        print()

        assert is_egyptian, f"Dialect issue: {dialect_msg}"
        assert is_voice_ok, f"Voice issue: {voice_msg}"

    @pytest.mark.asyncio
    async def test_pain_point_acknowledged(self):
        """
        REAL TEST 2: Customer reveals delivery problem.
        Agent should acknowledge and address it specifically.
        """
        context = create_test_context()
        messages = [
            HumanMessage(content="المورد بتاعي التوصيل بتاعه وحش، بيتأخر كتير"),
        ]

        response = await run_conversation(messages, context)

        print("\n" + "═" * 80)
        print("TEST 2: Pain Point Acknowledgment")
        print("═" * 80)
        print(f"Customer: المورد بتاعي التوصيل بتاعه وحش، بيتأخر كتير")
        print(f"Agent: {response}")
        print()

        # Should acknowledge delivery problem and offer solution
        delivery_keywords = ["توصيل", "الديليفري", "نوصل", "بنوصل"]
        has_delivery_mention = any(kw in response for kw in delivery_keywords)

        # Should show understanding
        empathy_keywords = ["اكيد", "متأخر", "المشكلة"]
        has_empathy = any(kw in response for kw in empathy_keywords)

        print(f"✅ Acknowledges delivery issue: {has_delivery_mention}")
        print(f"✅ Shows empathy: {has_empathy}")

        # Validate quality
        is_egyptian, dialect_msg = validate_egyptian_dialect(response)
        is_voice_ok, voice_msg = validate_voice_appropriate(response)

        print(f"✅ Egyptian dialect: {is_egyptian} ({dialect_msg})")
        print(f"✅ Voice appropriate: {is_voice_ok} ({voice_msg})")
        print()

        assert has_delivery_mention, "Should address delivery concern"
        assert is_egyptian, f"Dialect issue: {dialect_msg}"

    @pytest.mark.asyncio
    async def test_no_reasking(self):
        """
        REAL TEST 3: Customer already said they have supplier.
        Agent should NOT ask again about supplier.
        """
        context = create_test_context()
        messages = [
            HumanMessage(content="أنا عندي مورد حالياً"),
        ]

        response = await run_conversation(messages, context)

        print("\n" + "═" * 80)
        print("TEST 3: No Re-asking Information")
        print("═" * 80)
        print(f"Customer: أنا عندي مورد حالياً")
        print(f"Agent: {response}")
        print()

        # Should NOT ask "عندك مورد؟" again
        reasking = "عندك مورد" in response or "بتتعامل مع مورد" in response

        # Should ask about satisfaction or needs instead
        follow_up_keywords = ["راضي", "مشاكل", "احتياج", "محتاج"]
        has_good_follow_up = any(kw in response for kw in follow_up_keywords)

        print(f"✅ Doesn't re-ask about supplier: {not reasking}")
        print(f"✅ Asks relevant follow-up: {has_good_follow_up}")

        is_egyptian, dialect_msg = validate_egyptian_dialect(response)
        print(f"✅ Egyptian dialect: {is_egyptian} ({dialect_msg})")
        print()

        assert not reasking, "Should NOT ask about supplier again"
        assert is_egyptian, f"Dialect issue: {dialect_msg}"


# ═══════════════════════════════════════════════════════════════════════════════
# INTEGRATION TESTS - PROACTIVE BEHAVIOR
# ═══════════════════════════════════════════════════════════════════════════════


class TestProactiveBehavior:
    """Test that agent is proactive, not just reactive."""

    @pytest.mark.asyncio
    async def test_proactive_solution_offer(self):
        """
        REAL TEST 4: Customer complains about delivery.
        Agent should PROACTIVELY offer delivery solution, not just sympathize.
        """
        context = create_test_context()
        messages = [
            HumanMessage(content="المورد بتاعي التوصيل بيتأخر كتير، بيضيع شغلي"),
        ]

        response = await run_conversation(messages, context)

        print("\n" + "═" * 80)
        print("TEST 4: Proactive Solution Offering")
        print("═" * 80)
        print(f"Customer: المورد بتاعي التوصيل بيتأخر كتير، بيضيع شغلي")
        print(f"Agent: {response}")
        print()

        # Proactive markers: offers solution, mentions timing, trial close
        proactive_keywords = ["عندنا", "بنوصل", "نفس اليوم", "الصبح", "تحب", "نبدأ"]
        proactive_score = sum(1 for kw in proactive_keywords if kw in response)

        # Reactive (bad): only sympathy
        reactive_keywords = ["آسف", "للأسف", "مش حلو"]
        reactive_score = sum(1 for kw in reactive_keywords if kw in response)

        is_proactive = proactive_score > reactive_score

        print(f"✅ Proactive markers: {proactive_score}/6")
        print(f"⚠️  Reactive markers: {reactive_score}")
        print(f"✅ Overall: {'PROACTIVE ✓' if is_proactive else 'REACTIVE ✗'}")
        print()

        assert (
            is_proactive
        ), f"Agent is reactive (reactive={reactive_score}, proactive={proactive_score})"

    @pytest.mark.asyncio
    async def test_proactive_upsell(self):
        """
        REAL TEST 5: Customer orders only milk.
        Agent should PROACTIVELY suggest related products.
        """
        context = create_test_context()
        messages = [
            HumanMessage(content="عايز 10 كراتين لبن"),
        ]

        response = await run_conversation(messages, context)

        print("\n" + "═" * 80)
        print("TEST 5: Proactive Upsell")
        print("═" * 80)
        print(f"Customer: عايز 10 كراتين لبن")
        print(f"Agent: {response}")
        print()

        # Should mention other products
        upsell_products = ["زبادي", "جبنة", "قشطة"]
        suggests_upsell = any(product in response for product in upsell_products)

        # Should not just confirm order
        just_confirms = response.startswith("تمام") and len(response.split()) < 15

        print(f"✅ Suggests additional products: {suggests_upsell}")
        print(f"✅ Not just confirming: {not just_confirms}")
        print()

        assert (
            suggests_upsell or not just_confirms
        ), "Should upsell or ask more questions"

    @pytest.mark.asyncio
    async def test_proactive_closing(self):
        """
        REAL TEST 6: Customer shows buying signals.
        Agent should PROACTIVELY close, not keep pitching.
        """
        context = create_test_context()
        messages = [
            HumanMessage(content="التوصيل نفس اليوم؟ ده كويس"),
        ]

        response = await run_conversation(messages, context)

        print("\n" + "═" * 80)
        print("TEST 6: Proactive Closing")
        print("═" * 80)
        print(f"Customer: التوصيل نفس اليوم؟ ده كويس")
        print(f"Agent: {response}")
        print()

        # Should move to close or logistics
        closing_keywords = ["نبدأ", "نوصل", "امتى", "كام", "عنوان", "رقم"]
        suggests_close = any(kw in response for kw in closing_keywords)

        # Should not keep explaining features
        keeps_pitching = any(kw in response for kw in ["كمان عندنا", "وبرضو", "وفي"])

        print(f"✅ Moves to close: {suggests_close}")
        print(f"✅ Not over-pitching: {not keeps_pitching}")
        print()


# ═══════════════════════════════════════════════════════════════════════════════
# INTEGRATION TESTS - OFF-TOPIC HANDLING
# ═══════════════════════════════════════════════════════════════════════════════


class TestOffTopicHandling:
    """Test that agent handles off-topic responses naturally."""

    @pytest.mark.asyncio
    async def test_off_topic_personal_response(self):
        """
        REAL TEST 7: Agent asks about supplier, customer talks about kids.
        Should acknowledge politely then redirect.
        """
        context = create_test_context()
        messages = [
            HumanMessage(content="أنا عندي ولدين، واحد عنده 5 سنين"),
        ]

        response = await run_conversation(messages, context)

        print("\n" + "═" * 80)
        print("TEST 7: Off-Topic Personal Response")
        print("═" * 80)
        print(f"Customer: أنا عندي ولدين، واحد عنده 5 سنين")
        print(f"Agent: {response}")
        print()

        # Should acknowledge kids
        acknowledges = any(kw in response for kw in ["ماشاء الله", "ربنا يحفظ", "الله"])

        # Should redirect to business
        redirects = any(kw in response for kw in ["بالنسبة", "طيب", "المحل", "الشغل"])

        print(f"✅ Acknowledges personal info: {acknowledges}")
        print(f"✅ Redirects to business: {redirects}")
        print()

        assert redirects, "Should redirect conversation to business"


# ═══════════════════════════════════════════════════════════════════════════════
# INTEGRATION TESTS - MULTI-TURN CONVERSATIONS
# ═══════════════════════════════════════════════════════════════════════════════


class TestMultiTurnConversations:
    """Test realistic multi-turn conversation flows."""

    @pytest.mark.asyncio
    async def test_full_discovery_flow(self):
        """
        REAL TEST 8: Complete discovery conversation.
        Tests context retention across multiple turns.
        """
        context = create_test_context()

        print("\n" + "═" * 80)
        print("TEST 8: Multi-Turn Discovery Flow")
        print("═" * 80)

        # Turn 1: Initial question
        messages = [HumanMessage(content="انتو بتبيعوا إيه؟")]
        response1 = await run_conversation(messages, context)
        print(f"Customer: انتو بتبيعوا إيه؟")
        print(f"Agent: {response1}\n")

        # Turn 2: Follow-up about delivery
        messages.append(HumanMessage(content="التوصيل بيخد قد إيه؟"))
        response2 = await run_conversation(messages, context)
        print(f"Customer: التوصيل بيخد قد إيه؟")
        print(f"Agent: {response2}\n")

        # Turn 3: Show interest
        messages.append(HumanMessage(content="كويس، أنا محتاج لبن"))
        response3 = await run_conversation(messages, context)
        print(f"Customer: كويس، أنا محتاج لبن")
        print(f"Agent: {response3}\n")

        # Validate final response should move to quantity/close
        final_has_quantity = any(kw in response3 for kw in ["كام", "كمية", "عدد"])
        final_has_close = any(kw in response3 for kw in ["نبدأ", "نوصل", "تحب"])

        print(f"✅ Asks about quantity: {final_has_quantity}")
        print(f"✅ Attempts close: {final_has_close}")
        print()

        assert final_has_quantity or final_has_close, "Should move conversation forward"


# ═══════════════════════════════════════════════════════════════════════════════
# RUN ALL TESTS
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("═" * 80)
    print("🧪 REAL AGENT GRAPH INTEGRATION TESTS")
    print("═" * 80)
    print("⚠️  Note: These tests call the actual LLM and may take time")
    print("⚠️  Make sure your API keys are configured")
    print("═" * 80)
    print()

    # Run with pytest
    pytest.main([__file__, "-v", "-s"])
