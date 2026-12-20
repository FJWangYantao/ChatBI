# -*- coding: utf-8 -*-
"""对论文执行 A/B/C/F/G/H 六项改动，一次性原地写入。"""
from __future__ import annotations
from pathlib import Path
from docx import Document

DOCX = Path(r"C:\Users\WYT\Desktop\基于LLM的企业智能BI系统设计与实现 - 副本.docx")


# --------- helpers ---------
def set_text(p, new_text: str) -> None:
    """保留段落样式，把文字整体替换为 new_text。"""
    for r in p.runs:
        r.text = ""
    if p.runs:
        p.runs[0].text = new_text
    else:
        p.text = new_text


def insert_paragraph_after(doc, target_p, text: str, style_name: str):
    """在 target_p 之后插入一个新段落，返回新 paragraph 对象。"""
    new_p = doc.add_paragraph(text, style=style_name)
    new_elem = new_p._element
    new_elem.getparent().remove(new_elem)
    target_p._element.addnext(new_elem)
    return new_p


def replace_in_paragraph(p, old: str, new: str) -> bool:
    """在段落全文里做 old→new 替换；若发生替换返回 True。"""
    full = p.text or ""
    if old not in full:
        return False
    set_text(p, full.replace(old, new))
    return True


def delete_paragraph(p) -> None:
    el = p._element
    el.getparent().remove(el)


# --------- 定位器 ---------
def find_by_prefix(doc, prefix: str, style_contains: str | None = None):
    for p in doc.paragraphs:
        if (p.text or "").strip().startswith(prefix):
            if style_contains and style_contains not in (p.style.name or ""):
                continue
            return p
    return None


def find_by_contains(doc, needle: str):
    for p in doc.paragraphs:
        if needle in (p.text or ""):
            return p
    return None
def change_A(doc) -> None:
    """绪论论文组织结构：第7章改成评估，追加第8章总结。"""
    p7 = find_by_contains(doc, "第7章总结全文并展望未来工作")
    if not p7:
        print("[A] 未找到原第 7 章描述段，跳过")
        return
    set_text(p7, "第7章给出系统评估与消融实验；")
    insert_paragraph_after(doc, p7, "第8章总结全文并展望未来工作。", p7.style.name)
    print("[A] 组织结构已更新为 8 章")


def change_B(doc) -> None:
    """绪论研究内容：追加第 6 条。"""
    p5 = find_by_contains(doc, "（5）集成安全代码沙箱")
    if not p5:
        print("[B] 未找到 (5) 代码沙箱段，跳过")
        return
    new_text = (
        "（6）设计累积消融实验，量化各知识增强组件对执行准确率的边际贡献，"
        "并在自建评估集上验证完整配置下的整体执行准确率。"
    )
    insert_paragraph_after(doc, p5, new_text, p5.style.name)
    print("[B] 研究内容已追加 (6) 评估条")


def change_C(doc) -> None:
    """中文摘要 + ABSTRACT 各加一句评估结果。"""
    # 中文摘要
    cn_old = ("并通过SSE实现分析过程的流式快速可视化反馈。"
              "系统已完成多轮对话")
    cn_new = ("并通过SSE实现分析过程的流式快速可视化反馈。"
              "在自建的104题评估集上，本文通过累积添加的消融实验对7个增强因子"
              "进行了逐项评估，系统在完整配置下取得87.5%的执行准确率，"
              "验证了知识增强机制对领域化Text2SQL任务的有效性。"
              "系统已完成多轮对话")
    en_old = ("providing streaming visual feedback during the analysis process. "
              "The design and implementation of core functions")
    en_new = ("providing streaming visual feedback during the analysis process. "
              "On a self-constructed evaluation set of 104 questions, "
              "a forward-additive ablation study over seven augmentation factors "
              "shows that the full configuration achieves an execution accuracy "
              "of 87.5%, demonstrating the effectiveness of knowledge augmentation "
              "for domain-specific Text-to-SQL. "
              "The design and implementation of core functions")
    hits = 0
    for p in doc.paragraphs:
        if replace_in_paragraph(p, cn_old, cn_new):
            hits += 1
            print("[C] 中文摘要已加入评估结论")
        if replace_in_paragraph(p, en_old, en_new):
            hits += 1
            print("[C] ABSTRACT 已加入评估结论")
    if hits < 2:
        print(f"[C] 警告: 预期 2 处替换，实际 {hits} 处")


def change_F(doc) -> None:
    """未来展望改写，结合实验结论。"""
    p = find_by_contains(doc, "可进一步加强领域知识库建设")
    if not p:
        print("[F] 未找到未来展望段，跳过")
        return
    full = p.text or ""
    # 原最后一句："未来，可进一步加强领域知识库建设...从而提升企业智能BI系统的实用价值和落地能力。"
    # 用固定的开头定位
    idx = full.find("未来，可进一步加强领域知识库建设")
    if idx < 0:
        print("[F] 未在段内定位到 '未来' 句，跳过")
        return
    head = full[:idx].rstrip()
    tail = (
        "未来工作可基于本文的消融实验结论进一步展开：其一，业务术语与列值映射"
        "合计贡献31.7个百分点，表明持续扩充领域知识库仍是准确率提升的核心抓手，"
        "后续可引入半自动术语挖掘机制降低人工维护成本；其二，SQL后处理纠错"
        "边际贡献仅1.0个百分点，可探索基于生成置信度的条件触发，以降低整体"
        "调用开销；其三，Thinking模式对困难题的增益显著高于简单题，可基于"
        "意图难度进行自适应启用，在响应时延与准确率之间取得更优的平衡。"
        "此外，当前评估集样本规模为104题，后续可通过扩充至500题以上的规模"
        "并引入多次重复评估，进一步提高结论的统计置信度。"
    )
    set_text(p, head + tail)
    print("[F] 未来展望已改写为具体化三点")
# -- G 的用例压缩 --
USECASE_REWRITES = [
    # (保留段的定位文本, 新文字, 跟在它后面需删除的段数)
    ("查询分析主用例主要面向业务用户",
     "查询分析主用例主要面向业务用户，用于支持用户通过自然语言方式完成数据查询、"
     "统计分析和结果获取，是本系统智能化能力的集中体现。用户在前端输入业务问题后，"
     "系统依次完成意图识别、实体抽取、Schema与业务术语上下文增强、Text2SQL生成"
     "与校验、数据库执行以及结果返回等步骤，并支持用户在同一会话中持续追问、"
     "修正条件，形成多轮分析过程。具体的前置条件、后置条件和异常处理路径汇总于表1。",
     3),
    ("数据源管理用例主要面向数据/系统管理员",
     "数据源管理用例主要面向数据/系统管理员，用于支持系统对不同业务数据库的接入、"
     "配置和维护。管理员可新增、修改、删除和重新测试数据源连接，并在多个业务"
     "数据库之间灵活切换，为后续自然语言查询、文件导入和Schema读取等功能提供"
     "数据基础，是系统实现可扩展性与可维护性的关键支撑。",
     3),
    ("文件导入用例主要面向数据/系统管理员",
     "文件导入用例主要面向数据/系统管理员，用于支持将CSV、Excel等结构化文件"
     "导入到指定数据源中，解决临时统计数据、补充业务数据或跨系统导出数据的"
     "接入问题。管理员选择文件后指定目标数据源、表名和表头策略，系统完成格式"
     "校验、字段解析与数据写入，并返回导入结果。通过该用例，系统无需依赖额外"
     "数据库管理工具即可快速扩展分析数据集。",
     2),
    ("知识库维护用例主要面向数据/系统管理员",
     "知识库维护用例主要面向数据/系统管理员，用于支持对业务术语、字段映射关系"
     "和时间表达式规则等领域知识进行持续维护。管理员可新增、修改、删除术语信息"
     "并维护其与数据库字段、表结构之间的映射，同时补充\"本季度\"\"上月\"\"同比\"等"
     "业务时间表达的解析规则，从而提升系统在企业语义理解方面的准确性与一致性。",
     2),
]


def change_G(doc) -> None:
    """压缩第三章用例分析：每个用例从 3-4 段压成 1 段，前置/后置留给表1。"""
    paragraphs = list(doc.paragraphs)
    for anchor_text, new_text, delete_count in USECASE_REWRITES:
        # 找到锚点段
        anchor_idx = None
        for i, p in enumerate(paragraphs):
            if (p.text or "").startswith(anchor_text):
                anchor_idx = i
                break
        if anchor_idx is None:
            print(f"[G] 未找到锚点: {anchor_text[:20]}...")
            continue
        # 改写锚点段
        set_text(paragraphs[anchor_idx], new_text)
        # 删除紧随其后的 delete_count 个段
        removed = 0
        for j in range(anchor_idx + 1, min(anchor_idx + 1 + delete_count, len(paragraphs))):
            tgt = paragraphs[j]
            if (tgt.style.name or "").endswith("正文") and tgt.text.strip():
                delete_paragraph(tgt)
                removed += 1
        print(f"[G] 压缩 {anchor_text[:12]}...: 改写 1 段 + 删除 {removed} 段")


def change_H(doc) -> None:
    """第五章小结末尾加第五/六章职责衔接语。"""
    needle = "为系统在企业自助分析场景中的应用提供了实现基础。"
    p = find_by_contains(doc, needle)
    if not p:
        print("[H] 未找到第五章小结段，跳过")
        return
    add = (
        "本章聚焦关键实现的宏观组织与模块职责划分；"
        "涉及LLM调度、工作流引擎、多Agent协同等细粒度的运行时机制，"
        "将在第六章详细展开。"
    )
    full = p.text or ""
    if add in full:
        print("[H] 衔接语已存在，跳过")
        return
    set_text(p, full.rstrip() + add)
    print("[H] 第五章小结已加入衔接语")


def main() -> None:
    doc = Document(str(DOCX))
    change_A(doc)
    change_B(doc)
    change_C(doc)
    change_F(doc)
    change_G(doc)
    change_H(doc)
    doc.save(str(DOCX))
    print(f"\n[ok] saved to {DOCX.name}")


if __name__ == "__main__":
    main()


