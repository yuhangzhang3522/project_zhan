"""T1：早/中/晚与四类功能区的1/3倍频程频谱指纹。

计算约定：多观测合并一律在能量域进行，即
    L_bar = 10 * lg( mean( 10 ** (L_i / 10) ) )
不得对分贝值直接取算术平均。
"""

import numpy as np
import pandas as pd

import config
import data_loader
import plotting


def energy_mean(levels):
    """对二维数组按行做能量域平均。输入形状为(n_obs, n_freq)。"""
    arr = np.asarray(levels, dtype=float)
    if arr.size == 0:
        raise ValueError("能量平均的输入为空")
    if np.isnan(arr).any():
        raise ValueError("能量平均的输入含缺失值")
    return 10 * np.log10(np.mean(10 ** (arr / 10.0), axis=0))


def group_spectrum(df, group_col, order):
    """按分组计算能量域平均谱，返回宽表（group, n, leq_*）。"""
    rows = []
    for group in order:
        sub = df[df[group_col] == group]
        if sub.empty:
            raise ValueError(f"分组“{group}”没有观测记录")
        mean_spectrum = energy_mean(sub[config.FREQ_COLUMNS].to_numpy())
        row = {"group": group, "n": len(sub)}
        row.update(dict(zip(config.FREQ_COLUMNS, mean_spectrum)))
        rows.append(row)
    return pd.DataFrame(rows)


def band_level(spectrum_row, band):
    """由单条频谱计算指定频带的无计权能量合成声级。"""
    lo, hi = config.BANDS[band]
    cols = [f"leq_{f}" for f in config.FREQUENCIES if lo <= f <= hi]
    energy = sum(10 ** (spectrum_row[c] / 10.0) for c in cols)
    return 10 * np.log10(energy)


def check_intra_group_range(df, group_col, order):
    """核对平均谱落在组内最小与最大值之间。"""
    problems = []
    for group in order:
        sub = df[df[group_col] == group][config.FREQ_COLUMNS].to_numpy()
        mean_spectrum = energy_mean(sub)
        lower = sub.min(axis=0) - 1e-6
        upper = sub.max(axis=0) + 1e-6
        if np.any(mean_spectrum < lower) or np.any(mean_spectrum > upper):
            problems.append(group)
    return problems


def crosscheck_bands(period_table, metrics):
    """将分时段平均谱的三频带与表02频带字段对比（无计权口径）。"""
    mapping = {
        "low": "band_low_100_315_dB",
        "mid": "band_mid_400_2000_dB",
        "high": "band_high_2500_16000_dB",
    }
    rows = []
    for _, spec_row in period_table.iterrows():
        period = spec_row["group"]
        sub = metrics[metrics["period"] == period]
        for band, col in mapping.items():
            from_spec = band_level(spec_row, band)
            from_metrics = 10 * np.log10(np.mean(10 ** (sub[col] / 10.0)))
            rows.append({
                "check_item": "与表02频带字段一致",
                "group": f"{period}/{band}",
                "expected": round(from_metrics, 4),
                "actual": round(from_spec, 4),
                "delta": round(from_spec - from_metrics, 4),
                "pass": abs(from_spec - from_metrics) <= 0.01,
                "note": "无计权能量合成，容差0.01 dB",
            })
    return rows


def check_figure_files(paths):
    """核对图件文件存在；PNG 额外校验300 DPI。"""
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


def add_band_levels(df):
    """为每条观测计算三频带的无计权与A计权声级（能量合成）。"""
    arr = df[config.FREQ_COLUMNS].to_numpy(dtype=float)
    a_weight = np.array([config.A_WEIGHTING[f] for f in config.FREQUENCIES])
    result = pd.DataFrame(index=df.index)
    for band in config.BAND_ORDER:
        lo, hi = config.BANDS[band]
        idx = [i for i, f in enumerate(config.FREQUENCIES) if lo <= f <= hi]
        if not idx:
            raise ValueError(f"频带{band}没有对应频段")
        result[f"level_{band}_raw"] = 10 * np.log10(
            np.sum(10 ** (arr[:, idx] / 10.0), axis=1))
        weighted = arr[:, idx] + a_weight[idx]
        result[f"level_{band}_A"] = 10 * np.log10(
            np.sum(10 ** (weighted / 10.0), axis=1))
    return result


def compute_band_records(spectrum, metrics):
    """逐条计算三频带声级、能量占比与两种口径的主导频带。"""
    levels = add_band_levels(spectrum)
    records = pd.concat(
        [spectrum[["period", "point_id", "functional_zone"]], levels], axis=1)

    for caliber, suffix in (("A", "_A"), ("raw", "_raw")):
        energies = {
            band: 10 ** (records[f"level_{band}{suffix}"] / 10.0)
            for band in config.BAND_ORDER
        }
        total = sum(energies.values())
        for band in config.BAND_ORDER:
            records[f"share_{band}{suffix}"] = 100.0 * energies[band] / total

    a_cols = [f"level_{b}_A" for b in config.BAND_ORDER]
    raw_cols = [f"level_{b}_raw" for b in config.BAND_ORDER]
    records["dominant_A"] = records[a_cols].idxmax(axis=1).str.extract(
        r"level_(low|mid|high)_A")[0]
    records["dominant_raw"] = records[raw_cols].idxmax(axis=1).str.extract(
        r"level_(low|mid|high)_raw")[0]

    ref = metrics[["period", "point_id", "band_low_100_315_dB",
                   "band_mid_400_2000_dB", "band_high_2500_16000_dB",
                   "dominant_band"]]
    records = records.merge(ref, on=["period", "point_id"],
                            how="left", validate="one_to_one")
    reverse = {v: k for k, v in config.BAND_TABLE02.items()}
    records["dominant_table02"] = records["dominant_band"].map(reverse)
    if records["dominant_table02"].isna().any():
        unknown = records.loc[records["dominant_table02"].isna(),
                              "dominant_band"].unique()
        raise ValueError(f"表02出现未约定的主导频段取值：{unknown}")
    return records


def group_share_table(records):
    """按功能区×时段汇总，占比由组内能量平均后的频带声级重算。"""
    rows = []
    for period in config.PERIODS:
        for zone in config.ZONES:
            sub = records[(records["period"] == period)
                          & (records["functional_zone"] == zone)]
            if sub.empty:
                raise ValueError(f"{period}/{zone}没有记录")
            energies = {
                band: np.mean(10 ** (sub[f"level_{band}_A"] / 10.0))
                for band in config.BAND_ORDER
            }
            total = sum(energies.values())
            row = {
                "period": period,
                "functional_zone": zone,
                "n": len(sub),
                "dominant_low_n": int((sub["dominant_A"] == "low").sum()),
                "dominant_mid_n": int((sub["dominant_A"] == "mid").sum()),
                "dominant_high_n": int((sub["dominant_A"] == "high").sum()),
            }
            for band in config.BAND_ORDER:
                row[f"share_{band}_A"] = round(100.0 * energies[band] / total, 1)
            rows.append(row)
    return pd.DataFrame(rows)


def dominant_crosstab(records):
    """统计各功能区×时段的主导频带条数与占比（两种口径）。"""
    rows = []
    for period in config.PERIODS:
        for zone in config.ZONES:
            sub = records[(records["period"] == period)
                          & (records["functional_zone"] == zone)]
            row = {"period": period, "functional_zone": zone, "n": len(sub)}
            for caliber in ("A", "raw"):
                for band in config.BAND_ORDER:
                    count = int((sub[f"dominant_{caliber}"] == band).sum())
                    row[f"count_{band}_{caliber}"] = count
                    row[f"pct_{band}_{caliber}"] = round(100.0 * count / len(sub), 1)
            rows.append(row)
    return pd.DataFrame(rows)


def run_t2(spectrum, metrics):
    """执行T2：保存逐条表、分组表、交叉表与两张图，并完成自检。"""
    records = compute_band_records(spectrum, metrics)

    output_cols = ["period", "point_id", "functional_zone"]
    output_cols += [f"level_{b}_{c}" for b in config.BAND_ORDER
                    for c in ("A", "raw")]
    output_cols += [f"share_{b}_{c}" for b in config.BAND_ORDER
                    for c in ("A", "raw")]
    output_cols += ["dominant_A", "dominant_raw", "dominant_band",
                    "dominant_table02"]
    detail = records[output_cols].copy()
    detail[output_cols[3:]] = detail[output_cols[3:]].round(2)
    detail_path = config.TABLES_DIR / "band_energy_share.csv"
    detail.to_csv(detail_path, index=False, encoding="utf-8-sig")

    group_share = group_share_table(records)
    group_path = config.TABLES_DIR / "band_share_by_group.csv"
    group_share.to_csv(group_path, index=False, encoding="utf-8-sig")

    crosstab = dominant_crosstab(records)
    crosstab_path = config.TABLES_DIR / "dominant_band_crosstab.csv"
    crosstab.to_csv(crosstab_path, index=False, encoding="utf-8-sig")

    plotting.plot_band_stack(group_share, "band_energy_stack")
    plotting.plot_dominant_compare(records, "dominant_caliber_compare")

    qc_rows = []
    qc_rows.append({
        "check_item": "T2记录数", "group": "全表", "expected": 96,
        "actual": len(records), "delta": "",
        "pass": len(records) == 96, "note": "",
    })
    share_sum_a = records[[f"share_{b}_A" for b in config.BAND_ORDER]].sum(axis=1)
    share_sum_raw = records[[f"share_{b}_raw" for b in config.BAND_ORDER]].sum(axis=1)
    qc_rows.append({
        "check_item": "A计权占比合计100%", "group": "逐条",
        "expected": "100±0.01", "actual": f"{share_sum_a.min():.4f}–{share_sum_a.max():.4f}",
        "delta": round(float((share_sum_a - 100).abs().max()), 6),
        "pass": bool(np.allclose(share_sum_a, 100, atol=0.01)),
        "note": "能量占比",
    })
    qc_rows.append({
        "check_item": "无计权占比合计100%", "group": "逐条",
        "expected": "100±0.01", "actual": f"{share_sum_raw.min():.4f}–{share_sum_raw.max():.4f}",
        "delta": round(float((share_sum_raw - 100).abs().max()), 6),
        "pass": bool(np.allclose(share_sum_raw, 100, atol=0.01)),
        "note": "能量占比",
    })

    mapping = {
        "low": "band_low_100_315_dB",
        "mid": "band_mid_400_2000_dB",
        "high": "band_high_2500_16000_dB",
    }
    for band, col in mapping.items():
        diff = (records[f"level_{band}_raw"] - records[col]).abs().max()
        qc_rows.append({
            "check_item": "无计权频带与表02一致", "group": band,
            "expected": "≤0.01 dB", "actual": round(float(diff), 4),
            "delta": round(float(diff), 4), "pass": bool(diff <= 0.01),
            "note": "逐条最大偏差",
        })

    dominant_mismatch = int((records["dominant_raw"]
                             != records["dominant_table02"]).sum())
    qc_rows.append({
        "check_item": "无计权主导频段与表02一致", "group": "逐条",
        "expected": 0, "actual": dominant_mismatch, "delta": "",
        "pass": dominant_mismatch == 0, "note": "口径均为无计权",
    })

    count_total = int(crosstab[[f"count_{b}_A" for b in config.BAND_ORDER]]
                      .to_numpy().sum())
    qc_rows.append({
        "check_item": "交叉表条数合计", "group": "A计权", "expected": 96,
        "actual": count_total, "delta": "", "pass": count_total == 96,
        "note": "12组之和",
    })
    counts_by_period = crosstab.groupby("period")["n"].sum().to_dict()
    group_n_ok = counts_by_period == config.EXPECTED_N
    qc_rows.append({
        "check_item": "交叉表分组样本量", "group": "各时段",
        "expected": "各32",
        "actual": "通过" if group_n_ok else f"异常：{counts_by_period}",
        "delta": "", "pass": group_n_ok, "note": "",
    })

    figure_paths = [
        config.FIGURES_DIR / "band_energy_stack.png",
        config.FIGURES_DIR / "band_energy_stack.pdf",
        config.FIGURES_DIR / "dominant_caliber_compare.png",
        config.FIGURES_DIR / "dominant_caliber_compare.pdf",
    ]
    qc_rows.extend(check_figure_files(figure_paths))

    qc = pd.DataFrame(qc_rows)
    qc_path = config.TABLES_DIR / "qc_t2.csv"
    qc.to_csv(qc_path, index=False, encoding="utf-8-sig")

    failed = qc[~qc["pass"]]
    print(f"\nT2逐条表：{detail_path}")
    print(f"T2分组表：{group_path}")
    print(f"T2交叉表：{crosstab_path}")
    print(f"T2自检记录：{qc_path}（{len(qc)}项，未通过{len(failed)}项）")
    if not failed.empty:
        print(failed.to_string(index=False))
        raise SystemExit("T2自检未通过")

    print("\n主导频段条数（A计权 / 无计权）：")
    for period in config.PERIODS:
        sub = records[records["period"] == period]
        a_counts = {b: int((sub["dominant_A"] == b).sum())
                    for b in config.BAND_ORDER}
        raw_counts = {b: int((sub["dominant_raw"] == b).sum())
                      for b in config.BAND_ORDER}
        print(f"{period}: A={a_counts}，无计权={raw_counts}")

    print("\n分组能量占比（A计权，%）：")
    print(group_share.to_string(index=False))


def main():
    _, metrics, spectrum = data_loader.load_all()
    plotting.setup_style()

    period_table = group_spectrum(spectrum, "period", config.PERIODS)
    period_table.insert(0, "group_type", "period")

    zone_frames = {}
    zone_tables = []
    for period in config.PERIODS:
        sub = spectrum[spectrum["period"] == period]
        frame = group_spectrum(sub, "functional_zone", config.ZONES)
        frame.insert(0, "group_type", f"zone_{period}")
        zone_frames[period] = frame
        zone_tables.append(frame)
    noon_table = zone_frames["noon"]
    noon = spectrum[spectrum["period"] == "noon"]

    combined = pd.concat([period_table] + zone_tables, ignore_index=True)
    combined_round = combined.copy()
    combined_round[config.FREQ_COLUMNS] = combined_round[config.FREQ_COLUMNS].round(2)
    table_path = config.TABLES_DIR / "spectrum_avg.csv"
    combined_round.to_csv(table_path, index=False, encoding="utf-8-sig")

    period_labels = [
        f"{config.PERIOD_LABELS[p]}（n={int(period_table.loc[i, 'n'])}）"
        for i, p in enumerate(config.PERIODS)
    ]
    plotting.plot_spectrum(
        period_table,
        series_col="group",
        order=config.PERIODS,
        labels=period_labels,
        colors=[config.COLOR_PERIOD[p] for p in config.PERIODS],
        title="早/中/晚校园平均1/3倍频程频谱（能量域平均）",
        out_stem="spectrum_avg_by_period",
    )

    footnotes = {
        "morning": "注：含插补候选4条；各组合并为能量域平均。",
        "noon": "注：午间32点全覆盖；各组合并为能量域平均。",
        "night": "注：含插补候选10条；各组合并为能量域平均。",
    }
    for period in config.PERIODS:
        frame = zone_frames[period]
        labels = [
            f"{zone}（n={int(frame.loc[i, 'n'])}）"
            for i, zone in enumerate(config.ZONES)
        ]
        plotting.plot_spectrum(
            frame,
            series_col="group",
            order=config.ZONES,
            labels=labels,
            colors=[config.COLOR_ZONE[z] for z in config.ZONES],
            title=f"{config.PERIOD_LABELS[period]}四类功能区平均1/3倍频程频谱（能量域平均）",
            out_stem=f"spectrum_by_zone_{period}",
            footnote=footnotes[period],
        )

    footnote = "注：早间含插补候选4条、晚间10条；各组合并为能量域平均。"
    plotting.plot_zone_panels(
        zone_frames,
        out_stem="spectrum_by_zone_period",
        footnote=footnote,
    )

    # ---------- 自检 ----------
    qc_rows = []
    qc_rows.append({
        "check_item": "频谱表行数", "group": "全表",
        "expected": 96, "actual": len(spectrum), "delta": "",
        "pass": len(spectrum) == 96, "note": "32点×3时段",
    })
    for period in config.PERIODS:
        n = int((spectrum["period"] == period).sum())
        qc_rows.append({
            "check_item": "分时段点数", "group": period,
            "expected": config.EXPECTED_N[period], "actual": n, "delta": "",
            "pass": n == config.EXPECTED_N[period], "note": "",
        })
    qc_rows.append({
        "check_item": "午间功能区点数合计", "group": "午间",
        "expected": 32, "actual": int(len(noon)), "delta": "",
        "pass": len(noon) == 32, "note": "四类功能区全覆盖",
    })

    range_problems = check_intra_group_range(spectrum, "period", config.PERIODS)
    qc_rows.append({
        "check_item": "平均谱不越界（时段）", "group": "早/中/晚",
        "expected": "全部频段落在组内极值区间",
        "actual": "通过" if not range_problems else f"越界分组：{range_problems}",
        "delta": "", "pass": not range_problems,
        "note": "能量平均的数学性质",
    })

    noon_range = check_intra_group_range(noon, "functional_zone", config.ZONES)
    qc_rows.append({
        "check_item": "平均谱不越界（功能区）", "group": "午间四类",
        "expected": "全部频段落在组内极值区间",
        "actual": "通过" if not noon_range else f"越界分组：{noon_range}",
        "delta": "", "pass": not noon_range, "note": "",
    })

    qc_rows.extend(crosscheck_bands(period_table, metrics))

    expected_zone_n = zone_frames["noon"].set_index("group")["n"].to_dict()
    for period in config.PERIODS:
        for zone in config.ZONES:
            n = int(zone_frames[period].set_index("group").loc[zone, "n"])
            qc_rows.append({
                "check_item": "功能区×时段点数", "group": f"{period}/{zone}",
                "expected": int(expected_zone_n[zone]), "actual": n,
                "delta": "", "pass": n == int(expected_zone_n[zone]),
                "note": "各时段功能区分组应一致",
            })

    figure_paths = [
        config.FIGURES_DIR / "spectrum_avg_by_period.png",
        config.FIGURES_DIR / "spectrum_avg_by_period.pdf",
    ]
    for period in config.PERIODS:
        figure_paths.append(config.FIGURES_DIR / f"spectrum_by_zone_{period}.png")
        figure_paths.append(config.FIGURES_DIR / f"spectrum_by_zone_{period}.pdf")
    figure_paths.extend([
        config.FIGURES_DIR / "spectrum_by_zone_period.png",
        config.FIGURES_DIR / "spectrum_by_zone_period.pdf",
    ])
    qc_rows.extend(check_figure_files(figure_paths))

    qc = pd.DataFrame(qc_rows)
    qc_path = config.TABLES_DIR / "qc_t1.csv"
    qc.to_csv(qc_path, index=False, encoding="utf-8-sig")

    failed = qc[~qc["pass"]]
    print(f"频谱平均表：{table_path}")
    print(f"自检记录：{qc_path}（{len(qc)}项，未通过{len(failed)}项）")
    if not failed.empty:
        print(failed.to_string(index=False))
        raise SystemExit("T1自检未通过，请检查上方记录")

    print("\n分时段平均频谱（dB，未计权）主要频段：")
    show_cols = ["group", "n", "leq_100", "leq_250", "leq_630", "leq_1000",
                 "leq_2000", "leq_6300", "leq_16000"]
    print(combined_round[show_cols].to_string(index=False))

    print("\n午间功能区三频带（dB）：")
    zone_bands = []
    for _, row in noon_table.iterrows():
        zone_bands.append({
            "功能区": row["group"],
            "n": int(row["n"]),
            "低频": round(band_level(row, "low"), 2),
            "中频": round(band_level(row, "mid"), 2),
            "高频": round(band_level(row, "high"), 2),
        })
    print(pd.DataFrame(zone_bands).to_string(index=False))

    run_t2(spectrum, metrics)


if __name__ == "__main__":
    main()
