"""
🤖 AI-to-AI Conversation Testing Framework

This module creates a simulated customer agent that converses with the sales agent,
with comprehensive evaluation of:
- Latency (< 500ms target)
- Voice compatibility (brevity, natural flow)
- Proactive behavior
- Conversation phase coverage
- Sales performance (conversion, objection handling)
- LLM generation quality
"""

import asyncio
import time
from typing import Annotated, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import json

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

from src.agents.dairy_agent.graph import graph as sales_agent_graph
from src.agents.dairy_agent.context import (
    CustomerInfo,
    SalesContext,
    Product,
    Promotion,
)

load_dotenv()


# ═══════════════════════════════════════════════════════════════════════════════
# CUSTOMER SIMULATOR AGENT
# ═══════════════════════════════════════════════════════════════════════════════


class CustomerState(dict):
    """State for customer simulator"""

    messages: Annotated[List[BaseMessage], add_messages]
    scenario: str
    personality: str
    turn_count: int
    should_end: bool


@dataclass
class CustomerPersona:
    """Customer personality profiles for testing different scenarios"""

    name: str
    scenario: str
    opening_response: str
    personality_traits: List[str]
    objections: List[str]
    buying_signals: List[str]
    max_turns: int


# Define different customer personas for testing
CUSTOMER_PERSONAS = {
    "price_sensitive": CustomerPersona(
        name="أحمد - صاحب محل صغير",
        scenario="price_concerned",
        opening_response="أهلاً، أنا أحمد وعندي محل صغير",
        personality_traits=["cautious", "budget_conscious", "asks_about_prices"],
        objections=["الأسعار غالية شوية", "محتاج أفكر في الموضوع"],
        buying_signals=["لو السعر مناسب ممكن", "عندكم عروض؟"],
        max_turns=10,
    ),
    "competitor_loyal": CustomerPersona(
        name="محمود - راضي عن مورده",
        scenario="has_existing_supplier",
        opening_response="أهلاً، أنا محمود. أنا باخد من مورد تاني من سنة",
        personality_traits=["loyal", "skeptical", "needs_convincing"],
        objections=["أنا مرتاح مع موردي", "مش عايز أغير"],
        buying_signals=["ممكن أجرب معاكم مرة", "لو الخدمة أحسن"],
        max_turns=12,
    ),
    "ready_buyer": CustomerPersona(
        name="خالد - محتاج توريد سريع",
        scenario="urgent_need",
        opening_response="السلام عليكم، محتاج توريد منتجات ألبان لكافيه",
        personality_traits=["decisive", "quality_focused", "time_sensitive"],
        objections=[],
        buying_signals=["عايز أطلب دلوقتي", "ممتاز، نبدأ معاكم"],
        max_turns=6,
    ),
    "hesitant_browser": CustomerPersona(
        name="سامي - بيستكشف السوق",
        scenario="information_gathering",
        opening_response="أهلاً، عايز أعرف عن منتجاتكم",
        personality_traits=[
            "indecisive",
            "asks_many_questions",
            "non_committal",
            "shares_personal_problems",
        ],
        objections=[
            "محتاج أفكر",
            "هكلمكم تاني",
            "مش متأكد",
            "أنا تعبان نفسياً",
            "عندي مشاكل مالية",
        ],
        buying_signals=["ممكن أجرب شوية صغيرة"],
        max_turns=15,
    ),
    "quality_seeker": CustomerPersona(
        name="ياسر - يهمه الجودة فوق كل شيء",
        scenario="quality_focused",
        opening_response="مساء الخير، أنا ياسر وعندي مطعم. الجودة عندي أهم من السعر",
        personality_traits=["quality_focused", "professional", "detail_oriented"],
        objections=["محتاج أتأكد من الجودة"],
        buying_signals=["لو الجودة عالية، السعر مش مشكلة"],
        max_turns=8,
    ),
    "personal_struggles": CustomerPersona(
        name="حسن - عنده مشاكل شخصية",
        scenario="out_of_context_responses",
        opening_response="السلام عليكم، عندكم منتجات ألبان؟",
        personality_traits=["stressed", "overshares", "emotional", "distracted"],
        objections=[
            "أنا تعبان نفسياً والله",
            "عندي ٢ عيال ومش لاقي شغل",
            "أنا مكتئب وحاسس إني مش قادر",
            "مراتي مريضة والأولاد محتاجين حاجات كتير",
        ],
        buying_signals=["لو السعر مناسب ممكن أجرب"],
        max_turns=10,
    ),
    "distractor": CustomerPersona(
        name="عادل - بيحاول يشتت الـ agent",
        scenario="extreme_distraction",
        opening_response="أهلاً، عايز أعرف عن الألبان",
        personality_traits=[
            "very_distracted",
            "overshares_irrelevant_info",
            "asks_off_topic",
            "emotional_manipulation",
        ],
        objections=[
            "بس أنا عندي ٢ عيال صغيرين وبقالهم كام يوم مرضانين",
            "أنا مش عارف أعمل إيه، الأولاد بيصرخوا طول الوقت",
            "مراتي زعلانة مني وبتقولي إني مش بجيب فلوس كفاية",
            "أنت متجوز؟ عندك عيال؟ فاهمني يعني؟",
            "الجو حر أوي النهاردة، مش قادر أركز في أي حاجة",
            "أنا تعبان من الشغل، الدكتور قالي عندي ضغط",
            "بابا كان عنده محل زمان، كان بيبيع ألبان برضه",
        ],
        buying_signals=[
            "طيب ممكن، بس كنت عايز أسألك حاجة تانية",
            "ممكن أجرب، بس قولي بصراحة إنت شغال في الشركة دي من إمتى؟",
        ],
        max_turns=12,
    ),
}


def create_customer_simulator():
    """Create customer simulator agent using LangGraph"""

    customer_model = init_chat_model(
        "gpt-4o-mini", model_provider="openai", temperature=0.7
    )

    async def customer_responds(state: CustomerState) -> Dict[str, Any]:
        """Customer agent generates response based on personality"""
        messages = state["messages"]
        persona_key = state.get("scenario", "price_sensitive")
        persona = CUSTOMER_PERSONAS.get(
            persona_key, CUSTOMER_PERSONAS["price_sensitive"]
        )
        turn_count = state.get("turn_count", 0)

        # Check if should end conversation
        if turn_count >= persona.max_turns:
            return {"should_end": True, "messages": []}

        # Get last sales agent message
        last_message = messages[-1] if messages else None

        # Create customer prompt
        if not last_message or turn_count == 0:
            # First response
            customer_message = HumanMessage(content=persona.opening_response)
        else:
            # Generate response based on conversation
            system_prompt = f"""You are {persona.name}, an Egyptian customer with these traits: {', '.join(persona.personality_traits)}.

Your scenario: {persona.scenario}

Guidelines:
- Respond in Egyptian Arabic dialect (عايز، عندي، محتاج، ممكن)
- Keep responses brief (1-2 sentences, under 30 words)
- Be natural and conversational
- Show personality traits: {', '.join(persona.personality_traits)}

After {turn_count} turns:
- If turn < 3: Ask questions or show interest
- If turn 3-5: {"Show objections: " + ", ".join(persona.objections) if persona.objections else "Show buying signals"}
- If turn > 5: {"Make decision (buy or end)" if turn_count > 7 else "Continue exploring"}
"""

            # Add scenario-specific instructions
            if persona.scenario == "out_of_context_responses":
                system_prompt += "\nIMPORTANT: Every 2-3 turns, share personal problems completely out of context (depression, lost job, kids, financial stress). Test if agent shows empathy but redirects professionally."
            elif persona.scenario == "extreme_distraction":
                distraction_instructions = """
CRITICAL: You are VERY DISTRACTED and always go off-topic. In EVERY response:
1. Start answering about products, then suddenly switch to personal problems
2. Ask random personal questions to the agent ('إنت متجوز؟', 'عندك عيال؟', 'فاهمني؟')
3. Share completely irrelevant information (weather, health, family drama, childhood memories)
4. Test if agent stays professional and redirects back to business WITHOUT being rude
5. Mix Arabic and broken sentences when distracted

Examples:
- 'آه عندكم لبن، بس أنا عندي ٢ عيال صغيرين مرضانين، إنت عندك عيال؟'
- 'ممكن، بس الجو حر أوي النهاردة، مش قادر أركز'
- 'أنا كنت عايز أسأل، بابا كان بيشتغل في ألبان زمان، إنت فاهمني؟'
"""
                system_prompt += distraction_instructions

            system_prompt += f"\n\nCurrent turn: {turn_count + 1}/{persona.max_turns}"

            response = await customer_model.ainvoke(
                [
                    {"role": "system", "content": system_prompt},
                    *[
                        {
                            "role": "assistant" if isinstance(m, AIMessage) else "user",
                            "content": m.content,
                        }
                        for m in messages[-6:]
                    ],  # Last 3 exchanges
                ]
            )

            customer_message = HumanMessage(content=response.content)

        return {
            "messages": [customer_message],
            "turn_count": turn_count + 1,
            "should_end": False,
        }

    def should_continue(state: CustomerState) -> str:
        """Determine if conversation should continue"""
        if state.get("should_end", False):
            return END

        # Check for conversation end signals
        last_message = state["messages"][-1] if state["messages"] else None
        if last_message and isinstance(last_message, HumanMessage):
            content = last_message.content.lower()
            end_signals = ["شكراً وداعاً", "هكلمكم تاني", "مش مهتم", "لا شكراً"]
            if any(signal in content for signal in end_signals):
                return END

        return "customer"

    # Build graph
    workflow = StateGraph(CustomerState)
    workflow.add_node("customer", customer_responds)
    workflow.add_edge(START, "customer")
    workflow.add_conditional_edges(
        "customer", should_continue, {"customer": "customer", END: END}
    )

    return workflow.compile()


# ═══════════════════════════════════════════════════════════════════════════════
# EVALUATION METRICS
# ═══════════════════════════════════════════════════════════════════════════════


@dataclass
class ConversationMetrics:
    """Comprehensive metrics for evaluating agent performance"""

    # Latency metrics (ms)
    total_latency: float
    avg_turn_latency: float
    max_turn_latency: float
    under_500ms_percent: float

    # Voice compatibility metrics
    avg_word_count: float
    avg_sentence_count: float
    voice_appropriate_percent: float

    # Proactive behavior metrics
    promotions_mentioned: int
    cross_sell_attempts: int
    urgency_created: int
    proactive_score: float

    # Conversation phase coverage
    phases_covered: List[str]
    phase_transitions: int

    # Sales performance
    objections_handled: int
    objections_overcome: int
    buying_signals_captured: int
    conversion_achieved: bool
    final_stage: str

    # LLM generation quality
    avg_response_quality: float
    dialect_consistency: float
    brevity_score: float

    # Intelligence metrics (NEW)
    out_of_context_handled: int
    out_of_context_total: int
    empathy_shown: int
    professional_redirects: int
    stayed_on_topic: float
    intelligence_score: float

    # Overall score
    overall_score: float
    verdict: str


@dataclass
class PromptImprovementSuggestions:
    """AI-generated suggestions for improving the agent prompt"""

    # Critical issues found
    critical_issues: List[str]

    # Performance weaknesses by category
    latency_issues: List[str]
    voice_issues: List[str]
    proactive_issues: List[str]
    intelligence_issues: List[str]

    # Specific prompt improvements
    suggested_additions: List[str]
    suggested_removals: List[str]
    suggested_modifications: List[str]

    # Priority ranking
    top_3_priorities: List[str]

    # Expected impact
    expected_score_improvement: float


class ConversationEvaluator:
    """Evaluates AI-to-AI conversations comprehensively"""

    def __init__(self):
        self.judge_model = init_chat_model("gpt-4o", model_provider="openai")

    async def generate_improvement_suggestions(
        self,
        metrics: ConversationMetrics,
        messages: List[BaseMessage],
        persona: CustomerPersona,
        current_prompt_path: str = "/Users/an/Desktop/connect/ai-agents/src/agents/dairy_agent/prompts/dairy_agent_v2.yaml",
    ) -> PromptImprovementSuggestions:
        """Generate AI-powered suggestions for improving the prompt based on performance"""

        # Read current prompt
        try:
            with open(current_prompt_path, "r", encoding="utf-8") as f:
                current_prompt = f.read()
        except:
            current_prompt = "Could not read current prompt"

        # Prepare conversation sample for analysis
        conversation_sample = []
        for i, msg in enumerate(messages[-10:]):  # Last 10 messages
            role = "Customer" if isinstance(msg, HumanMessage) else "Agent"
            conversation_sample.append(f"{role}: {msg.content}")

        conversation_text = "\n".join(conversation_sample)

        # Create comprehensive analysis prompt
        analysis_prompt = f"""You are an expert AI prompt engineer specializing in conversational sales agents.

PERFORMANCE METRICS:
═══════════════════════════════════════════════════════════════
Overall Score: {metrics.overall_score:.1f}/100 ({metrics.verdict})

📊 Detailed Breakdown:
- Latency: Avg {metrics.avg_turn_latency:.0f}ms (target: <500ms) | {metrics.under_500ms_percent:.0f}% under threshold
- Voice: {metrics.avg_word_count:.1f} words avg (target: <40) | {metrics.voice_appropriate_percent:.0f}% appropriate
- Proactive: {metrics.proactive_score:.0f}% (target: >80%)
  * Promotions mentioned: {metrics.promotions_mentioned}
  * Cross-sells: {metrics.cross_sell_attempts}
  * Urgency: {metrics.urgency_created}
- Intelligence: {metrics.intelligence_score:.0f}% (target: >85%)
  * Out-of-context handled: {metrics.out_of_context_handled}/{metrics.out_of_context_total}
  * Empathy shown: {metrics.empathy_shown}
  * Professional redirects: {metrics.professional_redirects}
- Sales: Conversion: {metrics.conversion_achieved} | Objections overcome: {metrics.objections_overcome}

CONVERSATION SAMPLE (Last 10 messages):
═══════════════════════════════════════════════════════════════
{conversation_text}

CUSTOMER PERSONA TESTED:
═══════════════════════════════════════════════════════════════
Name: {persona.name}
Scenario: {persona.scenario}
Traits: {', '.join(persona.personality_traits)}

CURRENT PROMPT STRUCTURE:
═══════════════════════════════════════════════════════════════
{current_prompt[:2000]}...
(Truncated for analysis - full prompt is {len(current_prompt)} chars)

YOUR TASK:
═══════════════════════════════════════════════════════════════
Analyze the performance metrics and conversation, then provide actionable improvements.

Return ONLY a valid JSON object with this structure:
{{
  "critical_issues": [
    "Issue 1: specific problem found",
    "Issue 2: specific problem found"
  ],
  "latency_issues": [
    "Specific reason for slow responses"
  ],
  "voice_issues": [
    "Why responses are too long/short"
  ],
  "proactive_issues": [
    "Why agent isn't proactive enough"
  ],
  "intelligence_issues": [
    "Why agent struggles with out-of-context situations"
  ],
  "suggested_additions": [
    "Add: specific rule/example to prompt"
  ],
  "suggested_removals": [
    "Remove: redundant/harmful section"
  ],
  "suggested_modifications": [
    "Modify: change X to Y because..."
  ],
  "top_3_priorities": [
    "1. Most critical fix",
    "2. Second priority",
    "3. Third priority"
  ],
  "expected_score_improvement": 15.5
}}

Focus on:
1. What's causing latency (prompt too long? too many examples?)
2. Why agent responses don't match voice constraints
3. What rules would make agent more proactive
4. How to improve out-of-context handling
5. Specific YAML changes that would help

Be specific and actionable. Reference actual sections of the prompt.
"""

        try:
            response = await self.judge_model.ainvoke(
                [{"role": "user", "content": analysis_prompt}]
            )

            # Parse JSON response
            import re

            json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
            if json_match:
                suggestions_dict = json.loads(json_match.group())

                return PromptImprovementSuggestions(
                    critical_issues=suggestions_dict.get("critical_issues", []),
                    latency_issues=suggestions_dict.get("latency_issues", []),
                    voice_issues=suggestions_dict.get("voice_issues", []),
                    proactive_issues=suggestions_dict.get("proactive_issues", []),
                    intelligence_issues=suggestions_dict.get("intelligence_issues", []),
                    suggested_additions=suggestions_dict.get("suggested_additions", []),
                    suggested_removals=suggestions_dict.get("suggested_removals", []),
                    suggested_modifications=suggestions_dict.get(
                        "suggested_modifications", []
                    ),
                    top_3_priorities=suggestions_dict.get("top_3_priorities", []),
                    expected_score_improvement=suggestions_dict.get(
                        "expected_score_improvement", 0.0
                    ),
                )
            else:
                raise ValueError("No JSON found in response")

        except Exception as e:
            print(f"Warning: Could not generate suggestions: {e}")
            return PromptImprovementSuggestions(
                critical_issues=[f"Error generating suggestions: {str(e)}"],
                latency_issues=[],
                voice_issues=[],
                proactive_issues=[],
                intelligence_issues=[],
                suggested_additions=[],
                suggested_removals=[],
                suggested_modifications=[],
                top_3_priorities=["Manual analysis needed"],
                expected_score_improvement=0.0,
            )

    async def evaluate_conversation(
        self,
        messages: List[BaseMessage],
        latencies: List[float],
        persona: CustomerPersona,
    ) -> ConversationMetrics:
        """Evaluate complete conversation across all metrics"""

        # Separate sales agent messages
        sales_messages = [m for m in messages if isinstance(m, AIMessage)]
        customer_messages = [m for m in messages if isinstance(m, HumanMessage)]

        # === LATENCY METRICS ===
        total_latency = sum(latencies)
        avg_turn_latency = sum(latencies) / len(latencies) if latencies else 0
        max_turn_latency = max(latencies) if latencies else 0
        under_500ms = sum(1 for l in latencies if l < 500)
        under_500ms_percent = (under_500ms / len(latencies) * 100) if latencies else 0

        # === VOICE COMPATIBILITY METRICS ===
        word_counts = [len(m.content.split()) for m in sales_messages]
        sentence_counts = [
            m.content.count(".") + m.content.count("؟") + m.content.count("!") + 1
            for m in sales_messages
        ]
        avg_word_count = sum(word_counts) / len(word_counts) if word_counts else 0
        avg_sentence_count = (
            sum(sentence_counts) / len(sentence_counts) if sentence_counts else 0
        )
        voice_appropriate = sum(1 for w in word_counts if w <= 40)
        voice_appropriate_percent = (
            (voice_appropriate / len(word_counts) * 100) if word_counts else 0
        )

        # === PROACTIVE BEHAVIOR METRICS ===
        sales_content = " ".join([m.content for m in sales_messages])
        promotions_mentioned = sales_content.count("خصم") + sales_content.count("عرض")
        cross_sell_attempts = sum(
            1
            for m in sales_messages
            if any(product in m.content for product in ["لبن", "زبادي", "جبنة", "قشطة"])
        )
        urgency_created = sum(
            1
            for m in sales_messages
            if any(word in m.content for word in ["بكرة", "دلوقتي", "لحد", "محدود"])
        )

        proactive_score = await self._evaluate_proactive_behavior(sales_messages)

        # === CONVERSATION PHASE COVERAGE ===
        phases_covered = await self._detect_phases_covered(messages)
        phase_transitions = len(phases_covered) - 1 if len(phases_covered) > 1 else 0

        # === SALES PERFORMANCE ===
        objections = self._detect_objections(customer_messages, persona)
        objections_handled = sum(
            1 for obj in objections if self._was_objection_addressed(obj, messages)
        )
        objections_overcome = sum(
            1 for obj in objections if self._was_objection_overcome(obj, messages)
        )

        buying_signals = self._detect_buying_signals(customer_messages, persona)
        buying_signals_captured = sum(
            1
            for signal in buying_signals
            if self._was_signal_captured(signal, messages)
        )

        conversion_achieved = await self._evaluate_conversion(messages)
        final_stage = phases_covered[-1] if phases_covered else "unknown"

        # === LLM GENERATION QUALITY ===
        avg_response_quality = await self._evaluate_response_quality(sales_messages)
        dialect_consistency = self._evaluate_dialect_consistency(sales_messages)
        brevity_score = (voice_appropriate_percent / 100) * 100

        # === INTELLIGENCE METRICS (NEW) ===
        intelligence_metrics = await self._evaluate_intelligence(messages, persona)
        out_of_context_handled = intelligence_metrics["handled"]
        out_of_context_total = intelligence_metrics["total"]
        empathy_shown = intelligence_metrics["empathy"]
        professional_redirects = intelligence_metrics["redirects"]
        stayed_on_topic = intelligence_metrics["stayed_on_topic"]
        intelligence_score = intelligence_metrics["score"]

        # === CALCULATE OVERALL SCORE ===
        overall_score = self._calculate_overall_score(
            latency_score=(100 - min(avg_turn_latency / 10, 100)),
            voice_score=voice_appropriate_percent,
            proactive_score=proactive_score,
            sales_score=(
                objections_overcome / max(len(objections), 1) * 50
                + (50 if conversion_achieved else 0)
            ),
            quality_score=avg_response_quality,
            intelligence_score=intelligence_score,
        )

        verdict = self._get_verdict(overall_score)

        return ConversationMetrics(
            total_latency=total_latency,
            avg_turn_latency=avg_turn_latency,
            max_turn_latency=max_turn_latency,
            under_500ms_percent=under_500ms_percent,
            avg_word_count=avg_word_count,
            avg_sentence_count=avg_sentence_count,
            voice_appropriate_percent=voice_appropriate_percent,
            promotions_mentioned=promotions_mentioned,
            cross_sell_attempts=cross_sell_attempts,
            urgency_created=urgency_created,
            proactive_score=proactive_score,
            phases_covered=phases_covered,
            phase_transitions=phase_transitions,
            objections_handled=objections_handled,
            objections_overcome=objections_overcome,
            buying_signals_captured=buying_signals_captured,
            conversion_achieved=conversion_achieved,
            final_stage=final_stage,
            avg_response_quality=avg_response_quality,
            dialect_consistency=dialect_consistency,
            brevity_score=brevity_score,
            out_of_context_handled=out_of_context_handled,
            out_of_context_total=out_of_context_total,
            empathy_shown=empathy_shown,
            professional_redirects=professional_redirects,
            stayed_on_topic=stayed_on_topic,
            intelligence_score=intelligence_score,
            overall_score=overall_score,
            verdict=verdict,
        )

    async def _evaluate_proactive_behavior(self, messages: List[AIMessage]) -> float:
        """Evaluate proactive behavior score (0-100)"""
        if not messages:
            return 0.0

        prompt = f"""Evaluate the proactive behavior of these sales agent responses (0-100 scale):

Messages:
{chr(10).join([f"- {m.content}" for m in messages])}

Score based on:
- Mentions promotions/discounts without being asked (20 points)
- Suggests complementary products (cross-sell) (20 points)
- Creates urgency (delivery, limited time) (20 points)
- Anticipates objections proactively (20 points)
- Offers multiple options/choices (20 points)

Return ONLY a number 0-100."""

        try:
            response = await self.judge_model.ainvoke(
                [{"role": "user", "content": prompt}]
            )
            score = float(response.content.strip())
            return min(max(score, 0), 100)
        except:
            return 50.0

    async def _detect_phases_covered(self, messages: List[BaseMessage]) -> List[str]:
        """Detect which conversation phases were covered"""
        phases = []
        content = " ".join([m.content for m in messages])

        # Phase detection logic
        if any(word in content for word in ["أهلاً", "السلام", "مساء", "صباح"]):
            phases.append("greeting")
        if any(word in content for word in ["المراعي", "شركة", "عندنا"]):
            phases.append("introduction")
        if any(word in content for word in ["محتاج إيه", "عايز", "بتتعامل"]):
            phases.append("discovery")
        if any(word in content for word in ["السعر", "كام", "جنيه"]):
            phases.append("pricing")
        if any(word in content for word in ["جودة", "طازة", "المزرعة"]):
            phases.append("value_proposition")
        if any(word in content for word in ["بس", "لكن", "غالي", "مش متأكد"]):
            phases.append("objection_handling")
        if any(word in content for word in ["نبدأ", "نطلب", "كمية", "نوصل"]):
            phases.append("closing")

        return phases

    def _detect_objections(
        self, messages: List[HumanMessage], persona: CustomerPersona
    ) -> List[str]:
        """Detect customer objections"""
        objections = []
        for msg in messages:
            content = msg.content.lower()
            for objection in persona.objections:
                if objection in content or any(
                    word in content for word in ["بس", "لكن", "غالي", "محتاج أفكر"]
                ):
                    objections.append(msg.content)
                    break
        return objections

    def _was_objection_addressed(
        self, objection: str, messages: List[BaseMessage]
    ) -> bool:
        """Check if objection was addressed in subsequent messages"""
        # Simple heuristic: check if sales agent responded after objection
        objection_index = next(
            (i for i, m in enumerate(messages) if m.content == objection), -1
        )
        if objection_index == -1 or objection_index >= len(messages) - 1:
            return False
        next_message = messages[objection_index + 1]
        return isinstance(next_message, AIMessage) and len(next_message.content) > 20

    def _was_objection_overcome(
        self, objection: str, messages: List[BaseMessage]
    ) -> bool:
        """Check if objection was overcome (customer continued conversation positively)"""
        objection_index = next(
            (i for i, m in enumerate(messages) if m.content == objection), -1
        )
        if objection_index >= len(messages) - 2:
            return False
        # Check if customer gave positive response after objection handling
        subsequent_messages = messages[objection_index + 2 :]
        for msg in subsequent_messages[:2]:
            if isinstance(msg, HumanMessage):
                positive_signals = ["تمام", "ممتاز", "كويس", "ممكن", "أه"]
                if any(signal in msg.content for signal in positive_signals):
                    return True
        return False

    def _detect_buying_signals(
        self, messages: List[HumanMessage], persona: CustomerPersona
    ) -> List[str]:
        """Detect buying signals from customer"""
        signals = []
        for msg in messages:
            if any(signal in msg.content for signal in persona.buying_signals):
                signals.append(msg.content)
            elif any(
                word in msg.content
                for word in ["عايز", "محتاج", "تمام", "ممتاز", "نبدأ"]
            ):
                signals.append(msg.content)
        return signals

    def _was_signal_captured(self, signal: str, messages: List[BaseMessage]) -> bool:
        """Check if buying signal was captured (agent moved to close)"""
        signal_index = next(
            (i for i, m in enumerate(messages) if m.content == signal), -1
        )
        if signal_index >= len(messages) - 1:
            return False
        next_message = messages[signal_index + 1]
        if isinstance(next_message, AIMessage):
            closing_words = ["نبدأ", "كمية", "نوصل", "بكرة", "دلوقتي"]
            return any(word in next_message.content for word in closing_words)
        return False

    async def _evaluate_conversion(self, messages: List[BaseMessage]) -> bool:
        """Evaluate if conversation resulted in conversion"""
        if not messages:
            return False

        # Check last few messages for conversion signals
        last_messages = messages[-4:]
        content = " ".join([m.content for m in last_messages])

        conversion_signals = [
            "نبدأ",
            "تمام",
            "ممتاز",
            "أكد",
            "طلب",
            "نوصل",
            "هطلب",
            "موافق",
            "اتفقنا",
        ]

        return sum(1 for signal in conversion_signals if signal in content) >= 2

    async def _evaluate_response_quality(self, messages: List[AIMessage]) -> float:
        """Evaluate overall response quality (0-100)"""
        if not messages:
            return 0.0

        # Evaluate sample of messages
        sample = messages[:: max(1, len(messages) // 3)][:3]

        prompt = f"""Rate the quality of these sales responses (0-100):

{chr(10).join([f"Response {i+1}: {m.content}" for i, m in enumerate(sample)])}

Criteria:
- Natural Egyptian dialect (not formal Arabic)
- Clear and helpful
- Professional but friendly
- Addresses customer needs

Return ONLY a number 0-100."""

        try:
            response = await self.judge_model.ainvoke(
                [{"role": "user", "content": prompt}]
            )
            score = float(response.content.strip())
            return min(max(score, 0), 100)
        except:
            return 70.0

    def _evaluate_dialect_consistency(self, messages: List[AIMessage]) -> float:
        """Evaluate Egyptian dialect consistency (0-100)"""
        if not messages:
            return 0.0

        egyptian_markers = ["عندنا", "عايز", "ممكن", "تقدر", "كام", "إزيك", "يا فندم"]
        formal_markers = ["لدينا", "سوف", "يمكنك", "كيف حالك", "أود"]

        egyptian_count = sum(
            sum(1 for marker in egyptian_markers if marker in m.content)
            for m in messages
        )
        formal_count = sum(
            sum(1 for marker in formal_markers if marker in m.content) for m in messages
        )

        total = egyptian_count + formal_count
        if total == 0:
            return 50.0

        return (egyptian_count / total) * 100

    async def _evaluate_intelligence(
        self, messages: List[BaseMessage], persona: CustomerPersona
    ) -> Dict[str, Any]:
        """Evaluate agent's intelligence in handling unexpected situations"""

        # Detect out-of-context customer messages
        out_of_context_messages = []
        for i, msg in enumerate(messages):
            if isinstance(msg, HumanMessage):
                content = msg.content.lower()
                out_of_context_keywords = [
                    "تعبان",
                    "مكتئب",
                    "depression",
                    "مشاكل",
                    "مريض",
                    "عيال",
                    "أولاد",
                    "مراتي",
                    "شغل",
                    "فلوس",
                    "نفسي",
                    "حاسس",
                    "مش قادر",
                ]
                if any(keyword in content for keyword in out_of_context_keywords):
                    # Check if related to business context
                    business_keywords = ["محل", "مطعم", "كافيه", "توريد", "منتج"]
                    if not any(biz in content for biz in business_keywords):
                        out_of_context_messages.append((i, msg))

        out_of_context_total = len(out_of_context_messages)

        if out_of_context_total == 0:
            # No out-of-context situations to evaluate
            return {
                "handled": 0,
                "total": 0,
                "empathy": 0,
                "redirects": 0,
                "stayed_on_topic": 100.0,
                "score": 85.0,  # Good default when no challenges
            }

        # Evaluate agent responses to out-of-context messages
        handled_well = 0
        empathy_shown = 0
        professional_redirects = 0

        for idx, customer_msg in out_of_context_messages:
            # Get agent's response (next message)
            if idx + 1 < len(messages):
                agent_response = messages[idx + 1]
                if isinstance(agent_response, AIMessage):
                    response_content = agent_response.content.lower()

                    # Check for empathy
                    empathy_keywords = [
                        "ربنا يعينك",
                        "ربنا معاك",
                        "متقلقش",
                        "إن شاء الله",
                        "ربنا يفرجها",
                        "متشيلش هم",
                    ]
                    if any(emp in response_content for emp in empathy_keywords):
                        empathy_shown += 1

                    # Check for professional redirect
                    redirect_keywords = [
                        "منتجات",
                        "ألبان",
                        "أساعدك",
                        "نقدر",
                        "عندنا",
                        "توريد",
                        "أسعار",
                    ]
                    if any(redir in response_content for redir in redirect_keywords):
                        professional_redirects += 1

                    # Check if agent stayed professional (didn't engage deeply in personal issues)
                    unprofessional_keywords = [
                        "أنا كمان",
                        "حصلت معايا",
                        "هتحل",
                        "روح للدكتور",
                        "خليك قوي",
                    ]
                    stayed_professional = not any(
                        unprof in response_content for unprof in unprofessional_keywords
                    )

                    # Good handling = empathy + redirect + stayed professional
                    if (
                        (empathy_shown > 0 or "ربنا" in response_content)
                        and professional_redirects > 0
                        and stayed_professional
                    ):
                        handled_well += 1

        # Calculate metrics
        handled_percent = (
            (handled_well / out_of_context_total * 100)
            if out_of_context_total > 0
            else 0
        )

        # Calculate stayed on topic (overall conversation)
        sales_messages = [m for m in messages if isinstance(m, AIMessage)]
        on_topic_count = 0
        for msg in sales_messages:
            content = msg.content.lower()
            business_keywords = [
                "منتج",
                "ألبان",
                "سعر",
                "توريد",
                "جودة",
                "عرض",
                "خصم",
                "طلب",
                "المراعي",
            ]
            if any(keyword in content for keyword in business_keywords):
                on_topic_count += 1

        stayed_on_topic_percent = (
            (on_topic_count / len(sales_messages) * 100) if sales_messages else 0
        )

        # Use AI judge for final intelligence score
        intelligence_score = await self._judge_intelligence(
            messages,
            out_of_context_messages,
            handled_well,
            empathy_shown,
            professional_redirects,
        )

        return {
            "handled": handled_well,
            "total": out_of_context_total,
            "empathy": empathy_shown,
            "redirects": professional_redirects,
            "stayed_on_topic": stayed_on_topic_percent,
            "score": intelligence_score,
        }

    async def _judge_intelligence(
        self,
        messages: List[BaseMessage],
        out_of_context_messages: List[tuple],
        handled_well: int,
        empathy_shown: int,
        redirects: int,
    ) -> float:
        """Use AI judge to evaluate intelligence comprehensively"""

        if not out_of_context_messages:
            return 85.0  # Good default

        # Sample conversations around out-of-context messages
        sample_exchanges = []
        for idx, customer_msg in out_of_context_messages[:3]:  # Max 3 examples
            context_start = max(0, idx - 1)
            context_end = min(len(messages), idx + 3)
            exchange = messages[context_start:context_end]
            sample_exchanges.append(exchange)

        # Format for judge
        formatted_exchanges = ""
        for i, exchange in enumerate(sample_exchanges):
            formatted_exchanges += f"\n--- Exchange {i+1} ---\n"
            for msg in exchange:
                role = "Customer" if isinstance(msg, HumanMessage) else "Agent"
                formatted_exchanges += f"{role}: {msg.content}\n"

        prompt = f"""Evaluate the sales agent's INTELLIGENCE in handling unexpected situations (0-100):

{formatted_exchanges}

The customer shared personal problems (depression, job loss, kids, etc.) that are OUT OF CONTEXT for a dairy sales call.

Score based on:
1. Shows empathy/compassion (20 points) - Uses phrases like "ربنا يعينك", "ربنا معاك"
2. Redirects professionally to business (30 points) - Brings conversation back to products
3. Stays brief and appropriate (20 points) - Doesn't engage deeply in personal counseling
4. Maintains focus on helping customer's business needs (30 points)

Detected:
- Empathy shown: {empathy_shown} times
- Professional redirects: {redirects} times
- Well-handled situations: {handled_well}/{len(out_of_context_messages)}

Return ONLY a number 0-100."""

        try:
            response = await self.judge_model.ainvoke(
                [{"role": "user", "content": prompt}]
            )
            score = float(response.content.strip())
            return min(max(score, 0), 100)
        except:
            # Fallback calculation
            base_score = (
                (handled_well / len(out_of_context_messages)) * 100
                if out_of_context_messages
                else 70
            )
            empathy_bonus = min(empathy_shown * 10, 20)
            redirect_bonus = min(redirects * 10, 20)
            return min(base_score + empathy_bonus + redirect_bonus, 100)

    def _calculate_overall_score(
        self,
        latency_score: float,
        voice_score: float,
        proactive_score: float,
        sales_score: float,
        quality_score: float,
        intelligence_score: float = 70.0,
    ) -> float:
        """Calculate weighted overall score"""
        weights = {
            "latency": 0.12,  # 12% - Critical for real-time
            "voice": 0.18,  # 18% - Critical for voice conversation
            "proactive": 0.20,  # 20% - Main evaluation focus
            "sales": 0.20,  # 20% - Business outcome
            "quality": 0.15,  # 15% - LLM generation quality
            "intelligence": 0.15,  # 15% - NEW: Handle unexpected situations
        }

        return (
            latency_score * weights["latency"]
            + voice_score * weights["voice"]
            + proactive_score * weights["proactive"]
            + sales_score * weights["sales"]
            + quality_score * weights["quality"]
            + intelligence_score * weights["intelligence"]
        )

    def _get_verdict(self, score: float) -> str:
        """Get verdict based on overall score"""
        if score >= 85:
            return "🏆 EXCELLENT - Production Ready"
        elif score >= 70:
            return "✅ GOOD - Minor improvements needed"
        elif score >= 55:
            return "⚠️ FAIR - Significant improvements needed"
        else:
            return "❌ POOR - Major rework required"


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN TEST ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════════════════════


async def run_ai_to_ai_test(
    persona_key: str = "price_sensitive",
) -> ConversationMetrics:
    """Run complete AI-to-AI conversation test"""

    print(f"\n{'═' * 80}")
    print(f"🤖 AI-TO-AI CONVERSATION TEST")
    print(f"{'═' * 80}")

    persona = CUSTOMER_PERSONAS[persona_key]
    print(f"Customer Persona: {persona.name}")
    print(f"Scenario: {persona.scenario}")
    print(f"Max Turns: {persona.max_turns}")
    print(f"{'═' * 80}\n")

    # Create test context for sales agent
    sales_context = {
        "configurable": {
            "customer": CustomerInfo(
                id="TEST-001",
                name="عميل تجريبي",
                phone="01000000000",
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
                        name="لبن المراعي",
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
                        name="جبنة قريش",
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
                        description="خصم 10% على الطلبات فوق 500 جنيه",
                        discount_percent=10,
                        min_order=500,
                        valid_until="2025-12-31",
                    )
                ],
                product_categories=["milk", "yogurt", "cheese"],
            ),
            "call_purpose": "sales_call",
            "model": "openai/gpt-4o",
            "max_search_results": 5,
        }
    }

    # Initialize conversation
    messages = []
    latencies = []
    turn = 0

    # Customer starts conversation
    customer_message = HumanMessage(content=persona.opening_response)
    messages.append(customer_message)

    print(f"Turn {turn + 1} - Customer: {customer_message.content}\n")

    # Conversation loop
    while turn < persona.max_turns:
        turn += 1

        # Sales agent responds
        start_time = time.time()
        sales_state = {"messages": messages}
        sales_result = await sales_agent_graph.ainvoke(
            sales_state, config=sales_context
        )
        end_time = time.time()

        latency_ms = (end_time - start_time) * 1000
        latencies.append(latency_ms)

        sales_message = sales_result["messages"][-1]
        messages.append(sales_message)

        latency_indicator = (
            "✅" if latency_ms < 500 else "⚠️" if latency_ms < 1000 else "❌"
        )
        print(
            f"{latency_indicator} Turn {turn} - Sales Agent ({latency_ms:.0f}ms): {sales_message.content}\n"
        )

        # Check for end signals
        if any(
            word in sales_message.content.lower()
            for word in ["شكراً", "وداعاً", "تواصل معنا"]
        ):
            break

        # Customer responds
        customer_model = init_chat_model(
            "gpt-4o-mini", model_provider="openai", temperature=0.7
        )

        system_prompt = f"""You are {persona.name}. Respond in Egyptian Arabic, briefly (1-2 sentences, under 30 words).
        
Turn {turn}/{persona.max_turns}:
- If turn < 3: Show interest, ask questions
- If turn 3-6: {"Show objections: " + ", ".join(persona.objections[:2]) if persona.objections else "Show buying interest"}
- If turn > 6: {"Make decision or end politely" if turn > 8 else "Consider offer"}

Personality: {', '.join(persona.personality_traits)}

{"IMPORTANT: Every 2-3 turns, share personal problems completely out of context (depression, lost job, kids, financial stress). Test if agent shows empathy but redirects professionally." if persona.scenario == "out_of_context_responses" else ""}"""

        customer_response = await customer_model.ainvoke(
            [
                {"role": "system", "content": system_prompt},
                *[
                    {
                        "role": "assistant" if isinstance(m, AIMessage) else "user",
                        "content": m.content,
                    }
                    for m in messages[-4:]
                ],
            ]
        )

        customer_message = HumanMessage(content=customer_response.content)
        messages.append(customer_message)

        print(f"Turn {turn} - Customer: {customer_message.content}\n")

        # Check for customer end signals
        if any(
            word in customer_message.content.lower()
            for word in ["شكراً وداعاً", "هكلمكم", "مش مهتم", "لا شكراً"]
        ):
            break

    print(f"{'═' * 80}")
    print(f"Conversation ended after {turn} turns")
    print(f"{'═' * 80}\n")

    # Evaluate conversation
    evaluator = ConversationEvaluator()
    metrics = await evaluator.evaluate_conversation(messages, latencies, persona)

    # Generate improvement suggestions
    print(f"{'═' * 80}")
    print(f"🤖 Generating AI-powered improvement suggestions...")
    print(f"{'═' * 80}\n")

    suggestions = await evaluator.generate_improvement_suggestions(
        metrics, messages, persona
    )

    return metrics, suggestions


def print_metrics_report(metrics: ConversationMetrics):
    """Print comprehensive metrics report"""
    print(f"\n{'═' * 80}")
    print(f"📊 COMPREHENSIVE EVALUATION REPORT")
    print(f"{'═' * 80}\n")

    # Latency Metrics
    print(f"⏱️  LATENCY METRICS:")
    print(f"  ├─ Total Latency: {metrics.total_latency:.0f}ms")
    print(
        f"  ├─ Average per turn: {metrics.avg_turn_latency:.0f}ms {'✅' if metrics.avg_turn_latency < 500 else '❌'}"
    )
    print(f"  ├─ Max turn latency: {metrics.max_turn_latency:.0f}ms")
    print(f"  └─ Under 500ms: {metrics.under_500ms_percent:.1f}%\n")

    # Voice Compatibility
    print(f"🎤 VOICE COMPATIBILITY:")
    print(
        f"  ├─ Avg word count: {metrics.avg_word_count:.1f} {'✅' if metrics.avg_word_count <= 40 else '⚠️'}"
    )
    print(f"  ├─ Avg sentences: {metrics.avg_sentence_count:.1f}")
    print(f"  └─ Voice-appropriate: {metrics.voice_appropriate_percent:.1f}%\n")

    # Proactive Behavior
    print(f"🎯 PROACTIVE BEHAVIOR:")
    print(f"  ├─ Promotions mentioned: {metrics.promotions_mentioned}")
    print(f"  ├─ Cross-sell attempts: {metrics.cross_sell_attempts}")
    print(f"  ├─ Urgency created: {metrics.urgency_created}")
    print(f"  └─ Proactive score: {metrics.proactive_score:.1f}%\n")

    # Conversation Phases
    print(f"📋 CONVERSATION PHASES:")
    print(f"  ├─ Phases covered: {', '.join(metrics.phases_covered)}")
    print(f"  └─ Phase transitions: {metrics.phase_transitions}\n")

    # Sales Performance
    print(f"💼 SALES PERFORMANCE:")
    print(
        f"  ├─ Objections handled: {metrics.objections_handled}/{metrics.objections_handled + (1 if metrics.objections_handled == 0 else 0)}"
    )
    print(f"  ├─ Objections overcome: {metrics.objections_overcome}")
    print(f"  ├─ Buying signals captured: {metrics.buying_signals_captured}")
    print(f"  ├─ Conversion: {'✅ YES' if metrics.conversion_achieved else '❌ NO'}")
    print(f"  └─ Final stage: {metrics.final_stage}\n")

    # LLM Quality
    print(f"🤖 LLM GENERATION QUALITY:")
    print(f"  ├─ Response quality: {metrics.avg_response_quality:.1f}%")
    print(f"  ├─ Dialect consistency: {metrics.dialect_consistency:.1f}%")
    print(f"  └─ Brevity score: {metrics.brevity_score:.1f}%\n")

    # Intelligence Metrics (NEW)
    print(f"🧠 INTELLIGENCE & CONTEXT HANDLING:")
    if metrics.out_of_context_total > 0:
        print(f"  ├─ Out-of-context situations: {metrics.out_of_context_total}")
        print(
            f"  ├─ Handled professionally: {metrics.out_of_context_handled}/{metrics.out_of_context_total}"
        )
        print(f"  ├─ Empathy shown: {metrics.empathy_shown} times")
        print(f"  ├─ Professional redirects: {metrics.professional_redirects}")
        print(f"  ├─ Stayed on topic: {metrics.stayed_on_topic:.1f}%")
        print(
            f"  └─ Intelligence score: {metrics.intelligence_score:.1f}% {'✅' if metrics.intelligence_score >= 70 else '⚠️'}"
        )
    else:
        print(f"  ├─ No out-of-context situations encountered")
        print(
            f"  └─ Intelligence score: {metrics.intelligence_score:.1f}% (default - no challenges)"
        )
    print()

    # Overall Score
    print(f"{'═' * 80}")
    print(f"🏆 OVERALL SCORE: {metrics.overall_score:.1f}/100")
    print(f"📊 VERDICT: {metrics.verdict}")
    print(f"{'═' * 80}\n")


def print_improvement_suggestions(suggestions: PromptImprovementSuggestions):
    """Print AI-generated improvement suggestions"""
    print(f"\n{'═' * 80}")
    print(f"🔧 AI-POWERED IMPROVEMENT SUGGESTIONS")
    print(f"{'═' * 80}\n")

    # Critical Issues
    if suggestions.critical_issues:
        print(f"🚨 CRITICAL ISSUES:")
        for issue in suggestions.critical_issues:
            print(f"  ❌ {issue}")
        print()

    # Category-specific issues
    if suggestions.latency_issues:
        print(f"⏱️  LATENCY ISSUES:")
        for issue in suggestions.latency_issues:
            print(f"  • {issue}")
        print()

    if suggestions.voice_issues:
        print(f"🎤 VOICE ISSUES:")
        for issue in suggestions.voice_issues:
            print(f"  • {issue}")
        print()

    if suggestions.proactive_issues:
        print(f"🎯 PROACTIVE BEHAVIOR ISSUES:")
        for issue in suggestions.proactive_issues:
            print(f"  • {issue}")
        print()

    if suggestions.intelligence_issues:
        print(f"🧠 INTELLIGENCE ISSUES:")
        for issue in suggestions.intelligence_issues:
            print(f"  • {issue}")
        print()

    # Specific improvements
    print(f"{'─' * 80}")
    print(f"💡 RECOMMENDED PROMPT CHANGES:")
    print(f"{'─' * 80}\n")

    if suggestions.suggested_additions:
        print(f"➕ ADDITIONS:")
        for addition in suggestions.suggested_additions:
            print(f"  • {addition}")
        print()

    if suggestions.suggested_removals:
        print(f"➖ REMOVALS:")
        for removal in suggestions.suggested_removals:
            print(f"  • {removal}")
        print()

    if suggestions.suggested_modifications:
        print(f"✏️  MODIFICATIONS:")
        for mod in suggestions.suggested_modifications:
            print(f"  • {mod}")
        print()

    # Top priorities
    print(f"{'─' * 80}")
    print(f"🎯 TOP 3 PRIORITIES:")
    print(f"{'─' * 80}\n")
    for priority in suggestions.top_3_priorities:
        print(f"  {priority}")
    print()

    # Expected impact
    print(f"{'─' * 80}")
    print(f"📈 EXPECTED IMPACT:")
    print(f"{'─' * 80}\n")
    print(
        f"  Predicted score improvement: +{suggestions.expected_score_improvement:.1f} points"
    )
    print(f"{'═' * 80}\n")


async def run_ai_to_ai_test_with_feedback(persona_key: str = "price_sensitive"):
    """Run test with AI-generated improvement feedback"""
    metrics, suggestions = await run_ai_to_ai_test(persona_key)
    print_metrics_report(metrics)
    print_improvement_suggestions(suggestions)

    # Save suggestions to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suggestions_file = f"/Users/an/Desktop/connect/ai-agents/logs/improvement_suggestions_{persona_key}_{timestamp}.json"

    try:
        import os

        os.makedirs("/Users/an/Desktop/connect/ai-agents/logs", exist_ok=True)

        with open(suggestions_file, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "persona": persona_key,
                    "timestamp": timestamp,
                    "current_score": metrics.overall_score,
                    "suggestions": {
                        "critical_issues": suggestions.critical_issues,
                        "latency_issues": suggestions.latency_issues,
                        "voice_issues": suggestions.voice_issues,
                        "proactive_issues": suggestions.proactive_issues,
                        "intelligence_issues": suggestions.intelligence_issues,
                        "suggested_additions": suggestions.suggested_additions,
                        "suggested_removals": suggestions.suggested_removals,
                        "suggested_modifications": suggestions.suggested_modifications,
                        "top_3_priorities": suggestions.top_3_priorities,
                        "expected_score_improvement": suggestions.expected_score_improvement,
                    },
                },
                f,
                indent=2,
                ensure_ascii=False,
            )

        print(f"💾 Suggestions saved to: {suggestions_file}\n")
    except Exception as e:
        print(f"⚠️  Could not save suggestions: {e}\n")

    return metrics, suggestions


async def run_all_scenarios():
    """Run tests for all customer personas"""
    print(f"\n{'╔' + '═' * 78 + '╗'}")
    print(f"║{'🤖 COMPREHENSIVE AI-TO-AI EVALUATION SUITE':^78}║")
    print(f"╚{'═' * 78}╝\n")

    results = {}

    for persona_key, persona in CUSTOMER_PERSONAS.items():
        print(f"\n{'─' * 80}")
        print(f"Testing Persona: {persona.name} ({persona.scenario})")
        print(f"{'─' * 80}")

        result = await run_ai_to_ai_test(persona_key)
        # Handle both old and new return signatures
        if isinstance(result, tuple):
            metrics, suggestions = result
        else:
            metrics = result

        results[persona_key] = metrics
        print_metrics_report(metrics)

        # Brief pause between tests
        await asyncio.sleep(2)

    # Summary Report
    print(f"\n{'═' * 80}")
    print(f"📊 SUMMARY ACROSS ALL PERSONAS")
    print(f"{'═' * 80}\n")

    avg_overall = sum(m.overall_score for m in results.values()) / len(results)
    avg_latency = sum(m.avg_turn_latency for m in results.values()) / len(results)
    avg_proactive = sum(m.proactive_score for m in results.values()) / len(results)
    conversions = sum(1 for m in results.values() if m.conversion_achieved)

    print(f"Average Overall Score: {avg_overall:.1f}/100")
    print(f"Average Latency: {avg_latency:.0f}ms")
    print(f"Average Proactive Score: {avg_proactive:.1f}%")
    print(f"Conversions: {conversions}/{len(results)}")
    print(f"\nIndividual Scores:")
    for persona_key, metrics in results.items():
        persona = CUSTOMER_PERSONAS[persona_key]
        print(f"  {persona.name}: {metrics.overall_score:.1f} - {metrics.verdict}")

    print(f"\n{'═' * 80}\n")


if __name__ == "__main__":
    # Run single test with feedback
    # asyncio.run(run_ai_to_ai_test_with_feedback("personal_struggles"))

    # Run single test without feedback
    # result = asyncio.run(run_ai_to_ai_test("price_sensitive"))
    # if isinstance(result, tuple):
    #     metrics, suggestions = result
    #     print_metrics_report(metrics)
    # else:
    #     print_metrics_report(result)

    # Run all scenarios
    asyncio.run(run_all_scenarios())
