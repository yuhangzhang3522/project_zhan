"""统一绘图样式与频谱图绘制。

样式约定：Times New Roman + SimSun 字体链、300 DPI、仅横向浅色网格、
不使用渐变或高饱和配色，保证图件可直接用于正式报告。
"""

import matplotlib
import numpy as np

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullFormatter, ScalarFormatter

import config


def setup_style():
    """设置全局绘图参数，重复调用无副作用。"""
    plt.rcParams.update({
        # 直接给出字体链，matplotlib 会逐字回退：西文用 Times，汉字用 SimSun
        "font.family": config.FONT_FAMILY,
        "axes.unicode_minus": False,
        "font.size": 9,
        "axes.labelsize": 9.5,
        "axes.titlesize": 10,
        "legend.fontsize": 8,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "axes.linewidth": 0.6,
        "axes.edgecolor": "#4D4D4D",
        "xtick.major.width": 0.5,
        "ytick.major.width": 0.5,
        "xtick.direction": "out",
        "ytick.direction": "out",
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
    })
    for directory in (config.FIGURES_DIR, config.TABLES_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def _shade_bands(ax, y_bottom):
    """用极浅底色标出低/中/高频带，标签置于底部以免与图例冲突。"""
    for band, text in (("low", "低频"), ("mid", "中频"), ("high", "高频")):
        lo, hi = config.BANDS[band]
        ax.axvspan(lo / 1.06, hi * 1.06, color="#F4F4F1", zorder=0, linewidth=0)
        ax.text((lo * hi) ** 0.5, y_bottom, text, ha="center", va="bottom",
                fontsize=7.5, color="#9A9A94", zorder=1)


def plot_spectrum(df, series_col, order, labels, colors, title, out_stem,
                  ylabel="1/3倍频程声级 / dB（未计权）", footnote=None):
    """绘制多组1/3倍频程频谱折线图。

    参数
    ----
    df : DataFrame，含 FREQ_COLUMNS 与 series_col
    series_col : 分组字段名（period 或 functional_zone）
    order : 分组绘制顺序
    labels : 与 order 对应的图例文字（可含样本量）
    colors : 与 order 对应的颜色
    """
    setup_style()
    fig, ax = plt.subplots(figsize=(7.0, 4.2))

    values = df[config.FREQ_COLUMNS].to_numpy()
    y_low = values.min() - 3
    y_high = values.max() + 4
    _shade_bands(ax, y_low)

    for idx, group in enumerate(order):
        sub = df[df[series_col] == group]
        if sub.empty:
            raise ValueError(f"分组“{group}”没有数据，无法绘图")
        style = config.LINE_STYLES[idx % len(config.LINE_STYLES)]
        ax.plot(config.FREQUENCIES, sub[config.FREQ_COLUMNS].iloc[0],
                style, color=colors[idx], markersize=3.8, linewidth=1.2,
                markerfacecolor="white", markeredgewidth=0.9,
                label=labels[idx], zorder=3)

    ax.set_xscale("log")
    ax.set_xlim(90, 18000)
    ax.set_ylim(y_low, y_high)
    ticks = [100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000, 16000]
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xticklabels([f"{t}" for t in ticks])
    ax.set_xlabel("1/3倍频程中心频率 / Hz")
    ax.set_ylabel(ylabel)
    ax.set_title(title, loc="center", pad=10, fontsize=12, fontweight="bold")
    ax.grid(axis="y", color="#E8E8E5", linewidth=0.4)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper right", handlelength=2.6,
              labelspacing=0.4)

    if footnote:
        fig.subplots_adjust(left=0.12, right=0.88, top=0.89, bottom=0.16)
        fig.text(0.5, 0.012, footnote, ha="center", fontsize=7.5,
                 color="#8C8C8C")
    else:
        fig.subplots_adjust(left=0.12, right=0.88, top=0.89, bottom=0.13)
    save_figure(fig, out_stem, tight=False)
    plt.close(fig)


def plot_zone_panels(zone_frames, out_stem, footnote):
    """三时段功能区平均谱：三行面板，共用坐标轴，便于横向比较。

    zone_frames : {period: DataFrame(group, n, leq_*)}
    """
    setup_style()
    fig, axes = plt.subplots(3, 1, figsize=(7.0, 8.4), sharex=True, sharey=True)

    all_values = []
    for frame in zone_frames.values():
        all_values.append(frame[config.FREQ_COLUMNS].to_numpy())
    stacked = np.vstack(all_values)
    y_low = stacked.min() - 3
    y_high = stacked.max() + 4

    handles = []
    for ax, period in zip(axes, config.PERIODS):
        frame = zone_frames[period]
        _shade_bands(ax, y_low)
        for idx, zone in enumerate(config.ZONES):
            row = frame[frame["group"] == zone]
            if row.empty:
                raise ValueError(f"{period}的{zone}没有观测记录")
            style = config.LINE_STYLES[idx % len(config.LINE_STYLES)]
            line, = ax.plot(config.FREQUENCIES, row[config.FREQ_COLUMNS].iloc[0],
                            style, color=config.COLOR_ZONE[zone], markersize=3.4,
                            linewidth=1.1, markerfacecolor="white",
                            markeredgewidth=0.8, label=zone, zorder=3)
            if period == config.PERIODS[0]:
                handles.append(line)
        ax.set_title(config.PERIOD_LABELS[period], loc="center", pad=6,
                     fontsize=11, fontweight="bold")
        ax.set_ylim(y_low, y_high)
        ax.set_xscale("log")
        ax.set_xlim(90, 18000)
        ax.grid(axis="y", color="#E8E8E5", linewidth=0.4)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)

    ticks = [100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300, 10000, 16000]
    axes[-1].xaxis.set_major_locator(FixedLocator(ticks))
    axes[-1].xaxis.set_major_formatter(ScalarFormatter())
    axes[-1].xaxis.set_minor_formatter(NullFormatter())
    axes[-1].set_xticklabels([f"{t}" for t in ticks])
    axes[-1].set_xlabel("1/3倍频程中心频率 / Hz")

    fig.text(0.02, 0.5, "1/3倍频程声级 / dB（未计权）", rotation=90,
             va="center", fontsize=9.5)
    fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.985), fontsize=8)
    fig.text(0.5, 0.012, footnote, ha="center", fontsize=7.5, color="#8C8C8C")
    fig.subplots_adjust(left=0.13, right=0.87, top=0.92, bottom=0.075)
    save_figure(fig, out_stem, tight=False)
    plt.close(fig)


def plot_band_stack(share_df, out_stem):
    """各功能区×时段的三频带能量占比（100%水平堆叠条形图）。"""
    setup_style()
    short_period = {"morning": "早间", "noon": "午间", "night": "晚间"}
    rows = []
    for period in config.PERIODS:
        for zone in config.ZONES:
            sel = share_df[(share_df["period"] == period)
                           & (share_df["functional_zone"] == zone)]
            if sel.empty:
                raise ValueError(f"{period}/{zone}缺少分组占比")
            rows.append(sel.iloc[0])

    fig, ax = plt.subplots(figsize=(8.0, 5.2))
    y_positions = np.arange(len(rows))
    left = np.zeros(len(rows))
    for band in config.BAND_ORDER:
        values = np.array([row[f"share_{band}_A"] for row in rows])
        ax.barh(y_positions, values, left=left, height=0.62,
                color=config.COLOR_BAND[band], edgecolor="white",
                linewidth=0.5, label=config.BAND_LABELS[band], zorder=3)
        for y, value, start in zip(y_positions, values, left):
            if value >= 8:
                ax.text(start + value / 2, y, f"{value:.0f}", ha="center",
                        va="center", fontsize=7.5, color="white", zorder=4)
        left += values

    labels = [f"{row['functional_zone']}\n{short_period[row['period']]}"
              f"（n={int(row['n'])}）" for row in rows]
    ax.set_yticks(y_positions)
    ax.set_yticklabels(labels, fontsize=7.8)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("三频带能量占比 / %（A计权）")
    ax.set_title("各功能区与时段的三频带能量占比", loc="center", pad=34,
                 fontsize=12, fontweight="bold")
    ax.grid(axis="x", color="#E8E8E5", linewidth=0.4)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for boundary in (4, 8):
        ax.axhline(boundary - 0.5, color="#C9C9C4", linewidth=0.6, zorder=2)
    ax.legend(frameon=False, loc="lower right", ncol=3,
              bbox_to_anchor=(1.0, 1.004), handlelength=2.0)
    # 左右留白对称，使绘图区、标题与X轴标题在整图中居中
    fig.subplots_adjust(left=0.22, right=0.78, top=0.86, bottom=0.11)
    save_figure(fig, out_stem, tight=False)
    plt.close(fig)


def plot_dominant_compare(records, out_stem):
    """A计权与无计权两种口径下主导频段的条数分布。"""
    setup_style()
    short_period = {"morning": "早间", "noon": "午间", "night": "晚间"}
    fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.7), sharey=True)
    fig.suptitle("两种计权口径下的主导频段分布", fontsize=11.5,
                 fontweight="bold", y=0.985)

    for ax, caliber, title in (
        (axes[0], "A", "A计权口径"),
        (axes[1], "raw", "无计权口径"),
    ):
        bottom = np.zeros(len(config.PERIODS))
        for band in config.BAND_ORDER:
            counts = []
            for period in config.PERIODS:
                sub = records[records["period"] == period]
                counts.append(int((sub[f"dominant_{caliber}"] == band).sum()))
            counts = np.array(counts)
            label = config.BAND_LABELS[band] if ax is axes[0] else None
            ax.bar(np.arange(len(config.PERIODS)), counts, bottom=bottom,
                   width=0.55, color=config.COLOR_BAND[band],
                   edgecolor="white", linewidth=0.5,
                   label=label, zorder=3)
            for x, count, start in zip(range(len(config.PERIODS)), counts, bottom):
                if count > 0:
                    ax.text(x, start + count / 2, f"{count}", ha="center",
                            va="center", fontsize=7.5, color="white", zorder=4)
            bottom += counts
        ax.set_xticks(range(len(config.PERIODS)))
        ax.set_xticklabels([short_period[p] for p in config.PERIODS])
        ax.set_title(title, loc="left", pad=6)
        ax.set_xlim(-0.6, len(config.PERIODS) - 0.4)
        ax.grid(axis="y", color="#E8E8E5", linewidth=0.4)
        ax.set_axisbelow(True)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)

    axes[0].set_ylabel("记录数 / 条")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper right", ncol=3, frameon=False,
               bbox_to_anchor=(1.0, 0.93), handlelength=2.0)
    fig.tight_layout(rect=(0, 0, 1, 0.86))
    save_figure(fig, out_stem)
    plt.close(fig)


def _attenuation_panel(ax, obs_df, fit_df, group, period, title,
                       with_labels, show_ylabel, show_xlabel):
    """绘制单条梯度拟合面板：实测/插补点、幂律拟合、几何发散对照。"""
    color = config.COLOR_GROUP[group]
    sub = obs_df[(obs_df["source_group"] == group)
                 & (obs_df["period"] == period)].sort_values(
        "dist_to_source_m")
    fit = fit_df[(fit_df["source_group"] == group)
                 & (fit_df["period"] == period)]
    if sub.empty or fit.empty:
        raise ValueError(f"{group}/{period}缺少衰减拟合数据")
    fit = fit.iloc[0]

    observed = sub[~sub["is_interp"]]
    imputed = sub[sub["is_interp"]]
    ax.plot(observed["dist_to_source_m"], observed["leq_energy"],
            "o", color=color, markersize=4.2, zorder=4,
            label="实测" if with_labels else None)
    if not imputed.empty:
        ax.plot(imputed["dist_to_source_m"], imputed["leq_energy"],
                "s", color=color, markerfacecolor="white",
                markersize=4.6, markeredgewidth=0.9, zorder=4,
                label="插补候选" if with_labels else None)

    dense = np.geomspace(10, 60, 80)
    fitted = fit["L0"] - 10 * fit["n"] * np.log10(dense / config.FIT_D0_M)
    ax.plot(dense, fitted, "-", color=color, linewidth=1.3, zorder=3,
            label="幂律拟合" if with_labels else None)
    theory = fit["L10_obs"] - 20 * np.log10(dense / config.FIT_D0_M)
    ax.plot(dense, theory, "--", color="#8C8C8C", linewidth=1.0, zorder=2,
            label="自由场几何发散（n=2）" if with_labels else None)

    ax.text(0.04, 0.06, f"n={fit['n']:.2f}\nR²={fit['R2']:.2f}",
            transform=ax.transAxes, fontsize=8, color="#3C3C3C")
    if int(fit["n_interp_points"]) > 0:
        ax.text(0.96, 0.90, f"插补{int(fit['n_interp_points'])}/3",
                transform=ax.transAxes, fontsize=7.5, color="#8C8C8C",
                ha="right")

    ax.set_xscale("log")
    ax.set_xlim(8.2, 72)
    ax.set_xticks([10, 30, 60])
    ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.xaxis.set_minor_formatter(NullFormatter())
    if title:
        ax.set_title(title, loc="center", pad=5, fontsize=9.5,
                     fontweight="bold")
    ax.grid(axis="y", color="#E8E8E5", linewidth=0.4)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if show_ylabel:
        ax.set_ylabel("A计权总声级 / dB(A)")
    if show_xlabel:
        ax.set_xlabel("与声源距离 / m")


def _band_panel(ax, band_fit, period, title, ylim):
    """绘制单时段的分频衰减指数曲线。"""
    sub = band_fit[band_fit["period"] == period]
    for idx, group in enumerate(config.GRADIENT_GROUPS):
        line = sub[sub["source_group"] == group].sort_values("band_hz")
        if line.empty:
            raise ValueError(f"{group}/{period}缺少分频拟合结果")
        style = config.LINE_STYLES[idx % len(config.LINE_STYLES)]
        ax.plot(line["band_hz"], line["n"], style,
                color=config.COLOR_GROUP[group], markersize=3.4,
                linewidth=1.1, markerfacecolor="white",
                markeredgewidth=0.8, label=group, zorder=3)
    ax.axhline(2, color="#8C8C8C", linestyle="--", linewidth=1.0, zorder=1,
               label="自由场（n=2）")

    ticks = [100, 160, 250, 400, 630, 1000, 1600, 2500, 4000, 6300,
             10000, 16000]
    ax.set_xscale("log")
    ax.set_xlim(90, 18000)
    ax.set_ylim(*ylim)
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xticklabels([f"{t}" for t in ticks], rotation=45)
    if title:
        ax.set_title(title, loc="center", pad=5, fontsize=10.5,
                     fontweight="bold")
    ax.grid(axis="y", color="#E8E8E5", linewidth=0.4)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.set_xlabel("1/3倍频程中心频率 / Hz")


def _plot_center(fig):
    """绘图区的水平中心（图幅比例），标题、图例与注释共用同一轴线。"""
    return (fig.subplotpars.left + fig.subplotpars.right) / 2


def _figure_note(fig, text, y=0.012, fontsize=7.5, color="#8C8C8C"):
    """在整幅图绘图区水平居中放置注释；单行放不下时才在分号处折行。"""
    center_x = _plot_center(fig)
    artist = fig.text(center_x, y, text, ha="center", va="bottom",
                      fontsize=fontsize, color=color)
    try:
        renderer = fig.canvas.get_renderer()
        width = artist.get_window_extent(renderer=renderer).width
    except (AttributeError, RuntimeError):
        return artist
    if width > fig.bbox.width * 0.97 and "；" in text:
        head, tail = text.split("；", 1)
        artist.set_text(f"{head}；\n{tail.strip()}")
        artist.set_linespacing(1.5)
    return artist


def _figure_legend(fig, ax, anchor_y, ncol=4):
    """把图例放在标题下方，并与标题、注释共用绘图区中心。"""
    handles, labels = ax.get_legend_handles_labels()
    if not handles:
        raise ValueError("图例为空，无法生成图例")
    center_x = _plot_center(fig)
    fig.legend(handles, labels, loc="upper center",
               bbox_to_anchor=(center_x, anchor_y), ncol=ncol, frameon=False,
               fontsize=8, handlelength=2.2, columnspacing=1.5)


ATTENUATION_NOTE = ("注：模型 L(d)=L0−10n·lg(d/d0)，d0=10 m；虚线为ISO 9613-2:2024"
                    "几何发散（n=2）以10 m实测为基准平移；每组仅3点，R²仅供参考。")


def plot_attenuation_total(obs_df, fit_df, out_stem):
    """3×3梯度衰减图：行=声源组，列=时段。

    obs_df 为长表（period, source_group, dist_to_source_m, leq_energy, is_interp）；
    fit_df 为拟合参数（source_group, period, L0, n, R2, L10_obs, n_interp_points）。
    """
    setup_style()
    short_period = {"morning": "早间", "noon": "午间", "night": "晚间"}
    fig, axes = plt.subplots(3, 3, figsize=(8.6, 8.2), sharex=True,
                             sharey="row")
    for row, group in enumerate(config.GRADIENT_GROUPS):
        for col, period in enumerate(config.PERIODS):
            _attenuation_panel(
                axes[row, col], obs_df, fit_df, group, period,
                title=f"{group}｜{short_period[period]}",
                with_labels=(row == 0 and col == 0),
                show_ylabel=(col == 0), show_xlabel=(row == 2))

    fig.subplots_adjust(left=0.10, right=0.97, top=0.895, bottom=0.075,
                        hspace=0.32, wspace=0.16)
    _figure_legend(fig, axes[0, 0], 0.952)
    fig.suptitle("10/30/60 m梯度距离衰减拟合（A计权总声级）", fontsize=12,
                 fontweight="bold", x=_plot_center(fig), y=0.985)
    _figure_note(fig, ATTENUATION_NOTE)
    save_figure(fig, out_stem, tight=False)
    plt.close(fig)


def plot_attenuation_total_split(obs_df, fit_df):
    """按声源组拆成三张单图，每张为一时段三联面板。"""
    setup_style()
    short_period = {"morning": "早间", "noon": "午间", "night": "晚间"}
    for group in config.GRADIENT_GROUPS:
        fig, axes = plt.subplots(1, 3, figsize=(8.6, 3.8), sharey=True)
        for col, period in enumerate(config.PERIODS):
            _attenuation_panel(
                axes[col], obs_df, fit_df, group, period,
                title=short_period[period], with_labels=(col == 0),
                show_ylabel=(col == 0), show_xlabel=True)
        fig.subplots_adjust(left=0.085, right=0.975, top=0.80, bottom=0.175,
                            wspace=0.10)
        _figure_legend(fig, axes[0], 0.935)
        fig.suptitle(f"{group}10/30/60 m梯度衰减拟合（A计权总声级）",
                     fontsize=12, fontweight="bold", x=_plot_center(fig),
                     y=0.985)
        _figure_note(fig, ATTENUATION_NOTE)
        save_figure(fig, f"attenuation_total_{config.GROUP_KEYS[group]}",
                    tight=False)
        plt.close(fig)


def _band_ylim(band_fit):
    values = band_fit["n"].to_numpy(dtype=float)
    return (float(np.floor(values.min() * 10) / 10 - 0.2),
            float(np.ceil(values.max() * 10) / 10 + 0.4))


BAND_NOTE = ("注：n由10/30/60 m三点幂律拟合得到，样本数3；8 kHz频段受疑似设备频响"
             "影响，其n值不宜单独解读。")


def plot_attenuation_by_band(band_fit, out_stem):
    """按频段展示衰减指数n随频率的变化（三面板对应三时段）。"""
    setup_style()
    short_period = {"morning": "早间", "noon": "午间", "night": "晚间"}
    ylim = _band_ylim(band_fit)
    fig, axes = plt.subplots(1, 3, figsize=(8.6, 4.0), sharey=True)
    for ax, period in zip(axes, config.PERIODS):
        _band_panel(ax, band_fit, period, short_period[period], ylim)
    axes[0].set_ylabel("衰减指数 n")

    fig.subplots_adjust(left=0.075, right=0.985, top=0.82, bottom=0.225,
                        wspace=0.10)
    _figure_legend(fig, axes[0], 0.94)
    fig.suptitle("各频段衰减指数随频率的变化（未计权频段声级）", fontsize=12,
                 fontweight="bold", x=_plot_center(fig), y=0.985)
    _figure_note(fig, BAND_NOTE)
    save_figure(fig, out_stem, tight=False)
    plt.close(fig)


def plot_attenuation_by_band_split(band_fit):
    """按时段拆成三张单面板图。"""
    setup_style()
    short_period = {"morning": "早间", "noon": "午间", "night": "晚间"}
    ylim = _band_ylim(band_fit)
    for period in config.PERIODS:
        fig, ax = plt.subplots(figsize=(6.2, 3.9))
        _band_panel(ax, band_fit, period, None, ylim)
        ax.set_ylabel("衰减指数 n")
        fig.subplots_adjust(left=0.125, right=0.97, top=0.80, bottom=0.245)
        _figure_legend(fig, ax, 0.93)
        fig.suptitle(f"{short_period[period]}各频段衰减指数随频率的变化",
                     fontsize=12, fontweight="bold", x=_plot_center(fig),
                     y=0.985)
        _figure_note(fig, BAND_NOTE, y=0.015)
        save_figure(fig, f"attenuation_by_band_{period}", tight=False)
        plt.close(fig)


EXCEED_NOTE = ("注：昼间为早+中能量平均、夜间为晚时段记录，属时段近似，非法定昼夜评价；"
               "限值依据GB 3096-2008表1及4.1条1类区。")


def plot_exceedance_rate(stats, out_stem):
    """各功能区昼夜超标率分组条形图，条顶标注超标数与点位数。"""
    setup_style()
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    positions = np.arange(len(config.ZONES))
    width = 0.36
    colors = {"day": "#D96C4F", "night": "#005A8C"}

    for period_type, offset in (("day", -width / 2), ("night", width / 2)):
        sub = stats[stats["period_type"] == period_type].set_index(
            "functional_zone").loc[config.ZONES]
        rates = sub["exceed_rate"].to_numpy(dtype=float)
        threshold = float(sub["threshold"].iloc[0])
        label = f"{config.PERIOD_TYPE_LABELS[period_type]}　限值{threshold:.0f} dB(A)"
        ax.bar(positions + offset, rates, width=width,
               color=colors[period_type], edgecolor="white", linewidth=0.5,
               label=label, zorder=3)
        for x, rate, count, n in zip(positions + offset, rates,
                                     sub["exceed_count"], sub["n_points"]):
            ax.text(x, min(rate + 2.5, 112), f"{int(count)}/{int(n)}",
                    ha="center", va="bottom", fontsize=7.5, color="#3C3C3C")

    ax.set_xticks(positions)
    ax.set_xticklabels(config.ZONES)
    ax.set_ylim(0, 122)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_xlabel("功能区")
    ax.set_ylabel("超标率 / %")
    ax.set_title("各功能区昼夜超标率（GB 3096-2008 1类区）", loc="center",
                 pad=10, fontsize=12, fontweight="bold")
    ax.grid(axis="y", color="#E8E8E5", linewidth=0.4)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper center", ncol=2, fontsize=8,
              columnspacing=2.0)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.87, bottom=0.19)
    _figure_note(fig, EXCEED_NOTE)
    save_figure(fig, out_stem, tight=False)
    plt.close(fig)


def plot_exceedance_magnitude(records, out_stem):
    """各点位昼夜超出限值量的点图，负值表示未超标。"""
    setup_style()
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    colors = {"day": "#D96C4F", "night": "#005A8C"}
    limits = config.NOISE_LIMITS_1

    for period_type, offset in (("day", -0.17), ("night", 0.17)):
        for idx, zone in enumerate(config.ZONES):
            sub = records[records["functional_zone"] == zone]
            values = (sub[f"level_{period_type}"] - limits[period_type]).to_numpy()
            jitter = np.linspace(-0.055, 0.055, len(values))
            ax.scatter(np.full(len(values), idx + offset) + jitter, values,
                       s=20, color=colors[period_type], alpha=0.85,
                       linewidths=0, zorder=3,
                       label=config.PERIOD_TYPE_LABELS[period_type]
                       if idx == 0 else None)

    ax.axhline(0, color="#8C8C8C", linestyle="--", linewidth=0.9, zorder=2)
    counts = records.groupby("functional_zone").size().reindex(config.ZONES)
    ax.set_xticks(np.arange(len(config.ZONES)))
    ax.set_xticklabels([f"{zone}\n(n={int(counts[zone])})"
                        for zone in config.ZONES])
    ax.set_xlim(-0.6, len(config.ZONES) - 0.4)
    ax.set_xlabel("功能区")
    ax.set_ylabel("超出限值量 / dB(A)")
    ax.set_title("各点位昼夜超出限值量分布", loc="center", pad=10,
                 fontsize=12, fontweight="bold")
    ax.grid(axis="y", color="#E8E8E5", linewidth=0.4)
    ax.set_axisbelow(True)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.legend(frameon=False, loc="upper right", fontsize=8, ncol=2)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.87, bottom=0.19)
    _figure_note(fig, "注：纵轴为点位声级减对应限值，负值表示未超标；限值取1类区昼55、夜45 dB(A)。")
    save_figure(fig, out_stem, tight=False)
    plt.close(fig)


def save_figure(fig, stem, tight=True):
    """同时输出 PNG 与 PDF，PNG 固定300 DPI。

    tight=False 时保留完整画布与对称边距，用于需要整图居中的图件。
    """
    png_path = config.FIGURES_DIR / f"{stem}.png"
    pdf_path = config.FIGURES_DIR / f"{stem}.pdf"
    kwargs = {"bbox_inches": "tight"} if tight else {}
    fig.savefig(png_path, dpi=config.DPI, **kwargs)
    fig.savefig(pdf_path, **kwargs)
    return png_path, pdf_path
