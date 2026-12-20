# -*- coding: utf-8 -*-
"""向毕业论文 docx 注入新的第七章「系统评估与消融实验」。

- 在第六章「（九）小结」正文段之后插入新一级标题、二级标题、正文、表格和图片
- 修改原第七章「七、总结与展望」为「八、总结与展望」
- 改动 295、296 段的措辞：把「量化评估不足」从不足之处里去掉
"""
from __future__ import annotations
import io, json, sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
matplotlib.rcParams["font.family"] = "Microsoft YaHei"
matplotlib.rcParams["axes.unicode_minus"] = False
import matplotlib.pyplot as plt

from docx import Document
from docx.shared import Inches, Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

DOCX = Path(r"C:\Users\WYT\Desktop\基于LLM的企业智能BI系统设计与实现 - 副本.docx")
FIG_PATH = Path("tests/benchmark/results/figure_20_ablation_curve.png")

H1, H2 = "毕业论文-一级标题", "毕业论文-二级标题"
BODY, CAPTION = "毕业论文-正文", "毕业论文-图例说明"
TBL_STYLE = "Normal Table"

# 实验核心数据（来自 tests/benchmark/results/ablation_summary.md）
STEPS = ["C0", "C1", "C2", "C3", "C4", "C5", "C6", "C7"]
STEP_ACTION = ["全关基线", "+schema", "+col_mapping", "+terms",
               "+time", "+strict", "+sql_correction", "+thinking"]
OVERALL = [0.0, 36.5, 51.0, 68.3, 76.9, 79.8, 80.8, 87.5]
DELTA = [None, 36.5, 14.4, 17.3, 8.7, 2.9, 1.0, 6.7]
# 分难度（来自各组 summary.by_difficulty）
DIFF_ROWS = [
    ("C0", 0.0, 0.0, 0.0),
    ("C1", 80.0, 30.0, 35.3),
    ("C2", 100.0, 43.3, 50.0),
    ("C3", 100.0, 63.3, 67.7),
    ("C4", 100.0, 75.0, 73.5),
    ("C5", 100.0, 78.3, 76.5),
    ("C6", 100.0, 80.0, 76.5),
    ("C7", 100.0, 86.7, 85.3),
]
# 各因子是否开启（按 STEPS 顺序，列顺序: schema, col_map, terms, time, strict, sql_corr, think）
FLAGS = [
    [0,0,0,0,0,0,0],
    [1,0,0,0,0,0,0],
    [1,1,0,0,0,0,0],
    [1,1,1,0,0,0,0],
    [1,1,1,1,0,0,0],
    [1,1,1,1,1,0,0],
    [1,1,1,1,1,1,0],
    [1,1,1,1,1,1,1],
]
FLAG_LABELS = ["schema", "col_map", "terms", "time", "strict", "sql_corr", "think"]
# 数据集分布
DIFF_DIST = [("简单", 10, 9.6), ("中等", 60, 57.7), ("困难", 34, 32.7)]
CAT_DIST = [
    ("基础总量与时间口径", 10), ("产品/系列/生命周期/SS/EOL", 10),
    ("配置/属性维度", 10), ("复杂交叉维度 ODM+Geo+产品", 10),
    ("分组统计/月季度明细", 8), ("ODM/工厂维度", 8),
    ("Geo/国家/区域维度", 8), ("对比/同比/差异分析", 8),
    ("趋势分析", 8), ("占比/Mix/分布/贡献", 8),
    ("排名/最大最小/列表/存在性", 8), ("特殊指标/Forecast-Order/阈值", 8),
]


def draw_figure(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(8.0, 4.2), dpi=160)
    xs = list(range(len(STEPS)))
    ax.plot(xs, OVERALL, marker="o", linewidth=2.2, color="#2E86AB",
            markersize=7, markerfacecolor="#2E86AB", markeredgecolor="white")
    for i, (o, d) in enumerate(zip(OVERALL, DELTA)):
        ax.annotate(f"{o:.1f}%", (i, o), textcoords="offset points",
                    xytext=(0, 11), ha="center", fontsize=9, color="#222")
        if d is not None:
            ax.annotate(f"+{d:.1f}", (i, o), textcoords="offset points",
                        xytext=(0, -18), ha="center", fontsize=8, color="#888")
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{s}\n{a}" for s, a in zip(STEPS, STEP_ACTION)], fontsize=9)
    ax.set_ylabel("执行准确率 (%)", fontsize=11)
    ax.set_ylim(-5, 102)
    ax.set_yticks(range(0, 101, 20))
    ax.grid(True, axis="y", alpha=0.3, linestyle="--")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def find_anchor(doc: Document) -> "docx.oxml.OxmlElement":
    for p in doc.paragraphs:
        if "本章从意图路由" in p.text:
            return p._element
    raise RuntimeError("找不到第六章小结段落")


def mk_anchor_helpers(doc, anchor):
    """返回 (state, insert_para, insert_table, insert_picture) 四件套；state 可变保存当前 anchor。"""
    state = {"a": anchor}

    def _move_after(elem):
        elem.getparent().remove(elem)
        state["a"].addnext(elem)
        state["a"] = elem

    def ins_para(text: str, style: str) -> None:
        p = doc.add_paragraph(text, style=style)
        _move_after(p._element)

    def ins_table(rows: int, cols: int):
        tbl = doc.add_table(rows=rows, cols=cols)
        tbl.style = TBL_STYLE
        tbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _move_after(tbl._element)
        return tbl

    def ins_picture(path: Path, width=Inches(5.8)):
        p = doc.add_paragraph(style=BODY)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(path), width=width)
        _move_after(p._element)

    return ins_para, ins_table, ins_picture
def fill_header_row(row, texts):
    for c, t in zip(row.cells, texts):
        c.text = ""
        p = c.paragraphs[0]
        run = p.add_run(t)
        run.bold = True


def fill_row(row, texts):
    for c, t in zip(row.cells, texts):
        c.text = str(t)


def inject_chapter(doc: Document) -> None:
    anchor = find_anchor(doc)
    ins_para, ins_table, ins_picture = mk_anchor_helpers(doc, anchor)

    # ========== 一级标题 ==========
    ins_para("七、企业智能BI系统评估与消融实验", H1)

    # ---------- 二级 1：评估目标与指标 ----------
    ins_para("（一）评估目标与指标定义", H2)
    ins_para(
        "为验证系统各模块对查询准确性的实际贡献，本文在自建评估集上对系统的"
        "Text2SQL核心链路进行了消融实验。不同于传统的逐项剔除消融思路，本文"
        "采用累积添加的消融范式，即从完全关闭所有知识增强模块的基线开始，按"
        "依赖层次逐步打开每一个功能，直至复现完整系统。该方式可以直观反映每"
        "一个知识增强组件在已有基础上带来的边际增益，便于为后续工程取舍提供"
        "数据支撑。",
        BODY,
    )
    ins_para(
        "评估指标采用执行准确率（Execution Accuracy, EX），即模型生成的SQL"
        "在目标数据库上的执行结果表与标准SQL的执行结果表在列集合与行集合层"
        "面保持一致。该指标已被Spider、BIRD等主流Text-to-SQL评测基准所广泛"
        "采用，能够规避SQL表层差异（如列顺序、别名、等价写法）所带来的误判。",
        BODY,
    )

    # ---------- 二级 2：数据集 ----------
    ins_para("（二）评估数据集构建", H2)
    ins_para(
        "评估数据集共包含104道真实企业分析场景下的自然语言问题，覆盖基础总"
        "量口径、多维分组、排名筛选、同比对比、Geo/ODM维度交叉等业务典型"
        "查询模式。每道题目由领域人员撰写对应的标准SQL，并在目标数据库上预"
        "先执行得到基准结果集。题目按难度分为简单、中等和困难三类，按业务主"
        "题划分为12个类别，难度分布与类别分布分别如表12、表13所示。",
        BODY,
    )
    ins_para("表12 评估数据集难度分布", CAPTION)
    t12 = ins_table(1 + len(DIFF_DIST), 3)
    fill_header_row(t12.rows[0], ["难度", "题数", "占比"])
    for i, (lbl, n, pct) in enumerate(DIFF_DIST, 1):
        fill_row(t12.rows[i], [lbl, n, f"{pct:.1f}%"])

    ins_para("表13 评估数据集类别分布", CAPTION)
    t13 = ins_table(1 + len(CAT_DIST), 2)
    fill_header_row(t13.rows[0], ["业务类别", "题数"])
    for i, (cat, n) in enumerate(CAT_DIST, 1):
        fill_row(t13.rows[i], [cat, n])
    # ---------- 二级 3：实验设计 ----------
    ins_para("（三）累积消融实验设计", H2)
    ins_para(
        "本文将系统的查询增强能力拆解为六个可独立切换的配置开关：数据库Schema"
        "上下文注入（schema_context）、列值映射（mcp_col_mapping）、业务术语"
        "展开（mcp_terms）、时间表达式解析（mcp_time）、时间条件严格规则"
        "（mcp_strict）以及SQL后处理纠错（sql_correction）；并以LLM的thinking"
        "模式作为第七个可切换因子。七个因子按照基础层、语义层、后处理层的依赖"
        "顺序累积打开，形成C0至C7共8个实验配置，如表14所示。",
        BODY,
    )
    ins_para(
        "配置切换通过Spring Boot的外部化配置机制实现，消融脚本在每组实验前以"
        "环境变量覆盖相应的chatbi.experiment.*属性并重启后端服务，以确保各组"
        "之间不存在配置污染；thinking模式通过LLM请求头的专用字段单独控制。每"
        "组实验均在相同数据集上执行全部104道题目，使用相同的底层LLM服务与采"
        "样参数，仅切换上述配置开关，以保证各组结果之间的可比性。",
        BODY,
    )
    ins_para("表14 累积消融实验配置矩阵", CAPTION)
    t14 = ins_table(1 + len(STEPS), 2 + len(FLAG_LABELS))
    fill_header_row(t14.rows[0], ["配置", "累积动作"] + FLAG_LABELS)
    for i, (tag, action, row_flags) in enumerate(zip(STEPS, STEP_ACTION, FLAGS), 1):
        cells = [tag, action] + ["✓" if f else "✗" for f in row_flags]
        fill_row(t14.rows[i], cells)

    # ---------- 二级 4：实验结果 ----------
    ins_para("（四）实验结果", H2)
    ins_para(
        "各配置在104题评估集上的总体执行准确率及每一步相对于前一步的边际增益"
        "如表15所示。从C0全关配置的0.0%出发，系统随知识增强模块的逐步叠加呈"
        "现稳定递增趋势，在C7（启用全部七个因子）时达到87.5%的最高准确率。"
        "图20展示了执行准确率随功能叠加的累积变化曲线。",
        BODY,
    )
    ins_para("表15 各配置执行准确率与边际增益", CAPTION)
    t15 = ins_table(1 + len(STEPS), 4)
    fill_header_row(t15.rows[0], ["配置", "累积动作", "执行准确率", "Δ step"])
    for i, (tag, action, acc, d) in enumerate(zip(STEPS, STEP_ACTION, OVERALL, DELTA), 1):
        delta_cell = "—" if d is None else f"+{d:.1f} pp"
        fill_row(t15.rows[i], [tag, action, f"{acc:.1f}%", delta_cell])

    ins_picture(FIG_PATH)
    ins_para("图20 执行准确率随功能叠加的累积变化曲线", CAPTION)

    ins_para(
        "为进一步分析各组件在不同难度题目上的表现，表16按简单、中等、困难三"
        "档给出了各配置的分难度执行准确率。可以观察到，简单题在C2（启用列值"
        "映射）之后即已达到100%的饱和状态，中等与困难题目则随后续组件的叠加"
        "持续获得提升，thinking模式对困难题目的拉动尤为明显。",
        BODY,
    )
    ins_para("表16 各配置分难度执行准确率", CAPTION)
    t16 = ins_table(1 + len(DIFF_ROWS), 4)
    fill_header_row(t16.rows[0], ["配置", "简单", "中等", "困难"])
    for i, (tag, e, m, h) in enumerate(DIFF_ROWS, 1):
        fill_row(t16.rows[i], [tag, f"{e:.1f}%", f"{m:.1f}%", f"{h:.1f}%"])
    # ---------- 二级 5：分析与讨论 ----------
    ins_para("（五）结果分析与讨论", H2)
    ins_para(
        "从表15的边际增益可以得到以下几点观察。第一，Schema上下文注入的贡献"
        "最大，单项拉动36.5个百分点。该结果符合预期：在缺失表结构信息的前提"
        "下，模型无法知道可用的表名与字段，后续所有语义增强模块也失去作用对"
        "象。Schema注入是整个查询链路的基础前提。",
        BODY,
    )
    ins_para(
        "第二，业务术语展开（+17.3 pp）与列值映射（+14.4 pp）构成知识增强的"
        "主力，两者合计贡献31.7个百分点，超过除Schema之外其他所有增强模块之"
        "和。这说明在垂直业务场景下，领域知识层面的歧义消解（业务黑话到指标"
        "与字段的映射、枚举值到过滤条件的映射）是Text2SQL准确性的关键瓶颈，"
        "MCP知识服务的核心价值也正集中于此。",
        BODY,
    )
    ins_para(
        "第三，SQL后处理纠错的边际贡献最小，仅为1.0个百分点。这表明当Prompt"
        "层面的知识增强足够到位时，模型生成的SQL本身已具备较高正确率，后处理"
        "纠错的作用空间有限；但该模块在异常SQL上仍具备兜底价值，不宜直接移"
        "除，后续可以考虑根据生成SQL的置信度或语法检查结果进行条件触发，以降"
        "低整体调用成本。",
        BODY,
    )
    ins_para(
        "第四，Thinking模式带来6.7个百分点的整体增益，但该增益主要集中在困难"
        "题目上（困难分项+8.8 pp），简单题已在较早阶段饱和，中等题的提升幅度"
        "也明显小于困难题。这说明深度推理对复杂查询有明确价值，对简单查询则"
        "收益递减；同时在部分简单类别上观察到小幅倒退，提示Thinking模式可能"
        "带来过度推理的副作用，工程上可考虑按题目难度或意图类别选择性启用，"
        "以在响应时延与准确率之间取得更优的平衡。",
        BODY,
    )

    # ---------- 二级 6：小结 ----------
    ins_para("（六）小结", H2)
    ins_para(
        "本章围绕系统的效果评估与消融实验进行了说明，通过累积添加的消融范式"
        "在104题自建评估集上对Schema上下文、列值映射、业务术语、时间解析、"
        "严格规则、SQL纠错以及Thinking模式七个因子进行了逐项分析。实验结果"
        "表明，完整配置下系统的执行准确率达到87.5%，各知识增强组件在不同维"
        "度上均带来了可量化的边际增益，验证了系统在企业自助分析场景下的有效"
        "性；同时也识别出后处理纠错贡献有限、Thinking模式对简单题存在副作用"
        "等现象，为后续优化方向提供了依据。",
        BODY,
    )


def amend_summary_chapter(doc: Document) -> None:
    """把原'七、总结与展望'改成'八、...'；修正 295、296 段的措辞。"""
    for p in doc.paragraphs:
        text = (p.text or "").strip()
        if text == "七、总结与展望":
            # 改第一个 run 的文字，保留样式
            runs = p.runs
            if runs:
                runs[0].text = "八、总结与展望"
                for r in runs[1:]:
                    r.text = ""
            else:
                p.text = "八、总结与展望"
            break

    # 296 段那一整段开头「本文对系统效果的量化评估还不够充分...」要删掉那一句
    for p in doc.paragraphs:
        full = p.text or ""
        if "本文对系统效果的量化评估还不够充分" in full:
            # 找到该句起止位置并抹掉
            start = full.find("本文对系统效果的量化评估还不够充分")
            # 这句话以「。」或下个句号结尾
            # 我们保守地把从该起点到下一个句号（含）的文本移除
            rest_idx = full.find("。", start)
            if rest_idx == -1:
                new_text = full[:start].rstrip()
            else:
                new_text = (full[:start] + full[rest_idx + 1:]).strip()
            # 写回：清掉所有 run，再放一个 run 承载新文本
            for r in p.runs:
                r.text = ""
            if p.runs:
                p.runs[0].text = new_text
            else:
                p.text = new_text
            break


def main() -> None:
    draw_figure(FIG_PATH)
    print(f"[inject] figure saved: {FIG_PATH}")
    doc = Document(str(DOCX))
    inject_chapter(doc)
    amend_summary_chapter(doc)
    doc.save(str(DOCX))
    print(f"[inject] saved: {DOCX}")


if __name__ == "__main__":
    main()




