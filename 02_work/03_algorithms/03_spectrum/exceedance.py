"""T4：功能区噪声超标统计（GB 3096-2008）。

昼夜口径：昼间取同一点早、中两条记录的能量平均，夜间取晚时段单条记录。
主表按1类区限值（昼55、夜45 dB(A)）判定；4a类（昼70、夜55）仅作敏感性对照。
本文件只读输入表，输出统计表、图件与自检记录。
"""

import numpy as np
import pandas as pd

import config
import data_loader
import plotting


def energy_mean(levels):
    """对一组声级做能量域平均，禁止算术平均。"""
    values = np.asarray(levels, dtype=float)
    if values.size == 0:
        raise ValueError("能量平均的输入为空")
    if np.isnan(values).any():
        raise ValueError("能量平均的输入含缺失值")
    return float(10 * np.log10(np.mean(10 ** (values / 10.0))))


def build_point_levels(points, metrics):
    """把每条记录整理为点位级的昼间与夜间水平。"""
    pivot = metrics.pivot(index="point_id", columns="period",
                          values="leq_energy")
    missing_cols = [p for p in config.PERIODS if p not in pivot.columns]
    if missing_cols:
        raise ValueError(f"声级表缺少时段：{missing_cols}")
    if pivot[config.PERIODS].isna().any().any():
        raise ValueError("存在缺少某个时段记录的点位")

    records = points[["point_id", "functional_zone"]].copy()
    records = records.merge(pivot[config.PERIODS].reset_index(),
                            on="point_id", how="left", validate="one_to_one")
    if records[config.PERIODS].isna().any().any():
        raise ValueError("点位表与声级表的 point_id 无法一一对应")

    records["level_day"] = [
        energy_mean([m, n]) for m, n in zip(records["morning"], records["noon"])
    ]
    records["level_night"] = records["night"].astype(float)
    return records.sort_values("point_id").reset_index(drop=True)


def summarise(records, limits):
    """按功能区×昼夜汇总超标数、超标率与超出量。"""
    rows = []
    for zone in config.ZONES:
        sub = records[records["functional_zone"] == zone]
        if sub.empty:
            raise ValueError(f"功能区“{zone}”没有点位")
        for period_type in ("day", "night"):
            levels = sub[f"level_{period_type}"].astype(float)
            threshold = float(limits[period_type])
            excess = levels - threshold
            exceeded = excess[excess > 0]
            count = int(len(exceeded))
            row = {
                "functional_zone": zone,
                "period_type": period_type,
                "n_points": len(sub),
                "threshold": threshold,
                "exceed_count": count,
                "exceed_rate": round(100.0 * count / len(sub), 1),
                "mean_exceedance": round(float(exceeded.mean()), 2) if count else 0.0,
                "max_exceedance": round(float(exceeded.max()), 2) if count else 0.0,
                "max_point_id": int(sub.loc[exceeded.idxmax(), "point_id"])
                if count else "-",
            }
            rows.append(row)
    return pd.DataFrame(rows)


def _figure_rows(paths):
    """核对图件存在与300 DPI。"""
    from PIL import Image

    rows = []
    for path in paths:
        exists = path.exists() and path.stat().st_size > 10_000
        dpi_ok = True
        note = f"{path.stat().st_size / 1024:.0f} KB" if path.exists() else "文件缺失"
        if exists and path.suffix.lower() == ".png":
            try:
                with Image.open(path) as img:
                    dpi = img.info.get("dpi", (0, 0))
                    dpi_ok = all(abs(value - config.DPI) < 1 for value in dpi)
                    note = f"尺寸{img.size[0]}×{img.size[1]}px，DPI={dpi}"
            except OSError as exc:
                dpi_ok = False
                note = f"无法解析：{exc}"
        rows.append({
            "check_item": "图件输出",
            "group": path.name,
            "expected": "存在且300 DPI" if path.suffix.lower() == ".png" else "存在",
            "actual": "通过" if (exists and dpi_ok) else "未通过",
            "delta": "",
            "pass": bool(exists and dpi_ok),
            "note": note,
        })
    return rows


def build_qc(records, stats, stats_4a):
    """按AGENTS第九节逐项自检。"""
    qc_rows = []
    qc_rows.append({
        "check_item": "点位数", "group": "全表", "expected": 32,
        "actual": len(records), "delta": "", "pass": len(records) == 32,
        "note": "",
    })
    qc_rows.append({
        "check_item": "每点三时段齐全", "group": "32点",
        "expected": "无缺失",
        "actual": "通过" if not records[config.PERIODS].isna().any().any()
                  else "存在缺失",
        "delta": "", "pass": not records[config.PERIODS].isna().any().any(),
        "note": "",
    })
    qc_rows.append({
        "check_item": "昼夜判定数", "group": "昼夜各一组",
        "expected": 32, "actual": int(len(records)) * 2, "delta": "",
        "pass": len(records) * 2 == 64, "note": "32点×昼夜",
    })

    first = records.iloc[0]
    manual = 10 * np.log10(
        (10 ** (first["morning"] / 10.0) + 10 ** (first["noon"] / 10.0)) / 2.0)
    qc_rows.append({
        "check_item": "昼间能量平均手算", "group": f"point_id={int(first['point_id'])}",
        "expected": round(float(manual), 4),
        "actual": round(float(first["level_day"]), 4),
        "delta": round(float(first["level_day"] - manual), 10),
        "pass": abs(first["level_day"] - manual) <= 1e-9,
        "note": "早+中能量平均",
    })

    lower = records[["morning", "noon"]].min(axis=1)
    upper = records[["morning", "noon"]].max(axis=1)
    in_range = ((records["level_day"] >= lower - 1e-9)
                & (records["level_day"] <= upper + 1e-9)).all()
    qc_rows.append({
        "check_item": "昼间水平落在早晚极值之间", "group": "32点",
        "expected": "通过", "actual": "通过" if in_range else "越界",
        "delta": "", "pass": bool(in_range),
        "note": "能量平均的数学性质",
    })

    day_total = int(stats[stats["period_type"] == "day"]["n_points"].sum())
    night_total = int(stats[stats["period_type"] == "night"]["n_points"].sum())
    qc_rows.append({
        "check_item": "功能区点数合计", "group": "昼/夜各一遍",
        "expected": "各32", "actual": f"昼{day_total}、夜{night_total}",
        "delta": "", "pass": day_total == 32 and night_total == 32, "note": "",
    })

    rate_ok = True
    for _, row in stats.iterrows():
        rate = 100.0 * row["exceed_count"] / row["n_points"]
        rate_ok &= abs(rate - row["exceed_rate"]) <= 0.05
    qc_rows.append({
        "check_item": "超标率逐组复核", "group": "8组",
        "expected": "均等于超标数/点位数", "actual": "通过" if rate_ok else "不一致",
        "delta": "", "pass": bool(rate_ok), "note": "",
    })

    merged = stats.merge(stats_4a, on=["functional_zone", "period_type"],
                         suffixes=("_1", "_4a"))
    non_increase = bool((merged["exceed_count_4a"] <= merged["exceed_count_1"]).all())
    qc_rows.append({
        "check_item": "4a类超标数不超过1类区", "group": "8组",
        "expected": "通过", "actual": "通过" if non_increase else "异常",
        "delta": "", "pass": non_increase, "note": "限值更宽松",
    })

    limits_ok = (stats[stats["period_type"] == "day"]["threshold"].unique().tolist()
                 == [config.NOISE_LIMITS_1["day"]]
                 and stats[stats["period_type"] == "night"]["threshold"].unique().tolist()
                 == [config.NOISE_LIMITS_1["night"]])
    qc_rows.append({
        "check_item": "限值取值", "group": "1类区",
        "expected": "昼55/夜45", "actual": "通过" if limits_ok else "异常",
        "delta": "", "pass": bool(limits_ok), "note": "GB 3096-2008表1",
    })

    morning_interp = [p for p in config.INTERPOLATED_CANDIDATES.get("morning", [])
                      if p in set(records["point_id"])]
    night_interp = [p for p in config.INTERPOLATED_CANDIDATES.get("night", [])
                    if p in set(records["point_id"])]
    qc_rows.append({
        "check_item": "插补点参与判定（记录）", "group": "昼夜",
        "expected": "记录实际情况",
        "actual": f"昼间{len(morning_interp)}点、夜间{len(night_interp)}点",
        "delta": "", "pass": True,
        "note": "插补点会带动对应功能区的超标计数",
    })

    figure_paths = [
        config.FIGURES_DIR / "exceedance_rate.png",
        config.FIGURES_DIR / "exceedance_rate.pdf",
        config.FIGURES_DIR / "exceedance_magnitude.png",
        config.FIGURES_DIR / "exceedance_magnitude.pdf",
    ]
    qc_rows.extend(_figure_rows(figure_paths))
    return pd.DataFrame(qc_rows)


def main():
    points = data_loader.load_points()
    metrics = data_loader.load_metrics()
    plotting.setup_style()

    records = build_point_levels(points, metrics)
    stats = summarise(records, config.NOISE_LIMITS_1)
    stats_4a = summarise(records, config.NOISE_LIMITS_4A)

    stats.to_csv(config.TABLES_DIR / "exceedance_stats.csv", index=False,
                 encoding="utf-8-sig")
    stats_4a.to_csv(config.TABLES_DIR / "exceedance_stats_4a.csv",
                    index=False, encoding="utf-8-sig")

    plotting.plot_exceedance_rate(stats, "exceedance_rate")
    plotting.plot_exceedance_magnitude(records, "exceedance_magnitude")

    qc = build_qc(records, stats, stats_4a)
    qc_path = config.TABLES_DIR / "qc_t4.csv"
    qc.to_csv(qc_path, index=False, encoding="utf-8-sig")

    print("\nT4超标统计（1类区）：")
    print(stats.to_string(index=False))
    print(f"\nT4自检记录：{qc_path}（{len(qc)}项，未通过{len(qc[~qc['pass']])}项）")
    failed = qc[~qc["pass"]]
    if not failed.empty:
        print(failed.to_string(index=False))
        raise SystemExit("T4自检未通过")

    day = stats[stats["period_type"] == "day"]
    night = stats[stats["period_type"] == "night"]
    print(f"\n昼间超标：{int(day['exceed_count'].sum())}/32；"
          f"夜间超标：{int(night['exceed_count'].sum())}/32")
    print("4a类敏感性（超标数）：")
    print(stats_4a.pivot(index="functional_zone", columns="period_type",
                         values="exceed_count").to_string())


if __name__ == "__main__":
    main()
