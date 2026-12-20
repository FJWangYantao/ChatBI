#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Build the 114-question Text2SQL benchmark skeleton.

The output intentionally leaves ground_truth_sql empty. Step 2.2 fills it after
running Full ChatBI and manual SQL review.
"""

from __future__ import annotations

import json
from pathlib import Path


OUT = Path(__file__).with_name("questions.jsonl")


QUESTIONS = [
    (
        "基础总量与时间口径",
        "easy",
        [
            ("2024年4月所有产品的出货量一共多少？", ["2024年4月", "出货量"]),
            ("23财年消费NB 后半年一共出了多少货？", ["23财年", "消费NB", "后半年", "出货量"]),
            ("FY23全年所有产品的出货量", ["FY23", "出货量"]),
            ("2024年第一季度所有NB产品的出货量多少", ["2024年第一季度", "NB", "出货量"]),
            ("FY21全年所有产品的出货量是多少？", ["FY21", "出货量"]),
            ("FY22Q4所有产品总出货量是多少？", ["FY22Q4", "出货量"]),
            ("2023年10月所有产品的出货量是多少？", ["2023年10月", "出货量"]),
            ("FY24上半年所有产品的出货量是多少？", ["FY24", "上半年", "出货量"]),
            ("2025年1月所有NB产品的总出货量是多少？", ["2025年1月", "NB", "出货量"]),
            ("FY23每个财季的出货量分别是多少？", ["FY23", "财季", "出货量"]),
        ],
    ),
    (
        "产品/系列/生命周期/SS/EOL",
        "medium",
        [
            ("IPS5 16IRL8 整个lifecycle一共出了多少", ["IPS5", "Lifecycle", "出货量"]),
            ("IPS5 16IRL8 SS的前三个月一共出了多少", ["IPS5", "SS", "出货量"]),
            ("G80 NB 所有产品以及EOL 之后还有出货产品list, EOL 之后出货的by Q vol", ["G80", "NB", "EOL", "by Q", "Vol"]),
            ("LOQ 70代，80代，90代SS之后分季度的出货总量", ["LOQ", "70代", "80代", "90代", "SS", "分季度", "出货量"]),
            ("LOQ 15IRX9 整个生命周期总出货量是多少？", ["LOQ", "Lifecycle", "出货量"]),
            ("Yoga Pro 9 Gen 90 从SS开始每个月的出货量是多少？", ["Yoga Pro", "Gen90", "SS", "每月", "出货量"]),
            ("IdeaPad Pro 5 14IRH8 在EOL前一个季度的出货量是多少？", ["IdeaPad Pro 5", "EOL", "季度", "出货量"]),
            ("IPS3 15IAH8 SS后的前两个财季出货量是多少？", ["IPS3", "SS", "财季", "出货量"]),
            ("YGS7 14IMH9 从SS到FY24Q4累计出了多少货？", ["YGS7", "SS", "FY24Q4", "出货量"]),
            ("LOQ 90代在EOL之后是否仍有出货？", ["LOQ", "90代", "EOL", "出货量"]),
        ],
    ),
    (
        "分组统计/月季度明细",
        "medium",
        [
            ("从2024年4月到2024年9月，Yoga Pro 9 Gen 90 NA 每个月的出货量是多少？", ["2024年4月", "2024年9月", "Yoga Pro", "NA", "每月", "出货量"]),
            ("FY23/24年Q3的LOQ 15IRX9每个月的出货", ["FY23/24", "Q3", "LOQ", "每月", "出货量"]),
            ("IPS3 15IAH8 平均每个季度的出货量", ["IPS3", "季度", "出货量"]),
            ("LOQ 在FY23每个季度的出货量以及全年总量", ["LOQ", "FY23", "季度", "出货量"]),
            ("FY24每个月所有产品的出货量是多少？", ["FY24", "每月", "出货量"]),
            ("2024年每个季度NB产品的出货量是多少？", ["2024年", "季度", "NB", "出货量"]),
            ("FY23Q1到FY24Q1各季度总出货量是多少？", ["FY23Q1", "FY24Q1", "季度", "出货量"]),
            ("2023年下半年每个月的消费NB出货量是多少？", ["2023年下半年", "消费NB", "每月", "出货量"]),
        ],
    ),
    (
        "配置/属性维度",
        "medium",
        [
            ("S3 intel 平台和AMD平台 23财年分别出货多少？", ["S3", "Intel", "AMD", "23财年", "出货量"]),
            ("S3 intel 平台I3、I5、I7 23财年的出货量分别是多少？", ["S3", "Intel", "I3", "I5", "I7", "23财年", "出货量"]),
            ("FY23全年OLED的每个季度的出货量", ["FY23", "OLED", "季度", "出货量"]),
            ("C990 2024.2-2025.1 2.8K/4K 屏配置出货总量分别是多少", ["C990", "2024.2-2025.1", "2.8K", "4K", "出货量"]),
            ("FY24 Intel I7产品的出货量是多少？", ["FY24", "Intel", "I7", "出货量"]),
            ("FY23 AMD R7平台各产品系列的出货量是多少？", ["FY23", "AMD", "R7", "出货量"]),
            ("2024年OLED和IPS面板产品出货量对比如何？", ["2024年", "OLED", "IPS", "出货量", "对比"]),
            ("FY24Q1 16寸产品的出货量是多少？", ["FY24Q1", "16寸", "出货量"]),
            ("FY23 Raptor Lake平台每个季度出货量是多少？", ["FY23", "Raptor Lake", "季度", "出货量"]),
            ("FY24 4K屏产品按CPU_VENDOR分组的出货量是多少？", ["FY24", "4K", "CPU_VENDOR", "出货量"]),
        ],
    ),
    (
        "ODM/工厂维度",
        "medium",
        [
            ("2024年4月LCFC 的出货了多少？", ["2024年4月", "LCFC", "出货量"]),
            ("2023年Compal的总出货量是多少", ["2023年", "Compal", "出货量"]),
            ("FY23财年各家ODM的出货量及排名情况？", ["FY23", "ODM", "排名", "出货量"]),
            ("FY23每个月所有消费ODM的出货量", ["FY23", "每月", "消费", "ODM", "出货量"]),
            ("FY24Q1 LCFC和Compal出货量对比如何？", ["FY24Q1", "LCFC", "Compal", "对比", "出货量"]),
            ("FY23 Wistron按产品系列的出货量是多少？", ["FY23", "Wistron", "产品系列", "出货量"]),
            ("2024年Quanta每个季度的出货量是多少？", ["2024年", "Quanta", "季度", "出货量"]),
            ("FY24各ODM的出货量占比是多少？", ["FY24", "ODM", "占比", "出货量"]),
        ],
    ),
    (
        "Geo/国家/区域维度",
        "medium",
        [
            ("FY23 各个Geo的出货情况", ["FY23", "GEO", "出货量"]),
            ("FY24Q1在日本的出货情况", ["FY24Q1", "日本", "出货量"]),
            ("FY23 EMEA的出货量", ["FY23", "EMEA", "出货量"]),
            ("S3产品在23财年哪个Geo出货量最大？占整个出货量比例多少？", ["S3", "23财年", "GEO", "占比", "出货量"]),
            ("FY24 NA区域所有产品的出货量是多少？", ["FY24", "NA", "出货量"]),
            ("2023年PRC每个季度的出货量是多少？", ["2023年", "PRC", "季度", "出货量"]),
            ("FY23 AP India 的LOQ出货量是多少？", ["FY23", "AP India", "LOQ", "出货量"]),
            ("FY24各GEO的消费NB出货量分布如何？", ["FY24", "GEO", "消费NB", "分布", "出货量"]),
        ],
    ),
    (
        "复杂交叉维度 ODM+Geo+产品",
        "hard",
        [
            ("FY23Q3 Compal 的出货到EMEA", ["FY23Q3", "Compal", "EMEA", "出货量"]),
            ("FY23Q2  IPS3 的出货到AP India 的量是多少？", ["FY23Q2", "IPS3", "AP India", "出货量"]),
            ("FY24 IPS5 Gen90 的产品从各个ODM到PRC的出货情况", ["FY24", "IPS5", "Gen90", "ODM", "PRC", "出货量"]),
            ("FY21-FY23 LCFC  Yoga S 出货到 NA US 的出货量如何？", ["FY21", "FY23", "LCFC", "Yoga S", "NA", "US", "出货量"]),
            ("FY24Q1 LCFC 的LOQ产品到NA的出货量是多少？", ["FY24Q1", "LCFC", "LOQ", "NA", "出货量"]),
            ("FY23 Compal 的Yoga Pro产品到EMEA每季度出货量是多少？", ["FY23", "Compal", "Yoga Pro", "EMEA", "季度", "出货量"]),
            ("FY24 Wistron 的IPS3产品到AP India每月出货量是多少？", ["FY24", "Wistron", "IPS3", "AP India", "每月", "出货量"]),
            ("FY23Q4 Quanta 的C990产品到PRC的出货量是多少？", ["FY23Q4", "Quanta", "C990", "PRC", "出货量"]),
            ("FY24 LCFC 的IdeaPad Pro 5 到NA和EMEA的出货量分别是多少？", ["FY24", "LCFC", "IdeaPad Pro 5", "NA", "EMEA", "出货量"]),
            ("FY23各ODM到JP的OLED产品出货量排名如何？", ["FY23", "ODM", "JP", "OLED", "排名", "出货量"]),
        ],
    ),
    (
        "对比/同比/差异分析",
        "hard",
        [
            ("FY23 消费NB 出货与FY22年相比如何？", ["FY23", "FY22", "消费NB", "对比", "出货量"]),
            ("2023年上半年与下半年的出货量对比如何", ["2023年上半年", "下半年", "对比", "出货量"]),
            ("FY23年与FY24年第一季度的Intel和AMD产品出货量对比如何", ["FY23", "FY24", "第一季度", "Intel", "AMD", "对比", "出货量"]),
            ("FY23Q2  IPS3 LCFC 的出货到AP  India 与FY22 的对比如何？", ["FY23Q2", "IPS3", "LCFC", "AP India", "FY22", "对比", "出货量"]),
            ("FY24Q1和FY23Q1 LOQ出货量同比变化是多少？", ["FY24Q1", "FY23Q1", "LOQ", "同比", "出货量"]),
            ("2024年Q1与Q2 OLED产品出货差异是多少？", ["2024年Q1", "Q2", "OLED", "差异", "出货量"]),
            ("FY23 Intel和AMD平台出货量差距是多少？", ["FY23", "Intel", "AMD", "差异", "出货量"]),
            ("FY24 NA和EMEA区域出货量对比如何？", ["FY24", "NA", "EMEA", "对比", "出货量"]),
        ],
    ),
    (
        "趋势分析",
        "hard",
        [
            ("FY21~FY23年出货的变化趋势", ["FY21", "FY23", "趋势", "出货量"]),
            ("2023年上半年每月的出货量趋势如何", ["2023年上半年", "每月", "趋势", "出货量"]),
            ("FY21至FY23年Intel产品的比例变化趋势如何", ["FY21", "FY23", "Intel", "比例", "趋势"]),
            ("从SS开始，IPS590 各月份出货情况", ["SS", "IPS590", "每月", "出货量"]),
            ("FY22到FY24 LOQ每个季度出货量趋势如何？", ["FY22", "FY24", "LOQ", "季度", "趋势", "出货量"]),
            ("FY23 Yoga Pro在各GEO的月度出货趋势如何？", ["FY23", "Yoga Pro", "GEO", "月度", "趋势", "出货量"]),
            ("2024年C990 2.8K和4K配置月度趋势如何？", ["2024年", "C990", "2.8K", "4K", "月度", "趋势"]),
            ("FY24 AMD平台每个财月的出货变化趋势如何？", ["FY24", "AMD", "财月", "趋势", "出货量"]),
        ],
    ),
    (
        "占比/Mix/分布/贡献",
        "medium",
        [
            ("FY23/24年Q3各个FF的出货量和占比", ["FY23/24", "Q3", "FF", "占比", "出货量"]),
            ("FY24全年各个产品的出货量和占比", ["FY24", "产品", "占比", "出货量"]),
            ("FY24年Q1的ODM出货量分布如何", ["FY24", "Q1", "ODM", "分布", "出货量"]),
            ("2023年 IPS5在Japan的出货占AP的比例", ["2023年", "IPS5", "Japan", "AP", "比例", "出货量"]),
            ("FY23 Intel和AMD平台出货mix是多少？", ["FY23", "Intel", "AMD", "Mix", "出货量"]),
            ("FY24 OLED产品在所有产品中的出货占比是多少？", ["FY24", "OLED", "占比", "出货量"]),
            ("FY23各GEO对总出货量的贡献是多少？", ["FY23", "GEO", "贡献", "出货量"]),
            ("FY24 LOQ在Gaming品类中的出货占比是多少？", ["FY24", "LOQ", "Gaming", "占比", "出货量"]),
        ],
    ),
    (
        "排名/最大最小/列表/存在性",
        "medium",
        [
            ("从2024年4月到2024年9月，Yoga Pro 9 Gen 90 哪个CPU 的出货量最大？", ["2024年4月", "2024年9月", "Yoga Pro", "CPU", "最大", "出货量"]),
            ("Yoga 6xx在2024年有出货吗", ["Yoga", "2024年", "出货量"]),
            ("如下20个MTM的中出过货的mtm有什么：MTM1,MTM2,MTM3,MTM4,MTM5,MTM6,MTM7,MTM8,MTM9,MTM10,MTM11,MTM12,MTM13,MTM14,MTM15,MTM16,MTM17,MTM18,MTM19,MTM20", ["MTM", "出货量"]),
            ("2023年出货量排前3的ODM 是哪些？", ["2023年", "ODM", "排名", "出货量"]),
            ("FY24出货量最高的5个产品是什么？", ["FY24", "排名", "产品", "出货量"]),
            ("FY23哪个GEO出货量最小？", ["FY23", "GEO", "最小", "出货量"]),
            ("FY24Q1是否有Compal到JP的出货记录？", ["FY24Q1", "Compal", "JP", "出货量"]),
            ("FY23 OLED出货量排名前3的产品系列是什么？", ["FY23", "OLED", "排名", "产品系列", "出货量"]),
        ],
    ),
    (
        "特殊指标/Forecast-Order/阈值",
        "hard",
        [
            ("YGS7 14IMH9 截止目前byGeo出货总量，是否已经出到100K, 在几月份达成了出货总量100K", ["YGS7", "by GEO", "出货量", "100K"]),
            ("从2024年4月到2024年9月，Yoga Pro 9 Gen 90 各个月份出货量和forecast的对比", ["2024年4月", "2024年9月", "Yoga Pro", "每月", "出货量", "Forecast", "对比"]),
            ("从2024年4月到2024年9月，Yoga Pro 9 Gen 90 各个月份order和forecast的对比", ["2024年4月", "2024年9月", "Yoga Pro", "Order", "Forecast", "对比"]),
            ("从2024年4月到2024年9月, Yoga Pro 9 Gen 90 NA 每周forecast的变化趋势", ["2024年4月", "2024年9月", "Yoga Pro", "NA", "WeeklyForecast", "趋势"]),
            ("FY24Q1各ODM的forecast与实际出货差异是多少？", ["FY24Q1", "ODM", "Forecast", "出货量", "差异"]),
            ("FY23 LOQ订单量是否高于出货量？差异是多少？", ["FY23", "LOQ", "Order", "出货量", "差异"]),
            ("FY24每个月Forecast达成率最高的产品系列是什么？", ["FY24", "每月", "Forecast", "达成率", "产品系列"]),
            ("FY23Q3 WeeklyForecast最高的一周对应哪些产品？", ["FY23Q3", "WeeklyForecast", "排名", "产品"]),
        ],
    ),
    (
        "空结果/边界条件",
        "easy",
        [
            ("FY24Q1 火星区域的LOQ出货量是多少？", ["FY24Q1", "LOQ", "出货量"]),
            ("2030年所有产品的出货量是多少？", ["2030年", "出货量"]),
            ("FY21 Qualcomm OLED C990的出货量是多少？", ["FY21", "Qualcomm", "OLED", "C990", "出货量"]),
            ("FY24Q4 不存在ODM的出货量是多少？", ["FY24Q4", "ODM", "出货量"]),
        ],
    ),
    (
        "模糊口径澄清",
        "easy",
        [
            ("FY23情况怎么样？", ["FY23"]),
            ("最近表现最好的产品是什么？", ["最近", "产品", "排名"]),
            ("帮我看一下LOQ", ["LOQ"]),
            ("2024年哪个区域最好？", ["2024年", "区域", "排名"]),
            ("forecast准不准？", ["Forecast"]),
            ("订单和出货差很多吗？", ["Order", "出货量", "差异"]),
        ],
    ),
]


def main() -> None:
    rows = []
    qid = 1
    for category, default_difficulty, questions in QUESTIONS:
        for question, expected_terms in questions:
            difficulty = default_difficulty
            rows.append(
                {
                    "id": f"Q{qid:03d}",
                    "category": category,
                    "difficulty": difficulty,
                    "question": question,
                    "ground_truth_sql": "",
                    "alternative_sqls": [],
                    "expected_cols": [],
                    "order_sensitive": False,
                    "expected_mcp_terms": expected_terms,
                    "notes": "",
                }
            )
            qid += 1

    if len(rows) != 114:
        raise RuntimeError(f"Expected 114 questions, got {len(rows)}")

    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    print(f"Wrote {len(rows)} questions to {OUT}")


if __name__ == "__main__":
    main()
