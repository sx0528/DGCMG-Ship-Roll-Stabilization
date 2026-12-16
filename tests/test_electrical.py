"""Checks for the scheme-level electrical package."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ELEC = ROOT / "hardware" / "electrical"
SCHEMA = ELEC / "schematics"


def _summary():
    return json.loads((ELEC / "electrical_summary.json").read_text(encoding="utf-8"))


def test_power_budget_is_consistent():
    s = _summary()
    checks = s["checks"]
    assert 3500 < s["total_48V_W"] < 3550
    assert 72 < s["total_48V_A"] < 74
    assert s["bus"]["psu_W"] == 4800
    assert 70 < checks["psu_utilization_pct"] < 76
    assert checks["psu_margin_ratio"] > 1.3
    assert s["aux_input_48V_W"] > 80


def test_precharge_and_protection_values():
    c = _summary()["checks"]
    assert 0.7 < c["precharge_tau_s"] < 0.8
    assert 2.0 < c["precharge_3tau_s"] < 2.5
    assert 0.9 < c["precharge_peak_A"] < 1.1
    assert 40 < c["precharge_resistor_peak_W"] < 60
    assert 15 < c["precharge_energy_J"] < 22
    assert c["precharge_time_s"] >= 3 * c["precharge_tau_s"]
    assert c["main_fuse_A"] >= _summary()["total_48V_A"]
    assert c["main_contactor_A"] >= c["main_fuse_A"]


def test_encoder_resolution_and_speed_quantization():
    c = _summary()["checks"]
    assert 0.00037 < c["encoder_resolution_rad"] < 0.00040
    assert 0.021 < c["encoder_resolution_deg"] < 0.023
    assert 810000 < c["flywheel_counts_per_s"] < 830000
    assert c["speed_quantization_rad_s_at_1ms"] > c["speed_quantization_rad_s_at_10ms"] > c["speed_quantization_rad_s_at_20ms"] > 0


def test_bom_and_tables_exist():
    rows = list(csv.DictReader((ELEC / "electrical_BOM_v1.csv").open(encoding="utf-8")))
    assert len(rows) >= 60
    for name in [
        "power_budget.csv",
        "protection_schedule.csv",
        "io_map.csv",
        "cable_schedule.csv",
        "electrical_BOM_v1.xlsx",
    ]:
        assert (ELEC / name).stat().st_size > 0
    io_text = (ELEC / "io_map.csv").read_text(encoding="utf-8")
    for token in ["AS5047P", "ICM-42688-P", "FDCAN", "CANopen"]:
        assert token in io_text


def test_six_sheets_have_png_svg_pdf():
    pngs = sorted(SCHEMA.glob("CMG-EL-*电路原理图*.png"))
    pdfs = sorted(SCHEMA.glob("CMG-EL-*电路原理图*.pdf"))
    assert len(pngs) == 5
    assert len(pdfs) == 5
    for p in pngs:
        assert p.stat().st_size > 50_000
    names = " ".join(p.name for p in pngs)
    for token in ["02A", "02B", "02C", "03_", "04_"]:
        assert token in names
    blocks = sorted((SCHEMA / "block_diagrams").glob("CMG-EL-*.png"))
    assert len(blocks) == 6


def test_docs_and_memory_note_exist():
    assert (ROOT / "docs" / "electrical_system.md").read_text(encoding="utf-8").strip()
    assert (ELEC / "README.md").read_text(encoding="utf-8").strip()
    assert (SCHEMA / "_drawing_spec.md").read_text(encoding="utf-8").strip()


def test_kicad_final_schematic_and_erc_clean():
    kicad = ELEC / "kicad"
    for name in ["CMG_Controller.kicad_sch", "CMG_Controller.net", "CMG_Controller.pdf", "erc.rpt", "README.md"]:
        assert (kicad / name).stat().st_size > 0
    report = (kicad / "erc.rpt").read_text(encoding="utf-8")
    assert "Errors 0  Warnings 0" in report
    net = (kicad / "CMG_Controller.net").read_text(encoding="utf-8")
    for token in ["VCAP1", "VCAP2", "CAN1_H", "CAN1_L", "DRV1_EN", "STO_MON"]:
        assert token in net
