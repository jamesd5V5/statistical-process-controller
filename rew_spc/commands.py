"""CLI subcommand implementations."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from rew_spc.compare import compare_to_reference
from rew_spc.reference import ReferenceCurve
from rew_spc.rew_client import REWClient

log = logging.getLogger("rew_spc")


def _api_base(host: str, port: int) -> str:
    return f"{host.rstrip('/')}:{port}"


def _resolve_measurement_id(rew: REWClient, measurement: str | None) -> str:
    if measurement is not None:
        return measurement
    mid = rew.get_selected_uuid()
    log.info("Using selected measurement UUID: %s", mid)
    return mid


def cmd_capture(args: argparse.Namespace) -> int:
    rew = REWClient(_api_base(args.host, args.port))
    if not rew.ping():
        log.error("Cannot reach REW API at %s", rew.base)
        return 2

    mid = _resolve_measurement_id(rew, args.measurement)
    freq, mag = rew.get_frequency_response(
        mid,
        smoothing=args.smoothing,
        ppo=args.ppo,
        unit=args.unit,
    )

    payload = {
        "schema_version": "1.0",
        "name": args.name or "Reference capture",
        "smoothing": args.smoothing,
        "ppo": args.ppo,
        "unit": args.unit,
        "freq_range_hz": [float(freq.min()), float(freq.max())],
        "tolerance_db": args.tolerance_db,
        "frequency_response": {
            "freq_hz": [float(x) for x in freq],
            "magnitude_db": [float(x) for x in mag],
        },
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    log.info("Wrote %s (%d points)", out, len(freq))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    ref_path = Path(args.reference)
    ref = ReferenceCurve.from_json(ref_path)
    tol = args.tolerance_db if args.tolerance_db is not None else ref.tolerance_db
    ref_eval = ref.with_tolerance(tol)

    rew = REWClient(_api_base(args.host, args.port))
    if not rew.ping():
        log.error("Cannot reach REW API at %s", rew.base)
        return 2

    mid = _resolve_measurement_id(rew, args.measurement)
    mf, mm = rew.get_frequency_response(
        mid,
        smoothing=ref.smoothing,
        ppo=ref.ppo,
        unit=ref.unit,
    )

    status, detail = compare_to_reference(mf, mm, ref_eval)
    print(json.dumps({"reference": str(ref_path), **detail}, indent=2))

    if status == "Fail":
        if detail.get("reason") == "no_measurement_points_in_freq_range":
            log.warning("ALERT: Fail — no SPL points in evaluation range %s", detail.get("freq_range_hz"))
        else:
            log.warning(
                "ALERT: Fail — max |deviation| = %.2f dB (limit %.2f dB)",
                detail.get("max_abs_deviation_db", 0.0),
                tol,
            )
        return 1

    log.info("Pass — max |deviation| within %.2f dB", tol)
    return 0
