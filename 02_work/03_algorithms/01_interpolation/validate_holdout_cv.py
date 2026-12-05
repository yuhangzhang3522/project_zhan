#!/usr/bin/env python3
"""
模块 1 补充精度验证脚本：
基于 32 点早/中/晚规范化声级数据，补充多比例训练/验证划分精度评价：
  1. LOOCV（留一法，31/32 ≈ 97% 训练）
  2. 80% 训练 / 20% 测试（5 折交叉验证 + 100 次随机留出 Monte Carlo）
  3. 50% 训练 / 50% 测试（100 次随机留出抽稀稳定性测试）
并统计工程直观指标：±3 dB(A) 与 ±5 dB(A) 预测误差命中率（%）。

输出：
  - outputs/tables/cv_holdout_summary.csv
  - outputs/figures/fig5_validation_robustness.png（300 DPI，月白×竹青×墨绿配色）
"""

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


PROJECT_ROOT = Path(__file__).resolve().parents[3]
INPUT_DIR = PROJECT_ROOT / "02_work" / "02_Input data"
TABLES_DIR = PROJECT_ROOT / "outputs" / "tables"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"

# 东方留白主题配色（与 fig3 / fig4 保持一致）
THEME_BG = "#F3F0E8"
THEME_INK = "#1E2E28"
THEME_DARK = "#2F4A41"
THEME_BAMBOO = "#6E8C6B"
THEME_CLAY = "#C47D52"
THEME_MIST = "#A8BCA1"
THEME_GRID = "#D6D2C7"

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def idw_predict(x_tr: np.ndarray, y_tr: np.ndarray, z_tr: np.ndarray,
                x_te: np.ndarray, y_te: np.ndarray, power: float = 1.5) -> np.ndarray:
    dx = x_te[:, None] - x_tr[None, :]
    dy = y_te[:, None] - y_tr[None, :]
    dist = np.hypot(dx, dy)
    preds = np.empty(len(x_te), dtype=float)
    for i in range(len(x_te)):
        zero_idx = np.where(dist[i] < 1e-9)[0]
        if len(zero_idx) > 0:
            preds[i] = float(z_tr[zero_idx[0]])
        else:
            w = 1.0 / (dist[i] ** power)
            preds[i] = float(np.dot(w, z_tr) / w.sum())
    return preds


def sph_cov(h: np.ndarray, c0: float, c1: float, rng: float) -> np.ndarray:
    sill = c0 + c1
    cov = np.zeros_like(h, dtype=float)
    zero_m = h <= 1e-12
    inside_m = (~zero_m) & (h < rng)
    cov[zero_m] = sill
    r = h[inside_m] / rng
    gamma = c0 + c1 * (1.5 * r - 0.5 * r**3)
    cov[inside_m] = np.maximum(0.0, sill - gamma)
    return cov


def ok_predict(x_tr: np.ndarray, y_tr: np.ndarray, z_tr: np.ndarray,
               x_te: np.ndarray, y_te: np.ndarray,
               c0: float, c1: float, rng: float) -> np.ndarray:
    m = len(x_tr)
    d_tr = np.hypot(x_tr[:, None] - x_tr[None, :], y_tr[:, None] - y_tr[None, :])
    A = np.zeros((m + 1, m + 1), dtype=float)
    A[:m, :m] = sph_cov(d_tr, c0, c1, rng)
    A[:m, :m] += np.eye(m) * 1e-8
    A[:m, m] = 1.0
    A[m, :m] = 1.0

    d_te = np.hypot(x_tr[:, None] - x_te[None, :], y_tr[:, None] - y_te[None, :])
    B = np.zeros((m + 1, len(x_te)), dtype=float)
    B[:m, :] = sph_cov(d_te, c0, c1, rng)
    B[m, :] = 1.0

    sol = np.linalg.solve(A, B)
    return sol[:m, :].T @ z_tr


def compute_metrics(obs: np.ndarray, pred: np.ndarray) -> dict[str, float]:
    err = pred - obs
    abs_err = np.abs(err)
    return {
        "RMSE": float(np.sqrt(np.mean(err**2))),
        "MAE": float(np.mean(abs_err)),
        "Hit_3dB_pct": float(np.mean(abs_err <= 3.0) * 100.0),
        "Hit_5dB_pct": float(np.mean(abs_err <= 5.0) * 100.0),
    }


def eval_scheme(x: np.ndarray, y: np.ndarray, z: np.ndarray,
                pred_fn, scheme: str, seed: int = 42, n_repeats: int = 100) -> dict[str, float]:
    n = len(z)
    if scheme == "LOOCV":
        preds = np.empty(n, dtype=float)
        for i in range(n):
            mask = np.ones(n, dtype=bool)
            mask[i] = False
            preds[i] = pred_fn(x[mask], y[mask], z[mask], x[i:i+1], y[i:i+1])[0]
        m = compute_metrics(z, preds)
        return {
            "RMSE": m["RMSE"], "RMSE_std": 0.0,
            "MAE": m["MAE"], "MAE_std": 0.0,
            "Hit_3dB_pct": m["Hit_3dB_pct"], "Hit_3dB_std": 0.0,
            "Hit_5dB_pct": m["Hit_5dB_pct"], "Hit_5dB_std": 0.0,
        }

    rng = np.random.default_rng(seed)
    if scheme == "80/20 (5-Fold CV)":
        idx = rng.permutation(n)
        folds = np.array_split(idx, 5)
        preds = np.empty(n, dtype=float)
        fold_rmses, fold_maes, fold_h3, fold_h5 = [], [], [], []
        for f in folds:
            mask = np.ones(n, dtype=bool)
            mask[f] = False
            p_f = pred_fn(x[mask], y[mask], z[mask], x[f], y[f])
            preds[f] = p_f
            mf = compute_metrics(z[f], p_f)
            fold_rmses.append(mf["RMSE"])
            fold_maes.append(mf["MAE"])
            fold_h3.append(mf["Hit_3dB_pct"])
            fold_h5.append(mf["Hit_5dB_pct"])
        m_all = compute_metrics(z, preds)
        return {
            "RMSE": m_all["RMSE"], "RMSE_std": float(np.std(fold_rmses, ddof=1)),
            "MAE": m_all["MAE"], "MAE_std": float(np.std(fold_maes, ddof=1)),
            "Hit_3dB_pct": m_all["Hit_3dB_pct"], "Hit_3dB_std": float(np.std(fold_h3, ddof=1)),
            "Hit_5dB_pct": m_all["Hit_5dB_pct"], "Hit_5dB_std": float(np.std(fold_h5, ddof=1)),
        }

    train_ratio = 0.8 if scheme.startswith("80/20") else 0.5
    n_train = int(round(n * train_ratio))
    rmses, maes, h3s, h5s = [], [], [], []
    for _ in range(n_repeats):
        perm = rng.permutation(n)
        tr, te = perm[:n_train], perm[n_train:]
        p_te = pred_fn(x[tr], y[tr], z[tr], x[te], y[te])
        mr = compute_metrics(z[te], p_te)
        rmses.append(mr["RMSE"])
        maes.append(mr["MAE"])
        h3s.append(mr["Hit_3dB_pct"])
        h5s.append(mr["Hit_5dB_pct"])
    return {
        "RMSE": float(np.mean(rmses)), "RMSE_std": float(np.std(rmses, ddof=1)),
        "MAE": float(np.mean(maes)), "MAE_std": float(np.std(maes, ddof=1)),
        "Hit_3dB_pct": float(np.mean(h3s)), "Hit_3dB_std": float(np.std(h3s, ddof=1)),
        "Hit_5dB_pct": float(np.mean(h5s)), "Hit_5dB_std": float(np.std(h5s, ddof=1)),
    }


def style_axes(ax) -> None:
    ax.set_facecolor(THEME_BG)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(THEME_DARK)
    ax.spines["bottom"].set_color(THEME_DARK)
    ax.tick_params(colors=THEME_DARK)
    ax.grid(axis="y", color=THEME_GRID, linestyle="--", alpha=0.75, zorder=0)


def plot_fig5(summary_df: pd.DataFrame) -> None:
    best_model_map = {
        "morning": "OK 球状",
        "noon": "IDW (p=1.5)",
        "night": "OK 球状",
    }
    periods = ["morning", "noon", "night"]
    period_cn = {
        "morning": "早间 (OK 球状)",
        "noon": "午间 (IDW p=1.5)",
        "night": "晚间 (OK 球状)",
    }
    colors = {"morning": THEME_BAMBOO, "noon": THEME_CLAY, "night": THEME_DARK}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.6, 6.2), facecolor=THEME_BG)
    fig.subplots_adjust(left=0.065, right=0.975, top=0.84, bottom=0.145, wspace=0.22)

    # 左图：不同训练/验证划分比例下 RMSE 稳定性对比
    schemes = ["LOOCV", "80/20 (5-Fold CV)", "80/20 (100x Hold-out)", "50/50 (100x Hold-out)"]
    scheme_labels = ["LOOCV\n(31训练/1验证)", "80/20\n(5折交叉验证)", "80/20\n(100次随机留出)", "50/50\n(100次抽稀测试)"]
    x = np.arange(len(schemes))
    w = 0.25
    style_axes(ax1)

    for idx, period in enumerate(periods):
        bm = best_model_map[period]
        sub = summary_df[(summary_df["period"] == period) & (summary_df["model"] == bm)]
        vals = [sub[sub["scheme"] == s]["RMSE"].values[0] for s in schemes]
        stds = [sub[sub["scheme"] == s]["RMSE_std"].values[0] for s in schemes]
        bars = ax1.bar(
            x + (idx - 1) * w, vals, width=w,
            color=colors[period], alpha=0.92, edgecolor=THEME_BG, lw=0.7,
            yerr=stds, capsize=3, error_kw={"ecolor": THEME_INK, "lw": 1.0, "alpha": 0.7},
            label=period_cn[period], zorder=3,
        )
        for b, v, sd in zip(bars, vals, stds):
            offset = sd + 0.12 if sd > 0 else 0.12
            ax1.text(b.get_x() + b.get_width() / 2, v + offset, f"{v:.2f}",
                     ha="center", va="bottom", fontsize=7.6, color=THEME_INK, fontweight="bold")

    ax1.set_xticks(x)
    ax1.set_xticklabels(scheme_labels, fontsize=8.8, color=THEME_DARK)
    ax1.set_ylabel("验证集 RMSE [dB(A)]", fontsize=9.8, color=THEME_INK, fontweight="bold")
    ax1.set_title("不同训练/验证划分比例下最优模型误差稳定性", fontsize=11.2, fontweight="bold", color=THEME_INK, pad=10)
    ax1.set_ylim(0, 6.8)
    leg1 = ax1.legend(loc="upper left", fontsize=8.4, frameon=True, facecolor=THEME_BG, edgecolor=THEME_GRID)
    for t in leg1.get_texts():
        t.set_color(THEME_INK)

    # 右图：±3 dB 与 ±5 dB 工程预测命中率（%）
    style_axes(ax2)
    hit_groups = [
        ("LOOCV\n±3 dB 命中率", "LOOCV", "Hit_3dB_pct"),
        ("LOOCV\n±5 dB 命中率", "LOOCV", "Hit_5dB_pct"),
        ("80/20 留出\n±5 dB 命中率", "80/20 (100x Hold-out)", "Hit_5dB_pct"),
        ("50/50 抽稀\n±5 dB 命中率", "50/50 (100x Hold-out)", "Hit_5dB_pct"),
    ]
    x2 = np.arange(len(hit_groups))
    for idx, period in enumerate(periods):
        bm = best_model_map[period]
        sub = summary_df[(summary_df["period"] == period) & (summary_df["model"] == bm)]
        vals = [sub[sub["scheme"] == sc][col].values[0] for _, sc, col in hit_groups]
        bars = ax2.bar(
            x2 + (idx - 1) * w, vals, width=w,
            color=colors[period], alpha=0.92, edgecolor=THEME_BG, lw=0.7,
            label=period_cn[period], zorder=3,
        )
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2, v + 1.4, f"{v:.1f}%",
                     ha="center", va="bottom", fontsize=7.6, color=THEME_INK, fontweight="bold")

    ax2.axhline(80.0, color=THEME_CLAY, ls="--", lw=1.2, alpha=0.75, zorder=2)
    ax2.text(-0.38, 81.2, "80% 参考线", ha="left", va="bottom", fontsize=8.2, color=THEME_CLAY, fontweight="bold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels([g[0] for g in hit_groups], fontsize=8.8, color=THEME_DARK)
    ax2.set_ylabel("预测误差命中率 (%)", fontsize=9.8, color=THEME_INK, fontweight="bold")
    ax2.set_title("最优模型预测误差命中率（±3 dB / ±5 dB 容差）", fontsize=11.2, fontweight="bold", color=THEME_INK, pad=10)
    ax2.set_ylim(0, 112)
    leg2 = ax2.legend(loc="upper left", fontsize=8.4, frameon=True, facecolor=THEME_BG, edgecolor=THEME_GRID)
    for t in leg2.get_texts():
        t.set_color(THEME_INK)

    fig.suptitle("石湖校区噪声插值模型多比例划分（LOOCV / 80-20 / 50-50）稳健性与命中率验证",
                 fontsize=13.5, fontweight="bold", color=THEME_INK, y=0.955)
    fig.text(
        0.5, 0.03,
        "数据来源：32 点规范化声级表（01/02 CSV）与 C++17 拟合半变异参数（ok_variogram_params.csv） | 随机留出重复 100 次（seed=42），误差棒为 ±1 SD",
        ha="center", fontsize=8.2, color=THEME_DARK, alpha=0.85,
    )

    out_path = FIGURES_DIR / "fig5_validation_robustness.png"
    fig.savefig(out_path, dpi=300, facecolor=THEME_BG)
    plt.close(fig)
    print(f"[Saved] {out_path}")


def main() -> None:
    pts = pd.read_csv(INPUT_DIR / "01_spatial_base_points.csv")
    met = pd.read_csv(INPUT_DIR / "02_spatiotemporal_interp.csv")
    vparams = pd.read_csv(TABLES_DIR / "ok_variogram_params.csv")
    df = met.merge(pts[["point_id", "utm_e", "utm_n"]], on="point_id", how="left")

    schemes = ["LOOCV", "80/20 (5-Fold CV)", "80/20 (100x Hold-out)", "50/50 (100x Hold-out)"]
    rows = []

    for period in ["morning", "noon", "night"]:
        sub = df[df["period"] == period].sort_values("point_id")
        x = sub["utm_e"].to_numpy(dtype=float)
        y = sub["utm_n"].to_numpy(dtype=float)
        z = sub["leq_energy"].to_numpy(dtype=float)

        vp = vparams[(vparams["period"] == period) & (vparams["model"] == "spherical")].iloc[0]
        c0, c1, rng_m = float(vp["nugget"]), float(vp["partial_sill"]), float(vp["range_m"])

        model_fns = [
            ("OK 球状", lambda xtr, ytr, ztr, xte, yte, c0=c0, c1=c1, r=rng_m: ok_predict(xtr, ytr, ztr, xte, yte, c0, c1, r)),
            ("IDW (p=1.5)", lambda xtr, ytr, ztr, xte, yte: idw_predict(xtr, ytr, ztr, xte, yte, power=1.5)),
            ("IDW (p=2.0)", lambda xtr, ytr, ztr, xte, yte: idw_predict(xtr, ytr, ztr, xte, yte, power=2.0)),
        ]

        for m_name, m_fn in model_fns:
            for sc in schemes:
                res = eval_scheme(x, y, z, m_fn, sc, seed=42, n_repeats=100)
                rows.append({
                    "period": period,
                    "model": m_name,
                    "scheme": sc,
                    "RMSE": round(res["RMSE"], 4),
                    "RMSE_std": round(res["RMSE_std"], 4),
                    "MAE": round(res["MAE"], 4),
                    "MAE_std": round(res["MAE_std"], 4),
                    "Hit_3dB_pct": round(res["Hit_3dB_pct"], 2),
                    "Hit_3dB_std": round(res["Hit_3dB_std"], 2),
                    "Hit_5dB_pct": round(res["Hit_5dB_pct"], 2),
                    "Hit_5dB_std": round(res["Hit_5dB_std"], 2),
                })

    out_df = pd.DataFrame(rows)
    out_csv = TABLES_DIR / "cv_holdout_summary.csv"
    out_df.to_csv(out_csv, index=False, encoding="utf-8-sig")
    print(f"[Saved] {out_csv}\n")

    best_map = {"morning": "OK 球状", "noon": "IDW (p=1.5)", "night": "OK 球状"}
    best_rows = out_df[out_df.apply(lambda r: best_map[r["period"]] == r["model"], axis=1)]
    print("=== 各时段最优模型多比例划分精度汇总 ===")
    print(best_rows[["period", "model", "scheme", "RMSE", "RMSE_std", "MAE", "Hit_3dB_pct", "Hit_5dB_pct"]].to_string(index=False))

    plot_fig5(out_df)


if __name__ == "__main__":
    main()
