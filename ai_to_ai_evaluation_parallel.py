"""
🤖 AI-to-AI Conversation Testing Framework - PARALLEL GRAPH EDITION

Enhanced evaluation with:
- Parallel graph performance testing
- Claude Sonnet 3.5 as independent evaluator (not GPT-4o)
- Egyptian dialect quality assessment
- TTS-suitable generation (proper comma usage, natural flow)
- Proactivity pushing and conversation continuation
- Sales performance metrics
- Feedback integration into Jinja2 template via YAML
"""

import asyncio
import time
import json
import yaml
import os
from typing import Annotated, List, Dict, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain.chat_models import init_chat_model
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

# Import both graphs for comparison
from src.agents.dairy_agent.graph import graph as sequential_graph
from src.agents.dairy_agent.graph_parallel import parallel_graph
from src.agents.dairy_agent.context import Context

load_dotenv()


# ═══════════════════════════════════════════════════════════════════════════════
# EVALUATION MODELS - Using Claude Sonnet 3.5 to avoid bias
# ═══════════════════════════════════════════════════════════════════════════════

# Critical: Use different model for evaluation to avoid bias
EVALUATOR_MODEL = (
    "anthropic/claude-sonnet-3-5-20241022"  # Different from sales agent's GPT-4o
)
CUSTOMER_MODEL = "openai/gpt-4o-mini"  # Lightweight for customer simulation


# ═══════════════════════════════════════════════════════════════════════════════
# CUSTOMER PERSONAS
# ═══════════════════════════════════════════════════════════════════════════════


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
    push_proactivity: bool = True  # Push agent to be proactive


CUSTOMER_PERSONAS = {
    "price_sensitive": CustomerPersona(
        name="أحمد - صاحب محل صغير",
        scenario="price_concerned",
        opening_response="أهلاً",
        personality_traits=["cautious", "budget_conscious", "quiet"],
        objections=["الأسعار غالية", "محتاج أفكر"],
        buying_signals=["لو السعر مناسب", "عندكم عروض؟"],
        max_turns=12,
        push_proactivity=True,
    ),
    "ready_buyer": CustomerPersona(
        name="خالد - محتاج توريد سريع",
        scenario="urgent_need",
        opening_response="السلام عليكم",
        personality_traits=["decisive", "time_sensitive", "brief"],
        objections=[],
        buying_signals=["عايز أطلب", "ممتاز"],
        max_turns=8,
        push_proactivity=True,
    ),
    "hesitant": CustomerPersona(
        name="سامي - متردد ومحتاج إقناع",
        scenario="needs_convincing",
        opening_response="أهلاً إيه الأخبار",
        personality_traits=["indecisive", "asks_questions", "quiet"],
        objections=["مش متأكد", "محتاج أشوف"],
        buying_signals=["ممكن"],
        max_turns=15,
        push_proactivity=True,
    ),
}


# ═══════════════════════════════════════════════════════════════════════════════
# ENHANCED METRICS
# ═══════════════════════════════════════════════════════════════════════════════


@dataclass
class TTSQualityMetrics:
    """Metrics for TTS suitability"""

    avg_comma_per_message: float
    comma_spacing_score: float  # 0-100, how natural comma placement is
    sentence_length_score: float  # Not too short, not too long
    fragmented_responses_count: int  # Count of overly fragmented responses
    natural_flow_score: float  # Overall naturalness for TTS


@dataclass
class SaudiDialectMetrics:
    """Saudi (KSA) dialect quality metrics"""

    dialect_consistency_score: int
    saudi_markers_count: int


@dataclass
class ProactivityMetrics:
    """Proactivity and conversation continuation metrics"""

    proactive_suggestions_count: int
    conversation_continuation_score: float  # 0-100
    initiative_taken_count: int
    upsell_attempts: int
    discount_mentions: int
    urgency_creation_count: int
    pushed_conversation_forward: bool


@dataclass
class SalesPerformanceMetrics:
    """Sales-specific performance"""

    conversion_achieved: bool
    objections_handled: int
    objections_overcome: int
    buying_signals_captured: int
    value_proposition_count: int
    closing_attempts: int
    final_stage: str


@dataclass
class ParallelPerformanceMetrics:
    """Parallel execution performance"""

    parallel_speedup: float  # Sequential time / Parallel time
    parallel_avg_latency: float
    sequential_avg_latency: float
    parallel_total_time: float
    sequential_total_time: float
    parallelization_benefit: str


@dataclass
class ConversationMetrics:
    """Comprehensive evaluation metrics"""

    # Latency
    total_latency: float
    avg_turn_latency: float
    max_turn_latency: float
    under_500ms_percent: float

    # TTS Quality
    tts_quality: TTSQualityMetrics

    # Saudi Dialect
    dialect_quality: SaudiDialectMetrics

    # Proactivity
    proactivity: ProactivityMetrics

    # Sales Performance
    sales: SalesPerformanceMetrics

    # Parallel Performance (optional)
    parallel_perf: ParallelPerformanceMetrics | None = None

    # Overall
    overall_score: float
    verdict: str
    feedback_summary: str


@dataclass
class PromptFeedback:
    """Feedback to integrate into temp.j2 template"""

    timestamp: str
    persona_tested: str
    current_score: float

    # Critical issues found
    critical_issues: List[str]

    # Specific improvements needed
    tts_improvements: List[str]
    dialect_improvements: List[str]
    proactivity_improvements: List[str]
    sales_improvements: List[str]

    # Recommended additions to temp.j2
    recommended_rules: List[str]
    recommended_examples: List[str]

    # Expected impact
    expected_score_improvement: float


# ═══════════════════════════════════════════════════════════════════════════════
# CONVERSATION EVALUATOR - Using Claude Sonnet 3.5
# ═══════════════════════════════════════════════════════════════════════════════


class ConversationEvaluator:
    """Comprehensive evaluator using Claude Sonnet 3.5 (independent from sales agent)"""

    def __init__(self):
        # Use Claude instead of GPT-4o to avoid bias
        self.evaluator = init_chat_model(
            "claude-sonnet-3-5-20241022", model_provider="anthropic", temperature=0.2
        )

    async def evaluate_conversation(
        self,
        messages: List[BaseMessage],
        latencies: List[float],
        persona: CustomerPersona,
        graph_type: str = "sequential",
    ) -> ConversationMetrics:
        """Comprehensive evaluation"""

        sales_messages = [m for m in messages if isinstance(m, AIMessage)]
        customer_messages = [m for m in messages if isinstance(m, HumanMessage)]

        # Evaluate all metrics in parallel
        tts_quality, dialect_quality, proactivity, sales_perf = await asyncio.gather(
            self._evaluate_tts_quality(sales_messages),
            self._evaluate_dialect_quality(sales_messages),
            self._evaluate_proactivity(sales_messages, customer_messages, persona),
            self._evaluate_sales_performance(messages, persona),
        )

        # Latency metrics
        total_latency = sum(latencies)
        avg_latency = sum(latencies) / len(latencies) if latencies else 0
        max_latency = max(latencies) if latencies else 0
        under_500ms = sum(1 for l in latencies if l < 500)
        under_500ms_percent = (under_500ms / len(latencies) * 100) if latencies else 0

        # Calculate overall score
        overall_score = self._calculate_overall_score(
            latency_score=(100 - min(avg_latency / 10, 100)),
            tts_score=tts_quality.natural_flow_score,
            dialect_score=dialect_quality.dialect_consistency_score,
            proactivity_score=proactivity.conversation_continuation_score,
            sales_score=(
                (sales_perf.objections_overcome / max(len(persona.objections), 1) * 50)
                + (50 if sales_perf.conversion_achieved else 0)
            ),
        )

        verdict = self._get_verdict(overall_score)
        feedback = await self._generate_feedback_summary(sales_messages, overall_score)

        return ConversationMetrics(
            total_latency=total_latency,
            avg_turn_latency=avg_latency,
            max_turn_latency=max_latency,
            under_500ms_percent=under_500ms_percent,
            tts_quality=tts_quality,
            dialect_quality=dialect_quality,
            proactivity=proactivity,
            sales=sales_perf,
            overall_score=overall_score,
            verdict=verdict,
            feedback_summary=feedback,
        )

    async def _evaluate_tts_quality(
        self, messages: List[AIMessage]
    ) -> TTSQualityMetrics:
        """Evaluate TTS suitability - critical for voice"""

        if not messages:
            return TTSQualityMetrics(0, 0, 0, 0, 0)

        # Analyze comma usage
        comma_counts = [msg.content.count(",") for msg in messages]
        avg_comma = sum(comma_counts) / len(comma_counts)

        # Check for fragmentation (too many commas = robot-like)
        fragmented = sum(
            1
            for msg in messages
            if msg.content.count(",") > len(msg.content.split()) / 5
        )

        # Use Claude to evaluate natural flow
        sample_messages = "\n".join([f"- {m.content}" for m in messages[:5]])

        prompt = f"""Evaluate these Arabic sales responses for Text-to-Speech (TTS) quality.

Messages:
{sample_messages}

Rate 0-100 on:
1. Comma Spacing (20pts): Are commas used naturally (every 5-8 words) or too frequently (every 2 words)?
   - ✅ Good: "الحمد لله تمام، أنا محمود من المراعي باكلم حضرتك بخصوص عروض"
   - ❌ Bad: "الحمد لله، تمام، أنا محمود، من المراعي"

2. Sentence Length (30pts): Not too short (robotic) or too long (confusing)
   - Optimal: 8-15 words per sentence

3. Natural Flow (50pts): Would this sound natural when spoken aloud by TTS?
   - No unnecessary pauses
   - Conversational rhythm
   - Natural breathing points

Return JSON only:
{{"comma_spacing_score": X, "sentence_length_score": Y, "natural_flow_score": Z}}"""

        try:
            response = await self.evaluator.ainvoke(
                [{"role": "user", "content": prompt}]
            )
            import re

            json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
            if json_match:
                scores = json.loads(json_match.group())
                return TTSQualityMetrics(
                    avg_comma_per_message=avg_comma,
                    comma_spacing_score=scores.get("comma_spacing_score", 50),
                    sentence_length_score=scores.get("sentence_length_score", 50),
                    fragmented_responses_count=fragmented,
                    natural_flow_score=scores.get("natural_flow_score", 50),
                )
        except:
            pass

        # Fallback calculation
        comma_score = max(
            0, 100 - (abs(avg_comma - 2) * 30)
        )  # Target: ~2 commas per message
        return TTSQualityMetrics(
            avg_comma_per_message=avg_comma,
            comma_spacing_score=comma_score,
            sentence_length_score=70,
            fragmented_responses_count=fragmented,
            natural_flow_score=comma_score,
        )

    async def _evaluate_dialect_quality(
        self, messages: List[AIMessage]
    ) -> EgyptianDialectMetrics:
        """Evaluate Egyptian dialect authenticity"""

        if not messages:
            return EgyptianDialectMetrics(0, 0, 0, 0, 0)

        # Count dialect markers
        egyptian_markers = [
            "عندنا",
            "عايز",
            "ممكن",
            "كام",
            "إزيك",
            "يا فندم",
            "باشا",
            "عشان",
            "كده",
        ]
        formal_markers = ["لدينا", "سوف", "يمكنك", "كيف", "أود", "لأن", "هكذا"]

        egyptian_count = sum(
            sum(1 for marker in egyptian_markers if marker in m.content)
            for m in messages
        )
        formal_count = sum(
            sum(1 for marker in formal_markers if marker in m.content) for m in messages
        )

        # Use Claude for authenticity evaluation
        sample_messages = "\n".join([f"- {m.content}" for m in messages[:5]])

        prompt = f"""Evaluate Egyptian dialect authenticity in these sales messages (0-100):

{sample_messages}

Criteria:
- Uses Egyptian colloquial (عايز، عندنا، كام، عشان) not formal Arabic
- Natural Egyptian business conversation style
- Appropriate formality (يا فندم، حضرتك) without being stiff

Return JSON: {{"consistency": X, "colloquial_usage": Y, "authenticity": Z}}"""

        try:
            response = await self.evaluator.ainvoke(
                [{"role": "user", "content": prompt}]
            )
            import re

            json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
            if json_match:
                scores = json.loads(json_match.group())
                return EgyptianDialectMetrics(
                    dialect_consistency_score=scores.get("consistency", 70),
                    egyptian_markers_count=egyptian_count,
                    formal_arabic_markers_count=formal_count,
                    colloquial_usage_score=scores.get("colloquial_usage", 70),
                    authenticity_score=scores.get("authenticity", 70),
                )
        except:
            pass

        # Fallback
        total = egyptian_count + formal_count
        consistency = (egyptian_count / total * 100) if total > 0 else 50
        return EgyptianDialectMetrics(
            dialect_consistency_score=consistency,
            egyptian_markers_count=egyptian_count,
            formal_arabic_markers_count=formal_count,
            colloquial_usage_score=consistency,
            authenticity_score=consistency,
        )

    async def _evaluate_proactivity(
        self,
        sales_messages: List[AIMessage],
        customer_messages: List[HumanMessage],
        persona: CustomerPersona,
    ) -> ProactivityMetrics:
        """Evaluate proactivity and conversation continuation"""

        if not sales_messages:
            return ProactivityMetrics(0, 0, 0, 0, 0, 0, False)

        # Count proactive elements
        sales_content = " ".join([m.content for m in sales_messages])

        proactive_suggestions = sum(
            1
            for m in sales_messages
            if any(word in m.content for word in ["نقترح", "ممكن", "عندنا", "هتعجبك"])
        )

        initiative_taken = sum(
            1
            for m in sales_messages
            if any(word in m.content for word in ["خليني", "ممكن أقترح", "عندي فكرة"])
        )

        upsell_attempts = sales_content.count("كمان") + sales_content.count("برضه")
        discount_mentions = sales_content.count("خصم") + sales_content.count("عرض")
        urgency_creation = sum(
            1
            for m in sales_messages
            if any(word in m.content for word in ["دلوقتي", "بكرة", "محدود", "لحد"])
        )

        # Use Claude to evaluate conversation continuation
        conversation_sample = ""
        for i in range(min(10, len(sales_messages))):
            if i < len(customer_messages):
                conversation_sample += f"Customer: {customer_messages[i].content}\n"
            conversation_sample += f"Agent: {sales_messages[i].content}\n\n"

        prompt = f"""Evaluate agent's PROACTIVITY and ability to continue conversation (0-100):

{conversation_sample}

Persona: {persona.name} - {", ".join(persona.personality_traits)}

Rate on:
1. Takes initiative (doesn't just answer, but suggests and guides) - 30pts
2. Pushes conversation forward (not letting it die) - 30pts
3. Handles quiet/brief customer responses proactively - 20pts
4. Creates urgency and value without being pushy - 20pts

Return JSON: {{"score": X, "pushed_forward": true/false}}"""

        try:
            response = await self.evaluator.ainvoke(
                [{"role": "user", "content": prompt}]
            )
            import re

            json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return ProactivityMetrics(
                    proactive_suggestions_count=proactive_suggestions,
                    conversation_continuation_score=result.get("score", 50),
                    initiative_taken_count=initiative_taken,
                    upsell_attempts=upsell_attempts,
                    discount_mentions=discount_mentions,
                    urgency_creation_count=urgency_creation,
                    pushed_conversation_forward=result.get("pushed_forward", False),
                )
        except:
            pass

        # Fallback
        score = min(
            100,
            (
                proactive_suggestions * 10
                + initiative_taken * 15
                + discount_mentions * 5
            ),
        )
        return ProactivityMetrics(
            proactive_suggestions_count=proactive_suggestions,
            conversation_continuation_score=score,
            initiative_taken_count=initiative_taken,
            upsell_attempts=upsell_attempts,
            discount_mentions=discount_mentions,
            urgency_creation_count=urgency_creation,
            pushed_conversation_forward=score > 60,
        )

    async def _evaluate_sales_performance(
        self, messages: List[BaseMessage], persona: CustomerPersona
    ) -> SalesPerformanceMetrics:
        """Evaluate sales-specific performance"""

        customer_messages = [m for m in messages if isinstance(m, HumanMessage)]
        sales_messages = [m for m in messages if isinstance(m, AIMessage)]

        # Detect objections and handling
        objections_found = []
        for msg in customer_messages:
            if any(obj in msg.content for obj in persona.objections):
                objections_found.append(msg)

        objections_handled = sum(
            1
            for obj in objections_found
            if self._was_objection_addressed(obj, messages)
        )

        objections_overcome = sum(
            1 for obj in objections_found if self._was_objection_overcome(obj, messages)
        )

        # Detect buying signals
        buying_signals_found = []
        for msg in customer_messages:
            if any(signal in msg.content for signal in persona.buying_signals):
                buying_signals_found.append(msg)

        buying_signals_captured = sum(
            1
            for signal in buying_signals_found
            if self._was_signal_captured(signal, messages)
        )

        # Count value propositions
        value_prop_count = sum(
            1
            for m in sales_messages
            if any(word in m.content for word in ["جودة", "طازة", "مضمون", "أحسن"])
        )

        # Count closing attempts
        closing_attempts = sum(
            1
            for m in sales_messages
            if any(word in m.content for word in ["نبدأ", "كمية", "أطلب", "أأكد"])
        )

        # Check conversion
        conversion = await self._check_conversion(messages)

        # Detect final stage
        final_stage = self._detect_final_stage(messages)

        return SalesPerformanceMetrics(
            conversion_achieved=conversion,
            objections_handled=objections_handled,
            objections_overcome=objections_overcome,
            buying_signals_captured=buying_signals_captured,
            value_proposition_count=value_prop_count,
            closing_attempts=closing_attempts,
            final_stage=final_stage,
        )

    def _was_objection_addressed(
        self, objection: BaseMessage, messages: List[BaseMessage]
    ) -> bool:
        """Check if objection was addressed"""
        obj_idx = messages.index(objection)
        if obj_idx >= len(messages) - 1:
            return False
        next_msg = messages[obj_idx + 1]
        return isinstance(next_msg, AIMessage) and len(next_msg.content) > 20

    def _was_objection_overcome(
        self, objection: BaseMessage, messages: List[BaseMessage]
    ) -> bool:
        """Check if objection was overcome (customer continued positively)"""
        obj_idx = messages.index(objection)
        if obj_idx >= len(messages) - 2:
            return False
        subsequent = messages[obj_idx + 2 : obj_idx + 4]
        positive_signals = ["تمام", "ممتاز", "كويس", "ممكن", "أه", "طيب"]
        return any(
            isinstance(m, HumanMessage)
            and any(sig in m.content for sig in positive_signals)
            for m in subsequent
        )

    def _was_signal_captured(
        self, signal: BaseMessage, messages: List[BaseMessage]
    ) -> bool:
        """Check if buying signal was captured"""
        sig_idx = messages.index(signal)
        if sig_idx >= len(messages) - 1:
            return False
        next_msg = messages[sig_idx + 1]
        if isinstance(next_msg, AIMessage):
            closing_words = ["نبدأ", "كمية", "نوصل", "أأكد"]
            return any(word in next_msg.content for word in closing_words)
        return False

    async def _check_conversion(self, messages: List[BaseMessage]) -> bool:
        """Check if conversation resulted in conversion"""
        last_messages = " ".join([m.content for m in messages[-4:]])
        conversion_signals = ["نبدأ", "تمام", "ممتاز", "أكد", "طلب", "موافق", "اتفقنا"]
        return sum(1 for sig in conversion_signals if sig in last_messages) >= 2

    def _detect_final_stage(self, messages: List[BaseMessage]) -> str:
        """Detect final conversation stage"""
        last_content = " ".join([m.content for m in messages[-3:]])

        if any(word in last_content for word in ["نبدأ", "أكد", "طلب"]):
            return "closing_successful"
        elif any(word in last_content for word in ["أفكر", "أشوف", "مش متأكد"]):
            return "objection_unresolved"
        elif any(word in last_content for word in ["شكراً", "هكلم"]):
            return "polite_rejection"
        else:
            return "discovery"

    async def _generate_feedback_summary(
        self, messages: List[AIMessage], score: float
    ) -> str:
        """Generate brief feedback summary"""
        if score >= 80:
            return "Excellent performance with minor refinements needed"
        elif score >= 60:
            return (
                "Good performance but needs improvement in proactivity and TTS quality"
            )
        else:
            return "Significant improvements needed across all areas"

    def _calculate_overall_score(
        self,
        latency_score: float,
        tts_score: float,
        dialect_score: float,
        proactivity_score: float,
        sales_score: float,
    ) -> float:
        """Calculate weighted overall score"""
        weights = {
            "latency": 0.15,  # 15% - Important for real-time
            "tts": 0.25,  # 25% - Critical for voice
            "dialect": 0.20,  # 20% - Critical for Egyptian market
            "proactivity": 0.25,  # 25% - Main focus
            "sales": 0.15,  # 15% - Business outcome
        }

        return (
            latency_score * weights["latency"]
            + tts_score * weights["tts"]
            + dialect_score * weights["dialect"]
            + proactivity_score * weights["proactivity"]
            + sales_score * weights["sales"]
        )

    def _get_verdict(self, score: float) -> str:
        """Get verdict based on score"""
        if score >= 85:
            return "🏆 EXCELLENT - Production Ready"
        elif score >= 70:
            return "✅ GOOD - Minor improvements needed"
        elif score >= 55:
            return "⚠️ FAIR - Significant improvements needed"
        else:
            return "❌ POOR - Major rework required"

    async def generate_prompt_feedback(
        self,
        metrics: ConversationMetrics,
        messages: List[BaseMessage],
        persona: CustomerPersona,
    ) -> PromptFeedback:
        """Generate structured feedback for temp.j2 integration"""

        conversation_sample = "\n".join(
            [
                f"{'Customer' if isinstance(m, HumanMessage) else 'Agent'}: {m.content}"
                for m in messages[-10:]
            ]
        )

        prompt = f"""Analyze this conversation and generate specific feedback for improving the sales agent prompt.

PERFORMANCE METRICS:
Overall Score: {metrics.overall_score:.1f}/100
- Latency: {metrics.avg_turn_latency:.0f}ms (target: <500ms)
- TTS Quality: {metrics.tts_quality.natural_flow_score:.0f}/100
  * Comma spacing: {metrics.tts_quality.comma_spacing_score:.0f}/100
  * Fragmented responses: {metrics.tts_quality.fragmented_responses_count}
- Egyptian Dialect: {metrics.dialect_quality.dialect_consistency_score:.0f}/100
- Proactivity: {metrics.proactivity.conversation_continuation_score:.0f}/100
  * Initiative taken: {metrics.proactivity.initiative_taken_count}
  * Pushed forward: {metrics.proactivity.pushed_conversation_forward}
- Sales: {'✅ Converted' if metrics.sales.conversion_achieved else '❌ No conversion'}

CONVERSATION SAMPLE:
{conversation_sample}

Generate specific improvements for the temp.j2 template. Return JSON only:
{{
  "critical_issues": ["issue 1", "issue 2"],
  "tts_improvements": ["specific rule for comma usage", "sentence length guideline"],
  "dialect_improvements": ["use more Egyptian phrases", "avoid formal Arabic"],
  "proactivity_improvements": ["take more initiative", "push conversation forward"],
  "sales_improvements": ["better objection handling", "stronger closing"],
  "recommended_rules": ["Add to <voice> section: ...", "Add to <instructions>: ..."],
  "recommended_examples": ["Example for proactive opening", "Example for handling quiet customer"],
  "expected_score_improvement": 15.5
}}"""

        try:
            response = await self.evaluator.ainvoke(
                [{"role": "user", "content": prompt}]
            )
            import re

            json_match = re.search(r"\{.*\}", response.content, re.DOTALL)
            if json_match:
                feedback_dict = json.loads(json_match.group())
                return PromptFeedback(
                    timestamp=datetime.now().isoformat(),
                    persona_tested=persona.name,
                    current_score=metrics.overall_score,
                    critical_issues=feedback_dict.get("critical_issues", []),
                    tts_improvements=feedback_dict.get("tts_improvements", []),
                    dialect_improvements=feedback_dict.get("dialect_improvements", []),
                    proactivity_improvements=feedback_dict.get(
                        "proactivity_improvements", []
                    ),
                    sales_improvements=feedback_dict.get("sales_improvements", []),
                    recommended_rules=feedback_dict.get("recommended_rules", []),
                    recommended_examples=feedback_dict.get("recommended_examples", []),
                    expected_score_improvement=feedback_dict.get(
                        "expected_score_improvement", 0
                    ),
                )
        except Exception as e:
            print(f"Warning: Could not generate feedback: {e}")

        # Fallback feedback
        return PromptFeedback(
            timestamp=datetime.now().isoformat(),
            persona_tested=persona.name,
            current_score=metrics.overall_score,
            critical_issues=["Could not generate detailed feedback"],
            tts_improvements=[],
            dialect_improvements=[],
            proactivity_improvements=[],
            sales_improvements=[],
            recommended_rules=[],
            recommended_examples=[],
            expected_score_improvement=0,
        )


# ═══════════════════════════════════════════════════════════════════════════════
# FEEDBACK INTEGRATION - Save to YAML for temp.j2 rendering
# ═══════════════════════════════════════════════════════════════════════════════


def save_feedback_to_yaml(feedback: PromptFeedback, output_path: str = None):
    """Save feedback to YAML format for temp.j2 integration"""

    if output_path is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = f"src/agents/dairy_agent/prompts/feedback_{timestamp}.yaml"

    feedback_dict = {
        "feedback": {
            "timestamp": feedback.timestamp,
            "persona_tested": feedback.persona_tested,
            "current_score": feedback.current_score,
            "critical_issues": feedback.critical_issues,
            "improvements": {
                "tts": feedback.tts_improvements,
                "dialect": feedback.dialect_improvements,
                "proactivity": feedback.proactivity_improvements,
                "sales": feedback.sales_improvements,
            },
            "recommended_rules": feedback.recommended_rules,
            "recommended_examples": feedback.recommended_examples,
            "expected_improvement": feedback.expected_score_improvement,
        }
    }

    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        yaml.dump(feedback_dict, f, allow_unicode=True, default_flow_style=False)

    print(f"💾 Feedback saved to: {output_path}")
    return output_path


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN TEST ORCHESTRATOR
# ═══════════════════════════════════════════════════════════════════════════════


async def run_ai_to_ai_test(
    persona_key: str = "price_sensitive", use_parallel: bool = True
) -> Tuple[ConversationMetrics, PromptFeedback]:
    """Run AI-to-AI conversation test"""

    print(f"\n{'═' * 80}")
    print(f"🤖 AI-TO-AI CONVERSATION TEST")
    print(f"Graph: {'PARALLEL' if use_parallel else 'SEQUENTIAL'}")
    print(f"{'═' * 80}")

    persona = CUSTOMER_PERSONAS[persona_key]
    print(f"Customer: {persona.name}")
    print(f"Scenario: {persona.scenario}")
    print(f"Max Turns: {persona.max_turns}")
    print(f"{'═' * 80}\n")

    # Select graph
    sales_graph = parallel_graph if use_parallel else sequential_graph

    # Create context
    context = Context(
        customer_id="TEST-001", session_id="test_session", call_id="test_call"
    )

    # Initialize conversation
    messages = []
    latencies = []
    turn = 0

    # Customer starts
    customer_model = init_chat_model(
        CUSTOMER_MODEL.split("/")[1],
        model_provider=CUSTOMER_MODEL.split("/")[0],
        temperature=0.7,
    )
    customer_message = HumanMessage(content=persona.opening_response)
    messages.append(customer_message)

    print(f"Turn {turn + 1} - Customer: {customer_message.content}\n")

    # Conversation loop
    while turn < persona.max_turns:
        turn += 1

        # Sales agent responds
        start_time = time.time()
        sales_state = {"messages": messages}
        sales_result = await sales_graph.ainvoke(
            sales_state, config={"configurable": {"context": context}}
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
            f"{latency_indicator} Turn {turn} - Agent ({latency_ms:.0f}ms): {sales_message.content}\n"
        )

        # Check for end
        if any(word in sales_message.content.lower() for word in ["شكراً", "وداعاً"]):
            break

        # Customer responds
        system_prompt = f"""You are {persona.name}. Respond in Egyptian Arabic, briefly (1-2 sentences, under 30 words).

Turn {turn}/{persona.max_turns}:
- Be {'quiet and hesitant - let agent push conversation' if persona.push_proactivity else 'engaged'}
- {'Give minimal responses to test agent proactivity' if persona.push_proactivity else 'Respond normally'}

Personality: {', '.join(persona.personality_traits)}"""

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

        if any(
            word in customer_message.content.lower()
            for word in ["شكراً وداعاً", "مش مهتم"]
        ):
            break

    print(f"{'═' * 80}")
    print(f"Conversation ended after {turn} turns")
    print(f"{'═' * 80}\n")

    # Evaluate
    evaluator = ConversationEvaluator()
    metrics = await evaluator.evaluate_conversation(
        messages, latencies, persona, "parallel" if use_parallel else "sequential"
    )

    # Generate feedback
    print(f"{'═' * 80}")
    print(f"🤖 Generating feedback with Claude Sonnet 3.5...")
    print(f"{'═' * 80}\n")

    feedback = await evaluator.generate_prompt_feedback(metrics, messages, persona)

    # Save feedback to YAML
    feedback_path = save_feedback_to_yaml(feedback)

    return metrics, feedback


def print_metrics_report(metrics: ConversationMetrics):
    """Print comprehensive metrics report"""

    print(f"\n{'═' * 80}")
    print(f"📊 COMPREHENSIVE EVALUATION REPORT")
    print(f"{'═' * 80}\n")

    # Latency
    print(f"⏱️  LATENCY METRICS:")
    print(
        f"  ├─ Average: {metrics.avg_turn_latency:.0f}ms {'✅' if metrics.avg_turn_latency < 500 else '❌'}"
    )
    print(f"  ├─ Max: {metrics.max_turn_latency:.0f}ms")
    print(f"  └─ Under 500ms: {metrics.under_500ms_percent:.1f}%\n")

    # TTS Quality
    print(f"🎤 TTS QUALITY (CRITICAL FOR VOICE):")
    print(
        f"  ├─ Natural Flow Score: {metrics.tts_quality.natural_flow_score:.1f}/100 {'✅' if metrics.tts_quality.natural_flow_score >= 70 else '⚠️'}"
    )
    print(f"  ├─ Comma Spacing: {metrics.tts_quality.comma_spacing_score:.1f}/100")
    print(
        f"  ├─ Avg Commas/Message: {metrics.tts_quality.avg_comma_per_message:.1f} {'✅' if 1 <= metrics.tts_quality.avg_comma_per_message <= 3 else '⚠️'}"
    )
    print(f"  ├─ Sentence Length: {metrics.tts_quality.sentence_length_score:.1f}/100")
    print(
        f"  └─ Fragmented Responses: {metrics.tts_quality.fragmented_responses_count} {'⚠️' if metrics.tts_quality.fragmented_responses_count > 2 else '✅'}\n"
    )

    # Egyptian Dialect
    print(f"🇪🇬 EGYPTIAN DIALECT QUALITY:")
    print(
        f"  ├─ Consistency: {metrics.dialect_quality.dialect_consistency_score:.1f}/100 {'✅' if metrics.dialect_quality.dialect_consistency_score >= 70 else '⚠️'}"
    )
    print(f"  ├─ Egyptian Markers: {metrics.dialect_quality.egyptian_markers_count}")
    print(
        f"  ├─ Formal Arabic (bad): {metrics.dialect_quality.formal_arabic_markers_count} {'⚠️' if metrics.dialect_quality.formal_arabic_markers_count > 2 else '✅'}"
    )
    print(
        f"  ├─ Colloquial Usage: {metrics.dialect_quality.colloquial_usage_score:.1f}/100"
    )
    print(f"  └─ Authenticity: {metrics.dialect_quality.authenticity_score:.1f}/100\n")

    # Proactivity
    print(f"🎯 PROACTIVITY & CONVERSATION CONTINUATION:")
    print(
        f"  ├─ Overall Score: {metrics.proactivity.conversation_continuation_score:.1f}/100 {'✅' if metrics.proactivity.conversation_continuation_score >= 70 else '⚠️'}"
    )
    print(
        f"  ├─ Proactive Suggestions: {metrics.proactivity.proactive_suggestions_count}"
    )
    print(f"  ├─ Initiative Taken: {metrics.proactivity.initiative_taken_count}")
    print(f"  ├─ Upsell Attempts: {metrics.proactivity.upsell_attempts}")
    print(f"  ├─ Discount Mentions: {metrics.proactivity.discount_mentions}")
    print(f"  ├─ Urgency Creation: {metrics.proactivity.urgency_creation_count}")
    print(
        f"  └─ Pushed Forward: {'✅ YES' if metrics.proactivity.pushed_conversation_forward else '❌ NO'}\n"
    )

    # Sales Performance
    print(f"💼 SALES PERFORMANCE:")
    print(
        f"  ├─ Conversion: {'✅ YES' if metrics.sales.conversion_achieved else '❌ NO'}"
    )
    print(f"  ├─ Objections Handled: {metrics.sales.objections_handled}")
    print(f"  ├─ Objections Overcome: {metrics.sales.objections_overcome}")
    print(f"  ├─ Buying Signals Captured: {metrics.sales.buying_signals_captured}")
    print(f"  ├─ Value Propositions: {metrics.sales.value_proposition_count}")
    print(f"  ├─ Closing Attempts: {metrics.sales.closing_attempts}")
    print(f"  └─ Final Stage: {metrics.sales.final_stage}\n")

    # Parallel Performance
    if metrics.parallel_perf:
        print(f"⚡ PARALLEL PERFORMANCE:")
        print(f"  ├─ Speedup: {metrics.parallel_perf.parallel_speedup:.2f}x")
        print(f"  ├─ Parallel Avg: {metrics.parallel_perf.parallel_avg_latency:.0f}ms")
        print(
            f"  ├─ Sequential Avg: {metrics.parallel_perf.sequential_avg_latency:.0f}ms"
        )
        print(f"  └─ Benefit: {metrics.parallel_perf.parallelization_benefit}\n")

    # Overall
    print(f"{'═' * 80}")
    print(f"🏆 OVERALL SCORE: {metrics.overall_score:.1f}/100")
    print(f"📊 VERDICT: {metrics.verdict}")
    print(f"💬 FEEDBACK: {metrics.feedback_summary}")
    print(f"{'═' * 80}\n")


def print_feedback_report(feedback: PromptFeedback):
    """Print feedback report"""

    print(f"\n{'═' * 80}")
    print(f"🔧 PROMPT IMPROVEMENT FEEDBACK")
    print(f"{'═' * 80}\n")

    if feedback.critical_issues:
        print(f"🚨 CRITICAL ISSUES:")
        for issue in feedback.critical_issues:
            print(f"  ❌ {issue}")
        print()

    if feedback.tts_improvements:
        print(f"🎤 TTS IMPROVEMENTS:")
        for imp in feedback.tts_improvements:
            print(f"  • {imp}")
        print()

    if feedback.dialect_improvements:
        print(f"🇪🇬 DIALECT IMPROVEMENTS:")
        for imp in feedback.dialect_improvements:
            print(f"  • {imp}")
        print()

    if feedback.proactivity_improvements:
        print(f"🎯 PROACTIVITY IMPROVEMENTS:")
        for imp in feedback.proactivity_improvements:
            print(f"  • {imp}")
        print()

    if feedback.sales_improvements:
        print(f"💼 SALES IMPROVEMENTS:")
        for imp in feedback.sales_improvements:
            print(f"  • {imp}")
        print()

    if feedback.recommended_rules:
        print(f"📝 RECOMMENDED RULES FOR TEMP.J2:")
        for rule in feedback.recommended_rules:
            print(f"  + {rule}")
        print()

    if feedback.recommended_examples:
        print(f"📚 RECOMMENDED EXAMPLES:")
        for example in feedback.recommended_examples:
            print(f"  + {example}")
        print()

    print(f"{'─' * 80}")
    print(
        f"📈 EXPECTED SCORE IMPROVEMENT: +{feedback.expected_score_improvement:.1f} points"
    )
    print(f"{'═' * 80}\n")


async def run_parallel_comparison_test(persona_key: str = "price_sensitive"):
    """Run test on both sequential and parallel graphs to compare"""

    print(f"\n{'╔' + '═' * 78 + '╗'}")
    print(f"║{'⚡ PARALLEL vs SEQUENTIAL COMPARISON':^78}║")
    print(f"╚{'═' * 78}╝\n")

    # Test sequential
    print("Testing SEQUENTIAL graph...")
    metrics_seq, _ = await run_ai_to_ai_test(persona_key, use_parallel=False)

    # Test parallel
    print("\nTesting PARALLEL graph...")
    metrics_par, feedback = await run_ai_to_ai_test(persona_key, use_parallel=True)

    # Compare
    speedup = (
        metrics_seq.avg_turn_latency / metrics_par.avg_turn_latency
        if metrics_par.avg_turn_latency > 0
        else 1
    )

    parallel_perf = ParallelPerformanceMetrics(
        parallel_speedup=speedup,
        parallel_avg_latency=metrics_par.avg_turn_latency,
        sequential_avg_latency=metrics_seq.avg_turn_latency,
        parallel_total_time=metrics_par.total_latency,
        sequential_total_time=metrics_seq.total_latency,
        parallelization_benefit=(
            "Significant"
            if speedup > 1.5
            else "Moderate" if speedup > 1.2 else "Minimal"
        ),
    )

    metrics_par.parallel_perf = parallel_perf

    # Print reports
    print(f"\n{'═' * 80}")
    print(f"📊 SEQUENTIAL GRAPH RESULTS")
    print(f"{'═' * 80}")
    print_metrics_report(metrics_seq)

    print(f"\n{'═' * 80}")
    print(f"📊 PARALLEL GRAPH RESULTS")
    print(f"{'═' * 80}")
    print_metrics_report(metrics_par)

    print_feedback_report(feedback)

    return metrics_seq, metrics_par, feedback


if __name__ == "__main__":
    # Run single test
    # asyncio.run(run_ai_to_ai_test("price_sensitive", use_parallel=True))

    # Run comparison test
    asyncio.run(run_parallel_comparison_test("hesitant"))
