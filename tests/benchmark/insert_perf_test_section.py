"""
将系统端到端性能测试结果插入论文 .docx 文件。
插入位置：第5章"（六）小结"段落之后、"总结与展望"一级标题之前。
"""
import sys
sys.stdout.reconfigure(encoding='utf-8')

from docx import Document
from docx.shared import Pt, Cm
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from copy import deepcopy

THESIS_PATH = r'C:\Users\WYT\Desktop\基于LLM的企业智能BI系统设计与实现 .docx'

doc = Document(THESIS_PATH)

# 找到插入位置：段落369（小结内容）之后
# 我们在"总结与展望"一级标题之前插入
insert_before_idx = None
for i, para in enumerate(doc.paragraphs):
    if para.style.name == '毕业论文-一级标题' and '总结与展望' in para.text:
        insert_before_idx = i
        break

if insert_before_idx is None:
    print("ERROR: 找不到'总结与展望'段落")
    sys.exit(1)

print(f"将在段落 [{insert_before_idx}] '总结与展望' 之前插入性能测试内容")

# 获取插入点的 XML 元素
insert_before_element = doc.paragraphs[insert_before_idx]._element
body = doc.element.body

def add_paragraph_before(text, style_name):
    """在指定元素前插入段落"""
    new_para = OxmlElement('w:p')
    body.insert(list(body).index(insert_before_element), new_para)
    from docx.text.paragraph import Paragraph
    p = Paragraph(new_para, doc)
    p.style = doc.styles[style_name]
    p.add_run(text)
    return new_para

def add_table_before(headers, rows):
    """在指定元素前插入表格"""
    num_cols = len(headers)
    tbl = OxmlElement('w:tbl')
    body.insert(list(body).index(insert_before_element), tbl)

    from docx.table import Table
    # 用 document 的 add_table 然后移动
    table = doc.add_table(rows=1 + len(rows), cols=num_cols)
    table.style = 'Table Grid'
    # 填充表头
    for j, h in enumerate(headers):
        table.rows[0].cells[j].text = h
    # 填充数据
    for i, row_data in enumerate(rows):
        for j, val in enumerate(row_data):
            table.rows[i+1].cells[j].text = str(val)
    # 移动表格到正确位置
    tbl_element = table._tbl
    body.remove(tbl_element)
    body.insert(list(body).index(insert_before_element), tbl_element)
    return table

# === 插入内容 ===

# 二级标题
add_paragraph_before('（七）系统端到端性能测试', '毕业论文-二级标题')

# 正文段落1
add_paragraph_before(
    '为验证系统在实际使用场景下的端到端性能表现，本文设计了一组包含10个典型业务查询的性能测试用例。'
    '测试覆盖了不同时间粒度（月度、季度、半年度、全年）、不同产品范围（全产品、NB产品、消费NB）'
    '以及不同财年表述方式（自然年月、财年财季）的查询场景，能够较为全面地反映系统在日常使用中的性能水平。',
    '毕业论文-正文'
)

add_paragraph_before(
    '测试环境使用DeepSeek-v4-flash模型，通过Python自动化脚本向系统后端发送HTTP请求并解析SSE流式响应，'
    '逐条记录各项性能指标。每条测试用例均经过完整的PlanningAgent工作流处理，'
    '包括意图识别、语义锚定、知识增强、SQL生成与执行、结果返回等全部环节。'
    '测试指标包括：首字响应延迟（从发送请求到接收第一个有效内容token的时间）、'
    '端到端响应时间（从发送请求到完整响应结束的总耗时）、Token消耗量（单次请求的总token使用数）、'
    '提示词缓存命中率（DeepSeek服务端自动缓存命中的token占比）以及SQL执行成功率'
    '（系统生成的SQL能否成功执行并返回正确结果）。测试结果如表17所示。',
    '毕业论文-正文'
)

# 表17标题
add_paragraph_before('表17  系统端到端性能测试结果', '毕业论文-图例说明')

# 表17数据
table17_headers = ['编号', '测试问题', '首字延迟(ms)', '端到端耗时(ms)', 'Token消耗', '缓存命中(tokens)', 'SQL执行']
table17_rows = [
    ['Q001', '2024年4月所有产品的出货量一共多少？', '6816', '15770', '12454', '11776', '成功'],
    ['Q002', '23财年消费NB后半年一共出了多少货？', '8356', '38561', '19942', '18432', '成功'],
    ['Q003', 'FY23全年所有产品的出货量', '6193', '19937', '13408', '11776', '成功'],
    ['Q004', '2024年第一季度所有NB产品的出货量多少', '7642', '17853', '12466', '11648', '成功'],
    ['Q005', 'FY21全年所有产品的出货量是多少？', '6894', '17067', '12386', '11392', '成功'],
    ['Q006', 'FY22Q4所有产品总出货量是多少？', '7453', '30323', '26328', '24704', '成功'],
    ['Q007', '2023年10月所有产品的出货量是多少？', '6914', '27591', '19117', '17664', '成功'],
    ['Q008', 'FY24上半年所有产品的出货量是多少？', '7832', '51158', '22533', '18816', '成功'],
    ['Q009', '2025年1月所有NB产品的总出货量是多少？', '7978', '37209', '33878', '31744', '成功'],
    ['Q010', 'FY23每个财季的出货量分别是多少？', '6922', '19137', '12525', '11648', '成功'],
]
add_table_before(table17_headers, table17_rows)

# 表18标题
add_paragraph_before('表18  性能测试汇总指标', '毕业论文-图例说明')

# 表18数据
table18_headers = ['指标', '数值']
table18_rows = [
    ['SQL执行成功率', '100%（10/10）'],
    ['平均首字响应延迟', '7300ms'],
    ['平均端到端响应时间', '27461ms'],
    ['平均Token消耗', '18504'],
    ['提示词缓存命中率', '96.0%（169600/176736）'],
]
add_table_before(table18_headers, table18_rows)

# 分析段落
add_paragraph_before(
    '从测试结果可以得出以下结论。',
    '毕业论文-正文'
)

add_paragraph_before(
    '第一，SQL执行成功率达到100%，表明系统的语义理解、知识增强和SQL生成流程'
    '能够正确处理各类业务查询，包括涉及财年映射、产品分类等需要领域知识的复杂场景。'
    '这一结果与消融实验中完整配置下87.5%的执行准确率形成互补：消融实验使用的是覆盖'
    '多种难度的104题标准评估集，而本次性能测试侧重于验证系统在典型使用场景下的端到端可用性。',
    '毕业论文-正文'
)

add_paragraph_before(
    '第二，平均首字响应延迟为7300ms，主要由模型推理的思考阶段决定。'
    '在流式传输架构下，用户无需等待完整响应即可看到系统的中间状态反馈'
    '（如"思考中""生成SQL中"等），有效降低了感知等待时间。',
    '毕业论文-正文'
)

add_paragraph_before(
    '第三，端到端响应时间平均为27.5秒，其中涉及多轮工具调用的复杂查询'
    '（如Q002、Q008、Q009）耗时较长，这是因为系统需要经历'
    '"SQL生成→执行→结果验证→可能的重试"等多个环节。'
    '简单查询（如Q001、Q004、Q005）可在15至18秒内完成。',
    '毕业论文-正文'
)

add_paragraph_before(
    '第四，提示词缓存命中率高达96.0%，这得益于系统提示词和Schema信息在多次请求间保持稳定，'
    'DeepSeek服务端的自动缓存机制有效减少了重复计算，降低了推理成本。'
    '在实际部署中，高缓存命中率意味着系统的边际调用成本远低于首次调用，有利于控制运营成本。',
    '毕业论文-正文'
)

# 保存
doc.save(THESIS_PATH)
print("已成功插入系统端到端性能测试章节并保存。")