import json
from shop.orders import service


def post_order(item, quantity):
    order = service.write_order(item, quantity)
    with open("order-events.log", "a") as log:
        log.write(json.dumps({"type": "order.created", "item": item, "quantity": quantity}) + "\n")
    return order
