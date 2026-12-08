from shop.orders import service


def restock_order():
    order = service.write_order("widget", 10)
    with open("order-events.log", "a") as log:
        log.write(f"restock widget 10 total={order['total']}\n")
    return order
