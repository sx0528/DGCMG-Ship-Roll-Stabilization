"""Compare MWORKS/Sysplorer CMG test results with the Python CMG model.

Inputs (exported by scripts/export_mwoks_cmg.py):
  results/modelica_validation_cmg/data/ManeuverTest.csv
  results/modelica_validation_cmg/data/ZeroPoseTest.csv
  results/modelica_validation_cmg/data/SingularitySweep.csv

Outputs:
  results/modelica_validation_cmg/figures/*.png
  results/modelica_validation_cmg/tables/comparison_metrics.csv/.json
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.dgcmg import DualFrameCMG

OUT = ROOT / "results" / "modelica_validation_cmg"
DATA = OUT / "data"
FIG = OUT / "figures"
TAB = OUT / "tables"

plt.rcParams.update(
    {
        "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
        "axes.unicode_minus": False,
        "figure.dpi": 120,
        "savefig.dpi": 300,
    }
)


def err(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.max(np.abs(np.asarray(a) - np.asarray(b))))


def metric(rows: list[dict], case: str, quantity: str, a: np.ndarray, b: np.ndarray, ref: np.ndarray | None = None) -> None:
    e = err(a, b)
    denom = float(np.max(np.abs(ref if ref is not None else b)))
    rows.append(
        {
            "case": case,
            "quantity": quantity,
            "max_abs_error": e,
            "reference_max_abs": denom,
            "normalized_error": e / denom if denom > 0 else 0.0,
        }
    )


def maneuver_kinematics(t: np.ndarray) -> dict[str, np.ndarray]:
    duration = 8.0
    alpha_max = math.radians(45.0)
    beta_max = math.radians(30.0)
    env = 0.5 * (1.0 - np.cos(2.0 * math.pi * t / duration))
    denv = (math.pi / duration) * np.sin(2.0 * math.pi * t / duration)
    ddenv = (2.0 * math.pi**2 / duration**2) * np.cos(2.0 * math.pi * t / duration)
    return {
        "alpha": alpha_max * env,
        "beta": beta_max * env,
        "alpha_dot": alpha_max * denv,
        "beta_dot": beta_max * denv,
        "alpha_ddot": alpha_max * ddenv,
        "beta_ddot": beta_max * ddenv,
    }


def compute_mwoks_compare() -> tuple[list[dict], dict]:
    cmg = DualFrameCMG()
    rows: list[dict] = []

    # ---------------- ManeuverTest ----------------
    f = pd.read_csv(DATA / "ManeuverTest.csv")
    t = f["time"].to_numpy()
    kin = maneuver_kinematics(t)
    n = len(t)
    zeros = np.zeros(3)
    tr_py = np.zeros((n, 3))
    tf_py = np.zeros((n, 3))
    H_py = np.zeros((n, 3))
    Hr_py = np.zeros((n, 3))
    sv_py = np.zeros((n, 2))
    ra_py = np.zeros(n)
    for i in range(n):
        a, b = float(kin["alpha"][i]), float(kin["beta"][i])
        ad, bd = float(kin["alpha_dot"][i]), float(kin["beta_dot"][i])
        add, bdd = float(kin["alpha_ddot"][i]), float(kin["beta_ddot"][i])
        tr_py[i] = cmg.torque_reduced(a, b, ad, bd, zeros)
        tf_py[i] = cmg.reaction_torque(
            a, b, ad, bd, zeros, alpha_ddot=add, beta_ddot=bdd, include_frames=True
        )
        H_py[i] = cmg.angular_momentum(a, b, ad, bd, zeros, include_frames=True)
        Hr_py[i] = cmg.angular_momentum(a, b, ad, bd, zeros, include_frames=False)
        sv_py[i] = cmg.singular_values(a, b)
        ra_py[i] = cmg.roll_authority(a, b)

    mw_tr = f[["body.tau_red[1]", "body.tau_red[2]", "body.tau_red[3]"]].to_numpy()
    mw_tf = f[["body.tau_full[1]", "body.tau_full[2]", "body.tau_full[3]"]].to_numpy()
    mw_H = f[["body.H[1]", "body.H[2]", "body.H[3]"]].to_numpy()
    mw_Hr = f[["body.H_red[1]", "body.H_red[2]", "body.H_red[3]"]].to_numpy()
    mw_sv = f[["body.singular_values[1]", "body.singular_values[2]"]].to_numpy()
    mw_ra = f["body.roll_authority"].to_numpy()

    metric(rows, "ManeuverTest", "alpha", kin["alpha"], f["alpha"])
    metric(rows, "ManeuverTest", "beta", kin["beta"], f["beta"])
    metric(rows, "ManeuverTest", "alpha_dot", kin["alpha_dot"], f["alpha_dot"])
    metric(rows, "ManeuverTest", "beta_dot", kin["beta_dot"], f["beta_dot"])
    metric(rows, "ManeuverTest", "alpha_ddot", kin["alpha_ddot"], f["alpha_ddot"])
    metric(rows, "ManeuverTest", "beta_ddot", kin["beta_ddot"], f["beta_ddot"])
    metric(rows, "ManeuverTest", "tau_red", mw_tr, tr_py)
    metric(rows, "ManeuverTest", "tau_full", mw_tf, tf_py)
    metric(rows, "ManeuverTest", "H", mw_H, H_py)
    metric(rows, "ManeuverTest", "H_red", mw_Hr, Hr_py)
    metric(rows, "ManeuverTest", "singular_values", mw_sv, sv_py)
    metric(rows, "ManeuverTest", "roll_authority", mw_ra, ra_py)

    # ---------------- SingularitySweep ----------------
    s = pd.read_csv(DATA / "SingularitySweep.csv")
    beta = s["beta"].to_numpy()
    beta_dot = s["beta_dot"].to_numpy()
    a0 = np.zeros_like(beta)
    tau_map_py = np.zeros((len(beta), 3, 2))
    sv_s_py = np.zeros((len(beta), 2))
    ra_s_py = np.zeros(len(beta))
    rank_s_py = np.zeros(len(beta))
    for i in range(len(beta)):
        tau_map_py[i] = cmg.torque_map(0.0, float(beta[i]))
        sv_s_py[i] = cmg.singular_values(0.0, float(beta[i]))
        ra_s_py[i] = cmg.roll_authority(0.0, float(beta[i]))
        rank_s_py[i] = cmg.rank(0.0, float(beta[i]))
    mw_map = np.stack(
        [
            s[["body.tau_map[1,1]", "body.tau_map[1,2]"]].to_numpy(),
            s[["body.tau_map[2,1]", "body.tau_map[2,2]"]].to_numpy(),
            s[["body.tau_map[3,1]", "body.tau_map[3,2]"]].to_numpy(),
        ],
        axis=1,
    )
    mw_sv_s = s[["body.singular_values[1]", "body.singular_values[2]"]].to_numpy()
    mw_ra_s = s["body.roll_authority"].to_numpy()
    mw_rank_s = s["body.rank_value"].to_numpy()
    metric(rows, "SingularitySweep", "tau_map", mw_map, tau_map_py)
    metric(rows, "SingularitySweep", "singular_values", mw_sv_s, sv_s_py)
    metric(rows, "SingularitySweep", "roll_authority", mw_ra_s, ra_s_py)
    metric(rows, "SingularitySweep", "rank_value", mw_rank_s, rank_s_py)

    # ---------------- ZeroPoseTest (static) ----------------
    z = pd.read_csv(DATA / "ZeroPoseTest.csv")
    zr = z.iloc[0]
    z_map_mw = np.array(
        [
            [zr["body.tau_map[1,1]"], zr["body.tau_map[1,2]"]],
            [zr["body.tau_map[2,1]"], zr["body.tau_map[2,2]"]],
            [zr["body.tau_map[3,1]"], zr["body.tau_map[3,2]"]],
        ]
    )
    z_map_py = cmg.torque_map(0.0, 0.0)
    z_sv_mw = np.array([zr["body.singular_values[1]"], zr["body.singular_values[2]"]])
    z_sv_py = cmg.singular_values(0.0, 0.0)
    z_H_mw = np.array([zr["body.H[1]"], zr["body.H[2]"], zr["body.H[3]"]])
    z_H_py = cmg.angular_momentum(0.0, 0.0, 0.0, 0.0, np.zeros(3), include_frames=True)
    z_Hr_mw = np.array([zr["body.H_red[1]"], zr["body.H_red[2]"], zr["body.H_red[3]"]])
    z_Hr_py = cmg.angular_momentum(0.0, 0.0, 0.0, 0.0, np.zeros(3), include_frames=False)
    z_tr_mw = np.array([zr["body.tau_red[1]"], zr["body.tau_red[2]"], zr["body.tau_red[3]"]])
    z_tf_mw = np.array([zr["body.tau_full[1]"], zr["body.tau_full[2]"], zr["body.tau_full[3]"]])
    metric(rows, "ZeroPoseTest", "tau_map", z_map_mw, z_map_py)
    metric(rows, "ZeroPoseTest", "singular_values", z_sv_mw, z_sv_py)
    metric(rows, "ZeroPoseTest", "H", z_H_mw, z_H_py)
    metric(rows, "ZeroPoseTest", "H_red", z_Hr_mw, z_Hr_py)
    metric(rows, "ZeroPoseTest", "tau_red", z_tr_mw, np.zeros(3))
    metric(rows, "ZeroPoseTest", "tau_full", z_tf_mw, np.zeros(3))

    data = {
        "maneuver": {
            "t": t,
            "alpha": kin["alpha"],
            "beta": kin["beta"],
            "tau_red_py": tr_py,
            "tau_red_mw": mw_tr,
            "tau_full_py": tf_py,
            "tau_full_mw": mw_tf,
            "H_py": H_py,
            "H_mw": mw_H,
            "Hr_py": Hr_py,
            "Hr_mw": mw_Hr,
            "sv_py": sv_py,
            "sv_mw": mw_sv,
            "ra_py": ra_py,
            "ra_mw": mw_ra,
        },
        "sweep": {
            "beta": beta,
            "tau_map_py": tau_map_py,
            "tau_map_mw": mw_map,
            "sv_py": sv_s_py,
            "sv_mw": mw_sv_s,
            "ra_py": ra_s_py,
            "ra_mw": mw_ra_s,
        },
        "zero": {
            "map_mw": z_map_mw,
            "map_py": z_map_py,
            "sv_mw": z_sv_mw,
            "sv_py": z_sv_py,
        },
    }
    return rows, data


def plot_maneuver(rows: list[dict], a: dict) -> None:
    t = a["t"]
    colors = ["#1f77b4", "#d62728", "#2ca02c"]
    labels = ["x（横摇轴）", "y（轴向）", "z（垂向）"]

    # Figure 1: tau_red
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    for j, ax in enumerate(axes):
        ax.plot(t, a["tau_red_mw"][:, j], color=colors[j], lw=1.3, label="MWORKS/Sysplorer")
        ax.plot(t, a["tau_red_py"][:, j], color="k", lw=0.9, ls="--", label="Python 基线")
        ax.set_ylabel(f"τ_red,{['x','y','z'][j]} (N·m)")
        ax.grid(alpha=0.3)
        if j == 0:
            ax.legend(loc="upper right")
    axes[-1].set_xlabel("时间 t (s)")
    fig.suptitle("CMG 平滑摆角机动：简化反作用力矩 MWORKS vs Python", y=0.995)
    fig.tight_layout()
    fig.savefig(FIG / "01_maneuver_tau_red_mwoks_vs_python.png", dpi=300)
    plt.close(fig)

    # Figure 2: tau_full
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    for j, ax in enumerate(axes):
        ax.plot(t, a["tau_full_mw"][:, j], color=colors[j], lw=1.3, label="MWORKS/Sysplorer")
        ax.plot(t, a["tau_full_py"][:, j], color="k", lw=0.9, ls="--", label="Python 基线")
        ax.set_ylabel(f"τ_full,{['x','y','z'][j]} (N·m)")
        ax.grid(alpha=0.3)
        if j == 0:
            ax.legend(loc="upper right")
    axes[-1].set_xlabel("时间 t (s)")
    fig.suptitle("CMG 平滑摆角机动：完整反作用力矩（含框架惯量）MWORKS vs Python", y=0.995)
    fig.tight_layout()
    fig.savefig(FIG / "02_maneuver_tau_full_mwoks_vs_python.png", dpi=300)
    plt.close(fig)

    # Figure 3: angular momentum
    fig, axes = plt.subplots(2, 3, figsize=(14, 6.8), sharex=True)
    for j in range(3):
        ax = axes[0, j]
        ax.plot(t, a["H_mw"][:, j], color=colors[j], lw=1.4)
        ax.plot(t, a["H_py"][:, j], color="k", lw=0.9, ls="--")
        ax.set_title(f"H {['x','y','z'][j]} 分量")
        ax.set_ylabel("H (N·m·s)")
        ax.grid(alpha=0.3)
        ax = axes[1, j]
        ax.plot(t, a["Hr_mw"][:, j], color=colors[j], lw=1.4)
        ax.plot(t, a["Hr_py"][:, j], color="k", lw=0.9, ls="--")
        ax.set_title(f"H_red {['x','y','z'][j]} 分量")
        ax.set_xlabel("时间 t (s)")
        ax.set_ylabel("H_red (N·m·s)")
        ax.grid(alpha=0.3)
    fig.suptitle(
        "CMG 平滑摆角机动：角动量 MWORKS vs Python（实线 MWORKS/Sysplorer，虚线 Python 基线）",
        y=0.995,
    )
    fig.tight_layout()
    fig.savefig(FIG / "03_maneuver_angular_momentum_mwoks_vs_python.png", dpi=300)
    plt.close(fig)

    # Figure 4: error magnitude
    e_red = np.max(np.abs(a["tau_red_mw"] - a["tau_red_py"]), axis=1)
    e_full = np.max(np.abs(a["tau_full_mw"] - a["tau_full_py"]), axis=1)
    floor = 1e-12
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.semilogy(t, np.maximum(e_red, floor), label="max|τ_red MWORKS − Python|")
    ax.semilogy(t, np.maximum(e_full, floor), label="max|τ_full MWORKS − Python|")
    ax.set_ylim(1e-12, 2e-9)
    ax.set_xlabel("时间 t (s)")
    ax.set_ylabel("绝对误差 (N·m，对数坐标)")
    ax.set_title("CMG 力矩时域误差：MWORKS vs Python（低于 1e-12 按 1e-12 显示）")
    ax.grid(which="both", alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "04_maneuver_torque_error.png", dpi=300)
    plt.close(fig)


def plot_sweep_and_zero(s: dict, z: dict) -> None:
    beta_deg = np.rad2deg(s["beta"])
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    ax = axes[0]
    ax.plot(beta_deg, s["sv_mw"][:, 0], color="#1f77b4", lw=1.6, label="σ1 MWORKS")
    ax.plot(beta_deg, s["sv_py"][:, 0], color="k", lw=0.9, ls="--", label="σ1 Python")
    ax.plot(beta_deg, s["sv_mw"][:, 1], color="#d62728", lw=1.6, label="σ2 MWORKS")
    ax.plot(beta_deg, s["sv_py"][:, 1], color="k", lw=0.9, ls=":", label="σ2 Python")
    ax.set_xlabel("内框角 β (deg)")
    ax.set_ylabel("奇异值 (N·m·s)")
    ax.set_title("力矩映射奇异值扫描")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    ax = axes[1]
    ax.plot(beta_deg, s["ra_mw"], color="#2ca02c", lw=1.6, label="MWORKS")
    ax.plot(beta_deg, s["ra_py"], color="k", lw=0.9, ls="--", label="Python")
    ax.set_xlabel("内框角 β (deg)")
    ax.set_ylabel("|A_xα| (N·m·s)")
    ax.set_title("横摇控制能力随 β 变化")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.suptitle("CMG 奇异位形扫描：MWORKS vs Python", y=0.995)
    fig.tight_layout()
    fig.savefig(FIG / "05_singularity_sweep_mwoks_vs_python.png", dpi=300)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4.8))
    im = ax.imshow(z["map_mw"], cmap="RdBu_r", vmin=-800, vmax=800)
    ax.set_xticks([0, 1], [r"$\dot\alpha$", r"$\dot\beta$"])
    ax.set_yticks([0, 1, 2], ["x", "y", "z"])
    ax.set_xlabel("框架角速度输入")
    ax.set_ylabel("机体力矩分量")
    ax.set_title("零姿态静态检查：MWORKS 力矩映射 A (N·m·s)")
    for i in range(3):
        for j in range(2):
            ax.text(j, i, f"{z['map_mw'][i, j]:.1f}", ha="center", va="center", fontsize=11)
    fig.colorbar(im, ax=ax, label="A 元素 (N·m·s)")
    fig.tight_layout()
    fig.savefig(FIG / "06_zero_pose_static_check.png", dpi=300)
    plt.close(fig)


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    rows, data = compute_mwoks_compare()
    df = pd.DataFrame(rows)
    df.to_csv(TAB / "comparison_metrics.csv", index=False)
    with (TAB / "comparison_metrics.json").open("w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)
    plot_maneuver(rows, data["maneuver"])
    plot_sweep_and_zero(data["sweep"], data["zero"])
    print(df.to_string(index=False))
    print(f"saved: {TAB / 'comparison_metrics.csv'}")


if __name__ == "__main__":
    main()
