"""Compare a measured frequency response to a reference curve."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

import numpy as np

from rew_spc.constants import VIOLATION_SAMPLE_LIMIT
from rew_spc.reference import ReferenceCurve


def compare_to_reference(
    meas_freq: np.ndarray,
    meas_mag: np.ndarray,
    ref: ReferenceCurve,
) -> Tuple[str, Dict[str, Any]]:
    """Return status ('Pass' or 'Fail') and a JSON-serializable detail dict."""
    f_lo, f_hi = ref.freq_range_hz
    idx = (meas_freq >= f_lo) & (meas_freq <= f_hi) & np.isfinite(meas_mag)
    f = meas_freq[idx].astype(np.float64)
    m = meas_mag[idx].astype(np.float64)
    if f.size == 0:
        return "Fail", {
            "status": "Fail",
            "reason": "no_measurement_points_in_freq_range",
            "freq_range_hz": [f_lo, f_hi],
        }

    ref_mag = np.interp(f, ref.freq_hz, ref.magnitude_db)
    delta = m - ref_mag
    abs_dev = np.abs(delta)
    worst_i = int(np.argmax(abs_dev))
    worst_db = float(abs_dev[worst_i])
    tol = ref.tolerance_db
    fail_mask = abs_dev > tol

    violations: List[Dict[str, float]] = []
    if np.any(fail_mask):
        for i in np.where(fail_mask)[0][:VIOLATION_SAMPLE_LIMIT]:
            violations.append(
                {
                    "freq_hz": float(f[i]),
                    "measurement_db": float(m[i]),
                    "reference_db": float(ref_mag[i]),
                    "delta_db": float(delta[i]),
                }
            )

    status = "Fail" if worst_db > tol else "Pass"
    detail: Dict[str, Any] = {
        "status": status,
        "tolerance_db": tol,
        "eval_range_hz": [f_lo, f_hi],
        "points_evaluated": int(f.size),
        "max_abs_deviation_db": worst_db,
        "worst_freq_hz": float(f[worst_i]),
        "violation_count": int(np.sum(fail_mask)),
        "violations_sample": violations,
    }
    return status, detail
