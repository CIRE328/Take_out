class Order:
    def __init__(self, order_id, shop_type, distance_km,amount, item_count, promise_min):
        self.order_id = order_id
        self.shop_type = shop_type
        self.distance_km = distance_km
        self.amount = amount
        self.item_count = item_count
        self.promise_min = promise_min
        self.status = 'waiting'
        self.actual_min = None

class Rider:
    MAX_LOAD = 3

    def __init__(self, rider_id):
        self.rider_id = rider_id
        self.holding = []
        self.total = 0
        self.overtime = 0

    def take(self, order):
        if len(self.holding) >= Rider.MAX_LOAD:
            return False
        order.status = "delivering"
        self.holding.append(order)
        return True

    def complete(self, order_id, actual_min):
        target = None
        for r in self.holding:
            if r.order_id == order_id:
                target = r
                break
        if target is None:
            return None

        target.status = "done"
        target.actual_min = actual_min
        self.holding.remove(target)

        self.total += 1
        if actual_min > target.promise_min:
            self.overtime += 1
            return True
        return False

    @property
    def load(self):
        return len(self.holding)

    @property
    def stats(self):
        rate = round(self.overtime / self.total, 4) if self.total > 0 else 0.0
        return{
            "total": self.total,
            "overtime": self.overtime,
            "rate": rate,
        }
