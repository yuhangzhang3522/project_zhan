#!/usr/bin/env python3
"""
基于石湖校区 0.24 m 正射影像（EPSG:32651），采用归一化过绿指数
ExG_norm = (2G - R - B) / (R + G + B)（Woebbecke et al., 1995）
计算 32 个噪声采样点周边 50 m 圆形缓冲区内的绿地覆盖率（green_ratio_50m），
并追加写入 02_work/02_Input data/04_env_covariates.csv 与 outputs/tables/env_covariates.csv。
"""

from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds


PROJECT_ROOT = Path(__file__).resolve().parents[3]
TIF_PATH = (
    PROJECT_ROOT
    / "02_work"
    / "01_data preprocessing"
    / "01_data_range"
    / "campus"
    / "石湖校区0.24.tif"
)
COV_INPUT_PATH = PROJECT_ROOT / "02_work" / "02_Input data" / "04_env_covariates.csv"
COV_OUTPUT_PATH = PROJECT_ROOT / "outputs" / "tables" / "env_covariates.csv"

BUFFER_RADIUS_M = 50.0
EXG_NORM_THRESHOLD = 0.05  # 标准归一化过绿阈值（兼顾树冠阴影）


def compute_green_ratios(df: pd.DataFrame, tif_path: Path) -> list[float]:
    ratios: list[float] = []
    with rasterio.open(tif_path) as src:
        for _, row in df.iterrows():
            e = float(row["utm_e"])
            n = float(row["utm_n"])
            win = (
                from_bounds(
                    e - BUFFER_RADIUS_M,
                    n - BUFFER_RADIUS_M,
                    e + BUFFER_RADIUS_M,
                    n + BUFFER_RADIUS_M,
                    src.transform,
                )
                .round_offsets()
                .round_lengths()
            )
            arr = src.read([1, 2, 3], window=win, boundless=True, fill_value=0).astype(
                np.float32
            )
            r_band, g_band, b_band = arr[0], arr[1], arr[2]
            h, w = r_band.shape
            wt = src.window_transform(win)
            cols, rows = np.meshgrid(np.arange(w), np.arange(h))
            xs = wt.c + (cols + 0.5) * wt.a
            ys = wt.f + (rows + 0.5) * wt.e

            rgb_sum = r_band + g_band + b_band
            valid_mask = ((xs - e) ** 2 + (ys - n) ** 2 <= BUFFER_RADIUS_M**2) & (
                rgb_sum > 15.0
            )
            valid_count = int(valid_mask.sum())
            if valid_count == 0:
                ratios.append(0.0)
                continue

            exg_norm = np.divide(
                2.0 * g_band - r_band - b_band,
                rgb_sum,
                out=np.zeros_like(rgb_sum),
                where=valid_mask,
            )
            veg_mask = (
                valid_mask
                & (exg_norm > EXG_NORM_THRESHOLD)
                & (g_band > r_band)
                & (g_band > b_band)
            )
            ratios.append(round(float(veg_mask.sum()) / valid_count, 4))
    return ratios


def main() -> None:
    if not TIF_PATH.exists():
        raise FileNotFoundError(f"未找到正射影像底图: {TIF_PATH}")
    if not COV_INPUT_PATH.exists():
        raise FileNotFoundError(f"未找到协变量表: {COV_INPUT_PATH}")

    df = pd.read_csv(COV_INPUT_PATH)
    df["green_ratio_50m"] = compute_green_ratios(df, TIF_PATH)

    df.to_csv(COV_INPUT_PATH, index=False, encoding="utf-8-sig")
    if COV_OUTPUT_PATH.parent.exists():
        df.to_csv(COV_OUTPUT_PATH, index=False, encoding="utf-8-sig")

    print("=== 50 m 缓冲区归一化 ExG 绿地率提取完成 ===")
    print(f"有效点位数: {len(df)} | 范围: {df['green_ratio_50m'].min():.4f} ~ {df['green_ratio_50m'].max():.4f} | 均值: {df['green_ratio_50m'].mean():.4f}")
    print("\n各功能区绿地率统计:")
    print(df.groupby("functional_zone")["green_ratio_50m"].agg(["count", "mean", "min", "max"]).to_string())


if __name__ == "__main__":
    main()
