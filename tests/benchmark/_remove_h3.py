# -*- coding: utf-8 -*-
"""把论文里的 8 条三级标题降级：
- 7 条合并到下一段正文开头（加粗序号前缀）
- 1 条 (3. 主要用例说明表) 直接删除（表1 caption 已说明）
"""
from pathlib import Path
from docx import Document

DOCX = Path(r"C:\Users\WYT\Desktop\基于LLM的企业智能BI系统设计与实现 - 副本.docx")

# (三级标题精确文字, 是否合并到下一段)
H3_ACTIONS = [
    ("1. Spring Boot",       True),
    ("2. Spring AI",         True),
    ("3. Next.js",           True),
    ("3. 主要用例说明表",       False),  # 直接删除
    ("1. 数据库设计原则",       True),
    ("2. 概念结构设计",         True),
    ("3. 主要数据表设计",       True),
    ("4. 表间关系说明",         True),
]
BODY_STYLE = "毕业论文-正文"


def find_h3(doc, text: str):
    for p in doc.paragraphs:
        if "三级标题" in (p.style.name or "") and (p.text or "").strip() == text:
            return p
    return None


def next_body_paragraph(doc, h3_para):
    """在 paragraphs 序列里找到 h3 之后第一个"毕业论文-正文"段。"""
    paragraphs = list(doc.paragraphs)
    # 用 _element 对比身份（Paragraph 对象可能是新创建的包装器）
    h3_elem = h3_para._element
    idx = None
    for i, q in enumerate(paragraphs):
        if q._element is h3_elem:
            idx = i
            break
    if idx is None:
        return None
    for j in range(idx + 1, len(paragraphs)):
        q = paragraphs[j]
        style = q.style.name or ""
        if "正文" in style and (q.text or "").strip():
            return q
        # 跳过图例/Caption；如果遇到下一个标题就停
        if "标题" in style:
            return None
    return None


def delete_paragraph(p) -> None:
    el = p._element
    el.getparent().remove(el)


def merge_into_next_body(doc, h3_text: str) -> bool:
    h3 = find_h3(doc, h3_text)
    if h3 is None:
        print(f"  [跳过] 未找到三级标题: {h3_text}")
        return False
    body = next_body_paragraph(doc, h3)
    if body is None:
        print(f"  [跳过] {h3_text} 之后没有可合并的正文段")
        return False
    # 保存原正文文字，清空其 runs
    original = body.text or ""
    for r in body.runs:
        r.text = ""
    # 新结构：加粗前缀 run + 普通正文 run
    prefix_run = body.runs[0] if body.runs else body.add_run()
    prefix_run.text = f"{h3_text}。"
    prefix_run.bold = True
    body.add_run(original.lstrip())
    delete_paragraph(h3)
    print(f"  [合并] {h3_text}  →  合并进下一段并加粗前缀")
    return True


def delete_h3(doc, h3_text: str) -> bool:
    h3 = find_h3(doc, h3_text)
    if h3 is None:
        print(f"  [跳过] 未找到三级标题: {h3_text}")
        return False
    delete_paragraph(h3)
    print(f"  [删除] {h3_text}")
    return True


def main() -> None:
    doc = Document(str(DOCX))
    print("=== 处理 8 条三级标题 ===")
    for text, merge in H3_ACTIONS:
        if merge:
            merge_into_next_body(doc, text)
        else:
            delete_h3(doc, text)
    doc.save(str(DOCX))
    # 复核
    doc2 = Document(str(DOCX))
    remaining = [
        (p.text or "").strip()
        for p in doc2.paragraphs
        if "三级标题" in (p.style.name or "") and (p.text or "").strip()
    ]
    print(f"\n保存后剩余三级标题: {remaining if remaining else '无 ✓'}")


if __name__ == "__main__":
    main()
