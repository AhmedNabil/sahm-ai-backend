"""Dynamic worker pattern using Send API for product recommendations."""

import logging
import operator
from typing import Dict, Any, List, Annotated
from dataclasses import dataclass, field

from langgraph.types import Send
from rich.console import Console
from rich.panel import Panel

from src.agents.dairy_agent.state import AgentState
from src.agents.dairy_agent.tools import get_social_proof

logger = logging.getLogger(__name__)
console = Console()


@dataclass
class ProductWorkerState:
    """State for individual product recommendation workers"""

    product_name: str
    customer_area: str = ""
    recommendation: str = ""
    social_proof: str = ""
    priority_score: int = 0
    # Results are accumulated back to main state
    recommendations: Annotated[List[Dict[str, Any]], operator.add] = field(
        default_factory=list
    )


def create_product_recommendations(state: AgentState) -> Dict[str, Any]:
    """
    Orchestrator: Creates a list of products to recommend based on customer analysis
    """
    logger.info("🎯 [ORCHESTRATOR] Creating product recommendation tasks...")

    # Determine products to recommend based on customer info
    products_to_recommend = []

    if state.customer_info:
        # Check for low stock items
        low_stock_items = state.customer_info.get("low_stock_items", [])
        products_to_recommend.extend(low_stock_items)

        # Add complementary products based on tier
        tier = state.customer_info.get("customer_tier", "bronze")
        if tier in ["gold", "platinum"]:
            products_to_recommend.extend(["جبنة موتزاريلا", "قشطة"])

        # Add seasonal products
        products_to_recommend.append("عصير برتقال طازج")
    else:
        # Default recommendations for new customers
        products_to_recommend = ["لبن كامل الدسم", "زبادي", "جبنة بيضاء"]

    # Remove duplicates
    products_to_recommend = list(set(products_to_recommend))

    logger.info(f"📋 Created {len(products_to_recommend)} product recommendation tasks")
    console.print(
        Panel(
            f"[bold yellow]Creating {len(products_to_recommend)} parallel workers for products:[/bold yellow]\n"
            + "\n".join([f"- {p}" for p in products_to_recommend]),
            title="🎯 Orchestrator",
            border_style="yellow",
        )
    )

    return {"products_to_recommend": products_to_recommend}


def assign_product_workers(state: AgentState) -> List[Send]:
    """
    Conditional edge function: Creates worker tasks using Send API
    Each product gets its own worker that runs in parallel
    """
    logger.info(f"🔀 Assigning {len(state.products_to_recommend)} product workers...")

    # Create a Send task for each product
    # Each worker will run in parallel
    workers = [
        Send(
            "product_recommendation_worker",
            {
                "product_name": product,
                "customer_area": (
                    state.customer_info.get("area", "القاهرة")
                    if state.customer_info
                    else "القاهرة"
                ),
            },
        )
        for product in state.products_to_recommend
    ]

    logger.info(f"✅ Created {len(workers)} parallel Send tasks")
    return workers


def product_recommendation_worker(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Worker: Generates AI-powered recommendation for a single product (runs in parallel)
    Each worker has its own state but writes to shared state key

    Note: Receives a dict from Send API, not ProductWorkerState dataclass
    """
    from langchain_openai import ChatOpenAI

    product = state["product_name"]
    area = state.get("customer_area", "القاهرة")

    logger.info(f"👷 [WORKER] Processing AI recommendation for: {product}")

    # Get social proof for this product
    raw_social_proof = get_social_proof(product, area)

    # Use LLM to generate intelligent recommendation
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0.7)

    recommendation_prompt = f"""أنت خبير مبيعات منتجات ألبان في مصر. اكتب توصية مبيعات مقنعة لمنتج: {product}

معلومات السوق:
{raw_social_proof}

منطقة العميل: {area}

اكتب توصية قصيرة (2-3 جمل) تتضمن:
1. لماذا هذا المنتج مناسب للعميل
2. ميزة رئيسية واحدة
3. دعوة لطيفة للشراء

استخدم اللهجة المصرية الطبيعية والودودة."""

    ai_recommendation = llm.invoke([{"role": "user", "content": recommendation_prompt}])

    # Calculate priority score using LLM
    scoring_prompt = f"""قيم أولوية التوصية بهذا المنتج: {product}
بناءً على: {raw_social_proof}

أعط رقم من 1-100 فقط (رقم فقط بدون نص):"""

    score_response = llm.invoke([{"role": "user", "content": scoring_prompt}])
    try:
        priority_score = int(score_response.content.strip())
    except:
        priority_score = 50  # Default score if parsing fails

    logger.info(
        f"✅ [WORKER] AI recommendation completed: {product} (score: {priority_score})"
    )

    # Write to shared state key using operator.add annotation
    return {
        "recommendations": [
            {
                "product": product,
                "recommendation": ai_recommendation.content,
                "social_proof": raw_social_proof,
                "priority_score": priority_score,
            }
        ]
    }


def synthesize_recommendations(state: AgentState) -> Dict[str, Any]:
    """
    Synthesizer: Aggregates all worker results and creates final recommendations
    """
    logger.info("📊 [SYNTHESIZER] Aggregating all product recommendations...")

    if not state.recommendations:
        logger.warning("⚠️ No recommendations to synthesize")
        return {}

    # Sort recommendations by priority score
    sorted_recommendations = sorted(
        state.recommendations, key=lambda x: x["priority_score"], reverse=True
    )

    # Create formatted summary
    recommendations_summary = "\n\n".join(
        [
            f"🌟 {rec['product']}\n   {rec['recommendation']}\n   (Priority: {rec['priority_score']})"
            for rec in sorted_recommendations
        ]
    )

    console.print(
        Panel(
            f"[bold green]✅ Synthesized {len(sorted_recommendations)} recommendations:[/bold green]\n\n"
            + recommendations_summary,
            title="📊 Recommendations Summary",
            border_style="green",
        )
    )

    logger.info(f"✅ Synthesized {len(sorted_recommendations)} recommendations")

    # Create proactive message with top 3 recommendations
    top_recommendations = sorted_recommendations[:3]
    proactive_message = "بناءً على تحليلنا، نقترح عليك:\n\n" + "\n".join(
        [f"{i+1}. {rec['recommendation']}" for i, rec in enumerate(top_recommendations)]
    )

    return {
        "sorted_recommendations": sorted_recommendations,
        "proactive_message": proactive_message,
        "recommendations_ready": True,
    }
