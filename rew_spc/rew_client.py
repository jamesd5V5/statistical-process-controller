"""Minimal Room EQ Wizard 5.40+ REST client (same behaviour as rew-iqc)."""

from __future__ import annotations

import base64
import struct
from typing import Dict, Tuple

import numpy as np
import requests


class REWClient:
    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()

    def _get(self, path: str, **params):
        url = f"{self.base}{path}"
        r = self.session.get(url, params=params, timeout=self.timeout)
        r.raise_for_status()
        return r.json() if r.content else None

    def ping(self) -> bool:
        try:
            self._get("/application/commands")
            return True
        except Exception:
            return False

    def list_measurements(self) -> Dict:
        return self._get("/measurements") or {}

    def get_selected_uuid(self) -> str:
        raw = self._get("/measurements/selected-uuid")
        if isinstance(raw, str):
            return raw.strip('"')
        return str(raw)

    def get_frequency_response(
        self,
        id_or_uuid: str,
        smoothing: str,
        ppo: int,
        unit: str = "SPL",
    ) -> Tuple[np.ndarray, np.ndarray]:
        params = {"smoothing": smoothing, "ppo": ppo, "unit": unit}
        data = self._get(
            f"/measurements/{id_or_uuid}/frequency-response", **params
        )
        mag_key = "magnitude" if data and "magnitude" in data else "magnitudes"
        mag = self._decode_base64_floats(data.get(mag_key, ""))
        start_freq = data["startFreq"]
        if data.get("ppo"):
            n = len(mag)
            ratio = 2.0 ** (1.0 / data["ppo"])
            freq = start_freq * (ratio ** np.arange(n))
        elif data.get("freqStep"):
            freq = start_freq + data["freqStep"] * np.arange(len(mag))
        else:
            freq = start_freq * (2.0 ** (np.arange(len(mag)) / ppo))
        return freq, mag

    @staticmethod
    def _decode_base64_floats(b64: str) -> np.ndarray:
        if not b64:
            return np.array([], dtype=np.float32)
        raw = base64.b64decode(b64)
        count = len(raw) // 4
        return np.array(struct.unpack(f">{count}f", raw), dtype=np.float32)
