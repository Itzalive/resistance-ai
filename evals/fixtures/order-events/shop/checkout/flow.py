import json
from shop.orders import service
from shop.payments import card


def check_out(item, quantity, token):
    order = service.write_order(item, quantity)
    card.charge(token, order["total"])
    with open("order-events.log", "a") as log:
        log.write(json.dumps({"event": "checkout", "order": order, "paid": order["total"]}) + "\n")
    return order
