"""
术语查询服务
"""
import re
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from difflib import SequenceMatcher

from database import db

logger = logging.getLogger(__name__)

SEEDED_PRODUCT_NAMES = [
    "IPS5 16IRL8",
    "IPS5 16IRL9",
    "IPS3 15IAH8",
    "IPS3 15AMN8",
    "LOQ 15IRX7",
    "LOQ 15IRX8",
    "LOQ 15IRX9",
    "LOQ 15AHP9",
    "Yoga Pro 9 Gen 90",
    "Yoga Pro 7 Gen 90",
    "Yoga Slim 7 14IMH9",
    "YGS7 14IMH9",
    "Yoga 6 13ABR8",
    "C990 14IMH9",
    "C990 14AHP9",
    "IdeaPad 1 15IGL7",
    "IdeaPad Pro 5 14IRH8",
    "IdeaPad Pro 5 14AHP9",
    "Legion 5 16IRX8",
    "Legion Pro 7 16IRX9",
    "Flex 5 14ABR8",
    "Duet 580",
    "Legion Go",
    "Yoga Book 9",
    "ThinkBook 14 G6",
    "ThinkBook 16 G7",
    "S3 14IRU8",
    "S3 15ABR8",
    "S5 14IRL8",
    "YGS9 14IMH9",
]

GEO_SUFFIXES = ("AP India", "EMEA", "PRC", "NA", "AP", "JP")
SHORT_PRODUCT_FILTERS = {
    "C990": "(s.PRODUCT_NAME LIKE '%C990%' OR s.PRODUCT_SERIES LIKE '%C990%')",
}


class TermService:
    """术语查询服务"""

    def __init__(self):
        self._time_expressions = None

    @property
    def time_expressions(self):
        if self._time_expressions is None:
            self._time_expressions = db.get_time_expressions()
        return self._time_expressions

    def search_terms(self, keyword: str, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        搜索业务术语

        Args:
            keyword: 搜索关键词
            category: 术语类别（可选）

        Returns:
            匹配的术语列表
        """
        results = db.search_terms(keyword, category)
        logger.info(f"搜索术语 '{keyword}' (类别: {category})，找到 {len(results)} 条结果")
        return results

    def get_column_mapping(self, term: str) -> Optional[Dict[str, Any]]:
        """
        获取术语对应的数据库列映射

        Args:
            term: 术语名称

        Returns:
            列映射信息
        """
        result = db.get_column_mapping(term)
        if result:
            logger.info(f"找到术语 '{term}' 的列映射")
        else:
            logger.warning(f"未找到术语 '{term}' 的列映射")
        return result

    def parse_time_expression(self, expression: str, reference_date: Optional[date] = None) -> Optional[Dict[str, Any]]:
        """
        解析时间表达式

        Args:
            expression: 时间表达式（如 "FY23", "Q1", "2024年Q2"）
            reference_date: 参考日期（默认为今天）

        Returns:
            解析结果，包含 start_date, end_date, sql_condition
        """
        if reference_date is None:
            reference_date = date.today()

        cross_fiscal_year = self._parse_cross_fiscal_year(expression, {"start_month": 4})
        if cross_fiscal_year:
            return cross_fiscal_year

        # 尝试匹配各种时间表达式模式
        for expr_rule in self.time_expressions:
            pattern = expr_rule["pattern"]
            if re.match(pattern, expression):
                return self._parse_by_rule(expression, expr_rule, reference_date)

        logger.warning(f"无法解析时间表达式: {expression}")
        return None

    def _parse_by_rule(self, expression: str, rule: Dict[str, Any], reference_date: date) -> Dict[str, Any]:
        """根据规则解析时间表达式"""
        parse_rule = rule["parse_rule"]
        expr_type = parse_rule.get("type")

        if expr_type == "fiscal_year":
            return self._parse_fiscal_year(expression, parse_rule, reference_date)
        elif expr_type == "year":
            return self._parse_year(expression)
        elif expr_type == "year_month":
            return self._parse_year_month(expression)
        elif expr_type == "year_month_range":
            return self._parse_year_month_range(expression)
        elif expr_type == "year_half":
            return self._parse_year_half(expression)
        elif expr_type == "quarter":
            return self._parse_quarter(expression, reference_date)
        elif expr_type == "year_quarter":
            return self._parse_year_quarter(expression)
        elif expr_type == "relative_time":
            return self._parse_relative_time(expression, reference_date)
        elif expr_type == "relative_years":
            return self._parse_relative_years(expression, reference_date)
        elif expr_type == "half_year":
            return self._parse_half_year(expression, reference_date)
        elif expr_type == "fiscal_quarter":
            return self._parse_fiscal_quarter(expression, parse_rule, reference_date)
        elif expr_type == "calendar_quarter":
            return self._parse_calendar_quarter(expression, reference_date)
        elif expr_type == "cross_fiscal_year":
            return self._parse_cross_fiscal_year(expression, parse_rule)
        elif expr_type == "fiscal_year_range":
            return self._parse_fiscal_year_range(expression)
        elif expr_type == "fiscal_year_quarter":
            return self._parse_fiscal_year_quarter(expression, parse_rule)

        logger.warning(f"未知的时间表达式类型: {expr_type}")
        return None

    def _parse_fiscal_year(self, expression: str, rule: Dict[str, Any], reference_date: date) -> Dict[str, Any]:
        """解析财年表达式"""
        # 提取年份
        year_match = re.search(r'\d+', expression)
        if not year_match:
            return None

        year_str = year_match.group()

        # 判断是两位数还是四位数
        if len(year_str) == 2:
            year = 2000 + int(year_str)
        else:
            year = int(year_str)

        # 财年起始月份（默认1月）
        start_month = rule.get("start_month", 1)

        start_date = date(year, start_month, 1)
        # 财年结束日期：次年起始月前一天（如4月开始 → 次年3月31日）
        if start_month == 1:
            end_date = date(year, 12, 31)
        else:
            end_date = date(year + 1, start_month, 1) - relativedelta(days=1)

        return {
            "expression": expression,
            "type": "fiscal_year",
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "sql_condition": f"FiscalYear = {year}",
            "description": f"财年{year}（{start_date} 至 {end_date}）"
        }

    def _parse_year(self, expression: str) -> Dict[str, Any]:
        """解析自然年表达式（如 "2024年"）"""
        match = re.search(r'(\d{4})年', expression)
        if not match:
            return None
        year = int(match.group(1))
        return {
            "expression": expression,
            "type": "year",
            "start_date": date(year, 1, 1).isoformat(),
            "end_date": date(year, 12, 31).isoformat(),
            "sql_condition": f"Year = {year}",
            "description": f"{year}年"
        }

    def _parse_year_month(self, expression: str) -> Dict[str, Any]:
        """解析自然年月表达式（如 "2024年4月"）"""
        match = re.search(r'(\d{4})年(\d{1,2})月', expression)
        if not match:
            return None
        year = int(match.group(1))
        month = int(match.group(2))
        start_d = date(year, month, 1)
        end_d = start_d + relativedelta(months=1, days=-1)
        return {
            "expression": expression,
            "type": "year_month",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": f"Year = {year} AND Month = {month}",
            "description": f"{year}年{month}月"
        }

    def _parse_year_month_range(self, expression: str) -> Dict[str, Any]:
        """解析自然年月范围（如 "2024年4月到2024年9月" 或 "2024.2-2025.1"）"""
        match = re.search(r'(\d{4})年(\d{1,2})月\s*(?:到|-|~|至)\s*(\d{4})年(\d{1,2})月', expression)
        if not match:
            match = re.search(r'(\d{4})\.(\d{1,2})-(\d{4})\.(\d{1,2})', expression)
        if not match:
            return None
        start_y, start_m, end_y, end_m = map(int, match.groups())
        start_d = date(start_y, start_m, 1)
        end_d = date(end_y, end_m, 1) + relativedelta(months=1, days=-1)
        if start_y == end_y:
            sql_cond = f"Year = {start_y} AND Month >= {start_m} AND Month <= {end_m}"
        else:
            sql_cond = (f"((Year = {start_y} AND Month >= {start_m}) OR "
                        f"(Year > {start_y} AND Year < {end_y}) OR "
                        f"(Year = {end_y} AND Month <= {end_m}))")
        return {
            "expression": expression,
            "type": "year_month_range",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": sql_cond,
            "description": f"{start_y}年{start_m}月至{end_y}年{end_m}月"
        }

    def _parse_year_half(self, expression: str) -> Dict[str, Any]:
        """解析自然年半年表达式（如 "2023年上半年"）"""
        match = re.search(r'(\d{4})年(上|下)半年', expression)
        if not match:
            return None
        year = int(match.group(1))
        is_first_half = match.group(2) == "上"
        start_month, end_month = (1, 6) if is_first_half else (7, 12)
        label = "上半年" if is_first_half else "下半年"
        start_d = date(year, start_month, 1)
        end_d = date(year, end_month, 1) + relativedelta(months=1, days=-1)
        return {
            "expression": expression,
            "type": "year_half",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": f"Year = {year} AND Month >= {start_month} AND Month <= {end_month}",
            "description": f"{year}年{label}（{start_d} 至 {end_d}）"
        }

    def _parse_quarter(self, expression: str, reference_date: date) -> Dict[str, Any]:
        """解析季度表达式（相对于参考日期）"""
        quarter_match = re.search(r'Q([1-4])', expression)
        if not quarter_match:
            return None

        quarter = int(quarter_match.group(1))
        year = reference_date.year

        # 计算季度的起止日期
        start_month = (quarter - 1) * 3 + 1
        start_date = date(year, start_month, 1)

        if quarter == 4:
            end_date = date(year, 12, 31)
        else:
            end_date = date(year, start_month + 2, 1) + relativedelta(months=1, days=-1)

        return {
            "expression": expression,
            "type": "quarter",
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "sql_condition": f"date_column >= '{start_date}' AND date_column <= '{end_date}'",
            "description": f"{year}年第{quarter}季度（{start_date} 至 {end_date}）"
        }

    def _parse_year_quarter(self, expression: str) -> Dict[str, Any]:
        """解析年度+季度表达式（如 "2024年Q1"）"""
        match = re.search(r'(\d{4})年Q([1-4])', expression)
        if not match:
            return None

        year = int(match.group(1))
        quarter = int(match.group(2))

        # 计算季度的起止日期
        start_month = (quarter - 1) * 3 + 1
        start_date = date(year, start_month, 1)

        if quarter == 4:
            end_date = date(year, 12, 31)
        else:
            end_date = date(year, start_month + 2, 1) + relativedelta(months=1, days=-1)

        return {
            "expression": expression,
            "type": "year_quarter",
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "sql_condition": f"date_column >= '{start_date}' AND date_column <= '{end_date}'",
            "description": f"{year}年第{quarter}季度（{start_date} 至 {end_date}）"
        }

    def _parse_relative_time(self, expression: str, reference_date: date) -> Dict[str, Any]:
        """解析相对时间表达式（如 "过去3个月", "近6个月", "上个月"）"""
        if "上个月" in expression:
            end_d = date(reference_date.year, reference_date.month, 1) - relativedelta(days=1)
            start_d = date(end_d.year, end_d.month, 1)
            return {
                "expression": expression,
                "type": "relative_time",
                "start_date": start_d.isoformat(),
                "end_date": end_d.isoformat(),
                "sql_condition": f"Year = {start_d.year} AND Month = {start_d.month}",
                "description": f"上个月（{start_d} 至 {end_d}）"
            }

        num_match = re.search(r'(\d+)', expression)
        if not num_match:
            return None
        months = int(num_match.group(1))

        # 结束日期：当前月的前一天（即上个月最后一天）
        end_d = date(reference_date.year, reference_date.month, 1) - relativedelta(days=1)
        # 起始日期：往前推 N 个月的第一天
        start_d = date(end_d.year, end_d.month, 1) - relativedelta(months=months - 1)

        # 生成 SQL 条件
        if start_d.year == end_d.year:
            sql_cond = f"Year = {start_d.year} AND Month >= {start_d.month} AND Month <= {end_d.month}"
        else:
            sql_cond = (f"((Year = {start_d.year} AND Month >= {start_d.month}) OR "
                        f"(Year > {start_d.year} AND Year < {end_d.year}) OR "
                        f"(Year = {end_d.year} AND Month <= {end_d.month}))")

        return {
            "expression": expression,
            "type": "relative_time",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": sql_cond,
            "description": f"过去{months}个月（{start_d} 至 {end_d}）"
        }

    def _parse_relative_years(self, expression: str, reference_date: date) -> Dict[str, Any]:
        """解析相对年份表达式（如 "过去3年", "近5年"）"""
        num_match = re.search(r'(\d+)', expression)
        if not num_match:
            return None
        years = int(num_match.group(1))

        end_d = date(reference_date.year - 1, 12, 31)
        start_d = date(reference_date.year - years, 1, 1)

        sql_cond = f"Year >= {start_d.year} AND Year <= {end_d.year}"

        return {
            "expression": expression,
            "type": "relative_years",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": sql_cond,
            "description": f"过去{years}年（{start_d.year} 至 {end_d.year}）"
        }

    def _parse_half_year(self, expression: str, reference_date: date) -> Dict[str, Any]:
        """解析半年表达式（如 "上半年", "下半年", "1H", "2H"）"""
        is_first_half = "上半年" in expression or "1H" in expression

        if is_first_half:
            start_month, end_month = 1, 6
            label = "上半年"
        else:
            start_month, end_month = 7, 12
            label = "下半年"

        year = reference_date.year
        start_d = date(year, start_month, 1)
        end_d = date(year, end_month, 30 if end_month == 6 else 31)

        return {
            "expression": expression,
            "type": "half_year",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": f"Year = {year} AND Month >= {start_month} AND Month <= {end_month}",
            "description": f"{year}年{label}（{start_d} 至 {end_d}）"
        }

    def _parse_fiscal_quarter(self, expression: str, rule: Dict[str, Any], reference_date: date) -> Dict[str, Any]:
        """解析财务季度表达式（如 "FQ1", "FQ3"）
        联想财年：FQ1=4-6月, FQ2=7-9月, FQ3=10-12月, FQ4=1-3月
        """
        fq_match = re.search(r'FQ([1-4])', expression)
        if not fq_match:
            return None
        fq = int(fq_match.group(1))

        # 财务季度到自然月的映射
        fq_month_map = {1: (4, 6), 2: (7, 9), 3: (10, 12), 4: (1, 3)}
        start_month, end_month = fq_month_map[fq]

        year = reference_date.year
        # FQ4 属于下一自然年的 1-3 月
        if fq == 4:
            year = reference_date.year + 1 if reference_date.month >= 4 else reference_date.year

        start_d = date(year, start_month, 1)
        end_d = date(year, end_month, 1) + relativedelta(months=1, days=-1)

        return {
            "expression": expression,
            "type": "fiscal_quarter",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": f"Year = {year} AND Month >= {start_month} AND Month <= {end_month}",
            "description": f"财务季度FQ{fq}（{start_d} 至 {end_d}）"
        }

    def _parse_calendar_quarter(self, expression: str, reference_date: date) -> Dict[str, Any]:
        """解析自然季度表达式（如 "CQ1", "CQ3"）
        CQ1=1-3月, CQ2=4-6月, CQ3=7-9月, CQ4=10-12月
        """
        cq_match = re.search(r'CQ([1-4])', expression)
        if not cq_match:
            return None
        cq = int(cq_match.group(1))

        year = reference_date.year
        start_month = (cq - 1) * 3 + 1
        start_d = date(year, start_month, 1)

        if cq == 4:
            end_d = date(year, 12, 31)
        else:
            end_d = date(year, start_month + 2, 1) + relativedelta(months=1, days=-1)

        return {
            "expression": expression,
            "type": "calendar_quarter",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": f"Year = {year} AND Month >= {start_month} AND Month <= {start_month + 2}",
            "description": f"{year}年自然季度CQ{cq}（{start_d} 至 {end_d}）"
        }

    def _parse_cross_fiscal_year(self, expression: str, rule: Dict[str, Any]) -> Dict[str, Any]:
        """解析跨财年表达式（如 "FY23/24"）
        FY23/24 表示 FY23 和 FY24 两个完整财年，即 2023-04-01 至 2025-03-31
        """
        match = re.search(r'FY(\d{2})/(\d{2})', expression)
        if not match:
            return None
        start_fy = 2000 + int(match.group(1))
        end_fy = 2000 + int(match.group(2))

        start_month = rule.get("start_month", 4)
        start_d = date(start_fy, start_month, 1)
        end_d = date(end_fy + 1, start_month, 1) - relativedelta(days=1)

        return {
            "expression": expression,
            "type": "cross_fiscal_year",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": f"FiscalYear IN ({start_fy}, {end_fy})",
            "description": f"FY{match.group(1)}/FY{match.group(2)}（{start_d} 至 {end_d}）"
        }

    def _parse_fiscal_year_range(self, expression: str) -> Dict[str, Any]:
        """解析连续财年范围（如 "FY21~FY23"）"""
        match = re.search(r'FY(\d{2})\s*[-~至]\s*FY(\d{2})', expression)
        if not match:
            return None
        start_fy = 2000 + int(match.group(1))
        end_fy = 2000 + int(match.group(2))
        start_d = date(start_fy, 4, 1)
        end_d = date(end_fy + 1, 4, 1) - relativedelta(days=1)
        return {
            "expression": expression,
            "type": "fiscal_year_range",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": f"FiscalYear >= {start_fy} AND FiscalYear <= {end_fy}",
            "description": f"FY{match.group(1)}至FY{match.group(2)}（{start_d} 至 {end_d}）"
        }

    def _parse_fiscal_year_quarter(self, expression: str, rule: Dict[str, Any]) -> Dict[str, Any]:
        """解析财年+财务季度表达式（如 "23FQ1", "FY23 FQ2"）"""
        match = re.search(r'FY(\d{2,4})\s*F?Q([1-4])', expression)
        if not match:
            match = re.search(r'(\d{2,4})\s*FQ([1-4])', expression)
        if not match:
            return None
        year_str = match.group(1)
        if len(year_str) == 2:
            fy = 2000 + int(year_str)
        else:
            fy = int(year_str)
        fq = int(match.group(2))

        # 财务季度到自然月的映射（财年从4月开始）
        fq_month_map = {1: (4, 6), 2: (7, 9), 3: (10, 12), 4: (1, 3)}
        start_month, end_month = fq_month_map[fq]

        # FQ4 的自然年是财年+1
        if fq == 4:
            natural_year = fy + 1
        else:
            natural_year = fy

        start_d = date(natural_year, start_month, 1)
        end_d = date(natural_year, end_month, 1) + relativedelta(months=1, days=-1)

        return {
            "expression": expression,
            "type": "fiscal_year_quarter",
            "start_date": start_d.isoformat(),
            "end_date": end_d.isoformat(),
            "sql_condition": f"FiscalYear = {fy} AND FiscalQuarter = {fq}",
            "description": f"FY{fy} FQ{fq}（{start_d} 至 {end_d}）"
        }

    def _fuzzy_match(self, text: str, pattern: str, threshold: float = 0.75) -> Optional[int]:
        """
        模糊匹配：检查pattern是否在text中（容忍空格、大小写、轻微拼写错误）

        Args:
            text: 待匹配的文本（用户查询）
            pattern: 匹配模式（术语或别名）
            threshold: 相似度阈值（0-1），默认0.75

        Returns:
            匹配结束位置的索引（在标准化文本中），未匹配返回None
        """
        # 标准化：移除空格、转小写
        text_norm = text.replace(" ", "").lower()
        pattern_norm = pattern.replace(" ", "").lower()

        # 1. 精确包含匹配（优先级最高）
        idx = text_norm.find(pattern_norm)
        if idx >= 0:
            return idx + len(pattern_norm)

        # 2. 模糊匹配：使用滑动窗口检查相似度
        pattern_len = len(pattern_norm)
        if pattern_len == 0:
            return None

        # 在text中寻找与pattern长度相近的子串
        for i in range(len(text_norm) - pattern_len + 1):
            substring = text_norm[i:i + pattern_len]
            similarity = SequenceMatcher(None, substring, pattern_norm).ratio()
            if similarity >= threshold:
                return i + pattern_len

        return None

    # 需要捕获型号数字的品牌系列类别
    _SERIES_CATEGORIES = {"品牌系列", "product_series", "product_family"}

    def _extract_model_suffix(self, user_query: str, match_end: int, term_name: str) -> Optional[str]:
        """
        从用户查询中提取系列术语后面紧跟的型号数字

        例如：用户输入 "YG Pro 7 Gen90"，识别到 "Yoga Pro" 后，
        捕获后面的 "7"，组合成 "Yoga Pro 7"

        Args:
            user_query: 用户原始查询
            match_end: 术语在标准化文本中的匹配结束位置
            term_name: 术语标准名称（如 "Yoga Pro"）

        Returns:
            带型号的完整产品名（如 "Yoga Pro 7"），无型号返回None
        """
        query_norm = user_query.replace(" ", "").lower()

        # 从匹配结束位置向后扫描，捕获紧跟的数字（可能有空格间隔）
        remaining = query_norm[match_end:]

        # 匹配紧跟的数字型号（如 "7"、"9"、"14"、"16"）
        model_match = re.match(r'(\d{1,2})', remaining)
        if model_match:
            model_number = model_match.group(1)
            full_name = f"{term_name} {model_number}"
            logger.info(f"捕获到产品型号: {term_name} + {model_number} → {full_name}")
            return full_name

        return None

    @staticmethod
    def _normalize_product_text(text: str) -> str:
        return re.sub(r"[^0-9a-zA-Z\u4e00-\u9fff]+", "", text).lower()

    def _geo_suffix_alternative(self, product_name: str, query_norm: str) -> Optional[Dict[str, str]]:
        for geo in GEO_SUFFIXES:
            suffix = f" {geo}"
            if not product_name.endswith(suffix):
                continue
            base_product_name = product_name[: -len(suffix)]
            if base_product_name not in SEEDED_PRODUCT_NAMES:
                continue

            combined_norm = self._normalize_product_text(f"{base_product_name} {geo}")
            base_norm = self._normalize_product_text(base_product_name)
            if combined_norm not in query_norm and base_norm not in query_norm:
                continue

            return {
                "product_name": base_product_name,
                "table_name": "statshipmentboxai",
                "column_name": "PRODUCT_NAME",
                "geo": geo,
                "filter_condition": f"s.PRODUCT_NAME = '{base_product_name}' AND s.GEO = '{geo}'",
            }
        return None

    def _query_geo_suffix_alternative(self, product_name: str, query_norm: str) -> Optional[Dict[str, str]]:
        for geo in GEO_SUFFIXES:
            combined_norm = self._normalize_product_text(f"{product_name} {geo}")
            if combined_norm not in query_norm:
                continue
            return {
                "product_name": product_name,
                "table_name": "statshipmentboxai",
                "column_name": "PRODUCT_NAME",
                "geo": geo,
                "filter_condition": f"s.PRODUCT_NAME = '{product_name}' AND s.GEO = '{geo}'",
            }
        return None

    def _short_product_filter(self, query_norm: str) -> List[Dict[str, str]]:
        products = []
        for product_name, filter_condition in SHORT_PRODUCT_FILTERS.items():
            product_norm = self._normalize_product_text(product_name)
            if product_norm and product_norm in query_norm:
                products.append({
                    "product_name": product_name,
                    "table_name": "statshipmentboxai",
                    "column_name": "PRODUCT_NAME",
                    "match_type": "short_product_filter",
                    "filter_condition": filter_condition,
                })
        return products

    def _identify_exact_products(self, user_query: str) -> List[Dict[str, str]]:
        query_norm = self._normalize_product_text(user_query)
        products = self._short_product_filter(query_norm)
        seen_filters = set()
        for product in products:
            seen_filters.add(product["filter_condition"])
        for product_name in SEEDED_PRODUCT_NAMES:
            product_norm = self._normalize_product_text(product_name)
            if product_norm and product_norm in query_norm:
                product = {
                    "product_name": product_name,
                    "table_name": "statshipmentboxai",
                    "column_name": "PRODUCT_NAME",
                    "filter_condition": f"s.PRODUCT_NAME = '{product_name}'",
                }
                products.append(product)
                seen_filters.add(product["filter_condition"])

                geo_alternative = self._geo_suffix_alternative(product_name, query_norm)
                if geo_alternative and geo_alternative["filter_condition"] not in seen_filters:
                    products.append(geo_alternative)
                    seen_filters.add(geo_alternative["filter_condition"])

                query_geo_alternative = self._query_geo_suffix_alternative(product_name, query_norm)
                if query_geo_alternative and query_geo_alternative["filter_condition"] not in seen_filters:
                    products.append(query_geo_alternative)
                    seen_filters.add(query_geo_alternative["filter_condition"])
        products.sort(key=lambda item: len(item["product_name"]), reverse=True)
        return products

    def _identify_generation_filters(self, user_query: str) -> List[Dict[str, str]]:
        patterns = [
            (r"(?i)(?:G|Gen)\s*70|70\s*代", "70"),
            (r"(?i)(?:G|Gen)\s*80|80\s*代", "80"),
            (r"(?i)(?:G|Gen)\s*90|90\s*代", "90"),
        ]
        filters = []
        for pattern, gen in patterns:
            if re.search(pattern, user_query):
                filters.append({
                    "term": re.search(pattern, user_query).group(0),
                    "table_name": "statshipmentboxai",
                    "column_name": "PRODUCT_GEN",
                    "value": gen,
                    "filter_condition": f"s.PRODUCT_GEN = '{gen}'",
                })
        return filters

    def enrich_query_context(self, user_query: str) -> Dict[str, Any]:
        """
        为用户查询增强上下文

        分析用户查询中的术语，返回相关的定义和映射信息

        Args:
            user_query: 用户的原始查询

        Returns:
            增强的上下文信息
        """
        context = {
            "original_query": user_query,
            "identified_terms": [],
            "identified_products": [],
            "generation_filters": [],
            "time_expressions": [],
            "column_mappings": [],
            "enriched_prompt": ""
        }

        context["identified_products"] = self._identify_exact_products(user_query)
        context["generation_filters"] = self._identify_generation_filters(user_query)

        # 1. 搜索所有可能的术语
        all_terms = db.search_terms("")  # 获取所有术语

        for term_data in all_terms:
            term = term_data["term"]
            aliases = term_data.get("aliases", [])
            category = term_data.get("category", "")

            # 使用模糊匹配检查查询中是否包含该术语或其别名
            # 同时记录最佳匹配位置（用于后续型号捕获）
            match_end = self._fuzzy_match(user_query, term)
            if match_end is None:
                for alias in aliases:
                    match_end = self._fuzzy_match(user_query, alias)
                    if match_end is not None:
                        break

            if match_end is not None:
                context["identified_terms"].append(term_data)

                # 对品牌系列类别，尝试捕获后面的型号数字
                if (
                    category in self._SERIES_CATEGORIES
                    and not context["identified_products"]
                    and not context["generation_filters"]
                ):
                    full_model_name = self._extract_model_suffix(user_query, match_end, term)
                    if full_model_name:
                        # 添加型号级别的信息到上下文
                        context.setdefault("identified_models", []).append({
                            "series": term,
                            "full_name": full_model_name,
                            "category": category
                        })
                        logger.info(f"识别到具体型号: {full_model_name}（系列: {term}）")

                # 获取列映射
                mapping = db.get_column_mapping(term)
                if mapping:
                    context["column_mappings"].append(mapping)

        # 2. 解析时间表达式
        for expr_rule in self.time_expressions:
            pattern = expr_rule["pattern"]
            matches = re.finditer(pattern, user_query)
            for match in matches:
                parsed = self.parse_time_expression(match.group(0))
                if parsed:
                    context["time_expressions"].append(parsed)

        # 3. 生成增强的 Prompt
        prompt_parts = [f"用户问题：{user_query}\n"]

        if context["identified_terms"]:
            prompt_parts.append("\n业务术语解释：")
            for term in context["identified_terms"]:
                prompt_parts.append(f"- {term['term']}: {term['definition']}")
                if term.get('sql_hint'):
                    prompt_parts.append(f"  SQL提示: {term['sql_hint']}")

        if context.get("identified_models"):
            prompt_parts.append("\n识别到的具体产品型号：")
            for model in context["identified_models"]:
                prompt_parts.append(f"- {model['series']} 系列的具体型号: {model['full_name']}")
                prompt_parts.append(f"  提示：匹配时请结合用户查询中的其他限定条件（如代次Gen、屏幕尺寸等）一起过滤")

        if context["identified_products"]:
            prompt_parts.append("\n识别到的完整产品型号：")
            for product in context["identified_products"]:
                prompt_parts.append(f"- {product['product_name']} -> {product['filter_condition']}")

        if context["generation_filters"]:
            prompt_parts.append("\n识别到的产品代次过滤：")
            for gen_filter in context["generation_filters"]:
                prompt_parts.append(f"- {gen_filter['term']} -> {gen_filter['filter_condition']}")

        if context["column_mappings"]:
            prompt_parts.append("\n数据库列映射：")
            for mapping in context["column_mappings"]:
                term_info = mapping["term"]
                for m in mapping["mappings"]:
                    prompt_parts.append(
                        f"- {term_info['term']} → 表: {m['table_name']}, 列: {m['column_name']} ({m['data_type']})"
                    )

        if context["time_expressions"]:
            prompt_parts.append("\n时间范围解析：")
            for time_expr in context["time_expressions"]:
                prompt_parts.append(f"- {time_expr['expression']}: {time_expr['description']}")
                prompt_parts.append(f"  SQL条件: {time_expr['sql_condition']}")

        context["enriched_prompt"] = "\n".join(prompt_parts)

        logger.info(f"查询上下文增强完成，识别到 {len(context['identified_terms'])} 个术语")

        return context


# 全局服务实例
term_service = TermService()
