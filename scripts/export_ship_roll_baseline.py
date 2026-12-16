"""Export the initial Python ship-roll baseline results into a report/PPT-ready folder.

The script uses the canonical outputs produced by
``simulation/simulation_runner.py`` and writes a clean, numbered copy under
``results/ship_roll_baseline/``.  Run with ``--run`` to first regenerate the
canonical outputs from the Python simulation model.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXPORT_ROOT = PROJECT_ROOT / "results" / "ship_roll_baseline"

CASES = [
    {
        "id": "01",
        "slug": "free_decay_phi0-5deg",
        "name": "自由衰减（初始横摇 5°）",
        "short_name": "自由衰减",
        "summary": "roll_summary_free_decay.json",
        "csv": "roll_response_free_decay.csv",
        "figure": "roll_response_free_decay.png",
        "command": "--case free-decay",
    },
    {
        "id": "02",
        "slug": "regular_wave_H2m_T8s",
        "name": "规则波（H = 2 m，T = 8 s）",
        "short_name": "规则波 H2/T8",
        "summary": "roll_summary_regular.json",
        "csv": "roll_response_regular.csv",
        "figure": "roll_response_regular.png",
        "command": "--case regular --wave-height 2.0 --wave-period 8.0",
    },
    {
        "id": "03",
        "slug": "irregular_wave_Hs2m_Tp8s_seed42",
        "name": "JONSWAP 不规则波（Hs = 2 m，Tp = 8 s，seed = 42）",
        "short_name": "不规则波 Hs2/Tp8",
        "summary": "roll_summary_irregular.json",
        "csv": "roll_response_irregular.csv",
        "figure": "roll_response_irregular.png",
        "command": "--case irregular --hs 2.0 --tp 8.0 --seed 42",
    },
    {
        "id": "04",
        "slug": "resonant_wave_H2m_Tn11p65s",
        "name": "近共振规则波（H = 2 m，T = 11.647 s ≈ Tn）",
        "short_name": "近共振 H2/Tn",
        "summary": "roll_summary_regular_resonant.json",
        "csv": "roll_response_regular_resonant.csv",
        "figure": "roll_response_regular_resonant.png",
        "command": "--case regular --wave-height 2.0 --wave-period 11.647 --t-end 240 --tag resonant",
    },
]


def _read_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def _run_cases() -> None:
    """Regenerate canonical results with the Python simulation model."""
    for case in CASES:
        command = [sys.executable, "-m", "simulation.simulation_runner", *case["command"].split()]
        print(f"[run] python -m simulation.simulation_runner {case['command']}")
        subprocess.run(command, cwd=PROJECT_ROOT, check=True)


def _wave_fields(case: dict, wave: dict | None) -> dict:
    wave = wave or {}
    if case["id"] == "01":
        return {
            "wave_type": "free-decay",
            "wave_height_m": "",
            "wave_period_s": "",
            "significant_wave_height_m": "",
            "peak_period_s": "",
            "seed": "",
        }
    return {
        "wave_type": wave.get("type", ""),
        "wave_height_m": wave.get("height_m", ""),
        "wave_period_s": wave.get("period_s", ""),
        "significant_wave_height_m": wave.get("significant_wave_height_m", ""),
        "peak_period_s": wave.get("peak_period_s", ""),
        "seed": wave.get("seed", ""),
    }


def _write_comparison_figure(rows: list[dict], path: Path) -> None:
    if str(PROJECT_ROOT) not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT))
    from visualization.roll_response import _configure_chinese_font

    _configure_chinese_font()
    labels = [f"{r['id']}\n{r['short_name']}" for r in rows]
    overall = [r["max_abs_roll_deg"] for r in rows]
    tail = [r["steady_max_abs_roll_deg"] for r in rows]
    x = list(range(len(rows)))
    width = 0.36

    fig, ax = plt.subplots(figsize=(11, 5.8), constrained_layout=True)
    bars1 = ax.bar(
        [i - width / 2 for i in x], overall, width, color="#1f5fa8", label="全时段最大 |横摇|"
    )
    bars2 = ax.bar(
        [i + width / 2 for i in x],
        tail,
        width,
        color="#d98c2b",
        label="后 40% 时间窗最大 |横摇|",
    )
    ax.set_xticks(x, labels)
    ax.set_ylabel("横摇角幅值 (deg)")
    ax.set_title("初始船舶横摇仿真：各工况横摇幅值对比", fontsize=14, fontweight="bold")
    ax.grid(axis="y", alpha=0.3)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left")

    for bars in (bars1, bars2):
        for bar in bars:
            value = bar.get_height()
            ax.annotate(
                f"{value:.2f}",
                xy=(bar.get_x() + bar.get_width() / 2, value),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=9,
            )
    ax.set_ylim(0, max(overall + tail) * 1.16)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def _write_readme(rows: list[dict], path: Path) -> None:
    lines = [
        "# 初始船舶横摇仿真：结果与图表",
        "",
        "本文件夹由 **Python 单自由度船舶横摇基线模型** 导出，"
        "对应 `models/ship_roll.py` 与 `simulation/simulation_runner.py`，"
        "**不是** MWORKS/Sysplorer 模型的结果。",
        "",
        "整理目的：把第一批仿真的原始时序、响应曲线和指标汇总放到一起，"
        "方便直接插入研究报告或 PPT。所有算例来自同一组船体参数，"
        "未接入 DGCMG 控制力矩。",
        "",
        "## 目录",
        "",
        "```text",
        "results/ship_roll_baseline/",
        "├── README.md",
        "├── data/       各工况时域数据（CSV，可直接用 Excel/Origin 打开）",
        "├── figures/    各工况响应曲线与汇总对比图（PNG，180–200 dpi）",
        "└── tables/     各工况指标 JSON、汇总 CSV/JSON",
        "```",
        "",
        "## 文件清单",
        "",
        "| 工况 | 时域数据 | 响应曲线 | 指标摘要 |",
        "|---|---|---|---|",
    ]
    for r in rows:
        lines.append(
            f"| {r['id']} {r['case_name']} | `data/{r['data_file']}` | "
            f"`figures/{r['figure_file']}` | `tables/{r['summary_file']}` |"
        )
    lines += [
        f"| 汇总 | — | `figures/05_all_cases_summary.png` | `tables/05_all_cases_summary.csv` |",
        "",
        "文件编号与工况一一对应，编号顺序即建议在报告/PPT 中展示的顺序："
        "自由衰减 → 规则波 → 不规则波 → 近共振。",
        "",
        "## 主要结果（横摇角，deg）",
        "",
        "| 工况 | 全时段最大 | 全程 RMS | 后 40% 时间窗最大 | 后 40% RMS |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| {r['id']} {r['short_name']} | {r['max_abs_roll_deg']:.3f} | "
            f"{r['rms_roll_deg']:.3f} | {r['steady_max_abs_roll_deg']:.3f} | "
            f"{r['steady_rms_roll_deg']:.3f} |"
        )
    lines += [
        "",
        "> 说明：这里的“后 40% 时间窗”从仿真总时长的 60% 处开始"
        "（自由衰减 36–60 s，其余工况 72–120 s，近共振 144–240 s）。"
        "它只是统一的后段统计口径；自由衰减并非稳态，报告里建议称为“后段”。",
        "",
        "## 共同船体参数",
        "",
        "| 参数 | 取值 |",
        "|---|---|",
        "| 船舶质量 m | 1200 t |",
        "| 初稳性高 GM | 1.00 m |",
        "| 横摇惯性半径 k_xx | 5.30 m |",
        "| 附加转动惯量比例 | 0.20 |",
        "| 阻尼比 ζ | 0.050 |",
        "| 固有周期 Tn | 11.647 s |",
        "| 有效转动惯量 I_eff | 4.045e7 kg·m² |",
        "| 恢复刚度 C | 1.177e7 N·m/rad |",
        "| 阻尼系数 B | 2.182e6 N·m·s/rad |",
        "| 模型 | 单自由度线性横摇，SciPy `solve_ivp` RK45 |",
        "",
        "## 各图说明",
        "",
        "- `figures/01–04_..._response.png`：每个工况一张三联图，"
        "从上到下为横摇角、波面升高（自由衰减无此项）、波浪力矩。",
        "- `figures/05_all_cases_summary.png`：四个工况的最大横摇幅值对比柱状图，"
        "适合作为总览页或报告中的一张汇总图。",
        "- `data/..._timeseries.csv`：列为 `time_s`、`roll_deg`、`roll_rate_deg_s`、"
        "`wave_elevation_m`、`wave_moment_Nm`；自由衰减的波浪列为 0。",
        "",
        "## 复现",
        "",
        "重新运行四个工况并导出：",
        "",
        "```powershell",
        "cd D:\\DGCMG-Ship-Roll-Stabilization",
        "python scripts/export_ship_roll_baseline.py --run",
        "```",
        "",
        "只重新整理已有结果（不重跑仿真）：",
        "",
        "```powershell",
        "python scripts/export_ship_roll_baseline.py",
        "```",
        "",
        "导出的 CSV/JSON 与原始 `archive/legacy_ship_roll/processed/`、"
        "`archive/legacy_ship_roll/results_figures/`、"
        "`archive/legacy_ship_roll/results_tables/` 内容一致，仅做了统一编号和重命名。",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run",
        action="store_true",
        help="先用 Python 模型重新运行四个工况，再整理导出",
    )
    args = parser.parse_args()

    if args.run:
        _run_cases()

    data_dir = EXPORT_ROOT / "data"
    figures_dir = EXPORT_ROOT / "figures"
    tables_dir = EXPORT_ROOT / "tables"
    for d in (data_dir, figures_dir, tables_dir):
        d.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    for case in CASES:
        raw_dir = PROJECT_ROOT / "results" / "ship_roll_baseline" / "raw_run"
        summary_src = raw_dir / "tables" / case["summary"]
        csv_src = raw_dir / case["csv"]
        figure_src = raw_dir / "figures" / case["figure"]
        for src in (summary_src, csv_src, figure_src):
            if not src.exists():
                raise FileNotFoundError(f"缺少源文件：{src}（请先加 --run 重跑仿真）")

        summary = _read_json(summary_src)
        wave = summary.get("wave")
        response = summary["response"]
        sim = summary["simulation"]
        params = summary["parameters"]

        data_name = f"{case['id']}_{case['slug']}_timeseries.csv"
        figure_name = f"{case['id']}_{case['slug']}_response.png"
        summary_name = f"{case['id']}_{case['slug']}_summary.json"

        shutil.copy2(csv_src, data_dir / data_name)
        shutil.copy2(figure_src, figures_dir / figure_name)

        exported_summary = dict(summary)
        exported_summary["export"] = {
            "case_id": case["id"],
            "case_name": case["name"],
            "source_model": "Python 1-DOF ship roll model",
            "run_command": f"python -m simulation.simulation_runner {case['command']}",
            "data_file": f"data/{data_name}",
            "figure_file": f"figures/{figure_name}",
            "summary_file": f"tables/{summary_name}",
        }
        (tables_dir / summary_name).write_text(
            json.dumps(exported_summary, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        wave_fields = _wave_fields(case, wave)
        rows.append(
            {
                "id": case["id"],
                "case_name": case["name"],
                "short_name": case["short_name"],
                "case_key": summary["case"],
                "tag": summary.get("tag") or "",
                "title": summary["title"],
                **wave_fields,
                "t_end_s": sim["t_end_s"],
                "dt_s": sim["dt_s"],
                "initial_roll_deg": sim["initial_roll_deg"],
                "natural_period_s": params["natural_period_s"],
                "damping_ratio": params["damping_ratio"],
                "gm_m": params["gm"],
                "max_abs_roll_deg": response["max_abs_roll_deg"],
                "rms_roll_deg": response["rms_roll_deg"],
                "steady_window_start_s": response["steady_window_start_s"],
                "steady_max_abs_roll_deg": response["steady_max_abs_roll_deg"],
                "steady_rms_roll_deg": response["steady_rms_roll_deg"],
                "data_file": data_name,
                "figure_file": figure_name,
                "summary_file": summary_name,
                "run_command": f"python -m simulation.simulation_runner {case['command']}",
            }
        )

    fieldnames = list(rows[0].keys())
    with (tables_dir / "05_all_cases_summary.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    manifest = {
        "experiment": "initial_ship_roll_baseline",
        "source_model": "Python 1-DOF linear ship roll model",
        "source_entry": "simulation/simulation_runner.py",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "note": "Not the MWORKS/Sysplorer model; no DGCMG control torque.",
        "cases": rows,
    }
    (tables_dir / "05_all_cases_summary.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    _write_comparison_figure(rows, figures_dir / "05_all_cases_summary.png")
    _write_readme(rows, EXPORT_ROOT / "README.md")

    print(f"exported: {EXPORT_ROOT}")
    for r in rows:
        print(
            f"  {r['id']} {r['short_name']}: "
            f"max={r['max_abs_roll_deg']:.3f} deg, "
            f"tail={r['steady_max_abs_roll_deg']:.3f} deg"
        )
    print(f"  summary: {tables_dir / '05_all_cases_summary.csv'}")
    print(f"  chart:   {figures_dir / '05_all_cases_summary.png'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
