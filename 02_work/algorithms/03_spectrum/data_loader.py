"""输入表读取与结构校验。

三张规范表由组长统一维护，本模块只读不写。任何结构异常都显式报错，
避免后续计算出“看似正常”的空结果。
"""

import pandas as pd

import config


class SpectrumDataError(Exception):
    """输入数据结构不符合约定时抛出。"""


def _read_csv(path):
    if not path.exists():
        raise SpectrumDataError(f"输入文件不存在：{path}")
    try:
        return pd.read_csv(path, encoding="utf-8-sig")
    except Exception as exc:  # 文件被占用、编码异常等
        raise SpectrumDataError(f"读取失败：{path}（{exc}）") from exc


def _require_columns(df, columns, table_name):
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise SpectrumDataError(f"{table_name} 缺少字段：{missing}")


def load_points():
    """读取32个点位的静态属性表。"""
    df = _read_csv(config.POINTS_CSV)
    _require_columns(
        df,
        ["point_id", "point_type", "functional_zone", "source_group",
         "dist_to_source_m", "utm_e", "utm_n"],
        "01_spatial_base_points.csv",
    )
    if len(df) != 32:
        raise SpectrumDataError(f"点位表应有32行，实际{len(df)}行")
    if df["point_id"].duplicated().any():
        raise SpectrumDataError("点位表存在重复 point_id")
    return df


def load_metrics():
    """读取96条声级指标表。"""
    df = _read_csv(config.METRICS_CSV)
    _require_columns(
        df,
        ["period", "point_id", "leq_energy", "L10", "L50", "L90",
         "band_low_100_315_dB", "band_mid_400_2000_dB",
         "band_high_2500_16000_dB", "dominant_band"],
        "02_spatiotemporal_interp.csv",
    )
    _check_observations(df, "声级指标表")
    return df


def load_spectrum():
    """读取96条观测的23个1/3倍频程频谱表。"""
    df = _read_csv(config.SPECTRUM_CSV)
    _require_columns(df, ["period", "point_id"] + config.FREQ_COLUMNS,
                     "03_multisource_spectrum.csv")
    _check_observations(df, "频谱表")
    if df[config.FREQ_COLUMNS].isna().any().any():
        raise SpectrumDataError("频谱表存在缺失频段值")
    return df


def _check_observations(df, table_name):
    """校验96条观测的键唯一性、时段取值与点数。"""
    if len(df) != 96:
        raise SpectrumDataError(f"{table_name}应有96行，实际{len(df)}行")
    if df.duplicated(["period", "point_id"]).any():
        raise SpectrumDataError(f"{table_name}存在重复的(period, point_id)")
    unknown = set(df["period"]) - set(config.PERIODS)
    if unknown:
        raise SpectrumDataError(f"{table_name}出现未知时段：{sorted(unknown)}")
    counts = df.groupby("period").size().to_dict()
    if counts != config.EXPECTED_N:
        raise SpectrumDataError(
            f"{table_name}各时段记录数异常：{counts}，预期{config.EXPECTED_N}")


def load_all():
    """返回点位表、指标表、频谱表（频谱表附带功能区与点位类型）。"""
    points = load_points()
    metrics = load_metrics()
    spectrum = load_spectrum()

    merged = spectrum.merge(
        points[["point_id", "functional_zone", "point_type", "source_group",
                "dist_to_source_m"]],
        on="point_id",
        how="left",
        validate="many_to_one",
    )
    if merged[["functional_zone"]].isna().any().any():
        raise SpectrumDataError("频谱表存在无法匹配到点位表的 point_id")
    missing_ids = set(points["point_id"]) - set(spectrum["point_id"])
    if missing_ids:
        raise SpectrumDataError(f"以下点位无观测记录：{sorted(missing_ids)}")
    return points, metrics, merged
