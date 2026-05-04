"""Reference curve loaded from JSON."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Dict, Tuple

import numpy as np


@dataclass(frozen=True)
class ReferenceCurve:
    name: str
    smoothing: str
    ppo: int
    unit: str
    freq_range_hz: Tuple[float, float]
    tolerance_db: float
    freq_hz: np.ndarray
    magnitude_db: np.ndarray
    raw: Dict[str, Any]

    @classmethod
    def from_json(cls, path: Path) -> ReferenceCurve:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        fr = data.get("frequency_response") or {}
        fq = np.asarray(fr.get("freq_hz") or [], dtype=np.float64)
        mag = np.asarray(fr.get("magnitude_db") or [], dtype=np.float64)
        if fq.size < 2 or mag.size != fq.size:
            raise ValueError(
                "reference.json must contain frequency_response.freq_hz and "
                "magnitude_db with equal lengths (at least 2 points)."
            )
        order = np.argsort(fq)
        fq = fq[order]
        mag = mag[order]
        rng = data.get("freq_range_hz") or [float(fq[0]), float(fq[-1])]
        if len(rng) != 2:
            raise ValueError("freq_range_hz must be [low_hz, high_hz]")
        return cls(
            name=str(data.get("name") or path.stem),
            smoothing=str(data.get("smoothing") or "1/12"),
            ppo=int(data.get("ppo") or 48),
            unit=str(data.get("unit") or "SPL"),
            freq_range_hz=(float(rng[0]), float(rng[1])),
            tolerance_db=float(data.get("tolerance_db", 3.0)),
            freq_hz=fq,
            magnitude_db=mag,
            raw=data,
        )

    def with_tolerance(self, tolerance_db: float) -> ReferenceCurve:
        return replace(self, tolerance_db=float(tolerance_db))
