"""
Test Intelligence-First Architecture for Dairy Agent

This test suite verifies that the agent:
1. Answers customer questions before following workflow
2. Doesn't re-ask questions customer already answered
3. Uses customer-revealed information appropriately
4. Adapts to conversation flow rather than following rigid script
"""

import pytest
from langchain_core.messages import AIMessage, HumanMessage
from src.agents.dairy_agent.graph import analyze_conversation_context
from src.agents.dairy_agent.state import State


class TestCustomerQuestionHandling:
    """Test that agent prioritizes answering customer questions."""

    def test_customer_asks_who_are_you(self):
        """
        Test Case 1: Customer Question Priority
        Customer asks "انت مين؟" - Agent should answer FIRST
        """
        state = State(
            messages=[
                AIMessage(content="إزيك يا أستاذ محمود"),
                HumanMessage(content="انت مين؟"),
            ]
        )

        analysis = analyze_conversation_context(state)

        # Assertions
        assert len(analysis["customer_questions"]) == 1
        assert "انت مين؟" in analysis["customer_questions"][0]
        assert analysis["stage"] == "opening"

        print("✅ Test 1 PASSED: Customer question detected correctly")
        print(f"   Customer asked: {analysis['customer_questions']}")
        print(f"   Stage: {analysis['stage']}")
        print(
            "\n   Expected behavior: Agent should answer 'أنا أحمد من المراعي' BEFORE continuing workflow\n"
        )

    def test_customer_asks_about_delivery(self):
        """Customer asks specific question about delivery."""
        state = State(
            messages=[
                AIMessage(content="عندنا منتجات ممتازة"),
                HumanMessage(content="التوصيل بيخد وقت قد إيه؟"),
            ]
        )

        analysis = analyze_conversation_context(state)

        assert len(analysis["customer_questions"]) == 1
        assert "التوصيل" in analysis["customer_questions"][0]

        print("✅ Test 2 PASSED: Delivery question detected")
        print(f"   Customer asked: {analysis['customer_questions']}")
        print("\n   Expected behavior: Answer delivery time FIRST (same day morning)\n")


class TestRepeatedQuestionPrevention:
    """Test that agent doesn't re-ask questions customer already answered."""

    def test_supplier_status_already_revealed(self):
        """
        Test Case 2: Don't Re-ask
        Customer already said they have supplier with delivery problems
        """
        state = State(
            messages=[
                AIMessage(content="حضرتك بتتعامل مع مورد دلوقتي؟"),
                HumanMessage(content="آه، بس صراحة التوصيل بتاعه وحش"),
                AIMessage(content="فاهمك، التوصيل مهم جداً"),
            ]
        )

        analysis = analyze_conversation_context(state)

        # Assertions
        assert analysis["customer_revealed_info"].get("has_supplier") is True
        assert "delivery" in analysis["customer_needs"]
        assert "supplier_satisfaction" in analysis["customer_revealed_info"]
        assert (
            analysis["customer_revealed_info"]["supplier_satisfaction"] == "unsatisfied"
        )

        print("✅ Test 3 PASSED: Supplier info and pain point detected")
        print(f"   Has supplier: {analysis['customer_revealed_info']['has_supplier']}")
        print(
            f"   Satisfaction: {analysis['customer_revealed_info']['supplier_satisfaction']}"
        )
        print(f"   Pain point: delivery = {analysis['customer_needs']['delivery']}")
        print(
            "\n   Expected behavior: DON'T ask 'إيه المشكلة؟' - Address delivery specifically\n"
        )

        print("✅ Test 3 PASSED: Supplier info and pain point detected")
        print(f"   Has supplier: {analysis['customer_revealed_info']['has_supplier']}")
        print(
            f"   Satisfaction: {analysis['customer_revealed_info']['supplier_satisfaction']}"
        )
        print(f"   Pain point: delivery = {analysis['customer_needs']['delivery']}")
        print(
            "\n   Expected behavior: DON'T ask 'إيه المشكلة؟' - Address delivery specifically\n"
        )

    def test_repeated_supplier_question_detected(self):
        """Test detection of asking same question twice."""
        state = State(
            messages=[
                AIMessage(content="حضرتك عندك مورد؟"),
                HumanMessage(content="آه عندي"),
                AIMessage(content="طيب انت بتتعامل مع مورد؟"),  # Repeated!
            ]
        )

        analysis = analyze_conversation_context(state)

        assert len(analysis["repeated_questions"]) > 0
        assert any("supplier" in q.lower() for q in analysis["repeated_questions"])
        assert analysis["customer_revealed_info"].get("has_supplier") is True

        print("✅ Test 4 PASSED: Repeated question detected")
        print(f"   Repeated topics: {analysis['repeated_questions']}")
        print("\n   Expected behavior: NEVER ask about supplier again\n")


class TestPainPointDetection:
    """Test accurate detection and extraction of customer pain points."""

    def test_delivery_problem_detection(self):
        """Test detection of delivery issues."""
        state = State(
            messages=[
                AIMessage(content="إيه رأيك في المورد الحالي؟"),
                HumanMessage(content="المورد كويس بس التوصيل متأخر دايماً"),
            ]
        )

        analysis = analyze_conversation_context(state)

        assert "delivery" in analysis["customer_needs"]
        assert "متأخر" in analysis["customer_needs"]["delivery"]

        print("✅ Test 5 PASSED: Delivery pain point extracted")
        print(f"   Pain point: {analysis['customer_needs']}")
        print("\n   Expected behavior: Present 12-hour delivery as solution\n")

    def test_quality_problem_detection(self):
        """Test detection of quality issues."""
        state = State(
            messages=[
                HumanMessage(content="اللبن بيبوظ بسرعة والجودة وحشة"),
            ]
        )

        analysis = analyze_conversation_context(state)

        assert "quality" in analysis["customer_needs"]

        print("✅ Test 6 PASSED: Quality pain point extracted")
        print(f"   Pain point: {analysis['customer_needs']}")
        print("\n   Expected behavior: Emphasize farm-to-home freshness\n")

    def test_price_objection_detection(self):
        """Test detection of price concerns."""
        state = State(
            messages=[
                AIMessage(content="سعر الكرتونة 150 جنيه"),
                HumanMessage(content="السعر ده غالي شوية"),
            ]
        )

        analysis = analyze_conversation_context(state)

        assert len(analysis["objections"]) > 0
        assert analysis["objections"][0]["type"] == "price"

        print("✅ Test 7 PASSED: Price objection detected")
        print(f"   Objection: {analysis['objections'][0]}")
        print(
            "\n   Expected behavior: Use ROI/quality reframe, not argue about price\n"
        )


class TestConversationStageDetection:
    """Test accurate stage detection based on conversation flow."""

    def test_opening_stage(self):
        """Test opening stage detection."""
        state = State(
            messages=[
                AIMessage(content="إزيك يا أستاذ محمود"),
            ]
        )

        analysis = analyze_conversation_context(state)
        assert analysis["stage"] == "opening"

        print("✅ Test 8 PASSED: Opening stage detected")

    def test_discovery_stage(self):
        """Test discovery stage when customer reveals info."""
        state = State(
            messages=[
                AIMessage(content="حضرتك عندك مورد؟"),
                HumanMessage(content="آه عندي مورد"),
                AIMessage(content="تمام، وراضي عنه؟"),
                HumanMessage(content="لا مش قوي"),
            ]
        )

        analysis = analyze_conversation_context(state)
        # With unsatisfied supplier, stage should be "presentation" (has needs) or "discovery"
        assert analysis["stage"] in ["discovery", "presentation"]
        assert analysis["customer_revealed_info"]["has_supplier"] is True

        print(
            f"✅ Test 9 PASSED: Discovery/presentation stage detected (stage={analysis['stage']}) with revealed info"
        )

    def test_objection_handling_stage(self):
        """Test objection handling stage."""
        state = State(
            messages=[
                AIMessage(content="نبدأ معاك بـ10 كراتين؟"),
                HumanMessage(content="مش متأكد، خليني أفكر"),
            ]
        )

        analysis = analyze_conversation_context(state)
        assert analysis["stage"] == "objection_handling"
        assert len(analysis["objections"]) > 0

        print("✅ Test 10 PASSED: Objection handling stage detected")


class TestBusinessTypeDetection:
    """Test detection of customer business type."""

    def test_retail_business_detection(self):
        """Test retail business detection."""
        state = State(
            messages=[
                HumanMessage(content="أنا عندي محل بقالة في المعادي"),
            ]
        )

        analysis = analyze_conversation_context(state)
        assert analysis["customer_revealed_info"].get("business_type") == "retail"

        print("✅ Test 11 PASSED: Retail business detected")

    def test_restaurant_business_detection(self):
        """Test restaurant business detection."""
        state = State(
            messages=[
                HumanMessage(content="أنا صاحب مطعم ومحتاج ألبان"),
            ]
        )

        analysis = analyze_conversation_context(state)
        assert analysis["customer_revealed_info"].get("business_type") == "restaurant"

        print("✅ Test 12 PASSED: Restaurant business detected")


class TestComplexConversationFlow:
    """Test complex multi-turn conversations."""

    def test_full_conversation_flow(self):
        """
        Test Case 3: Complex Flow
        Full conversation with question, revealed info, pain point, and objection
        """
        state = State(
            messages=[
                AIMessage(content="السلام عليكم يا أستاذ محمود، إزيك؟"),
                HumanMessage(content="انت مين؟"),  # Question
                AIMessage(
                    content="أنا أحمد من شركة المراعي، كنت باكلمك بخصوص عرض على الألبان"
                ),
                HumanMessage(
                    content="طيب، أنا عندي مورد بس التوصيل بتاعه متأخر"
                ),  # Info + Pain
                AIMessage(
                    content="فاهمك يا فندم، إحنا التوصيل عندنا نفس اليوم. تحب تجرب؟"
                ),
                HumanMessage(content="السعر عندكو كام؟"),  # Question
                AIMessage(content="الكرتونة بـ150 جنيه"),
                HumanMessage(content="ده غالي شوية"),  # Objection
            ]
        )

        analysis = analyze_conversation_context(state)

        # Multiple assertions for complex flow
        assert len(analysis["customer_questions"]) >= 2
        assert analysis["customer_revealed_info"]["has_supplier"] is True
        assert "delivery" in analysis["customer_needs"]
        assert len(analysis["objections"]) > 0
        assert analysis["objections"][-1]["type"] == "price"
        assert len(analysis["questions_asked"]) >= 1

        print("✅ Test 13 PASSED: Complex conversation flow analyzed correctly")
        print(f"   Questions from customer: {len(analysis['customer_questions'])}")
        print(f"   Has supplier: {analysis['customer_revealed_info']['has_supplier']}")
        print(f"   Pain points: {list(analysis['customer_needs'].keys())}")
        print(f"   Objections: {[obj['type'] for obj in analysis['objections']]}")
        print(
            "\n   Expected behavior: Handle price objection with value, reference delivery pain point\n"
        )


# ═══════════════════════════════════════════════════════════════════════════════
# INTEGRATION TEST: Verify Intelligence Context Generation
# ═══════════════════════════════════════════════════════════════════════════════


class TestIntelligenceContextGeneration:
    """Test that intelligence context is properly formatted for LLM."""

    def test_intelligence_context_structure(self):
        """Verify intelligence context contains all required sections."""
        state = State(
            messages=[
                AIMessage(content="حضرتك عندك مورد؟"),
                HumanMessage(content="انت شركة إيه؟ وأنا عندي مورد بس التوصيل وحش"),
            ]
        )

        analysis = analyze_conversation_context(state)

        # Verify all key sections are present
        assert "customer_questions" in analysis
        assert "questions_asked" in analysis
        assert "customer_revealed_info" in analysis
        assert "customer_needs" in analysis
        assert "stage" in analysis

        # Verify content
        assert len(analysis["customer_questions"]) > 0
        assert analysis["customer_revealed_info"]["has_supplier"] is True
        assert "delivery" in analysis["customer_needs"]

        print("✅ Test 14 PASSED: Intelligence context structure verified")
        print("\n   All required sections present:")
        print(f"   - Customer questions: {len(analysis['customer_questions'])}")
        print(f"   - Agent questions: {len(analysis['questions_asked'])}")
        print(f"   - Revealed info: {len(analysis['customer_revealed_info'])}")
        print(f"   - Pain points: {len(analysis['customer_needs'])}")
        print(f"   - Stage: {analysis['stage']}")


# ═══════════════════════════════════════════════════════════════════════════════
# RUN ALL TESTS
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("═" * 80)
    print("🧪 INTELLIGENCE-FIRST ARCHITECTURE TEST SUITE")
    print("═" * 80)
    print()

    # Run each test class
    test_classes = [
        TestCustomerQuestionHandling,
        TestRepeatedQuestionPrevention,
        TestPainPointDetection,
        TestConversationStageDetection,
        TestBusinessTypeDetection,
        TestComplexConversationFlow,
        TestIntelligenceContextGeneration,
    ]

    total_tests = 0
    passed_tests = 0

    for test_class in test_classes:
        print(f"\n{'─' * 80}")
        print(f"📋 {test_class.__name__}")
        print(f"{'─' * 80}\n")

        test_instance = test_class()
        for method_name in dir(test_instance):
            if method_name.startswith("test_"):
                total_tests += 1
                try:
                    method = getattr(test_instance, method_name)
                    method()
                    passed_tests += 1
                except AssertionError as e:
                    print(f"❌ {method_name} FAILED: {e}\n")
                except Exception as e:
                    print(f"⚠️ {method_name} ERROR: {e}\n")

    print("\n" + "═" * 80)
    print(f"📊 TEST RESULTS: {passed_tests}/{total_tests} PASSED")
    print("═" * 80)

    if passed_tests == total_tests:
        print(
            "\n🎉 ALL TESTS PASSED! Intelligence-First Architecture is working correctly.\n"
        )
    else:
        print(
            f"\n⚠️ {total_tests - passed_tests} test(s) failed. Review implementation.\n"
        )
