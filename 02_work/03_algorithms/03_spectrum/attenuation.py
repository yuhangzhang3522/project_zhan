"""T3：10/30/60 m梯度距离衰减拟合与ISO 9613-2:2024几何发散对照。

模型：L(d) = L0 - 10n·lg(d/d0)，d0 = 10 m。
总声级取表02的 leq_energy（A计权总声级），分频取表03的23个未计权频段值。

插补记录处理：按用户决定只出全量版（3组×3时段共9条总声级曲线），
并在每条曲线中记录插补点数。全插补曲线只能作为“插补支撑”的参考，
不得写成实测衰减结论。
"""

import numpy as np
import pandas as pd

import config
import data_loader
import plotting


def fit_power_law(distances, levels, d0=config.FIT_D0_M):
    """对 L = L0 - 10n·lg(d/d0) 做最小二乘拟合。

    令 x = -10·lg(d/d0)，模型化为 L = L0 + n·x，
    以普通最小二乘求截距L0与斜率n，并返回R²、RMSE与残差。
    """
    d = np.asarray(distances, dtype=float)
    y = np.asarray(levels, dtype=float)
    if d.size != y.size:
        raise ValueError("距离与声级样本数不一致")
    if d.size < 3:
        raise ValueError(f"拟合至少需要3个点，当前{d.size}个")
    if np.isnan(d).any() or np.isnan(y).any():
        raise ValueError("拟合样本含缺失值")
    if np.unique(d).size < 2:
        raise ValueError("拟合样本距离无变化")

    x = -10.0 * np.log10(d / d0)
    slope, intercept = np.polyfit(x, y, 1)
    predicted = intercept + slope * x
    residuals = y - predicted

    ss_res = float(np.sum(residuals ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    if ss_tot <= 0:
        raise ValueError("拟合样本声级无变化，R²无定义")

    return {
        "L0": float(intercept),
        "n": float(slope),
        "R2": 1.0 - ss_res / ss_tot,
        "rmse": float(np.sqrt(ss_res / d.size)),
        "residuals": residuals,
        "predicted": predicted,
        "x": x,
        "y": y,
    }


def _interp_flags(periods, point_ids):
    """逐行标记是否属于对应时段的插补候选清单。"""
    return np.array([
        int(pid) in set(config.INTERPOLATED_CANDIDATES.get(period, []))
        for period, pid in zip(periods, point_ids)
    ])


def _validate_gradient_group(sub, context):
    """核对梯度组恰有10/30/60 m三个点，且距离不重复。"""
    if len(sub) != 3:
        raise ValueError(f"{context}应有3个梯度点，实际{len(sub)}个")
    distances = sorted(np.round(sub["dist_to_source_m"].astype(float), 1))
    if distances != config.GRADIENT_DISTANCES:
        raise ValueError(f"{context}距离应为10/30/60 m，实际{distances}")


def build_gradient_long(points, metrics):
    """构建梯度点的长表观测（时段×声源组×距离），并标记插补候选。"""
    gradient = points[points["point_type"] == "gradient"]
    if gradient.empty:
        raise ValueError("点位表中没有梯度点")
    missing = set(config.GRADIENT_GROUPS) - set(gradient["source_group"])
    if missing:
        raise ValueError(f"点位表缺少声源组：{sorted(missing)}")

    obs = metrics.merge(
        gradient[["point_id", "source_group", "dist_to_source_m"]],
        on="point_id", how="inner", validate="many_to_one")
    if obs.empty:
        raise ValueError("声级指标表与梯度点无法匹配")

    for period in config.PERIODS:
        for group in config.GRADIENT_GROUPS:
            sub = obs[(obs["period"] == period) & (obs["source_group"] == group)]
            _validate_gradient_group(sub, f"{period}/{group}")

    obs = obs.sort_values(["period", "source_group", "dist_to_source_m"])
    obs["is_interp"] = _interp_flags(obs["period"], obs["point_id"])
    return obs.reset_index(drop=True)


def build_band_long(spectrum):
    """构建梯度点的23频段长表（频谱表已合并点位属性）。"""
    obs = spectrum[spectrum["point_type"] == "gradient"].copy()
    if obs.empty:
        raise ValueError("频谱表合并结果中没有梯度点")
    for period in config.PERIODS:
        for group in config.GRADIENT_GROUPS:
            sub = obs[(obs["period"] == period) & (obs["source_group"] == group)]
            _validate_gradient_group(sub, f"{period}/{group}")
    obs["is_interp"] = _interp_flags(obs["period"], obs["point_id"])
    return obs.sort_values(
        ["period", "source_group", "dist_to_source_m"]).reset_index(drop=True)


def fit_total(obs):
    """拟合3组×3时段的总声级衰减曲线，表内附实测三点与插补计数。"""
    rows = []
    for period in config.PERIODS:
        for group in config.GRADIENT_GROUPS:
            sub = obs[(obs["period"] == period)
                      & (obs["source_group"] == group)].sort_values(
                "dist_to_source_m")
            _validate_gradient_group(sub, f"{period}/{group}")
            levels = sub["leq_energy"].to_numpy(dtype=float)
            fit = fit_power_law(sub["dist_to_source_m"], levels)
            rows.append({
                "source_group": group,
                "period": period,
                "L0": round(fit["L0"], 3),
                "n": round(fit["n"], 3),
                "R2": round(fit["R2"], 4),
                "n_points": len(sub),
                "rmse": round(fit["rmse"], 3),
                "n_interp_points": int(sub["is_interp"].sum()),
                "L10_obs": round(levels[0], 2),
                "L30_obs": round(levels[1], 2),
                "L60_obs": round(levels[2], 2),
                "rebound_60m": bool(levels[2] > levels[1]),
            })
    return pd.DataFrame(rows)


def fit_bands(band_obs):
    """对23个频段分别拟合，返回207行（9条曲线×23频段）结果。"""
    rows = []
    for period in config.PERIODS:
        for group in config.GRADIENT_GROUPS:
            sub = band_obs[(band_obs["period"] == period)
                           & (band_obs["source_group"] == group)].sort_values(
                "dist_to_source_m")
            _validate_gradient_group(sub, f"{period}/{group}")
            for freq in config.FREQUENCIES:
                levels = sub[f"leq_{freq}"].to_numpy(dtype=float)
                fit = fit_power_law(sub["dist_to_source_m"], levels)
                rows.append({
                    "source_group": group,
                    "period": period,
                    "band_hz": freq,
                    "L0": round(fit["L0"], 3),
                    "n": round(fit["n"], 3),
                    "R2": round(fit["R2"], 4),
                    "n_points": len(sub),
                    "rmse": round(fit["rmse"], 3),
                    "n_interp_points": int(sub["is_interp"].sum()),
                })
    return pd.DataFrame(rows)


def _figure_rows(paths):
    """核对图件存在与300 DPI，返回自检记录行。"""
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


def build_qc(obs, total_fit, band_fit):
    """按AGENTS第九节逐项自检：样本数、残差、质心、R²、手算与理论端点。"""
    qc_rows = []

    qc_rows.append({
        "check_item": "总声级拟合曲线数", "group": "3组×3时段",
        "expected": 9, "actual": len(total_fit), "delta": "",
        "pass": len(total_fit) == 9, "note": "全量版",
    })
    qc_rows.append({
        "check_item": "分频拟合行数", "group": "9条曲线×23频段",
        "expected": 9 * len(config.FREQUENCIES), "actual": len(band_fit),
        "delta": "", "pass": len(band_fit) == 9 * len(config.FREQUENCIES),
        "note": "",
    })
    for period in config.PERIODS:
        n = int((obs["period"] == period).sum())
        qc_rows.append({
            "check_item": "分时段梯度记录数", "group": period,
            "expected": 9, "actual": n, "delta": "", "pass": n == 9,
            "note": "3组×3距离",
        })

    distance_ok = True
    residual_max = 0.0
    centroid_max = 0.0
    for _, row in total_fit.iterrows():
        sub = obs[(obs["period"] == row["period"])
                  & (obs["source_group"] == row["source_group"])].sort_values(
            "dist_to_source_m")
        distances = np.round(sub["dist_to_source_m"].to_numpy(dtype=float), 1)
        distance_ok &= sorted(distances) == config.GRADIENT_DISTANCES
        fit = fit_power_law(distances, sub["leq_energy"].to_numpy(dtype=float))
        residual_max = max(residual_max, abs(float(np.sum(fit["residuals"]))))
        geo_distance = 10 ** np.mean(np.log10(distances))
        at_centroid = fit["L0"] - 10 * fit["n"] * np.log10(
            geo_distance / config.FIT_D0_M)
        centroid_max = max(centroid_max, abs(at_centroid - float(np.mean(fit["y"]))))

    qc_rows.append({
        "check_item": "梯度距离为10/30/60 m", "group": "全部曲线",
        "expected": "通过", "actual": "通过" if distance_ok else "异常",
        "delta": "", "pass": bool(distance_ok), "note": "",
    })
    qc_rows.append({
        "check_item": "最小二乘残差和≈0", "group": "9条总声级曲线",
        "expected": "≤1e-6", "actual": f"{residual_max:.2e}",
        "delta": round(residual_max, 10), "pass": bool(residual_max <= 1e-6),
        "note": "截距与斜率的最优性",
    })
    qc_rows.append({
        "check_item": "拟合线过质心", "group": "9条总声级曲线",
        "expected": "≤1e-6 dB", "actual": f"{centroid_max:.2e}",
        "delta": round(centroid_max, 10), "pass": bool(centroid_max <= 1e-6),
        "note": "几何平均距离处的预测等于声级均值",
    })

    r2_all = pd.concat([total_fit["R2"], band_fit["R2"]])
    qc_rows.append({
        "check_item": "R²范围", "group": "全部拟合",
        "expected": "0–1", "actual": f"{r2_all.min():.4f}–{r2_all.max():.4f}",
        "delta": "", "pass": bool((r2_all >= 0).all() and (r2_all <= 1).all()),
        "note": "3点2参数，自由度1",
    })

    # 手算核对：早间篮球场，端点斜率与最小二乘斜率对比
    manual = total_fit[(total_fit["source_group"] == "篮球场")
                       & (total_fit["period"] == "morning")].iloc[0]
    n_end = (manual["L10_obs"] - manual["L60_obs"]) / (
        10 * np.log10(60.0 / 10.0))
    diff = abs(n_end - manual["n"])
    qc_rows.append({
        "check_item": "手算端点斜率核对", "group": "早间/篮球场",
        "expected": f"与拟合n相差≤0.5", "actual": f"端点n={n_end:.3f}，拟合n={manual['n']:.3f}",
        "delta": round(diff, 3), "pass": bool(diff <= 0.5),
        "note": "差异来自中间30 m点，端点法不作结论",
    })

    theory_drop = 20 * np.log10(60.0 / 10.0)
    qc_rows.append({
        "check_item": "理论虚线端点衰减", "group": "10→60 m",
        "expected": round(20 * np.log10(6), 3), "actual": round(theory_drop, 3),
        "delta": round(theory_drop - 20 * np.log10(6), 10),
        "pass": bool(abs(theory_drop - 15.5630) < 1e-3),
        "note": "n=2自由场，20·lg(60/10)",
    })

    rebound = int(total_fit["rebound_60m"].sum())
    qc_rows.append({
        "check_item": "60 m较30 m回升曲线数", "group": "9条总声级曲线",
        "expected": "记录实际情况", "actual": f"{rebound}/9", "delta": "",
        "pass": True,
        "note": "仅记录现象，不作贡献比例归因",
    })

    n_nonpositive = total_fit[total_fit["n"] <= 0]
    qc_rows.append({
        "check_item": "总声级n≤0曲线（记录）", "group": "全部曲线",
        "expected": "记录实际情况",
        "actual": f"{len(n_nonpositive)}条"
                  + (f"：{list(n_nonpositive['period'] + '/' + n_nonpositive['source_group'])}"
                     if len(n_nonpositive) else ""),
        "delta": "", "pass": True,
        "note": "不符合常规衰减形态，需在结论中单独说明",
    })

    fully_interp = total_fit[total_fit["n_interp_points"] == total_fit["n_points"]]
    qc_rows.append({
        "check_item": "全部由插补点支撑的曲线", "group": "9条总声级曲线",
        "expected": "记录实际情况",
        "actual": f"{len(fully_interp)}条"
                  + (f"：{list(fully_interp['period'] + '/' + fully_interp['source_group'])}"
                     if len(fully_interp) else ""),
        "delta": "", "pass": True,
        "note": "其衰减趋势只能作为插补支撑的参考",
    })

    figure_paths = [
        config.FIGURES_DIR / "attenuation_total.png",
        config.FIGURES_DIR / "attenuation_total.pdf",
        config.FIGURES_DIR / "attenuation_by_band.png",
        config.FIGURES_DIR / "attenuation_by_band.pdf",
    ]
    split_stems = (
        [f"attenuation_total_{config.GROUP_KEYS[g]}" for g in config.GRADIENT_GROUPS]
        + [f"attenuation_by_band_{p}" for p in config.PERIODS]
    )
    for stem in split_stems:
        figure_paths.append(config.FIGURES_DIR / f"{stem}.png")
        figure_paths.append(config.FIGURES_DIR / f"{stem}.pdf")
    qc_rows.extend(_figure_rows(figure_paths))
    return pd.DataFrame(qc_rows)


def main():
    points, metrics, spectrum = data_loader.load_all()
    plotting.setup_style()

    obs = build_gradient_long(points, metrics)
    band_obs = build_band_long(spectrum)

    total_fit = fit_total(obs)
    band_fit = fit_bands(band_obs)
    key_fit = band_fit[band_fit["band_hz"].isin(config.KEY_BANDS_HZ)].copy()

    total_fit.round({"L0": 3, "n": 3, "R2": 4, "rmse": 3}).to_csv(
        config.TABLES_DIR / "attenuation_fit_total.csv",
        index=False, encoding="utf-8-sig")
    band_fit.to_csv(config.TABLES_DIR / "attenuation_fit_bands.csv",
                    index=False, encoding="utf-8-sig")
    key_fit.to_csv(config.TABLES_DIR / "attenuation_fit_bands_key.csv",
                   index=False, encoding="utf-8-sig")

    plotting.plot_attenuation_total(obs, total_fit, "attenuation_total")
    plotting.plot_attenuation_total_split(obs, total_fit)
    plotting.plot_attenuation_by_band(band_fit, "attenuation_by_band")
    plotting.plot_attenuation_by_band_split(band_fit)

    qc = build_qc(obs, total_fit, band_fit)
    qc_path = config.TABLES_DIR / "qc_t3.csv"
    qc.to_csv(qc_path, index=False, encoding="utf-8-sig")

    print("\nT3总声级拟合：")
    print(total_fit.to_string(index=False))
    print(f"\nT3自检记录：{qc_path}（{len(qc)}项，未通过{len(qc[~qc['pass']])}项）")

    failed = qc[~qc["pass"]]
    if not failed.empty:
        print(failed.to_string(index=False))
        raise SystemExit("T3自检未通过")

    abnormal = total_fit[total_fit["n"] <= 0]
    if not abnormal.empty:
        print("\n注意：以下曲线n≤0，不符合常规衰减形态，结论中需单独说明：")
        print(abnormal[["source_group", "period", "L10_obs", "L30_obs",
                        "L60_obs", "n", "R2"]].to_string(index=False))

    rebound = total_fit[total_fit["rebound_60m"]]
    print(f"\n60 m较30 m回升的曲线：{len(rebound)}/9")
    if not rebound.empty:
        print(rebound[["source_group", "period", "L30_obs", "L60_obs"]]
              .to_string(index=False))

    print("\n关键频段衰减指数n：")
    pivot = key_fit.pivot_table(index=["source_group", "period"],
                                columns="band_hz", values="n")
    print(pivot.round(2).to_string())


if __name__ == "__main__":
    main()
