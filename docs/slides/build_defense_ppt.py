#!/usr/bin/env python3
"""
生成《GIS 算法基础》期末答辩汇报 PPT（严格 10 页，16:9 宽屏）：
- 主题配色与项目核心统计图统一：「深墨绿 #1E2E28 × 月白 #F3F0E8 × 竹青 #6E8C6B × 暖陶赭 #C47D52」
- 首尾深色封面/收官 + 中间浅色内容（Sandwich 结构），无标题下划线，留白充足（≥0.5" 边距）
- 所有嵌入图件均按原始像素纵横比等比缩放，严禁拉伸变形。
输出路径：docs/slides/石湖校区校园噪声制图_期末汇报.pptx
"""

from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE


PROJECT_ROOT = Path(__file__).resolve().parents[2]
FIG_DIR = PROJECT_ROOT / "outputs" / "figures"
POINTS_IMG = (
    PROJECT_ROOT
    / "02_work"
    / "01_data preprocessing"
    / "01_data_range"
    / "point"
    / "points_final.png"
)
OUT_PPTX = PROJECT_ROOT / "docs" / "slides" / "石湖校区校园噪声制图_期末汇报.pptx"

# 调色板
C_INK = RGBColor(0x1E, 0x2E, 0x28)      # 主深墨绿
C_DARK = RGBColor(0x2F, 0x4A, 0x41)     # 次深墨绿
C_BAMBOO = RGBColor(0x6E, 0x8C, 0x6B)   # 竹青
C_CLAY = RGBColor(0xC4, 0x7D, 0x52)     # 暖陶赭（高亮/警示）
C_BG = RGBColor(0xF3, 0xF0, 0xE8)       # 月白画布
C_CARD = RGBColor(0xFF, 0xFF, 0xFF)     # 纯白卡片
C_BORDER = RGBColor(0xD6, 0xD2, 0xC7)   # 素灰边框
C_MUTED = RGBColor(0x5E, 0x6B, 0x66)    # 辅助灰绿
C_MIST = RGBColor(0xE6, 0xE2, 0xD8)     # 浅暖灰
C_WHITE = RGBColor(0xFF, 0xFF, 0xFF)
C_CREAM = RGBColor(0xEA, 0xE5, 0xD9)

FONT_HEAD = "微软雅黑"
FONT_BODY = "微软雅黑"


def set_slide_bg(slide, color: RGBColor):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, left, top, width, height, fill_color, border_color=None, border_pt=1.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    if border_color is not None:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    if rounded:
        shp.adjustments[0] = 0.06
    return shp


def add_textbox(slide, left, top, width, height, text="", font_size=14, bold=False,
                color=C_INK, align=PP_ALIGN.LEFT, font_name=FONT_BODY, valign=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.03)
    tf.margin_bottom = Inches(0.03)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font_name
    run.font.size = Pt(font_size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def add_bullets(slide, left, top, width, height, items: list[tuple[str, str]],
                font_size=13.5, space_after=8, text_color=C_INK, accent_color=C_DARK):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    for i, (head, body) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.22
        r0 = p.add_run()
        r0.text = "▪ "
        r0.font.name = FONT_BODY
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = C_CLAY
        if head:
            r1 = p.add_run()
            r1.text = head
            r1.font.name = FONT_HEAD
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = accent_color
        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT_BODY
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = text_color
    return tb


def add_picture_fit(slide, img_path: Path, box_l, box_t, box_w, box_h, add_frame=True):
    """按原图纵横比等比缩放并居中放入目标矩形框，绝不拉伸变形。"""
    if add_frame:
        add_rect(slide, box_l, box_t, box_w, box_h, C_CARD, border_color=C_BORDER, border_pt=1.0, rounded=False)
    if not img_path.exists():
        add_textbox(slide, box_l + 0.1, box_t + 0.1, box_w - 0.2, 0.5, f"Missing: {img_path.name}", color=C_CLAY)
        return
    pad = 0.08 if add_frame else 0.0
    avail_w = box_w - 2 * pad
    avail_h = box_h - 2 * pad
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(avail_w / iw, avail_h / ih)
    w = iw * ratio
    h = ih * ratio
    l = box_l + (box_w - w) / 2.0
    t = box_t + (box_h - h) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(l), Inches(t), width=Inches(w), height=Inches(h))


def add_slide_header(slide, tag: str, title: str, page_num: int):
    set_slide_bg(slide, C_BG)
    # 左上小徽章（统一视觉母题：圆角竹青/深墨绿标签）
    badge = add_rect(slide, 0.55, 0.36, 1.55, 0.32, C_DARK, rounded=True)
    add_textbox(slide, 0.55, 0.36, 1.55, 0.32, tag, font_size=10.5, bold=True,
                color=C_BG, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    # 主标题（大字号、无下划线）
    add_textbox(slide, 2.25, 0.30, 9.8, 0.52, title, font_size=24, bold=True,
                color=C_INK, font_name=FONT_HEAD)
    # 底部细微页码与课程标识
    add_textbox(slide, 0.55, 7.05, 8.5, 0.28, "苏州科技大学《GIS算法基础》期末汇报  |  石湖校区校园噪声时空制图",
                font_size=9.5, color=C_MUTED)
    add_textbox(slide, 11.8, 7.05, 0.98, 0.28, f"{page_num:02d} / 10",
                font_size=10, bold=True, color=C_DARK, align=PP_ALIGN.RIGHT)


def add_kpi_card(slide, left, top, width, height, num_text: str, label: str, sub: str, accent=C_DARK):
    add_rect(slide, left, top, width, height, C_CARD, border_color=C_BORDER, border_pt=1.0, rounded=True)
    add_rect(slide, left, top, 0.09, height, accent)
    add_textbox(slide, left + 0.18, top + 0.10, width - 0.24, 0.50, num_text,
                font_size=26, bold=True, color=accent, font_name=FONT_HEAD)
    add_textbox(slide, left + 0.18, top + 0.58, width - 0.24, 0.28, label,
                font_size=12.5, bold=True, color=C_INK)
    add_textbox(slide, left + 0.18, top + 0.85, width - 0.24, 0.30, sub,
                font_size=10.0, color=C_MUTED)


def build_deck():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # Slide 1: 深色封面（Hero）
    # =========================================================================
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, C_INK)
    # 右侧几何装饰色块（低调深绿层次 + 暖陶赭竖条）
    add_rect(s1, 9.65, 0.0, 3.683, 7.5, C_DARK)
    add_rect(s1, 9.55, 0.0, 0.10, 7.5, C_CLAY)
    # 左侧主内容
    add_rect(s1, 0.80, 1.25, 3.25, 0.38, C_BAMBOO, rounded=True)
    add_textbox(s1, 0.80, 1.25, 3.25, 0.38, "苏州科技大学 · 《GIS 算法基础》期末汇报",
                font_size=11.5, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    add_textbox(s1, 0.80, 1.95, 8.4, 1.65, "石湖校区校园噪声时空制图\n与多源空间关联分析",
                font_size=40, bold=True, color=C_BG, font_name=FONT_HEAD)
    add_textbox(s1, 0.80, 3.85, 8.2, 0.75, "基于纯 C++17 底层空间算法、1/3 倍频程频谱解析与多维交叉验证",
                font_size=16, color=C_CREAM)
    # 成员信息卡片
    add_rect(s1, 0.80, 5.20, 7.8, 1.35, C_DARK, border_color=C_BAMBOO, border_pt=1.0, rounded=True)
    add_textbox(s1, 1.05, 5.38, 7.3, 0.42, "小组成员：张宇航（组长） · 刘文昊 · 朱万里",
                font_size=16, bold=True, color=C_WHITE)
    add_textbox(s1, 1.05, 5.88, 7.3, 0.42, "专业：地理信息科学   |   汇报日期：2026 年 12 月 10 日",
                font_size=12.5, color=C_CREAM)
    # 右侧四大核心命题竖向概览
    topics = [
        ("01", "多源特性与衰减", "23 频段指纹 · 10/30/60 m 梯度"),
        ("02", "早中晚时空模拟", "纯 C++17 IDW / OK / RK 制图"),
        ("03", "空间聚集与关联", "Moran's I / Gi* · 路/建/绿因子"),
        ("04", "精准降噪优化", "锚定热点与超标特征的治理方案"),
    ]
    for i, (num, h, d) in enumerate(topics):
        y = 1.30 + i * 1.35
        add_rect(s1, 10.05, y, 0.56, 0.56, C_CLAY if i == 1 else C_BAMBOO, rounded=True)
        add_textbox(s1, 10.05, y, 0.56, 0.56, num, font_size=14, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(s1, 10.75, y - 0.02, 2.35, 0.34, h, font_size=14.5, bold=True, color=C_WHITE)
        add_textbox(s1, 10.75, y + 0.32, 2.35, 0.42, d, font_size=10.5, color=C_CREAM)

    # =========================================================================
    # Slide 2: 研究设计、采样布设与数据建库
    # =========================================================================
    s2 = prs.slides.add_slide(blank)
    add_slide_header(s2, "01 数据采集", "分层采样布设、风噪清洗与三表规范化建库", 2)
    # 左上 2x2 KPI 卡片
    add_kpi_card(s2, 0.55, 1.10, 2.75, 1.22, "32 点位", "23 网格 + 9 梯度", "150m 网格 + 10/30/60m 梯度", C_DARK)
    add_kpi_card(s2, 3.48, 1.10, 2.75, 1.22, "3 时段", "早 / 午 / 晚全覆盖", "08:00 / 11:30 / 19:00 三轮", C_CLAY)
    add_kpi_card(s2, 0.55, 2.48, 2.75, 1.22, "23 频段", "100–16000 Hz", "NoiseCapture 1/3 倍频程", C_BAMBOO)
    add_kpi_card(s2, 3.48, 2.48, 2.75, 1.22, "0.24 m", "石湖校区正射底图", "统一投影 EPSG:32651", C_DARK)
    # 左下 数据处理要点卡片
    add_rect(s2, 0.55, 3.90, 5.68, 2.88, C_CARD, border_color=C_BORDER, rounded=True)
    add_textbox(s2, 0.78, 4.05, 5.2, 0.36, "严格清洗与规范化建库流程", font_size=14.5, bold=True, color=C_DARK)
    add_bullets(s2, 0.75, 4.48, 5.25, 2.18, [
        ("骑行风噪剔除：", "按秒表截图精切 60 s 静止窗口，剔除骑行风噪（均值 66.5–74.1 → 55.3–62.2 dB(A)）。"),
        ("时空协同插补：", "以午间 32 点全实测为基准，补全早 4 / 晚 10 共 14 条缺失并显式记录。"),
        ("三表解耦建库：", "拆分点位基准表 (32×11)、声级表 (96×12) 与频谱表 (96×25)，全组统一调用。"),
    ], font_size=12.5, space_after=7)
    # 右侧：采样点布设图
    add_picture_fit(s2, POINTS_IMG, 6.45, 1.10, 6.33, 5.68)

    # =========================================================================
    # Slide 3: 技术路线与纯 C++17 底层算法架构
    # =========================================================================
    s3 = prs.slides.add_slide(blank)
    add_slide_header(s3, "02 算法架构", "纯 C++17 底层手写实现 + 三模块交叉互验流水线", 3)
    # 顶部核心亮点条
    add_rect(s3, 0.55, 1.05, 12.23, 0.60, C_DARK, rounded=True)
    add_textbox(s3, 0.72, 1.12, 11.90, 0.46,
                "核心工程亮点：空间插值（IDW/OK/RK）与空间统计（点线距离/建筑密度/Moran's I/Gi*）全用纯标准 C++17 手写，零第三方 GIS 库依赖！",
                font_size=12.8, bold=True, color=C_BG, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    # 三列模块卡片
    mods = [
        ("模块 1 · 时空插值与精度评价", "负责人：张宇航  |  C++17 + Python", C_DARK, [
            ("IDW 多参工程：", "p=1.0–3.0 × k=0/8/12 + 160m 截断。"),
            ("OK 克里金工程：", "手写半变异函数 + WLS 拟合 + 列主元高斯消元。"),
            ("RK 回归克里金：", "OLS（路/建/绿）+ 残差球状克里金。"),
            ("多维精度验证：", "LOOCV + 80/20 + 50/50 抽稀 + 命中率。"),
        ]),
        ("模块 2 · 校园矢量与空间关联", "负责人：刘文昊  |  C++17 + Python", C_BAMBOO, [
            ("道路最近距离：", "纯 C++ 解析 SHP，逐线段投影夹紧求最短距。"),
            ("50m 建筑密度：", "圆内 1m 网格采样（7,854 点）+ 射线法判定。"),
            ("50m ExG 绿地率：", "正射影像归一化 ExG_norm > 0.05 提取。"),
            ("聚集与冷热点：", "Moran's I（999 置换）与 Gi*，和 Python 对拍一致。"),
        ]),
        ("模块 3 · 多源频谱与衰减拟合", "负责人：朱万里  |  Python 质检流水线", C_CLAY, [
            ("能量域合成：", "全流程在声能量域平均，杜绝对数直接算术平均。"),
            ("双口径主导频段：", "A 计权为主 + 无计权对照，保证全链可追溯。"),
            ("衰减与标准对照：", "10/30/60m 幂律拟合，对照 ISO 9613-2 (n=2)。"),
            ("严格质检闭环：", "95 项自动质检全过 + 8 kHz 原始轨迹复现诊断。"),
        ]),
    ]
    for i, (m_title, m_sub, accent, bullets) in enumerate(mods):
        x = 0.55 + i * 4.18
        add_rect(s3, x, 1.92, 3.88, 4.05, C_CARD, border_color=C_BORDER, rounded=True)
        add_rect(s3, x, 1.92, 3.88, 0.72, accent, rounded=False)
        add_textbox(s3, x + 0.16, 1.98, 3.56, 0.34, m_title, font_size=14, bold=True, color=C_WHITE)
        add_textbox(s3, x + 0.16, 2.31, 3.56, 0.28, m_sub, font_size=10.5, color=C_CREAM)
        add_bullets(s3, x + 0.14, 2.78, 3.60, 3.05, bullets, font_size=12.0, space_after=8)
    # 底部数据流转衔接条
    add_rect(s3, 0.55, 6.18, 12.23, 0.62, C_MIST, border_color=C_BORDER, rounded=True)
    add_textbox(s3, 0.80, 6.26, 11.75, 0.45,
                "跨模块数据闭环：三表规范库  →  模块 2 输出 04_env_covariates.csv（路/建/绿） →  模块 1 实跑 RK 对比  →  与模块 3 多源衰减结论交叉印证",
                font_size=12.5, bold=True, color=C_INK, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)

    # =========================================================================
    # Slide 4: 时空插值分布与日变化格局
    # =========================================================================
    s4 = prs.slides.add_slide(blank)
    add_slide_header(s4, "03 时空模拟", "早/中/晚声场分布图与 GB 3096-2008 达标面积统计", 4)
    add_picture_fit(s4, FIG_DIR / "fig1_noise_maps_3periods.png", 0.55, 1.02, 12.23, 4.22)
    # 底部 3 张时段量化卡片
    cards4 = [
        ("早间 (08:00–09:00) · OK 球状", "57.15 dB(A)", ">55 dB 占 100.0%  |  >60 dB 占 0.0%\n受轻度风噪影响块基比高，OK 平滑背景场最优", C_BAMBOO),
        ("午间 (11:30–12:30) · IDW p=1.5", "62.47 dB(A)", ">55 dB 占 99.2%  |  >60 dB 占 90.4%\n下课就餐高峰跃升 +5.3 dB，高值聚焦食堂与主干道", C_CLAY),
        ("晚间 (19:00–20:00) · OK 球状", "56.23 dB(A)", ">55 dB 占 69.6%  |  >60 dB 占 1.8%\n整体回落超 6 dB，仅南侧教学区与西侧宿舍留高值", C_DARK),
    ]
    for i, (t, val, desc, accent) in enumerate(cards4):
        x = 0.55 + i * 4.18
        add_rect(s4, x, 5.40, 3.88, 1.45, C_CARD, border_color=C_BORDER, rounded=True)
        add_rect(s4, x, 5.40, 0.10, 1.45, accent)
        add_textbox(s4, x + 0.18, 5.46, 3.60, 0.30, t, font_size=11.5, bold=True, color=C_DARK)
        add_textbox(s4, x + 0.18, 5.76, 3.60, 0.42, f"区域能量均值 {val}", font_size=16, bold=True, color=accent)
        add_textbox(s4, x + 0.18, 6.20, 3.60, 0.58, desc, font_size=10.2, color=C_MUTED)

    # =========================================================================
    # Slide 5: 空间自相关、冷热点格局与环境关联
    # =========================================================================
    s5 = prs.slides.add_slide(blank)
    add_slide_header(s5, "04 空间关联", "晚间显著正空间自相关（I=+0.246, p=0.024）与冷热点格局", 5)
    add_picture_fit(s5, FIG_DIR / "fig06.png", 0.55, 1.05, 7.15, 5.75)
    # 右上：Moran's I 精简表卡片
    add_rect(s5, 7.92, 1.05, 4.86, 2.25, C_CARD, border_color=C_BORDER, rounded=True)
    add_textbox(s5, 8.12, 1.15, 4.45, 0.34, "全局 Moran's I（d=250 m，999 次置换）", font_size=13.5, bold=True, color=C_DARK)
    tbl_shape = s5.shapes.add_table(4, 4, Inches(8.12), Inches(1.56), Inches(4.46), Inches(1.55))
    tbl = tbl_shape.table
    headers5 = ["时段", "Moran's I", "Z 值", "p 值"]
    rows5 = [
        ["早间", "-0.0966", "-0.539", "0.584"],
        ["午间", "+0.0468", "+0.750", "0.443"],
        ["晚间*", "+0.2459", "+2.435", "0.024*"],
    ]
    for j, h in enumerate(headers5):
        c = tbl.cell(0, j)
        c.fill.solid(); c.fill.fore_color.rgb = C_DARK
        p = c.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = h; r.font.size = Pt(10.5); r.font.bold = True; r.font.color.rgb = C_WHITE; r.font.name = FONT_HEAD
    for i, rdata in enumerate(rows5):
        for j, v in enumerate(rdata):
            c = tbl.cell(i + 1, j)
            c.fill.solid(); c.fill.fore_color.rgb = RGBColor(0xF6, 0xEB, 0xE2) if i == 2 else (C_CARD if i % 2 == 0 else C_BG)
            p = c.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
            r = p.add_run(); r.text = v; r.font.size = Pt(10.5); r.font.bold = (i == 2); r.font.color.rgb = C_CLAY if i == 2 else C_INK; r.font.name = FONT_BODY
    # 右下：Gi* 精确点位与环境相关性解读
    add_rect(s5, 7.92, 3.48, 4.86, 3.32, C_CARD, border_color=C_BORDER, rounded=True)
    add_textbox(s5, 8.12, 3.60, 4.45, 0.34, "局部 Gi* 格局与环境要素关联", font_size=13.5, bold=True, color=C_DARK)
    add_bullets(s5, 8.10, 4.02, 4.50, 2.65, [
        ("晚间显著热点：", "南侧教学区 P13/P15（95%，P15 实测 65.9 dB）与西侧宿舍 P01、东侧干道 P18（90%）。"),
        ("晚间显著冷点：", "三食堂北侧 P30–P32（99%，晚间高峰已过/插补）及中部教学核心区 P11/P12/P14/P17。"),
        ("静态环境关联弱：", "道路距离（r=-0.11~0.32）、建筑密度（r=-0.20~0.09）与绿地率均 p>0.05，午间离路越远反而略吵 → 指向点/面人流声源主导。"),
    ], font_size=11.8, space_after=7)

    # =========================================================================
    # Slide 6: 多源频谱指纹与 10/30/60 m 距离衰减
    # =========================================================================
    s6 = prs.slides.add_slide(blank)
    add_slide_header(s6, "05 频谱衰减", "23 频段声源指纹、多源衰减抑制与 8 kHz 严谨排查", 6)
    add_picture_fit(s6, FIG_DIR / "spectrum_by_zone_period.png", 0.55, 1.05, 5.65, 4.42)
    add_picture_fit(s6, FIG_DIR / "attenuation_total.png", 6.38, 1.05, 6.40, 4.42)
    # 底部三栏核心发现
    findings6 = [
        ("频谱与 8 kHz 诊断", "夜间高频占比 55.9%–64.0%；94/96 记录在 8 kHz 现一致窄峰，经原始轨迹复现判为疑似设备频响，不误归因声源。", C_DARK),
        ("距离衰减 n < 2（多源叠加）", "二号门 n=0.33–0.40、三食堂午间 n=0.81，均远低于 ISO 9613-2 自由场 n=2；3/9 曲线 60 m 处因邻近校道叠加回升。", C_CLAY),
        ("GB 3096-2008 超标与质检", "1 类区（昼55/夜45）昼 30/32、晚 32/32 超标（4a 类昼 0/32、晚 19/32）；95 项自动质检全部通过，晚间注明为近似夜间。", C_BAMBOO),
    ]
    for i, (h, d, accent) in enumerate(findings6):
        x = 0.55 + i * 4.18
        add_rect(s6, x, 5.62, 3.88, 1.25, C_CARD, border_color=C_BORDER, rounded=True)
        add_rect(s6, x, 5.62, 3.88, 0.08, accent)
        add_textbox(s6, x + 0.14, 5.76, 3.60, 0.28, h, font_size=12, bold=True, color=accent)
        add_textbox(s6, x + 0.14, 6.06, 3.60, 0.74, d, font_size=10.0, color=C_INK)

    # =========================================================================
    # Slide 7: 全算法 LOOCV 精度对比与跨模块印证
    # =========================================================================
    s7 = prs.slides.add_slide(blank)
    add_slide_header(s7, "06 精度评价", "IDW / OK / RK 全算法 LOOCV 对比与跨模块交叉印证", 7)
    add_picture_fit(s7, FIG_DIR / "fig4_loocv_comparison.png", 0.55, 1.02, 8.35, 5.78)
    # 右侧结论与跨模块亮点卡片
    add_rect(s7, 9.10, 1.02, 3.68, 2.75, C_CARD, border_color=C_BORDER, rounded=True)
    add_textbox(s7, 9.28, 1.14, 3.35, 0.34, "各时段最优模型（LOOCV）", font_size=13.5, bold=True, color=C_DARK)
    add_bullets(s7, 9.26, 1.54, 3.38, 2.15, [
        ("早间 → OK 球状：", "RMSE 4.445 / MAE 3.399 dB(A)，风噪下平滑性最优。"),
        ("午间 → IDW p=1.5：", "RMSE 4.168 / MAE 3.410 dB(A)，精准刻画局部强点源。"),
        ("晚间 → OK 球状：", "RMSE 3.105 / MAE 2.546 dB(A)，变程 451 m 精度最高。"),
    ], font_size=11.8, space_after=8)

    add_rect(s7, 9.10, 3.95, 3.68, 2.85, C_DARK, rounded=True)
    add_textbox(s7, 9.28, 4.08, 3.35, 0.36, "关键跨模块发现：为何 RK 未胜出？", font_size=13.5, bold=True, color=C_CLAY)
    add_textbox(s7, 9.28, 4.50, 3.35, 2.18,
                "接入模块 2 的道路/建筑/绿地三因子后，RK 的 OLS R² 仅 0.024–0.141，LOOCV RMSE（5.75 / 4.65 / 3.43）略逊于纯空间模型。\n\n这与模块 2（静态因子 p>0.05）及模块 3（多源叠加）完美互相印证：n=32 小样本下弱静态因子会引入估计方差，校园声场需引入动态人流/点源距离因子才能进一步提精！",
                font_size=11.5, color=C_BG)

    # =========================================================================
    # Slide 8: 多比例划分稳健性与命中率验证
    # =========================================================================
    s8 = prs.slides.add_slide(blank)
    add_slide_header(s8, "07 稳健验证", "80/20 与 50/50 抽稀留出验证：点位减半误差仍高度稳定", 8)
    add_picture_fit(s8, FIG_DIR / "fig5_validation_robustness.png", 0.55, 1.02, 12.23, 4.48)
    # 底部 3 个大字号亮点指标
    add_kpi_card(s8, 0.55, 5.64, 3.88, 1.22, "91.3%", "晚间 80/20 留出 ±5 dB 命中率", "LOOCV ±3 dB 命中率达 75.0%", C_DARK)
    add_kpi_card(s8, 4.73, 5.64, 3.88, 1.22, "89.0%", "晚间 50/50 抽稀 ±5 dB 命中率", "采样点砍掉一半，RMSE 仅微增 0.10 dB", C_CLAY)
    add_kpi_card(s8, 8.90, 5.64, 3.88, 1.22, "+0.04~0.16 dB", "三时段 50/50 抽稀 RMSE 增幅", "证明 32 点布设与最优插值模型无过拟合", C_BAMBOO)

    # =========================================================================
    # Slide 9: 校园降噪与传播优化建议（2×2 行动卡片）
    # =========================================================================
    s9 = prs.slides.add_slide(blank)
    add_slide_header(s9, "08 优化建议", "锚定实测热点与衰减特征的石湖校区四维降噪方案", 9)
    opts = [
        ("01", "晚间核心热点精准管控", "锚定证据：Gi* 热点 P13/P15（最高 65.9 dB）与 P01",
         "• 19:00 后对教学区南侧干道实施校内机动车限行与禁鸣管控\n• 排查 P15 周边固定设备声源，教学楼临路窗优先升级中空隔声玻璃\n• 重点削减 400–4000 Hz 中高频人声与尖锐噪声干扰", C_CLAY),
        ("02", "主干道与校门复层绿篱阻隔", "锚定证据：50m 绿地率均值仅 10.5%，衰减指数 n=0.33–0.81",
         "• 二号门通道与宿舍边缘补植 ≥5 m 宽“灌木+乔木”复层绿篱\n• 结合微地形土坡或局部透明声屏障，打断建筑立面多次声反射\n• 针对性提升低频交通噪声（100–315 Hz）的近场衰减速率", C_BAMBOO),
        ("03", "午间高峰人流错峰与缓冲", "锚定证据：午间 90.4% 面积 >60 dB，静态道路因子无法解释峰值",
         "• 推行相邻教学楼错峰下课机制，削弱 11:30–12:30 瞬时人流叠加\n• 优化三食堂与篮球场周边非机动车分流路线，减少鸣笛与人车混行\n• 引导高声级文体活动避开紧邻教学科研楼的午休敏感时段", C_DARK),
        ("04", "低成本固定声环境监测微网", "锚定证据：50/50 抽稀（16 点）仍保持高插值精度",
         "• 仅在 P01/P13/P15/P17/P24/P27/P30 等 12–16 个关键节点布设微站\n• 接入 OK/IDW 自动化插值脚本，实现全校长期动态制图与超标预警\n• 后续引入 1 级声级计定期标定，消除手机终端 8 kHz 频响误差", C_DARK),
    ]
    for idx, (num, title, ev, body, accent) in enumerate(opts):
        r, c = divmod(idx, 2)
        x = 0.55 + c * 6.26
        y = 1.08 + r * 2.95
        add_rect(s9, x, y, 5.96, 2.72, C_CARD, border_color=C_BORDER, rounded=True)
        add_rect(s9, x, y, 0.12, 2.72, accent)
        add_rect(s9, x + 0.28, y + 0.20, 0.48, 0.42, accent, rounded=True)
        add_textbox(s9, x + 0.28, y + 0.20, 0.48, 0.42, num, font_size=13, bold=True, color=C_WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        add_textbox(s9, x + 0.88, y + 0.16, 4.90, 0.36, title, font_size=15.5, bold=True, color=C_INK)
        add_textbox(s9, x + 0.88, y + 0.50, 4.90, 0.28, ev, font_size=10.5, bold=True, color=accent)
        add_textbox(s9, x + 0.28, y + 0.90, 5.48, 1.68, body, font_size=12.0, color=C_INK)

    # =========================================================================
    # Slide 10: 深色总结与致谢（Closing）
    # =========================================================================
    s10 = prs.slides.add_slide(blank)
    set_slide_bg(s10, C_INK)
    add_rect(s10, 0.0, 0.0, 0.18, 7.5, C_CLAY)
    add_textbox(s10, 0.85, 0.80, 11.6, 0.70, "总结与展望", font_size=34, bold=True, color=C_BG, font_name=FONT_HEAD)
    # 左卡：三大核心贡献
    add_rect(s10, 0.85, 1.75, 5.75, 3.85, C_DARK, border_color=C_BAMBOO, border_pt=1.0, rounded=True)
    add_textbox(s10, 1.15, 1.95, 5.2, 0.40, "项目三大核心成果", font_size=17, bold=True, color=C_CLAY)
    add_bullets(s10, 1.12, 2.48, 5.2, 2.95, [
        ("纯 C++17 底层算法闭环：", "零第三方库手写 IDW / OK / RK、点线距离、建筑密度、Moran's I 与 Gi*，全流程可复现。"),
        ("三模块证据交叉印证：", "时空插值、空间关联与频谱衰减共同揭示“局部动态点/面声源主导”的校园声学机理。"),
        ("严苛多维精度验证：", "LOOCV + 80/20 + 50/50 抽稀 + Python 对拍 + 95 项质检，晚间 ±5 dB 命中率达 91.3%。"),
    ], font_size=13.0, space_after=12, text_color=C_BG, accent_color=C_WHITE)
    # 右卡：诚实局限与未来改进
    add_rect(s10, 6.90, 1.75, 5.58, 3.85, C_DARK, border_color=C_BORDER, border_pt=0.8, rounded=True)
    add_textbox(s10, 7.20, 1.95, 5.0, 0.40, "研究局限与后续改进", font_size=17, bold=True, color=C_CREAM)
    add_bullets(s10, 7.17, 2.48, 5.05, 2.95, [
        ("样本与插补披露：", "n=32 偏小且含 14 条时空插补点，所有图表与统计均如实标注。"),
        ("时段口径边界：", "19:00–20:00 仅作近似夜间对照，不外推至法定 22:00 后深夜。"),
        ("仪器与协变量升级：", "后续引入 1 级声级计标定 8 kHz 频响，并纳入动态人流因子提升 RK。"),
    ], font_size=13.0, space_after=12, text_color=C_CREAM, accent_color=C_WHITE)
    # 底部致谢
    add_textbox(s10, 0.85, 6.05, 11.6, 0.55, "感谢各位老师与同学聆听！欢迎批评指正（Q&A）",
                font_size=22, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
    add_textbox(s10, 0.85, 6.65, 11.6, 0.35, "张宇航 · 刘文昊 · 朱万里   |   GitHub: yuhangzhang3522/project_zhan",
                font_size=11.5, color=C_CREAM, align=PP_ALIGN.CENTER)

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    print(f"[Saved] {OUT_PPTX} (slides={len(prs.slides)})")


if __name__ == "__main__":
    build_deck()
