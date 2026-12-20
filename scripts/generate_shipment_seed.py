#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Generate deterministic seed data for shipment_data.statshipmentboxai.

Default output is SQL INSERT statements. The script does not connect to MySQL
or delete existing data; load the generated SQL explicitly after review.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, TextIO


TABLE_NAME = "statshipmentboxai"
LIFECYCLE_TABLE_NAME = "dim_product_lifecycle"

COLUMNS = [
    "id",
    "GEO",
    "SITE",
    "PN",
    "PRODUCT_ID",
    "PRODUCT_NAME",
    "PRODUCT_GEN",
    "PRODUCT_BRAND",
    "PRODUCT_SERIES",
    "PRODUCT_CATEGORY",
    "PRODUCT_CATEGORYSUB",
    "PRODUCT_PFVENDOR",
    "PRODUCT_PFINFO",
    "PRODUCT_SCREENSIZE",
    "CPU_VENDOR",
    "CPU_SKU",
    "CPU_PLATFORM",
    "CPU_GROUP",
    "CPU_CORE",
    "GPU_MKTNAME",
    "GPU_TYPE",
    "GPU_VRAM",
    "GPU_GROUP",
    "PANEL_ID",
    "PANEL_SIZE",
    "PANEL_RESOLUTION",
    "PANEL_REFRESHRATE",
    "PANEL_GAMUT",
    "PANEL_TYPE",
    "PANEL_ASPECT",
    "MEM1_CAPACITY",
    "MEM1_GEN",
    "MEM1_TYPE",
    "MEM2_CAPACITY",
    "MEM2_GEN",
    "MEM2_TYPE",
    "HD1_CAPACITY",
    "HD1_PERFORMANCE",
    "HD1_INTERFACE",
    "HD1_TECH",
    "HD1_TYPE",
    "HD2_CAPACITY",
    "HD2_PERFORMANCE",
    "HD2_INTERFACE",
    "HD2_TECH",
    "HD2_TYPE",
    "HD3_CAPACITY",
    "HD3_PERFORMANCE",
    "HD3_INTERFACE",
    "HD3_TECH",
    "HD3_TYPE",
    "WLAN_GEN",
    "WLAN_SUPPLIER",
    "COLOR_ID",
    "COLOR_NAME",
    "Month",
    "Quarter",
    "Year",
    "FiscalMonth",
    "FiscalQuarter",
    "FiscalYear",
    "Volume",
    "Forecast",
    "OrderQty",
    "WeeklyForecast",
]

LIFECYCLE_COLUMNS = [
    "PRODUCT_NAME",
    "PN",
    "SS_FiscalYear",
    "SS_FiscalMonth",
    "SS_FiscalQuarter",
    "EOL_FiscalYear",
    "EOL_FiscalMonth",
    "EOL_FiscalQuarter",
]


@dataclass(frozen=True)
class Product:
    product_id: int
    pn: str
    name: str
    gen: str
    brand: str
    series: str
    category: str
    sub_category: str
    screen_size: str
    cpu_vendor: str
    cpu_group: str
    cpu_platform: str
    panel_resolution: str
    panel_gamut: str
    panel_type: str
    gpu_type: str
    base_volume: int
    ss_fy: int
    ss_fm: int
    eol_fy: int
    eol_fm: int


def build_products() -> list[Product]:
    specs = [
        ("IPS5 16IRL8", "8", "IdeaPad", "IdeaPad Slim 5", "Consumer Notebook", "Ultraslim", "16", "Intel", "I5", "Raptor Lake", "2.8K", "OLED", 980, 2023, 1, 2024, 2),
        ("IPS5 16IRL9", "9", "IdeaPad", "IdeaPad Slim 5", "Consumer Notebook", "Ultraslim", "16", "Intel", "I7", "Meteor Lake", "2.8K", "OLED", 1120, 2023, 3, 2024, 4),
        ("IPS3 15IAH8", "8", "IdeaPad", "IdeaPad Slim 3", "Consumer Notebook", "Ultraslim", "15", "Intel", "I3", "Alder Lake", "FHD", "IPS", 820, 2022, 4, 2024, 2),
        ("IPS3 15AMN8", "8", "IdeaPad", "IdeaPad Slim 3", "Consumer Notebook", "Ultraslim", "15", "AMD", "R5", "Mendocino", "FHD", "IPS", 760, 2022, 3, 2024, 1),
        ("LOQ 15IRX7", "70", "LOQ", "LOQ", "Consumer Notebook", "Gaming", "15", "Intel", "I5", "Alder Lake", "FHD", "IPS", 900, 2022, 2, 2023, 4),
        ("LOQ 15IRX8", "80", "LOQ", "LOQ", "Consumer Notebook", "Gaming", "15", "Intel", "I7", "Raptor Lake", "FHD", "IPS", 1280, 2023, 1, 2024, 3),
        ("LOQ 15IRX9", "90", "LOQ", "LOQ", "Consumer Notebook", "Gaming", "15", "Intel", "I7", "Raptor Lake HX", "FHD", "IPS", 1560, 2023, 3, 2024, 4),
        ("LOQ 15AHP9", "90", "LOQ", "LOQ", "Consumer Notebook", "Gaming", "15", "AMD", "R7", "Hawk Point", "FHD", "IPS", 1360, 2023, 4, 2024, 4),
        ("Yoga Pro 9 Gen 90", "90", "Yoga", "Yoga Pro", "Consumer Notebook", "Ultraslim", "14", "Intel", "I7", "Meteor Lake", "4K", "OLED", 980, 2023, 4, 2024, 4),
        ("Yoga Pro 7 Gen 90", "90", "Yoga", "Yoga Pro", "Consumer Notebook", "Ultraslim", "14", "AMD", "R7", "Phoenix", "2.8K", "OLED", 920, 2023, 3, 2024, 4),
        ("Yoga Slim 7 14IMH9", "90", "Yoga", "Yoga Slim", "Consumer Notebook", "Ultraslim", "14", "Intel", "I7", "Meteor Lake", "2.8K", "OLED", 860, 2023, 4, 2024, 4),
        ("YGS7 14IMH9", "90", "Yoga", "Yoga Slim", "Consumer Notebook", "Ultraslim", "14", "Intel", "I7", "Meteor Lake", "2.8K", "OLED", 840, 2023, 4, 2024, 4),
        ("Yoga 6 13ABR8", "80", "Yoga", "Yoga", "Consumer Notebook", "Convertible", "13", "AMD", "R5", "Barcelo", "FHD", "IPS", 620, 2022, 4, 2024, 1),
        ("C990 14IMH9", "90", "Yoga", "Yoga C", "Consumer Notebook", "Convertible", "14", "Intel", "I7", "Meteor Lake", "4K", "OLED", 540, 2024, 1, 2024, 4),
        ("C990 14AHP9", "90", "Yoga", "Yoga C", "Consumer Notebook", "Convertible", "14", "AMD", "R7", "Hawk Point", "2.8K", "OLED", 520, 2024, 1, 2024, 4),
        ("IdeaPad 1 15IGL7", "70", "IdeaPad", "IdeaPad 1", "Consumer Notebook", "Entry", "15", "Intel", "I3", "Jasper Lake", "FHD", "IPS", 480, 2021, 2, 2023, 4),
        ("IdeaPad Pro 5 14IRH8", "80", "IdeaPad", "IdeaPad Pro 5", "Consumer Notebook", "Ultraslim", "14", "Intel", "I7", "Raptor Lake", "2.8K", "OLED", 720, 2022, 4, 2024, 3),
        ("IdeaPad Pro 5 14AHP9", "90", "IdeaPad", "IdeaPad Pro 5", "Consumer Notebook", "Ultraslim", "14", "AMD", "R7", "Hawk Point", "2.8K", "OLED", 790, 2023, 4, 2024, 4),
        ("Legion 5 16IRX8", "80", "Legion", "Legion", "Consumer Notebook", "Gaming", "16", "Intel", "I7", "Raptor Lake HX", "2.8K", "IPS", 880, 2022, 4, 2024, 3),
        ("Legion Pro 7 16IRX9", "90", "Legion", "Legion Pro", "Consumer Notebook", "Gaming", "16", "Intel", "I9", "Raptor Lake HX", "2.8K", "IPS", 760, 2023, 4, 2024, 4),
        ("Flex 5 14ABR8", "80", "IdeaPad", "Flex", "Consumer Notebook", "Convertible", "14", "AMD", "R5", "Barcelo", "FHD", "IPS", 600, 2022, 3, 2024, 2),
        ("Duet 580", "80", "IdeaPad", "Duet", "Commercial Notebook", "Detachable", "13", "Qualcomm", "QC", "Snapdragon", "2.8K", "OLED", 410, 2022, 2, 2023, 4),
        ("Legion Go", "90", "Legion", "Legion Go", "Consumer Tablet", "Gaming", "8", "AMD", "R7", "Phoenix", "2.8K", "IPS", 360, 2023, 3, 2024, 4),
        ("Yoga Book 9", "90", "Yoga", "Yoga Book", "Consumer Notebook", "Convertible", "13", "Intel", "I7", "Meteor Lake", "2.8K", "OLED", 300, 2023, 2, 2024, 4),
        ("ThinkBook 14 G6", "80", "ThinkBook", "ThinkBook", "Commercial Notebook", "Commercial", "14", "Intel", "I5", "Raptor Lake", "FHD", "IPS", 700, 2022, 4, 2024, 3),
        ("ThinkBook 16 G7", "90", "ThinkBook", "ThinkBook", "Commercial Notebook", "Commercial", "16", "AMD", "R7", "Hawk Point", "FHD", "IPS", 680, 2023, 4, 2024, 4),
        ("S3 14IRU8", "80", "IdeaPad", "IdeaPad Slim 3", "Consumer Notebook", "Ultraslim", "14", "Intel", "I5", "Raptor Lake", "FHD", "IPS", 740, 2022, 4, 2024, 2),
        ("S3 15ABR8", "80", "IdeaPad", "IdeaPad Slim 3", "Consumer Notebook", "Ultraslim", "15", "AMD", "R5", "Barcelo", "FHD", "IPS", 710, 2022, 4, 2024, 2),
        ("S5 14IRL8", "80", "IdeaPad", "IdeaPad Slim 5", "Consumer Notebook", "Ultraslim", "14", "Intel", "I5", "Raptor Lake", "2.8K", "OLED", 850, 2022, 4, 2024, 3),
        ("YGS9 14IMH9", "90", "Yoga", "Yoga Slim", "Consumer Notebook", "Ultraslim", "14", "Intel", "I9", "Meteor Lake", "4K", "OLED", 620, 2023, 4, 2024, 4),
    ]

    products = []
    for idx, spec in enumerate(specs, start=1001):
        (
            name,
            gen,
            brand,
            series,
            category,
            sub_category,
            screen_size,
            cpu_vendor,
            cpu_group,
            cpu_platform,
            panel_resolution,
            panel_gamut,
            base_volume,
            ss_fy,
            ss_fm,
            eol_fy,
            eol_fm,
        ) = spec
        products.append(
            Product(
                product_id=idx,
                pn=f"PN{idx}",
                name=name,
                gen=gen,
                brand=brand,
                series=series,
                category=category,
                sub_category=sub_category,
                screen_size=screen_size,
                cpu_vendor=cpu_vendor,
                cpu_group=cpu_group,
                cpu_platform=cpu_platform,
                panel_resolution=panel_resolution,
                panel_gamut=panel_gamut,
                panel_type="OLED" if panel_gamut == "OLED" else "IPS",
                gpu_type="DIS" if sub_category == "Gaming" else "UMA",
                base_volume=base_volume,
                ss_fy=ss_fy,
                ss_fm=ss_fm,
                eol_fy=eol_fy,
                eol_fm=eol_fm,
            )
        )
    return products


def month_range() -> list[tuple[int, int]]:
    months = []
    year, month = 2021, 4
    while (year, month) <= (2025, 3):
        months.append((year, month))
        month += 1
        if month == 13:
            year += 1
            month = 1
    return months


def fiscal_parts(year: int, month: int) -> tuple[int, int, int, int]:
    quarter = (month - 1) // 3 + 1
    fiscal_year = year if month >= 4 else year - 1
    fiscal_month = month - 3 if month >= 4 else month + 9
    fiscal_quarter = (fiscal_month - 1) // 3 + 1
    return quarter, fiscal_year, fiscal_month, fiscal_quarter


def lifecycle_factor(product: Product, fiscal_year: int, fiscal_month: int) -> float:
    current = fiscal_year * 12 + fiscal_month
    ss = product.ss_fy * 12 + product.ss_fm
    eol = product.eol_fy * 12 + product.eol_fm
    if current < ss:
        return 0.06
    if current > eol:
        return 0.12
    age = current - ss
    duration = max(1, eol - ss)
    x = age / duration
    return 0.35 + 0.95 * math.sin(math.pi * min(1.0, x))


def seasonal_factor(month: int) -> float:
    # Calendar Q4 and fiscal Q3 usually ship more units.
    if month in (10, 11, 12):
        return 1.32
    if month in (6, 7, 8):
        return 1.10
    if month in (1, 2):
        return 0.82
    return 1.0


def geo_factor(geo: str) -> float:
    return {
        "NA": 1.20,
        "EMEA": 1.12,
        "AP": 0.98,
        "PRC": 1.08,
        "JP": 0.62,
        "AP India": 0.72,
    }[geo]


def odm_factor(odm: str, geo: str) -> float:
    if odm == "LCFC" and geo in {"NA", "PRC"}:
        return 1.36
    if odm == "Compal" and geo == "EMEA":
        return 1.35
    if odm == "Wistron" and geo in {"AP", "AP India", "JP"}:
        return 1.18
    if odm == "Quanta" and geo in {"NA", "EMEA"}:
        return 1.05
    return 0.78


def strategic_factor(product: Product, fiscal_year: int, fiscal_quarter: int) -> float:
    if product.series == "LOQ" and fiscal_year == 2023 and fiscal_quarter == 3:
        return 1.55
    if product.series == "LOQ" and fiscal_year == 2024 and fiscal_quarter == 1:
        return 0.70
    if product.name == "IPS5 16IRL8" and fiscal_year == 2023 and fiscal_quarter == 1:
        return 1.30
    if product.name == "IPS5 16IRL8" and fiscal_year == 2024 and fiscal_quarter >= 2:
        return 0.35
    return 1.0


def weekly_forecast(forecast: int, rng: random.Random, weeks: int) -> list[int]:
    weights = [rng.uniform(0.85, 1.15) for _ in range(weeks)]
    total = sum(weights)
    weekly = [max(0, int(round(forecast * w / total))) for w in weights]
    diff = forecast - sum(weekly)
    weekly[-1] += diff
    return weekly


def sql_literal(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, int):
        return str(value)
    text = str(value).replace("\\", "\\\\").replace("'", "''")
    return f"'{text}'"


def product_pfinfo(odm: str) -> str:
    return {
        "LCFC": "Lenovo self-owned factory",
        "Compal": "Compal ODM",
        "Wistron": "Wistron ODM",
        "Quanta": "Quanta ODM",
    }[odm]


def row_values(row_id: int, product: Product, year: int, month: int, geo: str, odm: str, rng: random.Random) -> list[object]:
    quarter, fiscal_year, fiscal_month, fiscal_quarter = fiscal_parts(year, month)
    base = (
        product.base_volume
        * lifecycle_factor(product, fiscal_year, fiscal_month)
        * seasonal_factor(month)
        * geo_factor(geo)
        * odm_factor(odm, geo)
        * strategic_factor(product, fiscal_year, fiscal_quarter)
    )
    volume = max(0, int(round(base * rng.uniform(0.72, 1.28))))
    forecast = max(0, int(round(volume * (1 + rng.uniform(-0.30, 0.30)))))
    order_qty = max(0, int(round(volume * (1 + rng.uniform(-0.15, 0.15)))))
    weeks = 5 if month in (1, 4, 7, 10, 12) else 4

    gpu_group = "NVIDIA RTX" if product.gpu_type == "DIS" else "Integrated"
    gpu_name = "RTX4060" if product.gpu_type == "DIS" else "Intel Iris Xe"
    mem_type = "LPDDR5" if product.sub_category in {"Ultraslim", "Convertible"} else "DDR5"
    panel_id = "EDO" if product.panel_gamut == "OLED" else "BOE"

    return [
        row_id,
        geo,
        "Hefei" if odm == "LCFC" else odm,
        product.pn,
        product.product_id,
        product.name,
        product.gen,
        product.brand,
        product.series,
        product.category,
        product.sub_category,
        odm,
        product_pfinfo(odm),
        product.screen_size,
        product.cpu_vendor,
        f"{product.cpu_group}-{product.cpu_platform}",
        product.cpu_platform,
        product.cpu_group,
        "8C" if product.cpu_group in {"I7", "I9", "R7"} else "4C",
        gpu_name,
        product.gpu_type,
        "8GB" if product.gpu_type == "DIS" else "Shared",
        gpu_group,
        panel_id,
        product.screen_size,
        product.panel_resolution,
        "120Hz" if product.panel_resolution in {"2.8K", "4K"} else "60Hz",
        product.panel_gamut,
        product.panel_type,
        "16:10",
        "16GB",
        "LPDDR5X" if mem_type == "LPDDR5" else "DDR5",
        mem_type,
        "0GB",
        "",
        "",
        "1TB",
        "Performance",
        "PCIe",
        "SSD",
        "NVMe",
        "0GB",
        "",
        "",
        "",
        "",
        "0GB",
        "",
        "",
        "",
        "",
        "WiFi6E",
        "Intel" if product.cpu_vendor == "Intel" else "Qualcomm",
        f"C{row_id % 8}",
        ["Storm Grey", "Luna Grey", "Tidal Teal", "Onyx Grey"][row_id % 4],
        month,
        quarter,
        year,
        fiscal_month,
        fiscal_quarter,
        fiscal_year,
        volume,
        forecast,
        order_qty,
        json.dumps(weekly_forecast(forecast, rng, weeks), ensure_ascii=False),
    ]


def generate_rows(seed: int, rows: int, start_id: int) -> Iterable[list[object]]:
    rng = random.Random(seed)
    products = build_products()
    months = month_range()
    geos = ["NA", "EMEA", "AP", "PRC", "JP", "AP India"]
    odms = ["LCFC", "Compal", "Wistron", "Quanta"]

    row_id = start_id
    grid = [(p, ym, g, o) for p in products for ym in months for g in geos for o in odms]
    rng.shuffle(grid)
    while row_id < start_id + rows:
        for product, (year, month), geo, odm in grid:
            if row_id >= start_id + rows:
                break
            yield row_values(row_id, product, year, month, geo, odm, rng)
            row_id += 1


def write_sql(rows: Iterable[list[object]], out: TextIO, batch_size: int) -> None:
    out.write("SET NAMES utf8mb4;\n")
    write_lifecycle_dimension_sql(out)
    out.write("START TRANSACTION;\n")
    batch: list[list[object]] = []

    def flush() -> None:
        if not batch:
            return
        columns = ", ".join(f"`{c}`" for c in COLUMNS)
        out.write(f"INSERT INTO `{TABLE_NAME}` ({columns}) VALUES\n")
        value_lines = []
        for row in batch:
            value_lines.append("  (" + ", ".join(sql_literal(v) for v in row) + ")")
        out.write(",\n".join(value_lines))
        out.write(";\n")
        batch.clear()

    for row in rows:
        batch.append(row)
        if len(batch) >= batch_size:
            flush()
    flush()
    out.write("COMMIT;\n")


def lifecycle_row_values(product: Product) -> list[object]:
    return [
        product.name,
        product.pn,
        product.ss_fy,
        product.ss_fm,
        fiscal_quarter_from_month(product.ss_fm),
        product.eol_fy,
        product.eol_fm,
        fiscal_quarter_from_month(product.eol_fm),
    ]


def write_lifecycle_dimension_sql(out: TextIO) -> None:
    out.write(
        f"CREATE TABLE IF NOT EXISTS `{LIFECYCLE_TABLE_NAME}` (\n"
        "  `PRODUCT_NAME` VARCHAR(255) PRIMARY KEY,\n"
        "  `PN` VARCHAR(100),\n"
        "  `SS_FiscalYear` INT NOT NULL,\n"
        "  `SS_FiscalMonth` INT NOT NULL,\n"
        "  `SS_FiscalQuarter` INT NOT NULL,\n"
        "  `EOL_FiscalYear` INT NULL,\n"
        "  `EOL_FiscalMonth` INT NULL,\n"
        "  `EOL_FiscalQuarter` INT NULL,\n"
        "  INDEX `idx_lifecycle_pn` (`PN`)\n"
        ") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;\n"
    )
    out.write(
        "CREATE INDEX `idx_shipment_product_fym` "
        f"ON `{TABLE_NAME}` (`PRODUCT_NAME`, `FiscalYear`, `FiscalMonth`);\n"
    )
    out.write(f"DELETE FROM `{LIFECYCLE_TABLE_NAME}`;\n")
    columns = ", ".join(f"`{c}`" for c in LIFECYCLE_COLUMNS)
    value_lines = []
    for product in build_products():
        value_lines.append(
            "  (" + ", ".join(sql_literal(v) for v in lifecycle_row_values(product)) + ")"
        )
    out.write(f"INSERT INTO `{LIFECYCLE_TABLE_NAME}` ({columns}) VALUES\n")
    out.write(",\n".join(value_lines))
    out.write(";\n")


def fiscal_quarter_from_month(fiscal_month: int) -> int:
    return (fiscal_month - 1) // 3 + 1


def lifecycle_product_record(product: Product) -> dict[str, object]:
    ss_fq = fiscal_quarter_from_month(product.ss_fm)
    eol_fq = fiscal_quarter_from_month(product.eol_fm)
    return {
        "PRODUCT_ID": product.product_id,
        "PN": product.pn,
        "PRODUCT_NAME": product.name,
        "PRODUCT_GEN": product.gen,
        "PRODUCT_SERIES": product.series,
        "PRODUCT_CATEGORY": product.category,
        "SS_FiscalYear": product.ss_fy,
        "SS_FiscalMonth": product.ss_fm,
        "SS_FiscalQuarter": ss_fq,
        "SS_FiscalMonthSerial": product.ss_fy * 12 + product.ss_fm,
        "SS_FiscalQuarterSerial": product.ss_fy * 4 + ss_fq,
        "EOL_FiscalYear": product.eol_fy,
        "EOL_FiscalMonth": product.eol_fm,
        "EOL_FiscalQuarter": eol_fq,
        "EOL_FiscalMonthSerial": product.eol_fy * 12 + product.eol_fm,
        "EOL_FiscalQuarterSerial": product.eol_fy * 4 + eol_fq,
    }


def lifecycle_payload(seed: int, rows: int, start_id: int) -> dict[str, object]:
    return {
        "generated_by": "scripts/generate_shipment_seed.py",
        "visibility": "database_dimension_table_audit_mirror",
        "dimension_table": LIFECYCLE_TABLE_NAME,
        "dataset_policy": "frozen_after_generation; regenerate only with --overwrite and refresh all ground truth",
        "seed_config": {
            "seed": seed,
            "rows": rows,
            "start_id": start_id,
        },
        "definition": {
            "ss": "standard lifecycle SS fiscal month for each seeded product",
            "eol": "standard lifecycle EOL fiscal month for each seeded product",
            "fiscal_month_serial": "FiscalYear * 12 + FiscalMonth",
            "fiscal_quarter_serial": "FiscalYear * 4 + FiscalQuarter",
        },
        "products": [lifecycle_product_record(product) for product in build_products()],
    }


def write_lifecycle_json(path: Path, seed: int, rows: int, start_id: int) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as out:
        json.dump(lifecycle_payload(seed, rows, start_id), out, ensure_ascii=False, indent=2)
        out.write("\n")


def ensure_outputs_can_be_written(paths: list[Path], overwrite: bool) -> None:
    existing = [path for path in paths if path.exists()]
    if existing and not overwrite:
        joined = "\n".join(f"  - {path}" for path in existing)
        print(
            "ERROR: benchmark dataset artifact already exists:\n"
            f"{joined}\n"
            "Use --overwrite to regenerate benchmark dataset artifacts.",
            file=sys.stderr,
        )
        raise SystemExit(1)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate statshipmentboxai benchmark seed SQL.")
    parser.add_argument("--seed", type=int, default=20260507)
    parser.add_argument("--rows", type=int, default=30000)
    parser.add_argument("--start-id", type=int, default=90000000)
    parser.add_argument("--batch-size", type=int, default=500)
    parser.add_argument("--output", type=Path, default=Path("tests/benchmark/statshipmentboxai_seed.sql"))
    parser.add_argument("--lifecycle-output", type=Path, default=Path("tests/benchmark/lifecycle_ground_truth.json"))
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing benchmark dataset artifacts.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ensure_outputs_can_be_written([args.output, args.lifecycle_output], args.overwrite)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.lifecycle_output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as out:
        write_sql(generate_rows(args.seed, args.rows, args.start_id), out, args.batch_size)
    write_lifecycle_json(args.lifecycle_output, args.seed, args.rows, args.start_id)
    print(f"Generated {args.rows} rows into {args.output}")
    print(f"Generated lifecycle ground truth into {args.lifecycle_output}")


if __name__ == "__main__":
    main()
