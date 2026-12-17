import csv
import json
import os
import random

from game_core import Order, Rider

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load_orders(path):
    orders = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            o = Order(
                order_id=row["order_id"],
                shop_type=row["shop_type"],
                distance_km=float(row["distance_km"]),
                amount=float(row["order_amount"]),
                item_count=int(row["item_count"]),
                promise_min=int(row["promise_min"])
            )
            orders.append(o)
    return orders

def actual_minutes(order):
    return round(18 + order.distance_km * 5 + order.item_count * 2.5, 1)

def deliver_all(orders, riders):
    for i, order in enumerate(orders):
        rider = riders[i % 3]
        rider.take(order)

        if (i + 1) % 9 == 0 or i == len(orders) - 1:
            for r in riders:
                for o in list(r.holding):
                    am = actual_minutes(o)
                    r.complete(o.order_id, am)

def print_answer(answers):
    print("===ANSWER===")
    for key in sorted(answers, key=lambda k: int(k[1:])):
        value = answers[key]
        if isinstance(value, float):
            value = round(value, 4)
        print(f"{key}={value}")
    print("===END===")

random.seed(42)

def main():
    csv_path = os.path.join(BASE_DIR, "data", "orders_sample.csv")
    orders = load_orders(csv_path)

    riders = [Rider("R01"), Rider("R02"), Rider("R03")]

    deliver_all(orders, riders)

    total_orders = len(orders)
    total_overtime = sum(r.overtime for r in riders)
    total_rate = round(total_overtime / total_orders, 4) if total_orders > 0 else 0.0

    best_rider = min(riders, key=lambda r: (-r.stats["rate"], r.rider_id))

    out_dir = os.path.join(BASE_DIR, "output", "exp1")
    os.makedirs(out_dir, exist_ok=True)
    stats_dict = {r.rider_id: r.stats for r in riders}
    with open(os.path.join(out_dir, "rider_stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats_dict, f, ensure_ascii=False, indent=2)

    answers = {
        "Q1": total_orders,
        "Q2": total_overtime,
        "Q3": total_rate,
        "Q4": best_rider.rider_id,
        "Q5": best_rider.stats["rate"]
    }
    print_answer(answers)

if __name__ == "__main__":
    main()