#!/usr/bin/env python3
"""
生成《GIS 算法基础》期末实验报告完整版 Word (.docx)：
- 严格继承官方封面模板 01_task/GIS算法基础一期末作业封面.docx
- 汇总模块 1（时空插值与精度评价）、模块 2（校园矢量与空间关联）、模块 3（多源频谱与距离衰减）
  全部实测统计表、300 DPI 图件与跨模块交叉印证结论，补齐校园降噪优化建议与规范参考文献。
输出路径：docs/report/苏州科技大学_GIS算法基础期末实验报告_石湖校区校园噪声制图.docx
"""

from pathlib import Path
import docx
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls


PROJECT_ROOT = Path(__file__).resolve().parents[2]
COVER_DOCX = PROJECT_ROOT / "01_task" / "GIS算法基础一期末作业封面.docx"
FIG_DIR = PROJECT_ROOT / "outputs" / "figures"
POINTS_IMG = (
    PROJECT_ROOT
    / "02_work"
    / "01_data preprocessing"
    / "01_data_range"
    / "point"
    / "points_final.png"
)
OUT_DOCX = (
    PROJECT_ROOT
    / "docs"
    / "report"
    / "苏州科技大学_GIS算法基础期末实验报告_石湖校区校园噪声制图.docx"
)

COLOR_INK = RGBColor(0x1E, 0x2E, 0x28)
COLOR_DARK = RGBColor(0x2F, 0x4A, 0x41)
COLOR_MUTED = RGBColor(0x55, 0x62, 0x5D)


def set_run_font(run, cn_font="宋体", en_font="Times New Roman", size_pt=10.5, bold=False, color=None):
    run.font.name = en_font
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:eastAsia"), cn_font)
    rfonts.set(qn("w:ascii"), en_font)
    rfonts.set(qn("w:hAnsi"), en_font)
    run.font.size = Pt(size_pt)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def add_p_border_bottom(paragraph, color_hex="2F4A41", sz="8"):
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = parse_xml(
        f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="{sz}" w:space="4" w:color="{color_hex}"/></w:pBdr>'
    )
    pPr.append(pBdr)


def add_heading_1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    set_run_font(run, cn_font="黑体", en_font="Times New Roman", size_pt=15, bold=True, color=COLOR_INK)
    add_p_border_bottom(p, color_hex="2F4A41", sz="8")
    return p


def add_heading_2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    set_run_font(run, cn_font="黑体", en_font="Times New Roman", size_pt=12.5, bold=True, color=COLOR_DARK)
    return p


def add_heading_3(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    set_run_font(run, cn_font="黑体", en_font="Times New Roman", size_pt=11, bold=True, color=COLOR_INK)
    return p


def add_body(doc, text, indent=True, bold_prefix=None, space_after=4):
    p = doc.add_paragraph()
    p.paragraph_format.line_spacing = 1.28
    p.paragraph_format.space_after = Pt(space_after)
    if indent:
        p.paragraph_format.first_line_indent = Cm(0.74)
    if bold_prefix:
        r0 = p.add_run(bold_prefix)
        set_run_font(r0, cn_font="黑体", en_font="Times New Roman", size_pt=10.5, bold=True, color=COLOR_INK)
    r = p.add_run(text)
    set_run_font(r, cn_font="宋体", en_font="Times New Roman", size_pt=10.5)
    return p


def add_figure(doc, img_path: Path, caption: str, width_in: float = 5.9):
    if not img_path.exists():
        add_body(doc, f"[提示：未找到图件 {img_path.name}]", indent=False)
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(1)
    p_cap.paragraph_format.space_after = Pt(8)
    r = p_cap.add_run(caption)
    set_run_font(r, cn_font="黑体", en_font="Times New Roman", size_pt=9.5, bold=False, color=COLOR_MUTED)


def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)


def set_table_three_line(table):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="1E2E28"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="1E2E28"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="D6D2C7"/>'
        '<w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)


def add_three_line_table(doc, caption: str, headers: list[str], rows: list[list[str]], col_widths=None):
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(8)
    p_cap.paragraph_format.space_after = Pt(3)
    p_cap.paragraph_format.keep_with_next = True
    r_cap = p_cap.add_run(caption)
    set_run_font(r_cap, cn_font="黑体", en_font="Times New Roman", size_pt=9.5, bold=True, color=COLOR_INK)

    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_three_line(table)

    # Header row
    hdr_cells = table.rows[0].cells
    trPr = table.rows[0]._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    for j, h in enumerate(headers):
        cell = hdr_cells[j]
        set_cell_shading(cell, "ECE9E0")
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(h)
        set_run_font(run, cn_font="黑体", en_font="Times New Roman", size_pt=9.0, bold=True, color=COLOR_INK)
        if col_widths:
            cell.width = Cm(col_widths[j])

    # Data rows
    for i, row_data in enumerate(rows):
        row_cells = table.rows[i + 1].cells
        for j, val in enumerate(row_data):
            cell = row_cells[j]
            if i % 2 == 1:
                set_cell_shading(cell, "FAF9F5")
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j > 0 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            run = p.add_run(val)
            set_run_font(run, cn_font="宋体", en_font="Times New Roman", size_pt=9.0)
            if col_widths:
                cell.width = Cm(col_widths[j])

    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(0)
    p_sp.paragraph_format.space_after = Pt(4)


def fill_cover(doc):
    """填充官方封面模板字段，保持原有版式。"""
    replacements = {
        "报告名称：": "\t\t报告名称：石湖校区校园噪声时空制图与多源空间关联分析",
        "专    业：": "专    业：地理信息科学",
        "组    长：": "\t\t组    长：张宇航",
        "组    员：": "组    员：刘文昊、朱万里",
    }
    for p in doc.paragraphs:
        for key, new_text in replacements.items():
            if key in p.text:
                # 保留第一个 run 的格式
                if p.runs:
                    r0 = p.runs[0]
                    font_name = r0.font.name
                    font_size = r0.font.size
                    p.text = ""
                    nr = p.add_run(new_text)
                    nr.font.name = font_name or "宋体"
                    if font_size:
                        nr.font.size = font_size
                    else:
                        set_run_font(nr, cn_font="宋体", size_pt=14)
                else:
                    p.text = new_text
                break
    doc.add_page_break()


def add_header_footer(doc):
    section = doc.sections[0]
    section.different_first_page_header_footer = True
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

    hdr = section.header.paragraphs[0]
    hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rh = hdr.add_run("苏州科技大学《GIS算法基础》期末实验报告  |  石湖校区校园噪声制图")
    set_run_font(rh, cn_font="宋体", en_font="Times New Roman", size_pt=8.5, color=COLOR_MUTED)

    ftr = section.footer.paragraphs[0]
    ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rf1 = ftr.add_run("第 ")
    set_run_font(rf1, cn_font="宋体", size_pt=8.5, color=COLOR_MUTED)
    fld = parse_xml(r'<w:fldSimple %s w:instr="PAGE"/>' % nsdecls("w"))
    ftr._p.append(fld)
    rf2 = ftr.add_run(" 页")
    set_run_font(rf2, cn_font="宋体", size_pt=8.5, color=COLOR_MUTED)


def build_report():
    doc = docx.Document(str(COVER_DOCX))
    fill_cover(doc)
    add_header_footer(doc)

    # ==================== 摘要 ====================
    add_heading_1(doc, "摘要")
    add_body(
        doc,
        "校园声环境质量直接影响师生教学科研与生活健康。本文以苏州科技大学石湖校区为研究区，围绕“噪声多源特性与衰减、早中晚时空模拟、空间聚集与环境关联、校园降噪优化”四大命题，开展了 32 个采样点（23 个均匀网格点 + 9 个典型声源 10/30/60 m 梯度点）早（08:00–09:00）、午（11:30–12:30）、晚（19:00–20:00）三时段声级与 23 个 1/3 倍频程频谱实地采集，并叠加 0.24 m 正射影像（EPSG:32651）与校园道路/建筑矢量构建规范化空间数据库。在算法层面，采用纯标准 C++17（无第三方科学计算库）手写实现了反距离权重（IDW）、普通克里金（OK，含实验半变异函数与 WLS 拟合）、回归克里金（RK）、点到折线最近距离、50 m 缓冲区建筑密度、全局 Moran's I（999 次置换检验）与局部 Getis-Ord Gi* 热点分析，并结合 Python 完成了 50 m 归一化 ExG 绿地率提取、能量域 1/3 倍频程频谱分析、ISO 9613-2:2024 几何发散对照及多比例留出精度验证。",
    )
    add_body(
        doc,
        "研究结果表明：（1）石湖校区声级呈显著“午高、早次、晚低”日变化格局，全集能量均值早/中/晚分别为 57.16、62.22、55.34 dB(A)；（2）LOOCV 与多比例留出验证表明，早间（RMSE=4.445 dB(A)）与晚间（RMSE=3.105 dB(A)，80/20 留出 ±5 dB 命中率达 91.3%）以 OK 球状模型最优，午间（RMSE=4.168 dB(A)）以 IDW(p=1.5) 最优；50/50 抽稀测试下三时段 RMSE 仅微增 0.04–0.16 dB(A)，模型高度稳健；（3）仅晚间呈现显著全局正空间自相关（Moran's I=+0.2459，Z=+2.435，p=0.024），Gi* 热点集中于南侧教学科研区（P13/P15）与西侧宿舍区（P01）；（4）静态道路、建筑密度与绿地率对噪声的线性解释力较弱（|r|≤0.316，p>0.05；RK OLS R²=0.024–0.141），与距离衰减指数普遍小于自由场理论值（n<2）共同印证校园噪声由局部动态人流与多源点/面声源主导。最后针对实测热点与超标特征提出了四项可落地的校园降噪优化方案。",
    )
    add_body(
        doc,
        "校园噪声制图；反距离权重（IDW）；普通克里金（OK）；回归克里金（RK）；空间自相关（Moran's I / Gi*）；1/3 倍频程频谱；C++17",
        indent=False,
        bold_prefix="关键词：",
        space_after=8,
    )

    # ==================== 第一章 ====================
    add_heading_1(doc, "1 引言与研究设计")
    add_heading_2(doc, "1.1 研究背景与核心命题")
    add_body(
        doc,
        "城市高校校园兼具教学科研、学生宿舍、餐饮交通与体育休闲等复合功能，声源类型复杂且随作息时间剧烈变化。依据苏州科技大学《GIS 算法基础》课程期末大作业命题要求，本研究需综合运用地理信息系统空间插值、空间统计与多源数据分析算法，系统解决以下四项核心问题：（1）揭示校园多源噪声的频谱特性与空间传播衰减规律；（2）构建早、中、晚三时段连续噪声分布图并量化时空演变特征；（3）检验噪声是否存在显著空间聚集效应，以及是否与道路、建筑、绿地等环境要素存在空间关联；（4）结合《声环境质量标准》（GB 3096-2008）提出针对性的校园降噪与传播优化措施。",
    )
    add_heading_2(doc, "1.2 团队分工与总体技术路线")
    add_body(
        doc,
        "项目由张宇航（组长）、刘文昊、朱万里三人依托 GitHub 仓库（轻量分支 + PR 协作规范）并行推进。在统一完成野外三轮数据采集与三表规范化建库后，划分为三大核心算法模块独立开发、交叉互验，最终统一归档至规范目录并完成报告与答辩统稿（表 1）。",
    )
    add_three_line_table(
        doc,
        "表 1  项目团队分工与核心算法模块架构",
        ["模块", "负责人", "核心实现语言与算法", "主要交付成果"],
        [
            ["模块 1：时空插值与精度评价", "张宇航（组长）", "纯 C++17：IDW / OK / RK + Python 300 DPI 制图与多比例验证", "9 组 GeoASCII 栅格、LOOCV/80-20/50-50 精度表、fig1–fig5 专题图"],
            ["模块 2：校园矢量与空间关联", "刘文昊", "纯 C++17：点线距离 / 50m 建筑密度 / Moran's I / Gi* + ExG 绿地率", "04_env_covariates.csv、Moran/Gi* 统计表、fig01–fig10 专题图"],
            ["模块 3：多源频谱与距离衰减", "朱万里", "Python：能量域 1/3 倍频程、幂律衰减拟合、ISO 9613-2 与国标对照", "15 张统计与 95 项自检表、20 组（PNG+PDF）频谱与衰减图件"],
        ],
        col_widths=[3.4, 2.2, 5.2, 5.2],
    )

    # ==================== 第二章 ====================
    add_heading_1(doc, "2 研究区与多源数据采集处理")
    add_heading_2(doc, "2.1 研究区概况与 32 点分层采样布设")
    add_body(
        doc,
        "研究区为苏州科技大学石湖校区，底图采用分辨率 0.24 m、尺寸 10008×6979 的无人机正射影像（投影坐标系 WGS 84 / UTM Zone 51N，EPSG:32651）。为同时兼顾全校连续声场制图与典型声源传播衰减分析，采用“均匀网格 + 声源梯度”两级布点策略，共布设 32 个监测点（图 1）：其中 P01–P23 为覆盖教学科研区、宿舍生活区、食堂与校门、运动与东侧绿地四大功能区的均匀网格点（间距约 150 m）；P24–P32 为 3 组典型声源 10 m / 30 m / 60 m 距离梯度点，分别沿篮球场向西（P24–P26）、二号门向西（P27–P29）与三食堂向北（P30–P32）布设。",
    )
    add_figure(doc, POINTS_IMG, "图 1  石湖校区 32 个噪声采样点（23 网格点 + 9 梯度点）空间布设示意图", width_in=5.6)

    add_heading_2(doc, "2.2 数据采集、清洗与规范化建库")
    add_body(
        doc,
        "2026 年 11 月 25 日（周三）早（08:00–09:00）、午（11:30–12:30）、晚（19:00–20:00）三个典型作息时段，使用同一台 HONOR 手机（AAP-AN00）运行 NoiseCapture 1.3.2 连续采集 1 Hz 声级与 100–16000 Hz 共 23 个 1/3 倍频程频段（增益校准 0.00 dB），原始轨迹分别记录 4,925、5,248 与 3,468 帧。",
    )
    add_body(
        doc,
        "数据清洗严格对照手机秒表截图时间戳截取各点位 60 s 静止观测窗口，彻底剔除点位间骑行风噪段（原始全程均值 66.5–74.1 dB(A) 降至合理校园声级区间）。针对早间 4 点（P08、P27–P29）与晚间 10 点（P18、P24–P32）共 14 条缺失或风噪剔除记录，采用基于午间全覆盖实测值的时空协同插补（午间实测值叠加邻近点时段差值的 IDW p=1.5 插值）形成完整 32×3 面板，并将各点位三时段 GPS 坐标取中位数收敛至唯一固定 UTM 51N 坐标，最终规范化拆分为点位基准表（01_spatial_base_points.csv，32×11）、声级指标表（02_spatiotemporal_interp.csv，96×12）与频谱表（03_multisource_spectrum.csv，96×25）。",
    )
    add_three_line_table(
        doc,
        "表 2  石湖校区早/中/晚三时段声级基础统计特征（n=32 全集与实测子集）",
        ["时段", "采集窗口", "实测点数 / 插补点数", "全集能量均值 dB(A)", "实测子集均值 dB(A)", "主要特征说明"],
        [
            ["早间", "08:00–09:00", "28 / 4", "57.16", "57.31", "上课通勤高峰，伴轻度风噪（tags=wind）"],
            ["午间", "11:30–12:30", "32 / 0", "62.22", "62.22", "下课与就餐峰值，全点位实测无缺测"],
            ["晚间", "19:00–20:00", "22 / 10", "55.34", "55.67", "整体回落，属近似夜间参考时段"],
        ],
        col_widths=[1.8, 2.5, 2.6, 2.8, 2.8, 3.5],
    )

    # ==================== 第三章 ====================
    add_heading_1(doc, "3 GIS 核心算法设计与底层实现")
    add_heading_2(doc, "3.1 时空插值算法（纯 C++17 实现）")
    add_body(
        doc,
        "为深入践行《GIS 算法基础》课程对底层算法原理的考核要求，模块 1 与模块 2 的空间插值及空间统计核心均基于标准 C++17 从零编写，不依赖 GDAL、Eigen 或 scipy 等外部库，并在 Visual Studio 2019（Release | x64）下零报错编译通过：",
    )
    add_body(
        doc,
        "反距离权重（IDWInterpolation）支持多幂指数（p=1.0/1.5/2.0/2.5/3.0）与多邻域搜索（全局 k=0、局部 k=8/12）网格化计算，并引入 160 m 栅格外推截断半径（约为采样网格间距 150 m 的 1.07 倍），避免校园边界外无约束外推失真。",
        bold_prefix="（1）IDW 插值：",
    )
    add_body(
        doc,
        "普通克里金（KrigingInterpolation）手写实现了滞后距分箱实验半变异函数、加权最小二乘（WLS）球状与指数理论模型参数拟合、列主元高斯消元求解克里金线性方程组以及零拷贝留一法交叉验证，同步输出预测声级栅格与克里金估计方差栅格。",
        bold_prefix="（2）普通克里金（OK）：",
    )
    add_body(
        doc,
        "回归克里金（RegressionKriging）将 32 点环境协变量（距最近道路距离、50 m 建筑密度、50 m 绿地率）纳入多元线性回归（OLS，含 1e-6 微量岭正则项防奇异）提取确定性趋势项，再对回归残差执行球状协方差普通克里金插值，检验静态环境因子对声场预测的增益效果。",
        bold_prefix="（3）回归克里金（RK）：",
    )

    add_heading_2(doc, "3.2 空间关联与环境协变量算法（C++17 + Python）")
    add_body(
        doc,
        "模块 2（02_spatial_analysis）纯 C++17 解析校内道路折线与建筑多边形 Shapefile，采用点到线段投影夹紧（t∈[0,1]）求取 32 点距最近道路距离（dist_road_m），采用 50 m 圆形缓冲区 1 m 格网采样（约 7,854 个网格点）配合射线法点在面内判定计算建筑覆盖率（bldg_density_50m，误差约 ±0.5%）。空间聚集分析采用 d=250 m 距离带行标准化权重计算全局 Moran's I，并引入 999 次蒙特卡洛置换检验计算稳健 Z 值与双侧 p 值；局部冷热点采用含自身权重的 Getis-Ord Gi* 统计量并按 90%/95%/99% 置信度分级。同时基于 0.24 m 正射影像编写 extract_exg_green_ratio.py，计算归一化过绿指数 ExG_norm=(2G−R−B)/(R+G+B)>0.05（且 G>R、G>B）提取 50 m 缓冲区绿地覆盖率（green_ratio_50m），补全 04_env_covariates.csv。",
    )

    add_heading_2(doc, "3.3 多源频谱、距离衰减与超标评价算法")
    add_body(
        doc,
        "模块 3（03_spectrum）严格在声能量域完成多观测与多频段合成：L_bar = 10·lg(mean(10^(L_i/10)))，避免对数域直接算术平均导致的系统性低估。针对表 02 主导频段原为无计权口径的问题，设计“A 计权为主、无计权对照”双口径输出；距离衰减采用幂律模型 L(d)=L0−10n·lg(d/d0)（d0=10 m）拟合，并与 ISO 9613-2:2024 自由场几何发散（n=2，每倍距衰减 6 dB）定量对照；功能区超标统计对照 GB 3096-2008 1 类区（昼 55 / 夜 45 dB(A)）并附 4a 类敏感性分析，内置 95 项自动质检全部通过。",
    )

    # ==================== 第四章 ====================
    add_heading_1(doc, "4 实验结果分析")
    add_heading_2(doc, "4.1 校园噪声时空分布与日变化特征")
    add_body(
        doc,
        "基于各时段 LOOCV 最优插值模型（早/晚 OK 球状、午间 IDW p=1.5），在 160 m 有效插值域（总面积 103.50 ha）内绘制了早/中/晚三时段 300 DPI 专题声场图与时段差值图（图 2、图 3），并按 GB 3096-2008 统计了超标面积比例（表 3）。",
    )
    add_figure(doc, FIG_DIR / "fig1_noise_maps_3periods.png", "图 2  苏州科技大学石湖校区早/中/晚校园声环境时空插值分布图（300 DPI，EPSG:32651）", width_in=6.1)
    add_figure(doc, FIG_DIR / "fig2_spatiotemporal_diff.png", "图 3  校园噪声时段差值演变图（午−早、晚−午、晚−早 ΔL_Aeq）", width_in=6.1)
    add_three_line_table(
        doc,
        "表 3  有效插值域（103.50 ha）内 GB 3096-2008 声环境达标与超标面积统计",
        ["时段", "最优模型", "区域能量均值 dB(A)", ">55 dB 面积占比", ">60 dB 面积占比", "实测超 55 / 60 dB 点数"],
        [
            ["早间 (08:00–09:00)", "OK 球状", "57.15", "100.00% (103.50 ha)", "0.00% (0.00 ha)", "23 / 8"],
            ["午间 (11:30–12:30)", "IDW (p=1.5)", "62.47", "99.21% (102.67 ha)", "90.40% (93.56 ha)", "31 / 23"],
            ["晚间 (19:00–20:00)", "OK 球状", "56.23", "69.60% (72.03 ha)", "1.77% (1.83 ha)", "19 / 3"],
        ],
        col_widths=[3.1, 2.2, 2.7, 3.0, 2.8, 2.2],
    )
    add_body(
        doc,
        "从时空演变可见：早间因通勤人流分散且伴随风噪，空间自相关较弱，OK 模型呈现较平滑的 56.8–57.6 dB(A) 背景场；午间全校声级整体跃升约 +5.3 dB(A)，超过 90.4% 的校园面积突破 60 dB(A)，高值中心显著聚焦于食堂、二号门主干道及教学区人流通道；晚间全校声级普遍回落 6 dB(A) 以上，>60 dB(A) 面积缩减至 1.77%，仅在局部教学区南侧与宿舍区边缘残留高值斑块。",
    )

    add_heading_2(doc, "4.2 空间聚集效应与环境要素关联")
    add_body(
        doc,
        "全局 Moran's I（d=250 m，999 次置换检验）显示（表 4）：早间（I=−0.0966，p=0.584）与午间（I=+0.0468，p=0.443）在全校尺度未形成显著全局聚集，说明高声源呈多点分散态势；而晚间呈现显著正空间自相关（I=+0.2459，Z=+2.435，p=0.024），剔除 9 个梯度点后方向一致（I=+0.2322，p=0.078）。",
    )
    add_three_line_table(
        doc,
        "表 4  全局 Moran's I 置换检验与局部 Gi* 冷热点统计结果（d=250 m，n=32）",
        ["时段", "Moran's I (32 点)", "Z 值 / p 值", "23 网格点 I (p)", "Gi* 显著热点点位", "Gi* 显著冷点点位"],
        [
            ["早间", "-0.0966", "-0.539 / 0.584", "-0.1139 (0.675)", "无", "P18 (90%)"],
            ["午间", "+0.0468", "+0.750 / 0.443", "-0.0393 (0.941)", "P14 (90%)", "P21, P22, P23 (99%)"],
            ["晚间", "+0.2459", "+2.435 / 0.024*", "+0.2322 (0.078)", "P13, P15 (95%); P01, P18 (90%)", "P12, P30–P32 (99%); P11, P14, P17 (95%)"],
        ],
        col_widths=[1.4, 2.2, 2.6, 2.5, 3.6, 3.7],
    )
    add_figure(doc, FIG_DIR / "fig06.png", "图 4  晚间（19:00–20:00）校园噪声局部 Getis-Ord Gi* 冷热点分布图", width_in=5.7)
    add_body(
        doc,
        "局部 Gi* 格局（图 4，严格核对 gi_results.csv）清晰揭示了晚间声环境的分异特征：显著热点集中于南侧教学科研区沿路点位 P13（Z=+1.973）、P15（Z=+2.500，实测 65.92 dB(A) 为晚间显著异常高值点）、东侧干道 P18（Z=+1.950）及西侧宿舍生活区 P01（Z=+1.955）；而显著冷点则集中于晚间用餐高峰已过的三食堂北侧梯度带（P30–P32，99% 冷点，需注意属插补点）及校园中部核心教学区（P11、P12、P14、P17）。午间 99% 冷点位于校园东北角远离主干道与食堂的 P21–P23 一带。",
    )
    add_body(
        doc,
        "三项静态环境协变量（距最近道路距离均值 11.4 m、50 m 建筑密度均值 0.152、50 m 归一化 ExG 绿地率均值 0.105）与声级的 Pearson 相关性检验显示：三时段均未达到 0.05 显著性水平（距道路距离 r=0.146 / 0.316 / −0.110；建筑密度 r=0.003 / 0.088 / −0.201）。午间甚至出现距道路越远声级略高的微弱正相关（r=0.316，p=0.078），直接表明石湖校区午间噪声并非由道路交通单一决定，而是受食堂、运动场等面状/点状人流声源强烈主导。",
    )

    add_heading_2(doc, "4.3 多源 1/3 倍频程频谱指纹与距离衰减规律")
    add_figure(doc, FIG_DIR / "spectrum_by_zone_period.png", "图 5  早/中/晚四大功能区 23 个 1/3 倍频程平均频谱指纹对比", width_in=5.4)
    add_figure(doc, FIG_DIR / "attenuation_total.png", "图 6  篮球场、二号门、三食堂 10/30/60 m 距离衰减拟合与 ISO 9613-2 自由场发散对照", width_in=5.6)
    add_body(
        doc,
        "频谱与衰减分析得出四项关键结论：（1）低频（100–315 Hz）对应交通与风噪背景，中频（400–2000 Hz）对应人声活动；按 A 计权主导频段口径，全校 96 条观测中高频占 58 条、低频 26 条、中频 12 条（无计权原表口径为低频 86 条、高频 10 条，报告保留双口径以保可追溯），夜间高频能量占比达 55.9%–64.0%；（2）94/96 条记录在 8 kHz 处均存在跨功能区一致的窄峰（四类功能区均值仅差 2.4 dB），经原始轨迹脚本（verify_8k.py）复核后谨慎判为疑似手机麦克风设备频响特征，不直接归因环境声源；（3）三组 10/30/60 m 梯度实测的总声级衰减指数普遍远低于 ISO 9613-2 自由场理论值 n=2（二号门 n=0.33–0.40，三食堂午间 n=0.81、晚间 n=0.67），反映校园内存在显著的建筑反射与邻近校道多源叠加，其中 60 m 较 30 m 回升现象出现于 3/9 条曲线（早晨三食堂、午间篮球场可由原始帧复算，晚间篮球场为插补值）；（4）对照 GB 3096-2008 1 类区标准（昼 55 / 夜 45 dB(A)），昼间 30/32 点超标、晚间 32/32 点超标（4a 类交通干线敏感性为昼 0/32、夜 19/32），需特别注明晚时段（19:00–20:00）属近似夜间对照，不可直接等同于法定 22:00–06:00 夜间评价。",
    )

    # ==================== 第五章 ====================
    add_heading_1(doc, "5 多维精度评价与跨模块交叉印证")
    add_heading_2(doc, "5.1 半变异函数诊断与 IDW / OK / RK 全算法 LOOCV 对比")
    add_figure(doc, FIG_DIR / "fig3_variogram_diagnostics.png", "图 7  早/中/晚实验半变异函数与球状/指数理论模型 WLS 拟合诊断图", width_in=6.0)
    add_figure(doc, FIG_DIR / "fig4_loocv_comparison.png", "图 8  IDW、普通克里金（OK）与回归克里金（RK）LOOCV 精度对比与最优模型散点诊断", width_in=6.1)
    add_three_line_table(
        doc,
        "表 5  IDW、OK 与 RK 全算法留一法交叉验证（LOOCV，n=32）精度对比（单位：dB(A)）",
        ["时段", "IDW (p=1.5)", "IDW (p=2.0)", "OK 球状", "OK 指数", "RK 回归克里金 (OLS R²)", "最优推荐模型"],
        [
            ["早间 RMSE / MAE", "4.966 / 3.785", "5.232 / 3.924", "4.445 / 3.399", "4.449 / 3.402", "5.749 / 4.272 (0.024)", "OK 球状"],
            ["午间 RMSE / MAE", "4.168 / 3.410", "4.198 / 3.441", "4.233 / 3.453", "4.292 / 3.490", "4.650 / 3.652 (0.141)", "IDW (p=1.5)"],
            ["晚间 RMSE / MAE", "3.224 / 2.456", "3.245 / 2.562", "3.105 / 2.546", "3.192 / 2.585", "3.435 / 2.672 (0.100)", "OK 球状"],
        ],
        col_widths=[2.6, 2.2, 2.2, 2.2, 2.2, 3.0, 1.6],
    )
    add_body(
        doc,
        "跨模块交叉印证是本研究的重要发现：在接入模块 2 产出的距道路距离、50 m 建筑密度及正射影像 ExG 绿地率后，回归克里金（RK）的 OLS 拟合优度在早/中/晚分别仅为 0.024、0.141 与 0.100，留一法 RMSE 反而比最优纯空间模型（OK/IDW）高出 0.33–1.30 dB(A)。这一看似“负增益”的实验结果与模块 2 的静态因子相关性检验（p>0.05）以及模块 3 的多源叠加衰减规律高度吻合：在 n=32 小样本下引入解释力较弱的静态地形/地物因子，会额外增加多元回归参数估计方差；这也从定量上说明，未来若要提升校园 RK 精度，需引入动态人流密度或至食堂/球场等点源距离等时变协变量。",
    )

    add_heading_2(doc, "5.2 多比例训练/验证划分（80/20 与 50/50 抽稀）稳健性检验")
    add_body(
        doc,
        "为全面评估最优插值模型在不同采样密度与训练/验证划分比例下的泛化能力，补充开展了 5 折交叉验证、100 次 80/20 随机留出及 100 次 50/50 抽稀测试（固定随机种子 seed=42），并统计了工程直观的 ±3 dB 与 ±5 dB 预测误差命中率（图 9、表 6）。",
    )
    add_figure(doc, FIG_DIR / "fig5_validation_robustness.png", "图 9  最优模型在 LOOCV / 80-20 / 50-50 划分下的误差稳定性与 ±3/±5 dB 命中率", width_in=6.0)
    add_three_line_table(
        doc,
        "表 6  各时段最优模型多比例划分验证精度与命中率汇总（100 次随机留出，seed=42）",
        ["时段（最优模型）", "划分方案", "RMSE ± SD dB(A)", "MAE dB(A)", "±3 dB 命中率", "±5 dB 命中率"],
        [
            ["早间（OK 球状）", "LOOCV / 80-20 / 50-50", "4.44 / 4.20±1.14 / 4.48±0.54", "3.40 / 3.35 / 3.50", "50.0% / 50.5% / 51.9%", "71.9% / 71.8% / 69.4%"],
            ["午间（IDW p=1.5）", "LOOCV / 80-20 / 50-50", "4.17 / 3.99±0.97 / 4.33±0.54", "3.41 / 3.36 / 3.55", "56.2% / 53.7% / 48.6%", "75.0% / 76.7% / 73.1%"],
            ["晚间（OK 球状）", "LOOCV / 80-20 / 50-50", "3.11 / 3.07±0.95 / 3.21±0.58", "2.55 / 2.62 / 2.58", "75.0% / 72.2% / 70.5%", "90.6% / 91.3% / 89.0%"],
        ],
        col_widths=[2.8, 3.0, 3.6, 2.4, 2.1, 2.1],
    )
    add_body(
        doc,
        "结果显示：即便将 32 个采样点直接减半（50% 训练 / 50% 验证），早/中/晚三时段 RMSE 仅微幅上升 0.04、0.16 与 0.10 dB(A)，±5 dB 命中率降幅均不超过 2.5%，晚间 80/20 验证的 ±5 dB 命中率高达 91.3%（50/50 抽稀下仍达 89.0%）。同时，模块 2 C++17 与 Python 独立对拍的 Moran's I 及前 5 点 Gi* 得分完全一致，模块 3 的 95 项自动质检全部通过，充分验证了全流程算法结果的可靠性与可复现性。",
    )

    # ==================== 第六章 ====================
    add_heading_1(doc, "6 校园降噪与传播优化建议")
    add_body(
        doc,
        "结合石湖校区早/中/晚时空分布、Gi* 显著热点、频谱特征与低衰减指数（n<2）的实证结论，提出四项面向规划与管理落地的精准降噪优化措施：",
    )
    add_body(
        doc,
        "晚间显著热点集中于南侧教学科研区沿线（P13、P15，实测最高 65.92 dB(A)）与西侧宿舍生活区（P01）。建议在晚自习及 19:00 后对 P13/P15 周边校内干道实施机动车限行禁鸣与设施运行排查，并在教学楼南侧临路窗体优先升级中空隔声玻璃，重点削减中高频（400–4000 Hz）人声与设备尖锐噪声。",
        bold_prefix="（1）聚焦晚间核心热点（P13/P15/P01）实施精准声源管控：",
    )
    add_body(
        doc,
        "实测显示校园 50 m 缓冲区绿地率均值仅 10.5%，且二号门与三食堂方向距离衰减指数仅 n=0.33–0.81（远低于自由场 n=2）。建议在二号门进校通道、主干道与宿舍区之间补植“常绿灌木 + 乔木”复层密植绿篱（宽度 ≥5 m），配合微地形土坡或局部透明声屏障，增强对交通低频噪声与建筑多次反射声的吸收阻隔。",
        bold_prefix="（2）沿主干道与校门构建复层绿篱阻隔带，提升空间衰减率：",
    )
    add_body(
        doc,
        "午间（11:30–12:30）全校 90.4% 面积超过 60 dB(A)，且静态道路因子无法解释午间噪声峰值，症结在于下课与就餐的瞬时人流叠加。建议通过错峰下课、优化三食堂与篮球场周边非机动车分流路线、引导高声级文体活动避开紧邻教学楼的时段，从源头削峰 3–5 dB(A)。",
        bold_prefix="（3）针对午间高峰实施人流错峰分流与功能区声学缓冲：",
    )
    add_body(
        doc,
        "50/50 抽稀验证表明，仅需约 16 个代表性关键节点即可保持与 32 点相近的全校插值精度（晚间 RMSE 仅增 0.10 dB）。建议学校在 P01、P13、P15、P17、P24、P27、P30 等典型网格与声源节点布设低成本固定声级监测微站，实现校园声环境的长期自动化动态制图与超标预警。",
        bold_prefix="（4）依托抽稀稳健性结论布设低成本校园声环境监测微网：",
    )

    # ==================== 第七章 ====================
    add_heading_1(doc, "7 结论、局限性与参考文献")
    add_heading_2(doc, "7.1 主要结论与局限性说明")
    add_body(
        doc,
        "本研究圆满完成了苏州科技大学石湖校区校园噪声的数据采集建库、纯 C++17 空间插值与空间关联算法研发、多源频谱衰减解析及多维精度评价，形成了完整的“数据—算法—验证—治理”闭环。同时，本着科学严谨原则如实说明四项研究局限：（1）受单日人工采集条件限制，样本量 n=32 偏小，且早间含 4 条、晚间含 10 条时空插补记录，报告已在全部图表与结论中明确标注；（2）晚时段采集时间为 19:00–20:00，仅作为 GB 3096-2008 夜间限值的近似对照，不直接外推至法定 22:00–06:00 深夜；（3）8 kHz 全点位窄峰经排查疑似手机麦克风频响，后续需使用经校准的 1 级声级计进行交叉标定；（4）现有校园建筑矢量局部存在 10–30 m 几何偏移，后续可结合高分遥感建筑物语义分割进一步提升协变量精度。",
    )
    add_heading_2(doc, "7.2 参考文献与执行标准")
    refs = [
        "[1] 中华人民共和国环境保护部. GB 3096-2008 声环境质量标准 [S]. 北京: 中国环境科学出版社, 2008.",
        "[2] 中华人民共和国环境保护部. HJ 640-2012 环境噪声监测技术规范 城市声环境常规监测 [S]. 北京: 中国环境科学出版社, 2012.",
        "[3] 中华人民共和国国家质量监督检验检疫总局. GB/T 15190-2014 声环境功能区划分技术规范 [S]. 北京: 中国标准出版社, 2014.",
        "[4] ISO 9613-2:2024. Acoustics — Attenuation of sound during propagation outdoors — Part 2: Engineering method for the prediction of sound pressure levels outdoors [S]. Geneva: ISO, 2024.",
        "[5] 中华人民共和国国家质量监督检验检疫总局. GB/T 20257.1-2017 国家基本比例尺地图图式 [S]. 北京: 中国标准出版社, 2017.",
        "[6] Woebbecke D M, Meyer G E, Von Bargen K, et al. Color indices for weed identification under various soil, residue, and lighting conditions [J]. Transactions of the ASAE, 1995, 38(1): 259-269.",
    ]
    for ref in refs:
        add_body(doc, ref, indent=False, space_after=2)

    OUT_DOCX.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT_DOCX))
    print(f"[Saved] {OUT_DOCX}")


if __name__ == "__main__":
    build_report()
