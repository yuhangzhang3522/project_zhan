"""8 kHz窄峰诊断：用原始1秒帧复现高频抬升，并判断其随声级的变化。

用途：给“8 kHz峰是设备频响还是环境声源”提供可复现的数据证据。
只读原始track.geojson，不修改任何数据。

运行：
    python verify_8k.py
产出：
    outputs/tables/qc_8k_contrast.csv
    outputs/figures/verify_8k_contrast.png/.pdf
"""

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import config
import plotting

RAW_DIR = (config.PROJECT_ROOT / "02_work" / "01_data preprocessing"
           / "02_data_collection")
PERIOD_DIRS = {"morning": "morning", "noon": "noon", "night": "night"}
FREQ_COLUMNS = [f"leq_{f}" for f in config.FREQUENCIES]


def load_frames():
    """读取三个时段的1秒帧，返回合并后的DataFrame。"""
    frames = []
    for period, folder in PERIOD_DIRS.items():
        path = RAW_DIR / folder / "track.geojson"
        if not path.exists():
            raise FileNotFoundError(f"原始轨迹缺失：{path}")
        with path.open(encoding="utf-8") as handle:
            features = json.load(handle)["features"]
        frame = pd.DataFrame([feat["properties"] for feat in features])
        missing = [col for col in FREQ_COLUMNS if col not in frame.columns]
        if missing:
            raise ValueError(f"{path.name}缺少频段列：{missing}")
        frame["period"] = period
        frames.append(frame)
    data = pd.concat(frames, ignore_index=True)
    if data[["leq_mean", "leq_6300", "leq_8000", "leq_10000"]].isna().any().any():
        raise ValueError("原始帧存在缺失的声级值")
    return data


def add_contrast(data):
    """局部对比度 = 8 kHz 减去相邻两频带均值。"""
    data = data.copy()
    data["contrast"] = data["leq_8000"] - (data["leq_6300"] + data["leq_10000"]) / 2
    return data


def summarise(data):
    """按整体、时段与声级分层统计局部对比度。"""
    rows = []

    def add_row(group, values):
        values = np.asarray(values, dtype=float)
        rows.append({
            "group": group,
            "n": len(values),
            "mean_dB": round(float(values.mean()), 2),
            "sd_dB": round(float(values.std(ddof=1)), 2),
            "p05_dB": round(float(np.percentile(values, 5)), 2),
            "p95_dB": round(float(np.percentile(values, 95)), 2),
        })

    add_row("全时段", data["contrast"])
    for period in config.PERIODS:
        add_row(period, data.loc[data["period"] == period, "contrast"])

    quantiles = data["leq_mean"].quantile([0.1, 0.45, 0.55, 0.9])
    layers = {
        "最静10%": data[data["leq_mean"] <= quantiles.loc[0.1]],
        "中间10%": data[(data["leq_mean"] >= quantiles.loc[0.45])
                      & (data["leq_mean"] <= quantiles.loc[0.55])],
        "最响10%": data[data["leq_mean"] >= quantiles.loc[0.9]],
    }
    for name, sub in layers.items():
        add_row(name, sub["contrast"])
        rows[-1]["mean_leq_dB"] = round(float(sub["leq_mean"].mean()), 2)
    return pd.DataFrame(rows), layers


def _draw_scatter(ax, data):
    """局部对比度随声级的散点。"""
    ax.scatter(data["leq_mean"], data["contrast"], s=2, alpha=0.12,
               color="#4D6E8C", linewidths=0, rasterized=True, zorder=2)
    mean_value = data["contrast"].mean()
    ax.axhline(mean_value, color="#D96C4F", linewidth=1.0, zorder=3,
               label=f"局部对比度均值 {mean_value:.1f} dB")
    ax.set_xlabel("1秒帧总声级 / dB(A)")
    ax.set_ylabel("8 kHz相对邻带抬升 / dB")
    ax.set_title("局部对比度与声级的关系", loc="center", pad=8,
                 fontsize=11, fontweight="bold")
    ax.set_xlim(25, 95)
    ax.set_ylim(-5, 30)
    ax.grid(color="#E8E8E5", linewidth=0.4)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper left")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def _draw_spectrum(ax, layers):
    """最静与最响帧的平均谱。"""
    for name, color, style in (("最静10%", "#005A8C", "-o"),
                               ("最响10%", "#D96C4F", "--s")):
        sub = layers[name]
        spectrum = 10 * np.log10(
            np.mean(10 ** (sub[FREQ_COLUMNS].to_numpy() / 10.0), axis=0))
        ax.plot(config.FREQUENCIES, spectrum, style, color=color,
                markersize=3, linewidth=1.1, markerfacecolor="white",
                label=f"{name}（n={len(sub)}）")
    ax.set_xscale("log")
    ax.set_xlim(90, 18000)
    ax.set_xlabel("1/3倍频程中心频率 / Hz")
    ax.set_ylabel("声级 / dB（未计权）")
    ax.set_title("最静与最响帧的平均谱", loc="center", pad=8,
                 fontsize=11, fontweight="bold")
    ax.grid(axis="y", color="#E8E8E5", linewidth=0.4)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, loc="upper right")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def plot_evidence(data, layers, out_stem):
    """合并版：左右两面板；另出两张独立图。"""
    plotting.setup_style()
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
    _draw_scatter(axes[0], data)
    _draw_spectrum(axes[1], layers)
    fig.subplots_adjust(left=0.09, right=0.91, top=0.86, bottom=0.17)
    plotting.save_figure(fig, out_stem, tight=False)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    _draw_scatter(ax, data)
    fig.subplots_adjust(left=0.15, right=0.85, top=0.87, bottom=0.18)
    plotting.save_figure(fig, "verify_8k_level_scatter", tight=False)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(4.6, 3.4))
    _draw_spectrum(ax, layers)
    fig.subplots_adjust(left=0.15, right=0.85, top=0.87, bottom=0.18)
    plotting.save_figure(fig, "verify_8k_spectrum_quiet_loud", tight=False)
    plt.close(fig)


def main():
    data = add_contrast(load_frames())
    summary, layers = summarise(data)
    table_path = config.TABLES_DIR / "qc_8k_contrast.csv"
    summary.to_csv(table_path, index=False, encoding="utf-8-sig")

    plot_evidence(data, layers, "verify_8k_contrast")

    print(f"帧数：{len(data)}")
    print(summary.to_string(index=False))
    print(f"\n证据表：{table_path}")
    print("判读提示：若局部对比度在各声级层与各时段基本恒定，"
          "更符合固定频响增益（设备特性）；若随地点或时段大幅变化，"
          "更可能是真实声源。")


if __name__ == "__main__":
    main()
