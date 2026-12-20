#!/usr/bin/env python3
"""Generate a deterministic ecommerce demo dataset for ChatBI defense demos."""

from __future__ import annotations

import csv
import random
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = ROOT / "docs" / "demo" / "ecommerce_dataset"
RANDOM_SEED = 20260505


REGIONS = [
    ("华东", 1.35),
    ("华南", 1.22),
    ("华北", 1.05),
    ("华中", 0.96),
    ("西南", 0.86),
    ("东北", 0.72),
    ("西北", 0.62),
]

MONTH_WEIGHTS = {
    1: 0.92,
    2: 0.78,
    3: 0.98,
    4: 1.00,
    5: 1.08,
    6: 1.35,
    7: 1.04,
    8: 1.02,
    9: 1.10,
    10: 1.16,
    11: 1.58,
    12: 1.42,
}

BRANDS = ["青云", "星联", "云禾", "北辰", "飞鹿", "悦选", "简物", "海棠"]


@dataclass(frozen=True)
class ProductSeed:
    category: str
    name: str
    base_price: Decimal
    popularity: float


PRODUCT_SEEDS = [
    ProductSeed("数码产品", "智能手机 Pro", Decimal("4299.00"), 1.22),
    ProductSeed("数码产品", "蓝牙耳机", Decimal("399.00"), 1.48),
    ProductSeed("数码产品", "平板电脑", Decimal("2999.00"), 0.86),
    ProductSeed("数码产品", "智能手表", Decimal("1299.00"), 1.06),
    ProductSeed("数码产品", "移动电源", Decimal("129.00"), 1.36),
    ProductSeed("数码产品", "机械键盘", Decimal("329.00"), 0.84),
    ProductSeed("数码产品", "无线鼠标", Decimal("159.00"), 1.10),
    ProductSeed("数码产品", "便携音箱", Decimal("259.00"), 0.90),
    ProductSeed("家用电器", "空气炸锅", Decimal("499.00"), 1.18),
    ProductSeed("家用电器", "扫地机器人", Decimal("2299.00"), 0.78),
    ProductSeed("家用电器", "电饭煲", Decimal("399.00"), 1.08),
    ProductSeed("家用电器", "加湿器", Decimal("219.00"), 0.82),
    ProductSeed("家用电器", "吸尘器", Decimal("899.00"), 0.76),
    ProductSeed("家用电器", "净水器", Decimal("1599.00"), 0.68),
    ProductSeed("家用电器", "电热水壶", Decimal("129.00"), 1.16),
    ProductSeed("家用电器", "智能台灯", Decimal("189.00"), 0.92),
    ProductSeed("服饰鞋包", "基础款 T 恤", Decimal("89.00"), 1.44),
    ProductSeed("服饰鞋包", "运动鞋", Decimal("399.00"), 1.24),
    ProductSeed("服饰鞋包", "双肩包", Decimal("199.00"), 1.02),
    ProductSeed("服饰鞋包", "休闲外套", Decimal("299.00"), 0.88),
    ProductSeed("服饰鞋包", "牛仔裤", Decimal("229.00"), 0.96),
    ProductSeed("服饰鞋包", "防晒衣", Decimal("159.00"), 0.90),
    ProductSeed("服饰鞋包", "帆布鞋", Decimal("169.00"), 0.94),
    ProductSeed("服饰鞋包", "通勤衬衫", Decimal("189.00"), 0.82),
    ProductSeed("食品饮料", "精品咖啡", Decimal("79.00"), 1.40),
    ProductSeed("食品饮料", "每日坚果", Decimal("69.00"), 1.34),
    ProductSeed("食品饮料", "低脂牛奶", Decimal("59.00"), 1.28),
    ProductSeed("食品饮料", "矿泉水整箱", Decimal("39.00"), 1.20),
    ProductSeed("食品饮料", "燕麦片", Decimal("49.00"), 1.05),
    ProductSeed("食品饮料", "即食鸡胸肉", Decimal("89.00"), 0.92),
    ProductSeed("食品饮料", "果汁饮料", Decimal("45.00"), 0.98),
    ProductSeed("食品饮料", "黑巧克力", Decimal("55.00"), 0.78),
    ProductSeed("美妆个护", "氨基酸洗面奶", Decimal("89.00"), 1.18),
    ProductSeed("美妆个护", "保湿面霜", Decimal("159.00"), 1.02),
    ProductSeed("美妆个护", "洗发水", Decimal("69.00"), 1.16),
    ProductSeed("美妆个护", "护手霜", Decimal("39.00"), 1.10),
    ProductSeed("美妆个护", "口红", Decimal("129.00"), 0.96),
    ProductSeed("美妆个护", "防晒霜", Decimal("119.00"), 1.08),
    ProductSeed("美妆个护", "身体乳", Decimal("79.00"), 0.86),
    ProductSeed("美妆个护", "电动牙刷", Decimal("259.00"), 0.80),
]


def money(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def write_csv(path: Path, headers: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)


def weighted_choice(items: list[tuple[str, float]]) -> str:
    names = [item[0] for item in items]
    weights = [item[1] for item in items]
    return random.choices(names, weights=weights, k=1)[0]


def random_date(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, (end - start).days))


def build_users() -> list[dict[str, object]]:
    users: list[dict[str, object]] = []
    start = date(2023, 7, 1)
    end = date(2024, 12, 31)
    for user_id in range(1, 301):
        register_date = random_date(start, end)
        users.append(
            {
                "user_id": user_id,
                "user_name": f"用户{user_id:03d}",
                "gender": random.choice(["男", "女"]),
                "age": random.randint(18, 55),
                "region": weighted_choice(REGIONS),
                "register_date": register_date.isoformat(),
            }
        )
    return users


def build_products() -> list[dict[str, object]]:
    products: list[dict[str, object]] = []
    for product_id, seed in enumerate(PRODUCT_SEEDS, start=1):
        price_factor = Decimal(str(random.uniform(0.94, 1.06)))
        products.append(
            {
                "product_id": product_id,
                "product_name": seed.name,
                "category": seed.category,
                "brand": random.choice(BRANDS),
                "price": money(seed.base_price * price_factor),
                "popularity": f"{seed.popularity:.2f}",
            }
        )
    return products


def build_orders_and_items(
    users: list[dict[str, object]], products: list[dict[str, object]]
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    orders: list[dict[str, object]] = []
    items: list[dict[str, object]] = []
    product_by_id = {int(product["product_id"]): product for product in products}
    product_weights = [
        (int(product["product_id"]), float(product["popularity"])) for product in products
    ]

    order_id = 1
    item_id = 1
    monthly_base_orders = {
        1: 55,
        2: 48,
        3: 61,
        4: 64,
        5: 70,
        6: 88,
        7: 66,
        8: 68,
        9: 72,
        10: 76,
        11: 104,
        12: 92,
    }

    for month in range(1, 13):
        order_count = monthly_base_orders[month] + random.randint(-5, 5)
        month_start = date(2024, month, 1)
        month_end = date(2024, month + 1, 1) - timedelta(days=1) if month < 12 else date(2024, 12, 31)
        for _ in range(order_count):
            user = random.choice(users)
            order_date = random_date(month_start, month_end)
            status = random.choices(
                ["已完成", "已取消", "已退款"],
                weights=[0.89, 0.07, 0.04],
                k=1,
            )[0]
            line_count = random.choices([1, 2, 3, 4], weights=[0.52, 0.29, 0.14, 0.05], k=1)[0]
            selected_product_ids = random.choices(
                [pid for pid, _ in product_weights],
                weights=[weight for _, weight in product_weights],
                k=line_count,
            )
            total_amount = Decimal("0.00")
            order_item_rows: list[dict[str, object]] = []
            for product_id in selected_product_ids:
                product = product_by_id[product_id]
                base_price = Decimal(str(product["price"]))
                quantity = random.choices([1, 2, 3, 4], weights=[0.68, 0.22, 0.08, 0.02], k=1)[0]
                if product["category"] in ["食品饮料", "美妆个护"] and random.random() < 0.18:
                    quantity += 1
                discount = Decimal(str(random.uniform(0.86, 1.00)))
                if month in [6, 11, 12]:
                    discount = Decimal(str(random.uniform(0.80, 0.96)))
                unit_price = base_price * discount
                rounded_unit_price = unit_price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                amount = rounded_unit_price * Decimal(quantity)
                total_amount += amount
                order_item_rows.append(
                    {
                        "item_id": item_id,
                        "order_id": order_id,
                        "product_id": product_id,
                        "quantity": quantity,
                        "unit_price": money(rounded_unit_price),
                        "amount": money(amount),
                    }
                )
                item_id += 1

            if status != "已完成":
                total_amount = total_amount * Decimal("0.00")
                for row in order_item_rows:
                    row["amount"] = "0.00"

            orders.append(
                {
                    "order_id": order_id,
                    "user_id": user["user_id"],
                    "order_date": order_date.isoformat(),
                    "total_amount": money(total_amount),
                    "status": status,
                    "region": user["region"],
                }
            )
            items.extend(order_item_rows)
            order_id += 1

    return orders, items


def sql_value(value: object) -> str:
    if isinstance(value, int):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def create_insert_statements(table: str, headers: list[str], rows: list[dict[str, object]]) -> list[str]:
    statements: list[str] = []
    batch_size = 100
    column_sql = ", ".join(f"`{header}`" for header in headers)
    for offset in range(0, len(rows), batch_size):
        batch = rows[offset : offset + batch_size]
        values = []
        for row in batch:
            values.append("(" + ", ".join(sql_value(row[header]) for header in headers) + ")")
        statements.append(f"INSERT INTO `{table}` ({column_sql}) VALUES\n" + ",\n".join(values) + ";")
    return statements


def write_mysql_sql(
    users: list[dict[str, object]],
    products: list[dict[str, object]],
    orders: list[dict[str, object]],
    items: list[dict[str, object]],
) -> None:
    path = OUTPUT_DIR / "mysql_demo_ecommerce.sql"
    parts = [
        "-- ChatBI 电商销售演示数据集",
        "-- 导入方式示例：mysql -u root -p shipment_data < mysql_demo_ecommerce.sql",
        "SET NAMES utf8mb4;",
        "SET FOREIGN_KEY_CHECKS = 0;",
        "DROP TABLE IF EXISTS `demo_order_items`;",
        "DROP TABLE IF EXISTS `demo_orders`;",
        "DROP TABLE IF EXISTS `demo_products`;",
        "DROP TABLE IF EXISTS `demo_users`;",
        "SET FOREIGN_KEY_CHECKS = 1;",
        """
CREATE TABLE `demo_users` (
  `user_id` INT PRIMARY KEY,
  `user_name` VARCHAR(50) NOT NULL,
  `gender` VARCHAR(10) NOT NULL,
  `age` INT NOT NULL,
  `region` VARCHAR(20) NOT NULL,
  `register_date` DATE NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
""".strip(),
        """
CREATE TABLE `demo_products` (
  `product_id` INT PRIMARY KEY,
  `product_name` VARCHAR(80) NOT NULL,
  `category` VARCHAR(30) NOT NULL,
  `brand` VARCHAR(30) NOT NULL,
  `price` DECIMAL(10,2) NOT NULL,
  `popularity` DECIMAL(4,2) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
""".strip(),
        """
CREATE TABLE `demo_orders` (
  `order_id` INT PRIMARY KEY,
  `user_id` INT NOT NULL,
  `order_date` DATE NOT NULL,
  `total_amount` DECIMAL(12,2) NOT NULL,
  `status` VARCHAR(20) NOT NULL,
  `region` VARCHAR(20) NOT NULL,
  INDEX `idx_demo_orders_date` (`order_date`),
  INDEX `idx_demo_orders_region` (`region`),
  CONSTRAINT `fk_demo_orders_user` FOREIGN KEY (`user_id`) REFERENCES `demo_users` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
""".strip(),
        """
CREATE TABLE `demo_order_items` (
  `item_id` INT PRIMARY KEY,
  `order_id` INT NOT NULL,
  `product_id` INT NOT NULL,
  `quantity` INT NOT NULL,
  `unit_price` DECIMAL(10,2) NOT NULL,
  `amount` DECIMAL(12,2) NOT NULL,
  INDEX `idx_demo_order_items_order` (`order_id`),
  INDEX `idx_demo_order_items_product` (`product_id`),
  CONSTRAINT `fk_demo_items_order` FOREIGN KEY (`order_id`) REFERENCES `demo_orders` (`order_id`),
  CONSTRAINT `fk_demo_items_product` FOREIGN KEY (`product_id`) REFERENCES `demo_products` (`product_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
""".strip(),
    ]
    parts.extend(create_insert_statements("demo_users", list(users[0].keys()), users))
    parts.extend(create_insert_statements("demo_products", list(products[0].keys()), products))
    parts.extend(create_insert_statements("demo_orders", list(orders[0].keys()), orders))
    parts.extend(create_insert_statements("demo_order_items", list(items[0].keys()), items))
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8")


def monthly_summary(orders: list[dict[str, object]]) -> list[dict[str, object]]:
    result: dict[str, dict[str, Decimal | int]] = {}
    for order in orders:
        if order["status"] != "已完成":
            continue
        month = str(order["order_date"])[:7]
        bucket = result.setdefault(month, {"orders": 0, "sales": Decimal("0.00")})
        bucket["orders"] = int(bucket["orders"]) + 1
        bucket["sales"] = Decimal(str(bucket["sales"])) + Decimal(str(order["total_amount"]))
    return [
        {
            "month": month,
            "completed_orders": values["orders"],
            "sales_amount": money(Decimal(str(values["sales"]))),
        }
        for month, values in sorted(result.items())
    ]


def write_docs(
    users: list[dict[str, object]],
    products: list[dict[str, object]],
    orders: list[dict[str, object]],
    items: list[dict[str, object]],
) -> None:
    data_dictionary = """
# ChatBI 电商销售演示数据字典

## 数据集说明

本数据集用于毕业答辩中的 ChatBI 系统功能演示，主题为“电商平台销售分析”。数据覆盖 2024 年全年，包含用户、商品、订单和订单明细四类业务数据。数据为模拟业务数据，仅用于展示自然语言查询、SQL 生成、数据库查询和图表展示流程，不代表真实线上经营数据。

## 表结构

### demo_users：用户表

| 字段 | 类型 | 含义 |
|---|---|---|
| user_id | INT | 用户编号 |
| user_name | VARCHAR | 用户名称 |
| gender | VARCHAR | 性别 |
| age | INT | 年龄 |
| region | VARCHAR | 用户所在地区 |
| register_date | DATE | 注册日期 |

### demo_products：商品表

| 字段 | 类型 | 含义 |
|---|---|---|
| product_id | INT | 商品编号 |
| product_name | VARCHAR | 商品名称 |
| category | VARCHAR | 商品分类 |
| brand | VARCHAR | 品牌 |
| price | DECIMAL | 商品标价 |
| popularity | DECIMAL | 模拟热度系数，用于生成演示数据 |

### demo_orders：订单表

| 字段 | 类型 | 含义 |
|---|---|---|
| order_id | INT | 订单编号 |
| user_id | INT | 下单用户编号 |
| order_date | DATE | 下单日期 |
| total_amount | DECIMAL | 订单总金额 |
| status | VARCHAR | 订单状态，包括已完成、已取消、已退款 |
| region | VARCHAR | 订单所属地区 |

### demo_order_items：订单明细表

| 字段 | 类型 | 含义 |
|---|---|---|
| item_id | INT | 订单明细编号 |
| order_id | INT | 订单编号 |
| product_id | INT | 商品编号 |
| quantity | INT | 购买数量 |
| unit_price | DECIMAL | 实际成交单价 |
| amount | DECIMAL | 明细成交金额 |

## 表关系

- demo_orders.user_id 关联 demo_users.user_id
- demo_order_items.order_id 关联 demo_orders.order_id
- demo_order_items.product_id 关联 demo_products.product_id

## 答辩说明建议

为展示系统在 BI 分析场景中的应用效果，本文构建了电商销售示例数据集。用户通过自然语言提出业务分析问题后，系统自动生成 SQL 查询语句，从数据库中获取统计结果，并将结果以折线图、柱状图等形式展示，从而验证系统从自然语言输入到数据可视化输出的完整流程。
""".strip()

    questions = """
# ChatBI 答辩演示问题序列

## 推荐主线

这组问题按“整体趋势 -> 分类对比 -> 商品排行 -> 地区分析 -> 用户增长”的 BI 分析顺序设计，适合在答辩 PPT 或现场演示中使用。

## 重点演示问题

1. 统计 2024 年每个月的销售额变化趋势
2. 统计 2024 年每个月的订单数量变化趋势
3. 对比 2024 年各商品分类每个月的销售额变化趋势
4. 查询 2024 年销售额最高的前 10 个商品
5. 统计 2024 年不同地区的销售额占比
6. 查询 2024 年各地区每个月的销售额变化趋势
7. 统计 2024 年每个月新增用户数量
8. 统计 2024 年每个月的平均客单价变化趋势
9. 查询 2024 年销量最高的前 10 个商品
10. 统计 2024 年不同商品分类的订单数量

## PPT 最推荐展示的 3 个用例

### 用例一：月度销售额趋势分析

自然语言问题：

```text
统计 2024 年每个月的销售额变化趋势
```

建议图表：折线图。

说明重点：展示系统可以完成时间维度上的经营指标趋势分析。

参考 SQL：

```sql
SELECT DATE_FORMAT(order_date, '%Y-%m') AS month,
       SUM(total_amount) AS sales_amount
FROM demo_orders
WHERE YEAR(order_date) = 2024
  AND status = '已完成'
GROUP BY DATE_FORMAT(order_date, '%Y-%m')
ORDER BY month;
```

### 用例二：商品分类销售额趋势对比

自然语言问题：

```text
对比 2024 年各商品分类每个月的销售额变化趋势
```

建议图表：多折线图。

说明重点：展示系统可以同时按时间和商品分类两个维度进行聚合分析。

参考 SQL：

```sql
SELECT DATE_FORMAT(o.order_date, '%Y-%m') AS month,
       p.category,
       SUM(oi.amount) AS sales_amount
FROM demo_orders o
JOIN demo_order_items oi ON o.order_id = oi.order_id
JOIN demo_products p ON oi.product_id = p.product_id
WHERE YEAR(o.order_date) = 2024
  AND o.status = '已完成'
GROUP BY DATE_FORMAT(o.order_date, '%Y-%m'), p.category
ORDER BY month, p.category;
```

### 用例三：商品销售额排行榜

自然语言问题：

```text
查询 2024 年销售额最高的前 10 个商品
```

建议图表：柱状图或表格。

说明重点：展示系统可以完成排序、聚合和 TopN 分析。

参考 SQL：

```sql
SELECT p.product_name,
       p.category,
       SUM(oi.amount) AS sales_amount
FROM demo_orders o
JOIN demo_order_items oi ON o.order_id = oi.order_id
JOIN demo_products p ON oi.product_id = p.product_id
WHERE YEAR(o.order_date) = 2024
  AND o.status = '已完成'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY sales_amount DESC
LIMIT 10;
```

## 答辩表述

```text
该演示数据集为模拟电商销售数据，主要用于验证系统功能流程。系统通过自然语言问题自动生成 SQL，完成数据库查询，并将结果转化为图表展示。演示重点是系统功能闭环，而不是线上真实运营数据。
```
""".strip()

    import_guide = f"""
# 导入说明

## 文件说明

| 文件 | 作用 |
|---|---|
| demo_users.csv | 用户表数据 |
| demo_products.csv | 商品表数据 |
| demo_orders.csv | 订单表数据 |
| demo_order_items.csv | 订单明细表数据 |
| mysql_demo_ecommerce.sql | MySQL 建表和导入脚本 |
| data_dictionary.md | 数据字典 |
| demo_questions.md | 答辩演示问题序列 |

## 推荐导入方式

如果你的 ChatBI 当前主数据源仍使用 `application.yml` 中的默认配置，数据库名是 `shipment_data`，可以执行：

```powershell
mysql -u root -p shipment_data < docs\\demo\\ecommerce_dataset\\mysql_demo_ecommerce.sql
```

如果你的数据库名不是 `shipment_data`，请把命令中的数据库名换成你的实际业务数据库名。

## 构建摘要

- 生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
- 随机种子：{RANDOM_SEED}
- 用户数：{len(users)}
- 商品数：{len(products)}
- 订单数：{len(orders)}
- 订单明细数：{len(items)}
- 时间范围：2024-01-01 至 2024-12-31
- 业务主题：电商销售分析

## 注意

该数据集是示例业务数据，不是线上真实数据。答辩时建议称为“电商销售示例数据集”或“模拟业务数据集”。
""".strip()

    (OUTPUT_DIR / "data_dictionary.md").write_text(data_dictionary + "\n", encoding="utf-8-sig")
    (OUTPUT_DIR / "demo_questions.md").write_text(questions + "\n", encoding="utf-8-sig")
    (OUTPUT_DIR / "README.md").write_text(import_guide + "\n", encoding="utf-8-sig")


def main() -> None:
    random.seed(RANDOM_SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    users = build_users()
    products = build_products()
    orders, items = build_orders_and_items(users, products)

    write_csv(OUTPUT_DIR / "demo_users.csv", list(users[0].keys()), users)
    write_csv(OUTPUT_DIR / "demo_products.csv", list(products[0].keys()), products)
    write_csv(OUTPUT_DIR / "demo_orders.csv", list(orders[0].keys()), orders)
    write_csv(OUTPUT_DIR / "demo_order_items.csv", list(items[0].keys()), items)
    write_csv(
        OUTPUT_DIR / "monthly_sales_summary.csv",
        ["month", "completed_orders", "sales_amount"],
        monthly_summary(orders),
    )
    write_mysql_sql(users, products, orders, items)
    write_docs(users, products, orders, items)

    print(f"Generated demo dataset in {OUTPUT_DIR}")
    print(f"users={len(users)} products={len(products)} orders={len(orders)} order_items={len(items)}")


if __name__ == "__main__":
    main()
