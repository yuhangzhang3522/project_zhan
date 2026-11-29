"""模块3统一入口：按T1→T2→T3→T4顺序执行，并汇总自检记录。

用法（在仓库根目录或本目录均可）：
    python "02_work/03_algorithms/03_spectrum/run_all.py"

单个任务失败不会中断后续任务，但最终退出码为非零，便于发现异常。
"""

import sys
import time

import pandas as pd

import config
import spectrum_analysis
import attenuation
import exceedance

QC_COLUMNS = ["check_item", "group", "expected", "actual", "delta", "pass", "note"]
QC_FILES = [("T1", "qc_t1.csv"), ("T2", "qc_t2.csv"),
            ("T3", "qc_t3.csv"), ("T4", "qc_t4.csv")]


def build_qc_summary():
    """合并四个任务的自检表，形成统一的 qc_summary.csv。"""
    frames = []
    missing = []
    for task, name in QC_FILES:
        path = config.TABLES_DIR / name
        if not path.exists():
            missing.append(name)
            continue
        frame = pd.read_csv(path, encoding="utf-8-sig")
        absent = [col for col in QC_COLUMNS if col not in frame.columns]
        if absent:
            raise ValueError(f"{name} 缺少自检字段：{absent}")
        frame.insert(0, "task", task)
        frames.append(frame[["task"] + QC_COLUMNS])
    if missing:
        raise FileNotFoundError(f"自检文件缺失：{missing}")

    summary = pd.concat(frames, ignore_index=True)
    summary.to_csv(config.TABLES_DIR / "qc_summary.csv", index=False,
                   encoding="utf-8-sig")
    return summary


def report_outputs():
    """打印当前模块的表与图件清单（只读目录，不判断归属）。"""
    tables = sorted(config.TABLES_DIR.glob("*.csv"))
    pngs = sorted(config.FIGURES_DIR.glob("*.png"))
    pdfs = sorted(config.FIGURES_DIR.glob("*.pdf"))
    print(f"表格目录：{config.TABLES_DIR}（{len(tables)}个CSV）")
    print(f"图件目录：{config.FIGURES_DIR}（{len(pngs)}个PNG、{len(pdfs)}个PDF）")


def main():
    tasks = [
        ("T1/T2 频谱指纹与频带占比", spectrum_analysis.main),
        ("T3 距离衰减拟合", attenuation.main),
        ("T4 功能区超标统计", exceedance.main),
    ]

    failures = []
    for name, runner in tasks:
        print("\n" + "=" * 64)
        print(f"开始：{name}")
        started = time.perf_counter()
        try:
            runner()
        except SystemExit as exc:
            failures.append(name)
            print(f"[失败] {name}：{exc}")
        except Exception as exc:  # 输入异常、文件缺失等
            failures.append(name)
            print(f"[异常] {name}：{type(exc).__name__}: {exc}")
        else:
            print(f"完成：{name}（耗时{time.perf_counter() - started:.1f} s）")

    print("\n" + "=" * 64)
    if failures:
        report_outputs()
        print("未完成的任务：" + "；".join(failures))
        return 1

    summary = build_qc_summary()
    report_outputs()
    failed = summary[~summary["pass"].astype(bool)]
    print(f"自检汇总：{config.TABLES_DIR / 'qc_summary.csv'}"
          f"（{len(summary)}项，未通过{len(failed)}项）")
    if not failed.empty:
        print(failed.to_string(index=False))
        return 1

    print("全部任务完成，自检全部通过。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
