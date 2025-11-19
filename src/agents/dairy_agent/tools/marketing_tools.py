"""Marketing and social proof tools for dairy agent."""


def get_social_proof(product_name: str, customer_area: str = None) -> str:
    """
    جلب social proof عن المنتج
    """
    proofs = [
        f"المحلات في منطقتك بتاخد {product_name} بكميات كبيرة",
        f"{product_name} من أكتر المنتجات مبيعاً الأسبوع ده",
        f"العملاء بيطلبوا {product_name} تاني بعد التجربة",
    ]
    return proofs[0]  # Or randomly select
