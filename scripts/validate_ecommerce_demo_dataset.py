#!/usr/bin/env python3
"""Validate the generated ecommerce demo dataset."""

from __future__ import annotations

import csv
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "docs" / "demo" / "ecommerce_dataset"


def read_csv(name: str) -> list[dict[str, str]]:
    with (DATA_DIR / name).open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    users = read_csv("demo_users.csv")
    products = read_csv("demo_products.csv")
    orders = read_csv("demo_orders.csv")
    items = read_csv("demo_order_items.csv")

    require(len(users) == 300, f"用户数量异常: {len(users)}")
    require(len(products) == 40, f"商品数量异常: {len(products)}")
    require(800 <= len(orders) <= 900, f"订单数量异常: {len(orders)}")
    require(1200 <= len(items) <= 2000, f"订单明细数量异常: {len(items)}")

    user_ids = {row["user_id"] for row in users}
    product_ids = {row["product_id"] for row in products}
    order_ids = {row["order_id"] for row in orders}

    require(all(row["user_id"] in user_ids for row in orders), "订单存在无效 user_id")
    require(all(row["order_id"] in order_ids for row in items), "订单明细存在无效 order_id")
    require(all(row["product_id"] in product_ids for row in items), "订单明细存在无效 product_id")

    months = {row["order_date"][:7] for row in orders}
    require(months == {f"2024-{month:02d}" for month in range(1, 13)}, "订单月份覆盖不完整")

    items_by_order: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for item in items:
        items_by_order[item["order_id"]] += Decimal(item["amount"])

    for order in orders:
        expected = money(items_by_order[order["order_id"]])
        actual = Decimal(order["total_amount"])
        require(actual == expected, f"订单金额不一致: order_id={order['order_id']} actual={actual} expected={expected}")

    completed_orders = [order for order in orders if order["status"] == "已完成"]
    require(len(completed_orders) >= 700, f"已完成订单过少: {len(completed_orders)}")

    monthly_sales: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    monthly_order_count: dict[str, int] = defaultdict(int)
    for order in completed_orders:
        month = order["order_date"][:7]
        monthly_sales[month] += Decimal(order["total_amount"])
        monthly_order_count[month] += 1
    require(len(monthly_sales) == 12, "已完成订单未覆盖 12 个月")

    product_by_id = {row["product_id"]: row for row in products}
    order_by_id = {row["order_id"]: row for row in orders}
    category_month_sales: dict[tuple[str, str], Decimal] = defaultdict(lambda: Decimal("0.00"))
    product_sales: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    for item in items:
        order = order_by_id[item["order_id"]]
        if order["status"] != "已完成":
            continue
        product = product_by_id[item["product_id"]]
        amount = Decimal(item["amount"])
        category_month_sales[(order["order_date"][:7], product["category"])] += amount
        product_sales[product["product_name"]] += amount

    require(len(category_month_sales) >= 50, "分类月度销售额维度不足")
    require(len(product_sales) >= 30, "商品销售额排行样本不足")

    print("验证通过")
    print(f"用户: {len(users)}")
    print(f"商品: {len(products)}")
    print(f"订单: {len(orders)}")
    print(f"订单明细: {len(items)}")
    print(f"已完成订单: {len(completed_orders)}")
    print("月度销售额:")
    for month in sorted(monthly_sales):
        print(f"  {month}: 订单 {monthly_order_count[month]} 单, 销售额 {money(monthly_sales[month])}")
    print("销售额 Top 3 商品:")
    for name, amount in sorted(product_sales.items(), key=lambda item: item[1], reverse=True)[:3]:
        print(f"  {name}: {money(amount)}")


if __name__ == "__main__":
    main()
