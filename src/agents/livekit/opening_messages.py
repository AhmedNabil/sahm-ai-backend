"""Opening message generation based on customer status and call type."""

from src.agents.dairy_agent.context import CustomerInfo, CustomerStatus


def generate_opening_message(
    customer_info: CustomerInfo,
    customer_status: CustomerStatus,
    call_type: str = "outbound",
) -> str:
    """
    Generate contextual opening message based on customer status and call type.

    Args:
        customer_info: Customer information
        customer_status: Customer status analysis
        call_type: "outbound" or "inbound"

    Returns:
        Opening message string in Egyptian dialect
    """
    days_since_last_order = customer_status.days_since_last_order
    is_new_customer = customer_status.is_new_customer
    customer_name = customer_info.name.replace("أستاذ ", "").replace("استاذ ", "")

    # OUTBOUND CALLS (Agent initiates)
    if call_type == "outbound":
        if days_since_last_order is not None and days_since_last_order >= 14:
            # PROACTIVE: Stock alert opening for returning customer
            return f"""السلام عليكم أستاذ {customer_name}! 
محمود من المراعي. شفت أن آخر طلب لك كان من {days_since_last_order} يوم، 
ومخزونك من الحليب والعصير المفروض قرب يخلص. 
جهزت لك عرض زين يوفر لك فلوس. معاك دقيقتين؟"""

        elif is_new_customer:
            # OUTBOUND: First time customer (cold call) - Professional approach
            return (
                f"""السلام عليكم أستاذ {customer_name}! أخبار سيدي وش يارب تكون بخير؟"""
            )

        else:
            # OUTBOUND: Standard greeting for returning customer (recent order)
            return f"""السلام عليكم أستاذ {customer_name}! 
محمود من المراعي. كيفك؟ 
فيه عروض جديدة ممتازة اليوم. معاك دقيقة؟"""

    # INBOUND CALLS (Customer calls us)
    else:  # call_type == "inbound"
        if is_new_customer:
            # INBOUND: New customer calling us
            return f"""السلام عليكم أستاذ {customer_name}! 
محمود من المراعي. أهلاً وسهلاً! 
أقدر أساعدك في وش اليوم؟"""

        else:
            # INBOUND: Returning customer calling us
            return f"""السلام عليكم أستاذ {customer_name}! 
محمود من المراعي. كيفك يا أخوي؟ 
محتاج حاجة من المنتجات ولا فيه استفسار؟"""
