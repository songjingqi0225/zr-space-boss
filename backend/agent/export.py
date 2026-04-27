"""PDF and Word report generation from analysis results."""
import io
import os
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ── 注册中文字体 ──
# 优先用系统自带的微软雅黑，没有则用 reportlab 默认
FONT_REGISTERED = False
FONT_NAME = "Helvetica"
FONT_BOLD = "Helvetica-Bold"

def _register_font():
    global FONT_REGISTERED, FONT_NAME, FONT_BOLD
    if FONT_REGISTERED:
        return
    font_paths = [
        "C:/Windows/Fonts/msyh.ttc",      # 微软雅黑
        "C:/Windows/Fonts/simhei.ttf",     # 黑体
        "C:/Windows/Fonts/simsun.ttc",     # 宋体
    ]
    for fp in font_paths:
        if os.path.exists(fp):
            try:
                pdfmetrics.registerFont(TTFont("Chinese", fp))
                FONT_NAME = "Chinese"
                FONT_BOLD = "Chinese"
                FONT_REGISTERED = True
                return
            except Exception:
                continue
    FONT_REGISTERED = True


def generate_pdf(report: dict, metadata: dict = None) -> bytes:
    """生成 PDF 报告，返回 bytes"""
    _register_font()

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    meta = metadata or {}

    # ── 封面 ──
    _draw_cover(c, w, h, report, meta)
    c.showPage()

    # ── 核心结论 ──
    y = _draw_section_header(c, w, h, "核心结论")
    if report.get("answer"):
        y = _draw_label_value(c, w, y, "核心问题回答", report["answer"])
    y = _draw_label_value(c, w, y, "当前阶段", report.get("current_stage", "—"))
    y = _draw_label_value(c, w, y, "最可能发生", report.get("most_likely", "—"))
    y = _draw_label_value(c, w, y, "综合判断", report.get("summary", "—"))

    # ── 情景预测 ──
    y -= 10
    y = _draw_subtitle(c, w, y, "情景预测")
    for s in report.get("scenarios", []):
        name = s.get("name", "")
        prob = s.get("probability", 0)
        desc = s.get("description", "")
        y = _draw_scenario(c, w, y, name, prob, desc)

    c.showPage()

    # ── 关键转折点 ──
    y = _draw_section_header(c, w, h, "深度分析")
    y = _draw_subtitle(c, w, y, "关键转折点")
    for tp in report.get("turning_points", []):
        y = _draw_bullet(c, w, y, tp)

    y -= 10
    y = _draw_subtitle(c, w, y, "辩论收敛分析")
    y = _draw_wrapped_text(c, w, y, report.get("convergence", "—"))

    y -= 10
    y = _draw_subtitle(c, w, y, "高风险节点")
    for node in report.get("high_risk_nodes", []):
        y = _draw_bullet(c, w, y, node)

    y -= 10
    y = _draw_subtitle(c, w, y, "置信度")
    conf = report.get("confidence", 0)
    y = _draw_wrapped_text(c, w, y, f"{int(conf * 100)}%")

    c.showPage()

    # ── 证据与分歧 ──
    y = _draw_section_header(c, w, h, "支撑证据与分歧")
    y = _draw_subtitle(c, w, y, "支撑证据")
    for ev in report.get("evidence", []):
        y = _draw_bullet(c, w, y, ev)
        if y < 60:
            c.showPage()
            y = h - 40

    y -= 10
    y = _draw_subtitle(c, w, y, "未解决分歧")
    for d in report.get("disagreements", []):
        y = _draw_bullet(c, w, y, d)

    y -= 10
    y = _draw_subtitle(c, w, y, "不确定性说明")
    for l in report.get("limitations", []):
        y = _draw_bullet(c, w, y, l)

    # ── 页脚 ──
    c.save()
    return buf.getvalue()


def _draw_cover(c, w, h, report, meta):
    # 背景
    c.setFillColor(HexColor("#0a0a14"))
    c.rect(0, 0, w, h, fill=True, stroke=False)

    # 顶部装饰线
    c.setStrokeColor(HexColor("#ff2233"))
    c.setLineWidth(2)
    c.line(40, h - 60, w - 40, h - 60)

    # 公司名
    c.setFont(FONT_NAME, 10)
    c.setFillColor(HexColor("#52526a"))
    c.drawString(40, h - 50, "飞渡科技空间智能实验室")

    # 标题
    c.setFont(FONT_BOLD, 28)
    c.setFillColor(HexColor("#e2e2f0"))
    c.drawString(40, h - 160, "空间态势研判报告")

    # 副标题
    stage = report.get("current_stage", "")
    if stage:
        c.setFont(FONT_NAME, 14)
        c.setFillColor(HexColor("#8a8aaa"))
        c.drawString(40, h - 195, stage)

    # 元信息
    c.setFont(FONT_NAME, 10)
    c.setFillColor(HexColor("#52526a"))
    info_y = h - 260
    c.drawString(40, info_y, f"生成日期：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    info_y -= 18
    c.drawString(40, info_y, f"分析模型：{meta.get('model', 'N/A')}")
    info_y -= 18
    c.drawString(40, info_y, f"分析深度：{meta.get('depth', 'N/A')}")
    info_y -= 18
    is_ultimate = meta.get("is_ultimate", False)
    c.drawString(40, info_y, f"报告类型：{'终极报告' if is_ultimate else '初始报告'}")
    info_y -= 18
    if meta.get("question"):
        c.drawString(40, info_y, f"核心问题：{meta['question']}")

    # 底部装饰线
    c.setStrokeColor(HexColor("#1a1a28"))
    c.setLineWidth(0.5)
    c.line(40, 60, w - 40, 60)
    c.setFont(FONT_NAME, 8)
    c.setFillColor(HexColor("#32324a"))
    c.drawString(40, 45, "SPATIAL SITUATION DEMO — CONFIDENTIAL")
    c.drawRightString(w - 40, 45, "Powered by Multi-Agent Debate System")


def _draw_section_header(c, w, h, title):
    y = h - 40
    c.setFont(FONT_BOLD, 16)
    c.setFillColor(HexColor("#e2e2f0"))
    c.drawString(40, y, f"◆ {title}")
    c.setStrokeColor(HexColor("#1a1a28"))
    c.setLineWidth(0.5)
    y -= 8
    c.line(40, y, w - 40, y)
    return y - 20


def _draw_subtitle(c, w, y, title):
    c.setFont(FONT_BOLD, 11)
    c.setFillColor(HexColor("#ff2233"))
    c.drawString(40, y, f"▸ {title}")
    return y - 18


def _draw_label_value(c, w, y, label, value):
    c.setFont(FONT_BOLD, 10)
    c.setFillColor(HexColor("#8a8aaa"))
    c.drawString(40, y, f"{label}：")
    y -= 16
    y = _draw_wrapped_text(c, w, y, value)
    return y - 8


def _draw_wrapped_text(c, w, y, text, font_size=10):
    c.setFont(FONT_NAME, font_size)
    c.setFillColor(HexColor("#c0c0d8"))
    max_width = w - 100
    chars_per_line = int(max_width / (font_size * 0.6))
    lines = []
    while text:
        lines.append(text[:chars_per_line])
        text = text[chars_per_line:]
    for line in lines:
        if y < 60:
            c.showPage()
            y = A4[1] - 40
        c.drawString(50, y, line)
        y -= font_size + 4
    return y


def _draw_bullet(c, w, y, text):
    if y < 60:
        c.showPage()
        y = A4[1] - 40
    c.setFont(FONT_NAME, 10)
    c.setFillColor(HexColor("#c0c0d8"))
    c.drawString(50, y, f"· {text[:80]}")
    y -= 16
    if len(text) > 80:
        y = _draw_wrapped_text(c, w, y, text[80:], 9)
    return y


def generate_word(report: dict, metadata: dict = None) -> bytes:
    """生成 Word 报告，返回 bytes"""
    from docx import Document
    from docx.shared import Pt, Inches, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()
    meta = metadata or {}

    # ── 设置默认字体 ──
    style = doc.styles['Normal']
    font = style.font
    font.name = '微软雅黑'
    font.size = Pt(10.5)
    style.element.rPr.rFonts.set('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}eastAsia', '微软雅黑')

    # ── 封面 ──
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('飞渡科技空间智能实验室')
    run.font.size = Pt(12)
    run.font.color.rgb = RGBColor(0x52, 0x52, 0x6a)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('空间态势研判报告')
    run.font.size = Pt(26)
    run.font.bold = True

    stage = report.get("current_stage", "")
    if stage:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(stage)
        run.font.size = Pt(14)
        run.font.color.rgb = RGBColor(0x8a, 0x8a, 0xaa)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    info_lines = [
        f"生成日期：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"分析模型：{meta.get('model', 'N/A')}",
        f"分析深度：{meta.get('depth', 'N/A')}",
        f"报告类型：{'终极报告' if meta.get('is_ultimate') else '初始报告'}",
    ]
    if meta.get("question"):
        info_lines.append(f"核心问题：{meta['question']}")
    run = p.add_run('\n'.join(info_lines))
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

    doc.add_page_break()

    # ── 核心结论 ──
    doc.add_heading('核心结论', level=1)
    if report.get("answer"):
        doc.add_heading('核心问题回答', level=2)
        doc.add_paragraph(report["answer"])
    doc.add_heading('当前阶段', level=2)
    doc.add_paragraph(report.get("current_stage", "—"))
    doc.add_heading('最可能发生', level=2)
    doc.add_paragraph(report.get("most_likely", "—"))
    doc.add_heading('综合判断', level=2)
    doc.add_paragraph(report.get("summary", "—"))

    # ── 情景预测 ──
    doc.add_heading('情景预测', level=1)
    scenarios = report.get("scenarios", [])
    if scenarios:
        table = doc.add_table(rows=1, cols=3)
        table.style = 'Table Grid'
        hdr = table.rows[0].cells
        hdr[0].text = '情景'
        hdr[1].text = '概率'
        hdr[2].text = '描述'
        for s in scenarios:
            row = table.add_row().cells
            row[0].text = s.get("name", "")
            row[1].text = f"{s.get('probability', 0)}%"
            row[2].text = s.get("description", "")

    doc.add_page_break()

    # ── 关键转折点 ──
    doc.add_heading('关键转折点', level=1)
    for tp in report.get("turning_points", []):
        doc.add_paragraph(tp, style='List Bullet')

    # ── 辩论收敛分析 ──
    doc.add_heading('辩论收敛分析', level=1)
    doc.add_paragraph(report.get("convergence", "—"))

    # ── 高风险节点 ──
    doc.add_heading('高风险节点', level=1)
    for node in report.get("high_risk_nodes", []):
        doc.add_paragraph(node, style='List Bullet')

    # ── 置信度 ──
    conf = report.get("confidence", 0)
    doc.add_heading('置信度', level=1)
    doc.add_paragraph(f"{int(conf * 100) if isinstance(conf, float) else conf}%")

    # ── 支撑证据 ──
    doc.add_heading('支撑证据', level=1)
    for ev in report.get("evidence", []):
        doc.add_paragraph(ev, style='List Bullet')

    # ── 未解决分歧 ──
    doc.add_heading('未解决分歧', level=1)
    for d in report.get("disagreements", []):
        doc.add_paragraph(d, style='List Bullet')

    # ── 不确定性说明 ──
    doc.add_heading('不确定性说明', level=1)
    for l in report.get("limitations", []):
        doc.add_paragraph(l, style='List Bullet')

    # ── 页脚 ──
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('SPATIAL SITUATION DEMO — Powered by Multi-Agent Debate System')
    run.font.size = Pt(8)
    run.font.color.rgb = RGBColor(0x99, 0x99, 0x99)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _draw_scenario(c, w, y, name, prob, desc):
    if y < 80:
        c.showPage()
        y = A4[1] - 40
    # 名称和概率
    c.setFont(FONT_BOLD, 10)
    c.setFillColor(HexColor("#e2e2f0"))
    c.drawString(50, y, name)
    c.setFillColor(HexColor("#ff2233"))
    c.drawRightString(w - 50, y, f"{prob}%")
    y -= 14
    # 概率条
    bar_w = (w - 120) * prob / 100
    c.setFillColor(HexColor("#1a1a28"))
    c.rect(50, y, w - 120, 6, fill=True, stroke=False)
    c.setFillColor(HexColor("#ff2233"))
    c.rect(50, y, bar_w, 6, fill=True, stroke=False)
    y -= 14
    # 描述
    if desc:
        y = _draw_wrapped_text(c, w, y, desc, 9)
    y -= 6
    return y
