# Innovation study artefacts

Main report: [`docs/innovation_study.md`](../../docs/innovation_study.md) (DOCX alongside).

## Data

| File | Content |
|---|---|
| `data/frequency_sweep.csv` | 11 wave periods (6–16 s): open-loop RAO, PID and MPC tail peaks/RMS, torque saturation |
| `data/flywheel_h_sweep.csv` | h = 79.2–2000 N·m·s: tail peak, RMS, saturation, authority |
| `data/flywheel_js_sweep.csv` | h = 750: Js vs spin speed and stored energy |
| `data/initial_angle_sweep.csv` | 5×7 initial (α0, β0) grid, fixed inner vs singularity-aware |
| `data/singularity_grid.csv` | 49×73 map of min singular value/h, roll authority, condition number |
| `data/controller_compare.csv` | CMG off, PID fixed/aware, LQR aware, MPC aware at T=8 s |
| `data/timeseries_*.csv` | Representative 120 s time histories for plots |

## Figures

| Figure | Content |
|---|---|
| `figures/01_wave_frequency.png` | open-loop RAO and PID/MPC vs wave period |
| `figures/02_flywheel_parameters.png` | h sweep and Js vs speed/energy |
| `figures/03_initial_angles.png` | initial angle heatmaps, fixed inner vs aware |
| `figures/04_singularity_map.png` | singular value, roll authority, condition number |
| `figures/05_controller_compare.png` | controller comparison at T=8 s |

## MWORKS cross-check

- `modelica/CMGInnovationStudy.mo` has `ScaledT12PID`, `ScaledH500PID`, `ScaledBeta90FixedPID`.
- Sysplorer model check: 0 errors / 0 warnings; 191 variables / 191 equations.
- Raw results: `results/modelica_validation_innovation/raw/`.
- Comparison summary and plots: `results/modelica_validation_innovation/`.

The three MWORKS benches confirm representative frequency, h and initial-angle cases; the full sweep and the MPC/aware allocator remain Python-based and are labelled as such in the report.
