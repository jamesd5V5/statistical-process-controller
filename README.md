# Statistical Process Controller (SPC)

Small Python tool that talks to **Room EQ Wizard (REW)** over its local REST API, saves a **reference** frequency-response curve as JSON, and **checks** new measurements against that reference. If any in-range frequency sample differs from the reference by more than the allowed tolerance (default **3 dB**), the run is a **Fail**.

## Prerequisites

- **REW 5.40+** running with the HTTP API enabled (see REW Preferences → API). Default URL: `http://127.0.0.1:4735`.
- **Python 3.10+** recommended.
- Dependencies:

```bash
pip install -r requirements.txt
```

## How to run

From this folder (`statistical-process-controller`):

```bash
python spc.py <subcommand> [options]
```

Equivalent:

```bash
python -m rew_spc <subcommand> [options]
```

Global options apply **before** the subcommand name.

---

## Global options

These work with **every** subcommand:

| Option | Default | Description |
|--------|---------|-------------|
| `--host` | `http://127.0.0.1` | REW API base URL (scheme + host; no trailing path). |
| `--port` | `4735` | REW API port (combined with `--host` as `host:port`). |

Example:

```bash
python spc.py --host http://localhost --port 4735 check --reference my_ref.json
```

---

## Command: `capture-reference`

Exports the **current** REW measurement’s SPL frequency response to a JSON file you can use as the golden reference for later checks.

```bash
python spc.py capture-reference --output reference.json
```

### `capture-reference` arguments

| Argument | Required | Default | Description |
|----------|----------|---------|-------------|
| `--output` / `-o` | **Yes** | — | Path to write the reference JSON (e.g. `reference.json`). |
| `--measurement` / `-m` | No | Selected measurement in REW | Measurement index (`1`, `2`, …) or UUID string. |
| `--smoothing` | No | `1/12` | REW smoothing string passed to the API (e.g. `1/6`, `1/3`). |
| `--ppo` | No | `48` | Points per octave for the frequency response request. |
| `--unit` | No | `SPL` | Magnitude unit for the API (typically `SPL`). |
| `--tolerance-db` | No | `3.0` | Default pass/fail tolerance in dB, stored in the JSON for `check`. |
| `--name` | No | `Reference capture` | Human-readable name stored in the JSON. |

After capture, you can edit the JSON (for example narrow `freq_range_hz`) so `check` only evaluates the band you care about.

---

## Command: `check`

Loads a reference JSON, pulls the same kind of frequency response from REW (using the reference’s `smoothing`, `ppo`, and `unit`), and compares **each** measurement sample in `freq_range_hz` to the reference (reference SPL is **linearly interpolated** onto the measurement’s frequency axis).

- **Pass**: maximum absolute deviation ≤ tolerance.  
- **Fail**: any sample exceeds the tolerance, or there are no valid points inside `freq_range_hz`.

```bash
python spc.py check --reference reference.json
```

### `check` arguments

| Argument | Required | Default | Description |
|----------|----------|---------|-------------|
| `--reference` / `-r` | **Yes** | — | Path to the reference JSON (from `capture-reference` or hand-built). |
| `--measurement` / `-m` | No | Selected measurement in REW | Which measurement to compare. |
| `--tolerance-db` | No | Value from reference JSON | Override the stored tolerance for this run only. |

**Output:** one JSON object on stdout (includes `status`, `max_abs_deviation_db`, `worst_freq_hz`, violation samples, etc.). Logs go to stderr.

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Pass |
| `1` | Fail (including “no points in evaluation range”) |
| `2` | Could not reach the REW API |

Useful in scripts or CI: `python spc.py check --reference ref.json || echo "Failed"`.

---

## Reference JSON shape

A minimal file looks like `reference.example.json`:

- `smoothing`, `ppo`, `unit` — must match how you want REW to return data during `check`.
- `freq_range_hz` — `[low_hz, high_hz]`; only samples inside this band are evaluated.
- `tolerance_db` — default ±dB envelope for Pass/Fail (unless overridden by `--tolerance-db` on `check`).
- `frequency_response.freq_hz` / `magnitude_db` — same length, monotonic frequency; capture writes full arrays.

---

## Typical workflow

1. In REW, measure a **golden** unit (or load a trusted sweep). Select that measurement if needed.
2. `python spc.py capture-reference --output reference.json`
3. For each new DUT: run or load a measurement in REW, then  
   `python spc.py check --reference reference.json`  
   (optionally `-m 2` to pick a specific slot).
