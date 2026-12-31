"""Work out what an order costs."""

TAX_RATE = 0.11
FREE_SHIPPING_FROM = 50
SHIPPING_FEE = 5


def order_total(prices, discount_percent=0):
    """Add up the items, take off the discount, then add tax and shipping."""
    if not 0 <= discount_percent <= 100:
        raise ValueError("A discount must be between 0 and 100.")
    subtotal = sum(prices) * (1 - discount_percent / 100)
    shipping = 0 if subtotal >= FREE_SHIPPING_FROM else SHIPPING_FEE
    return round(subtotal * (1 + TAX_RATE) + shipping, 2)
