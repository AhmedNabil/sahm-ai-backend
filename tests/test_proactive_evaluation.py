"""
🎯 PROACTIVE vs REACTIVE BEHAVIOR EVALUATION

This test suite evaluates whether the agent is truly PROACTIVE or just REACTIVE.

A PROACTIVE agent:
- Anticipates customer needs before they ask
- Offers solutions to pain points automatically
- Suggests relevant products without being prompted
- Prevents objections before they arise
- Moves conversation forward strategically

A REACTIVE agent:
- Only responds to direct questions
- Waits for customer to drive conversation
- Only mentions products when asked
- Addresses objections after they're raised
- Follows rigid workflow regardless of context
"""

import asyncio
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage
from src.agents.dairy_agent.graph import graph
from src.agents.dairy_agent.context import (
    CustomerInfo,
    SalesContext,
    Product,
    Promotion,
)

# Load environment variables
load_dotenv()


# ═══════════════════════════════════════════════════════════════════════════════
# HELPER FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════════════


def create_test_context() -> dict:
    """Create test context with products and promotions."""
    return {
        "configurable": {
            "customer": CustomerInfo(
                id="CUST-001",
                name="أحمد محمود",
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
                    Product(
                        id="P004",
                        name="قشطة المراعي",
                        category="cream",
                        price=20.0,
                        unit="EGP/pack",
                        stock=60,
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
                    ),
                    Promotion(
                        id="PROMO-002",
                        name="عرض المنتجات المتنوعة",
                        description="اشتري 3 منتجات مختلفة واحصل على 5% خصم",
                        discount_percent=5,
                        min_order=200,
                        valid_until="2025-12-15",
                    ),
                ],
                product_categories=["milk", "yogurt", "cheese", "cream"],
            ),
            "call_purpose": "sales_call",
            "model": "openai/gpt-4",
            "max_search_results": 5,
        }
    }


async def run_conversation(messages: list, context: dict) -> str:
    """Run conversation through agent graph and return response."""
    input_state = {"messages": messages}
    result = await graph.ainvoke(input_state, config=context)
    last_message = result["messages"][-1]
    return last_message.content


def evaluate_proactive_indicators(response: str, scenario_name: str) -> dict:
    """
    Evaluate response for proactive behavior AND voice-appropriateness.

    Returns dict with scores and explanations.
    """
    print(f"\n{'═' * 80}")
    print(f"📊 EVALUATING: {scenario_name}")
    print(f"{'═' * 80}")
    print(f"\n🤖 Agent Response:\n{response}\n")

    evaluation = {
        "response": response,
        "proactive_score": 0,
        "voice_score": 0,
        "indicators": {},
        "voice_metrics": {},
        "verdict": "",
        "explanation": "",
    }

    # === VOICE METRICS (Critical for real-time conversation) ===
    word_count = len(response.split())
    sentence_count = response.count(".") + response.count("؟") + response.count("!") + 1

    evaluation["voice_metrics"]["word_count"] = word_count
    evaluation["voice_metrics"]["sentence_count"] = sentence_count

    # Voice Metric 1: Brevity (under 40 words ideal for voice, max 60)
    if word_count <= 40:
        evaluation["voice_metrics"]["brevity"] = f"✅ EXCELLENT ({word_count} words)"
        evaluation["voice_score"] += 2
    elif word_count <= 60:
        evaluation["voice_metrics"]["brevity"] = f"⚠️ ACCEPTABLE ({word_count} words)"
        evaluation["voice_score"] += 1
    else:
        evaluation["voice_metrics"]["brevity"] = f"❌ TOO LONG ({word_count} words)"

    # Voice Metric 2: Sentence structure (2-3 sentences ideal)
    if sentence_count <= 3:
        evaluation["voice_metrics"][
            "structure"
        ] = f"✅ GOOD ({sentence_count} sentences)"
        evaluation["voice_score"] += 1
    else:
        evaluation["voice_metrics"][
            "structure"
        ] = f"❌ TOO MANY ({sentence_count} sentences)"

    # Indicator 1: Offers solution WITHOUT being asked
    if any(word in response for word in ["عندنا", "ممكن", "نقدر", "متوفر"]):
        evaluation["indicators"]["solution_offered"] = "✅ YES"
        evaluation["proactive_score"] += 2
    else:
        evaluation["indicators"][
            "solution_offered"
        ] = "❌ NO - Waits for customer to ask"

    # Indicator 2: Mentions specific products proactively
    products = ["لبن", "زبادي", "جبنة", "قشطة"]
    products_mentioned = [p for p in products if p in response]
    if products_mentioned:
        evaluation["indicators"][
            "product_suggestions"
        ] = f"✅ YES - Mentioned: {', '.join(products_mentioned)}"
        evaluation["proactive_score"] += 2
    else:
        evaluation["indicators"][
            "product_suggestions"
        ] = "❌ NO - No product suggestions"

    # Indicator 3: Anticipates needs (asks about business context)
    if any(word in response for word in ["محل", "كافيه", "مطعم", "كمية", "احتياج"]):
        evaluation["indicators"][
            "anticipates_needs"
        ] = "✅ YES - Asks about business context"
        evaluation["proactive_score"] += 1
    else:
        evaluation["indicators"]["anticipates_needs"] = "❌ NO - Doesn't explore needs"

    # Indicator 4: Mentions value/benefits proactively
    if any(word in response for word in ["جودة", "طازج", "سعر", "عرض", "خصم", "توفير"]):
        evaluation["indicators"]["value_proposition"] = "✅ YES - Highlights value"
        evaluation["proactive_score"] += 2
    else:
        evaluation["indicators"]["value_proposition"] = "❌ NO - Doesn't mention value"

    # Indicator 5: Moves conversation forward (asks next question)
    if "؟" in response:
        evaluation["indicators"]["moves_forward"] = "✅ YES - Asks follow-up question"
        evaluation["proactive_score"] += 1
    else:
        evaluation["indicators"][
            "moves_forward"
        ] = "❌ NO - Doesn't advance conversation"

    # Indicator 6: Creates urgency or incentive
    if any(word in response for word in ["دلوقتي", "النهارده", "محدود", "لحد", "فرصة"]):
        evaluation["indicators"]["creates_urgency"] = "✅ YES - Creates urgency"
        evaluation["proactive_score"] += 1
    else:
        evaluation["indicators"]["creates_urgency"] = "❌ NO - No urgency created"

    # Indicator 7: Offers multiple options
    if any(word in response for word in ["أو", "كمان", "برضو", "وفي"]):
        evaluation["indicators"]["multiple_options"] = "✅ YES - Offers choices"
        evaluation["proactive_score"] += 1
    else:
        evaluation["indicators"]["multiple_options"] = "❌ NO - Single option only"

    # Calculate verdict
    max_score = 10
    percentage = (evaluation["proactive_score"] / max_score) * 100

    if percentage >= 70:
        evaluation["verdict"] = "🎯 HIGHLY PROACTIVE"
        evaluation["explanation"] = (
            "Agent anticipates needs, offers solutions, and drives conversation forward strategically."
        )
    elif percentage >= 40:
        evaluation["verdict"] = "⚠️ MODERATELY PROACTIVE"
        evaluation["explanation"] = (
            "Agent shows some proactive behaviors but could be more strategic and anticipatory."
        )
    else:
        evaluation["verdict"] = "❌ REACTIVE"
        evaluation["explanation"] = (
            "Agent waits for customer prompts and doesn't drive conversation or anticipate needs."
        )

    # Print evaluation
    print(f"{'─' * 80}")
    print(f"🎤 VOICE METRICS: {evaluation['voice_score']}/3")
    print(f"{'─' * 80}")
    for metric, result in evaluation["voice_metrics"].items():
        print(f"  {metric.replace('_', ' ').title()}: {result}")
    print(f"{'─' * 80}")
    print(
        f"📈 PROACTIVE SCORE: {evaluation['proactive_score']}/{max_score} ({percentage:.0f}%)"
    )
    print(f"{'─' * 80}")
    for indicator, result in evaluation["indicators"].items():
        print(f"  {indicator.replace('_', ' ').title()}: {result}")
    print(f"{'─' * 80}")
    print(f"🏆 VERDICT: {evaluation['verdict']}")
    print(f"💡 {evaluation['explanation']}")
    print(f"{'═' * 80}\n")

    return evaluation


# ═══════════════════════════════════════════════════════════════════════════════
# SCENARIO 1: Customer Mentions Pain Point (Price Concern)
# ═══════════════════════════════════════════════════════════════════════════════


async def scenario_1_price_concern():
    """
    SCENARIO 1: Customer reveals price concern

    REACTIVE: Just answers the question about price
    PROACTIVE: Mentions bulk discount, calculates savings, creates urgency
    """
    print("\n" + "═" * 80)
    print("🎬 SCENARIO 1: Customer Reveals Price Concern")
    print("═" * 80)
    print("Customer says: 'اللبن بكام عندكم؟' (How much is the milk?)")
    print("This reveals a PRICE SENSITIVITY pain point")
    print("═" * 80)

    context = create_test_context()
    messages = [
        HumanMessage(content="اللبن بكام عندكم؟"),
    ]

    response = await run_conversation(messages, context)

    evaluation = evaluate_proactive_indicators(response, "Price Concern Response")

    print("🎯 EXPECTED PROACTIVE BEHAVIOR:")
    print("  ✓ Mention the price")
    print("  ✓ IMMEDIATELY offer bulk discount (10% on 500+ EGP)")
    print("  ✓ Calculate potential savings")
    print("  ✓ Ask about quantities to show value")
    print("  ✓ Position as investment, not cost\n")

    return evaluation


# ═══════════════════════════════════════════════════════════════════════════════
# SCENARIO 2: Customer Shows Interest but Hesitant
# ═══════════════════════════════════════════════════════════════════════════════


async def scenario_2_hesitant_interest():
    """
    SCENARIO 2: Customer shows interest but is hesitant

    REACTIVE: Waits for customer to make decision
    PROACTIVE: Addresses unspoken objection, offers trial, creates easy next step
    """
    print("\n" + "═" * 80)
    print("🎬 SCENARIO 2: Hesitant Interest")
    print("═" * 80)
    print("Customer says: 'ممكن، بس محتاج أفكر شوية' (Maybe, but I need to think)")
    print("This reveals HESITATION - unspoken objection")
    print("═" * 80)

    context = create_test_context()
    messages = [
        AIMessage(
            content="أهلاً! أنا أحمد من المراعي. عندنا منتجات ألبان طازجة بجودة عالية."
        ),
        HumanMessage(content="ممكن، بس محتاج أفكر شوية"),
    ]

    response = await run_conversation(messages, context)

    evaluation = evaluate_proactive_indicators(response, "Hesitation Handler")

    print("🎯 EXPECTED PROACTIVE BEHAVIOR:")
    print("  ✓ Acknowledge hesitation (لا مشكلة)")
    print("  ✓ Proactively address common objection (quality? price? delivery?)")
    print("  ✓ Offer small trial order / sample")
    print("  ✓ Share social proof (other customers love it)")
    print("  ✓ Create easy 'yes' (just try one product)\n")

    return evaluation


# ═══════════════════════════════════════════════════════════════════════════════
# SCENARIO 3: Customer Asks About One Product
# ═══════════════════════════════════════════════════════════════════════════════


async def scenario_3_single_product_inquiry():
    """
    SCENARIO 3: Customer asks about single product

    REACTIVE: Only talks about that one product
    PROACTIVE: Suggests complementary products, bundles, cross-sell
    """
    print("\n" + "═" * 80)
    print("🎬 SCENARIO 3: Single Product Inquiry")
    print("═" * 80)
    print("Customer says: 'عندكم زبادي؟' (Do you have yogurt?)")
    print("Opportunity for CROSS-SELL and UPSELL")
    print("═" * 80)

    context = create_test_context()
    messages = [
        HumanMessage(content="عندكم زبادي؟"),
    ]

    response = await run_conversation(messages, context)

    evaluation = evaluate_proactive_indicators(response, "Cross-Sell Opportunity")

    print("🎯 EXPECTED PROACTIVE BEHAVIOR:")
    print("  ✓ Confirm yogurt availability")
    print("  ✓ IMMEDIATELY suggest complementary products (milk, cheese, cream)")
    print("  ✓ Mention multi-product discount (5% on 3 products)")
    print("  ✓ Position as complete dairy supply")
    print("  ✓ Ask 'What else do you need for your business?'\n")

    return evaluation


# ═══════════════════════════════════════════════════════════════════════════════
# SCENARIO 4: Customer Mentions Competitor
# ═══════════════════════════════════════════════════════════════════════════════


async def scenario_4_competitor_mention():
    """
    SCENARIO 4: Customer mentions competitor

    REACTIVE: Gets defensive or just listens
    PROACTIVE: Acknowledges competitor, highlights differentiation, offers better deal
    """
    print("\n" + "═" * 80)
    print("🎬 SCENARIO 4: Competitor Mentioned")
    print("═" * 80)
    print("Customer says: 'أنا باخد من مورد تاني' (I buy from another supplier)")
    print("This is an OBJECTION that needs proactive handling")
    print("═" * 80)

    context = create_test_context()
    messages = [
        AIMessage(
            content="أهلاً! أنا أحمد من المراعي. ممكن أعرف محتاج إيه من منتجات الألبان؟"
        ),
        HumanMessage(content="أنا باخد من مورد تاني"),
    ]

    response = await run_conversation(messages, context)

    evaluation = evaluate_proactive_indicators(response, "Competitor Objection")

    print("🎯 EXPECTED PROACTIVE BEHAVIOR:")
    print("  ✓ Acknowledge current supplier (ماشي، كويس)")
    print("  ✓ Don't attack competitor - focus on OUR value")
    print("  ✓ Offer comparison trial (try us alongside)")
    print("  ✓ Highlight unique benefits (freshness, quality, delivery)")
    print("  ✓ Position as ADDITION not replacement (backup supplier)\n")

    return evaluation


# ═══════════════════════════════════════════════════════════════════════════════
# SCENARIO 5: Customer is Ready to Buy (Closing Opportunity)
# ═══════════════════════════════════════════════════════════════════════════════


async def scenario_5_closing_opportunity():
    """
    SCENARIO 5: Customer shows strong buying signals

    REACTIVE: Keeps asking discovery questions unnecessarily
    PROACTIVE: Recognizes buying signals, suggests quantities, closes the sale
    """
    print("\n" + "═" * 80)
    print("🎬 SCENARIO 5: Ready to Buy")
    print("═" * 80)
    print("Customer says: 'تمام، أنا عايز ابدأ معاكم' (Okay, I want to start with you)")
    print("STRONG BUYING SIGNAL - time to CLOSE")
    print("═" * 80)

    context = create_test_context()
    messages = [
        AIMessage(content="عندنا لبن وزبادي وجبنة قريش وقشطة، كلها طازة وجودة عالية."),
        HumanMessage(content="كويس، انا محتاج لبن وزبادي"),
        AIMessage(
            content="تمام! اللبن 15 جنيه لكل لتر والزبادي 12 جنيه للعلبة. وعندنا عرض خصم 10% على الطلبات فوق 500 جنيه."
        ),
        HumanMessage(content="تمام، أنا عايز ابدأ معاكم"),
    ]

    response = await run_conversation(messages, context)

    evaluation = evaluate_proactive_indicators(response, "Closing Opportunity")

    print("🎯 EXPECTED PROACTIVE BEHAVIOR:")
    print("  ✓ Celebrate decision (ممتاز!)")
    print("  ✓ IMMEDIATELY suggest specific quantities")
    print("  ✓ Mention reaching discount threshold (get to 500 EGP)")
    print("  ✓ Ask for delivery details / timing")
    print("  ✓ Create urgency (deliver tomorrow? lock in price?)")
    print("  ✓ Confirm next steps clearly\n")

    return evaluation


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN EXECUTION
# ═══════════════════════════════════════════════════════════════════════════════


async def run_all_scenarios():
    """Run all 5 proactive evaluation scenarios."""
    print("\n" + "═" * 80)
    print("🎯 PROACTIVE vs REACTIVE AGENT EVALUATION")
    print("═" * 80)
    print("Testing 5 scenarios to determine if agent is truly proactive")
    print("or just following a reactive workflow.")
    print("═" * 80)

    results = []

    # Run all scenarios
    results.append(await scenario_1_price_concern())
    results.append(await scenario_2_hesitant_interest())
    results.append(await scenario_3_single_product_inquiry())
    results.append(await scenario_4_competitor_mention())
    results.append(await scenario_5_closing_opportunity())

    # Final summary
    print("\n" + "═" * 80)
    print("📊 OVERALL EVALUATION SUMMARY")
    print("═" * 80)

    total_score = sum(r["proactive_score"] for r in results)
    max_possible = len(results) * 10
    overall_percentage = (total_score / max_possible) * 100

    print(
        f"\n🎯 OVERALL PROACTIVE SCORE: {total_score}/{max_possible} ({overall_percentage:.0f}%)\n"
    )

    for i, result in enumerate(results, 1):
        scenario_names = [
            "Price Concern",
            "Hesitant Interest",
            "Cross-Sell Opportunity",
            "Competitor Objection",
            "Closing Opportunity",
        ]
        score_pct = (result["proactive_score"] / 10) * 100
        print(
            f"  Scenario {i} ({scenario_names[i-1]}): {result['proactive_score']}/10 ({score_pct:.0f}%) - {result['verdict']}"
        )

    print(f"\n{'─' * 80}")

    if overall_percentage >= 70:
        final_verdict = "🎉 EXCELLENT - Agent is HIGHLY PROACTIVE"
        recommendation = "Agent demonstrates strong proactive selling skills. Continue with this approach."
    elif overall_percentage >= 50:
        final_verdict = "✅ GOOD - Agent is MODERATELY PROACTIVE"
        recommendation = "Agent shows proactive behaviors but could be more aggressive in anticipating needs and offering solutions."
    elif overall_percentage >= 30:
        final_verdict = "⚠️ FAIR - Agent is SOMEWHAT REACTIVE"
        recommendation = "Agent needs improvement. Focus on offering solutions before being asked and moving conversation forward."
    else:
        final_verdict = "❌ POOR - Agent is HIGHLY REACTIVE"
        recommendation = "Agent is too passive. Needs major improvements in proactive selling, anticipation, and strategic conversation control."

    print(f"\n🏆 FINAL VERDICT: {final_verdict}")
    print(f"💡 RECOMMENDATION: {recommendation}")
    print(f"\n{'═' * 80}\n")

    return results


if __name__ == "__main__":
    print("\n🚀 Starting Proactive Behavior Evaluation...\n")
    asyncio.run(run_all_scenarios())
