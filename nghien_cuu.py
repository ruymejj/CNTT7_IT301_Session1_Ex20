import random
from bao_cao_ngay import daily_report


def make_orders(n, seed=3):
    rng = random.Random(seed)
    k = max(1, n // 4)
    return [{"code": f"DH{i}", "buyer": f"k{rng.randint(1, k)}", "amount": rng.randint(1, 2000) * 1000}
            for i in range(n)]


if __name__ == "__main__":
    orders = make_orders(3000)
    print(daily_report(orders)["total"])
