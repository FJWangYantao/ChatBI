# Benchmark Ground Truth Conventions

本文档固定 `tests/benchmark/questions_main.jsonl` 的评测口径，避免业务等价 SQL 因单位、别名或输出形状漂移被误判。

## 占比、Mix、分布、贡献

- `mix` / `volume_mix`：默认返回 `0-1` 小数比例，列名统一为 `volume_mix`。
- `占比` / `比例` / `贡献` / `pct` / `percent` / `Percentage`：默认返回 `0-100` 百分比，并使用 `ROUND(..., 2)`，列名统一为 `share_pct`。
- `出货量和占比`：统一返回 `维度列, total_volume, share_pct`。
- 单一对象占比：统一返回一个指标列 `share_pct`。
- 分组总量列统一为 `total_volume`。
- 比较器仅在题目 `category = 占比/Mix/分布/贡献` 或 `notes` 标记 `ratio_equivalent=true` 时，允许 `0-1` 小数比例与 `0-100` 百分比等价。

## 对比、同比、差异

- `对比如何`：保留明细行，输出对比维度和 `total_volume`，例如 `label, total_volume` 或 `GEO, total_volume`。
- `差异`：默认后者减前者，例如 `Q2 - Q1`。
- `差距`：默认使用绝对值，例如 `ABS(Intel - AMD)`。
- `同比变化`：统一为 `(current - previous) / previous * 100`，输出 `0-100` 百分比并 `ROUND(..., 2)`。
- `差异/差距是多少`：只输出最终差值列，避免明细列造成形状冲突；分组差异保留必要分组维度和差值列。

## Forecast、Order、阈值

- `Forecast与实际出货差异`：统一为 `SUM(Forecast) - SUM(Volume)`。
- `Order与出货差异`：统一为 `SUM(OrderQty) - SUM(Volume)`。
- Forecast 达成率：统一为 `SUM(Volume) / SUM(Forecast)`，默认返回 `0-1` 小数比例。
- 阈值达成：按累计出货量首次达到阈值判断，阈值题保留达成标记和首次达成年月。

## WeeklyForecast

`WeeklyForecast` 固定为 JSON 数字数组，统一用以下模板展开：

```sql
JSON_TABLE(
  s.WeeklyForecast,
  '$[*]' COLUMNS (
    week_index FOR ORDINALITY,
    weekly_forecast INT PATH '$'
  )
) AS jt
```

`WeeklyForecast` 题不启用占比单位归一化，按展开后的列顺序和值严格比较。

## 财年表达

- `FY23/24`：统一使用 `FiscalYear IN (2023, 2024)`。
- 单一财年使用 `FiscalYear = YYYY`。
- 财季使用 `FiscalQuarter`，自然年季度使用 `Quarter`。
