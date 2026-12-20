# statshipmentboxai 中文数据字典

表：`shipment_data.statshipmentboxai`

用途：按产品、区域、代工厂、配置和月份记录出货事实数据。Text2SQL 评测默认只查这一张表。

数据集规则：`tests/benchmark/statshipmentboxai_seed.sql` 是冻结的 benchmark 数据集 SQL。正常评测和后端启动不重新生成数据；只有主动重建数据集时才运行 `scripts/generate_shipment_seed.py --overwrite`。一旦重建 seed 数据，所有 ground truth SQL 和 expected results 必须同步作废重建。

## 时间字段

| 字段 | 含义 | 示例 |
|---|---|---|
| `Year` | 自然年 | `2024` |
| `Month` | 自然月，1-12 | `4` |
| `Quarter` | 自然季度，1-4 | `2` |
| `FiscalYear` | 财年。联想口径为每年 4 月至次年 3 月 | `2023` 表示 2023-04 到 2024-03 |
| `FiscalMonth` | 财月，4 月为 1，次年 3 月为 12 | `1` |
| `FiscalQuarter` | 财季，FQ1=4-6 月，FQ2=7-9 月，FQ3=10-12 月，FQ4=1-3 月 | `3` |

查询规则：用户提到 FY/财年/财季时优先使用 `FiscalYear/FiscalMonth/FiscalQuarter`；用户提到自然年/月/季度时使用 `Year/Month/Quarter`。

## 生命周期维表

生命周期相关问题必须同时查询出货事实表 `statshipmentboxai` 和产品生命周期维表 `dim_product_lifecycle`。

`statshipmentboxai` 记录每个产品在不同月份的实际出货、forecast 和订单事实；`dim_product_lifecycle` 记录每个产品的 SS/EOL 业务主数据。

EOL 不是最后一次 `Volume > 0` 的月份。EOL 是产品生命周期管理中的业务属性；EOL 后仍可能存在尾单、清库存或售后补货，所以不能仅从出货事实表可靠派生。

生命周期相关查询统一使用：

```sql
JOIN dim_product_lifecycle d
  ON s.PRODUCT_NAME = d.PRODUCT_NAME
```

标准序号表达式：

| 表达式 | 含义 | 用途 |
|---|---|---|
| `FiscalYear * 12 + FiscalMonth` | 财月序号 | SS/EOL 月份范围比较 |
| `FiscalYear * 4 + FiscalQuarter` | 财季序号 | EOL 前一个季度、SS 后前 N 个财季 |

标准查询模板：

```sql
-- SS 后 N 个月
(s.FiscalYear * 12 + s.FiscalMonth)
BETWEEN (d.SS_FiscalYear * 12 + d.SS_FiscalMonth)
    AND (d.SS_FiscalYear * 12 + d.SS_FiscalMonth + N - 1)

-- EOL 之后
d.EOL_FiscalYear IS NOT NULL
AND (s.FiscalYear * 12 + s.FiscalMonth)
    > (d.EOL_FiscalYear * 12 + d.EOL_FiscalMonth)

-- EOL 前一个季度
(s.FiscalYear * 4 + s.FiscalQuarter)
    = (d.EOL_FiscalYear * 4 + d.EOL_FiscalQuarter - 1)

-- 整个 lifecycle
(s.FiscalYear * 12 + s.FiscalMonth)
    >= (d.SS_FiscalYear * 12 + d.SS_FiscalMonth)
AND (
    d.EOL_FiscalYear IS NULL
    OR (s.FiscalYear * 12 + s.FiscalMonth)
       <= (d.EOL_FiscalYear * 12 + d.EOL_FiscalMonth)
)
```

`tests/benchmark/lifecycle_ground_truth.json` 是 `dim_product_lifecycle` 的审计镜像，用于人工复核 seed 数据；ground truth SQL 和 Agent SQL 都应优先 JOIN `dim_product_lifecycle`，不要硬编码 SS/EOL serial。

示例：

```sql
SELECT SUM(s.Volume) AS total_shipment_volume
FROM statshipmentboxai s
JOIN dim_product_lifecycle d
  ON s.PRODUCT_NAME = d.PRODUCT_NAME
WHERE s.PRODUCT_NAME = 'IPS5 16IRL8'
  AND (s.FiscalYear * 12 + s.FiscalMonth)
      >= (d.SS_FiscalYear * 12 + d.SS_FiscalMonth)
  AND (
      d.EOL_FiscalYear IS NULL
      OR (s.FiscalYear * 12 + s.FiscalMonth)
         <= (d.EOL_FiscalYear * 12 + d.EOL_FiscalMonth)
  );
```

## 产品字段

| 字段 | 含义 | 示例 |
|---|---|---|
| `PN` | 产品料号 | `PN1001` |
| `PRODUCT_ID` | 产品 ID | `1001` |
| `PRODUCT_NAME` | 产品完整名称或型号 | `IPS5 16IRL8` |
| `PRODUCT_GEN` | 产品代次 | `70`, `80`, `90` |
| `PRODUCT_BRAND` | 品牌 | `IdeaPad`, `Yoga`, `LOQ`, `Legion` |
| `PRODUCT_SERIES` | 产品系列 | `IdeaPad Slim 5`, `Yoga Pro`, `LOQ` |
| `PRODUCT_CATEGORY` | 产品大类 | `Consumer Notebook`, `Commercial Notebook` |
| `PRODUCT_CATEGORYSUB` | 子品类或形态 | `Ultraslim`, `Gaming`, `Convertible` |
| `PRODUCT_PFVENDOR` | ODM/代工厂 | `LCFC`, `Compal`, `Wistron`, `Quanta` |
| `PRODUCT_PFINFO` | 代工厂补充说明 | `Compal ODM` |
| `PRODUCT_SCREENSIZE` | 屏幕尺寸 | `14`, `15`, `16` |

## 区域字段

| 字段 | 含义 | 示例 |
|---|---|---|
| `GEO` | 销售区域或国家区域口径 | `NA`, `EMEA`, `AP`, `PRC`, `JP`, `AP India` |
| `SITE` | 出货或制造站点 | `Hefei`, `Compal` |

## CPU / GPU / Panel 字段

| 字段 | 含义 | 示例 |
|---|---|---|
| `CPU_VENDOR` | CPU 厂商 | `Intel`, `AMD`, `Qualcomm` |
| `CPU_SKU` | CPU SKU 描述 | `I7-Meteor Lake` |
| `CPU_PLATFORM` | CPU 平台代号 | `Raptor Lake`, `Meteor Lake`, `Hawk Point` |
| `CPU_GROUP` | CPU 档位 | `I3`, `I5`, `I7`, `R5`, `R7` |
| `CPU_CORE` | CPU 核心数描述 | `4C`, `8C` |
| `GPU_MKTNAME` | GPU 市场名称 | `RTX4060`, `Intel Iris Xe` |
| `GPU_TYPE` | 显卡类型 | `DIS`, `UMA` |
| `GPU_VRAM` | 显存 | `8GB`, `Shared` |
| `GPU_GROUP` | GPU 分组 | `NVIDIA RTX`, `Integrated` |
| `PANEL_ID` | 面板供应商或面板 ID | `EDO`, `BOE` |
| `PANEL_SIZE` | 面板尺寸 | `14`, `16` |
| `PANEL_RESOLUTION` | 分辨率 | `FHD`, `2.8K`, `4K` |
| `PANEL_REFRESHRATE` | 刷新率 | `60Hz`, `120Hz` |
| `PANEL_GAMUT` | 色域或面板技术关键词 | `OLED`, `IPS` |
| `PANEL_TYPE` | 面板类型 | `OLED`, `IPS` |
| `PANEL_ASPECT` | 屏幕比例 | `16:10` |

## 内存 / 存储 / 其他配置

`MEM1_*`、`MEM2_*` 表示内存容量、代际和类型；`HD1_*`、`HD2_*`、`HD3_*` 表示硬盘容量、接口、性能和技术；`WLAN_GEN`、`WLAN_SUPPLIER` 表示无线规格；`COLOR_ID`、`COLOR_NAME` 表示颜色。

## 度量字段

| 字段 | 含义 | 默认聚合 |
|---|---|---|
| `Volume` | 实际出货量，单位台 | `SUM(Volume)` |
| `Forecast` | 历史 forecast 快照，表示计划时刻的预测出货量；不是实时预测结果 | `SUM(Forecast)` |
| `OrderQty` | 历史订单量 | `SUM(OrderQty)` |
| `WeeklyForecast` | 月内按周 forecast 快照，JSON 数组，通常 4-5 个整数 | JSON 展开后按周分析 |

常用口径：用户说“出货量/出了多少货/vol/shipment”时使用 `Volume`；说“forecast/预测”时使用 `Forecast`；说“order/订单”时使用 `OrderQty`。
