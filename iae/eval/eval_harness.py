from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

from iae.contracts.coreops_schema import CoreOpsPayload

REQUIRED_ARTIFACTS = [
    "input.png",
    "normalized.png",
    "perception.json",
    "contours.png",
    "dims.json",
    "context.json",
    "coreops.json",
    "model.stl",
    "state.json",
    "events.log",
    "report.json",
    "assistant_response.json",
]


def _check_case(case_dir: Path) -> Dict:
    result = {"case": case_dir.name, "status": "pass", "details": []}
    for name in REQUIRED_ARTIFACTS:
        path = case_dir / name
        if not path.exists():
            result["status"] = "fail"
            result["details"].append(f"missing {name}")
    coreops_path = case_dir / "coreops.json"
    if coreops_path.exists():
        try:
            CoreOpsPayload.model_validate_json(coreops_path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            result["status"] = "fail"
            result["details"].append(f"coreops invalid: {exc}")
    stl_path = case_dir / "model.stl"
    if stl_path.exists() and stl_path.stat().st_size <= 0:
        result["status"] = "fail"
        result["details"].append("model.stl empty")
    return result


def run_eval(eval_root: Path | None = None) -> Dict:
    root = eval_root or Path(__file__).resolve().parents[2] / "data" / "eval_set"
    report = {"root": str(root), "cases": []}
    if not root.exists():
        report["error"] = "eval_set not found"
        return report
    cases = [p for p in root.iterdir() if p.is_dir()]
    for case in cases:
        report["cases"].append(_check_case(case))
    report_path = root / "eval_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    out = run_eval()
    print(json.dumps(out, indent=2, ensure_ascii=False))
