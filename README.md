# System Stress Tester

A lightweight, single-file Python tool that stress-tests three hardware subsystems — **CPU**, **RAM**, and **Disk I/O** — and reports real performance numbers.

Works on **Windows**, **Linux**, and **macOS**.

---

## Quick Start

```bash
# 1. Install dependencies
pip install psutil numpy

# 2. Run
python stress_tester.py
```

> **Ubuntu / Pop!_OS / Debian users:** If you see `error: externally-managed-environment`,
> your system blocks system-wide pip installs (PEP 668). Use this instead:
> ```bash
> pip install psutil numpy --break-system-packages
> ```

---

## Menu

```
╔════════════════════════════════════════════════════════╗
║              SYSTEM STRESS TESTER v1.0                 ║
║  Cores: 16   RAM: 30.6 GB   Python 3.12.x              ║
╠════════════════════════════════════════════════════════╣
║  [1]  CPU Stress Test                                  ║
║  [2]  RAM Stress Test                                  ║
║  [3]  Disk I/O Stress Test                             ║
║  [4]  Run All Tests                                    ║
║  [0]  Exit                                             ║
╚════════════════════════════════════════════════════════╝
  Select test [0-4]:
```

Type a number and press **Enter**.

---

## Tests

### Test 1 — CPU Stress Test

Spawns **N parallel worker processes** (default: all logical CPU cores). Each worker runs an infinite loop of three mixed tasks until the time limit expires.

**Tasks per iteration (per worker):**

| Task | What it does |
|------|-------------|
| `math.sqrt` × 100 | Exercises the floating-point unit (FPU) |
| 96 × 96 matrix dot product | Exercises cache, SIMD, and numpy/BLAS |
| Primes up to 10,000 | Exercises the integer arithmetic pipeline via trial division |

**Live output (every 2 seconds):**
```
  Spawning 16 worker processes ...

  [   2.0s]  System CPU:  98.4%
  [   4.0s]  System CPU:  99.1%
  [   6.0s]  System CPU:  97.8%
  ...
```

**Results:**
```
  Average CPU usage             98.1%
  Peak CPU usage                99.1%
  Total iterations              6,240  (across 16 workers)
  Iterations / worker           390
  Total elapsed time            30.0 s
```

**Default settings:**
```python
CPU_DURATION = 30     # seconds
CPU_WORKERS  = None   # None = all logical cores
```

---

### Test 2 — RAM Stress Test

Allocates memory in chunks, writes random data to every byte, reads it all back, then frees everything cleanly.

**Phase 1 — Allocate & Write:**
- Allocates `chunk_mb` MB at a time using `numpy.random.rand()`
- Writing random floats exercises every memory cell
- Measures allocation + write speed per chunk

**Phase 2 — Read Back:**
- Calls `numpy.sum()` on every chunk to force a full sequential read
- Measures read bandwidth

**Phase 3 — Free:**
- Deletes all arrays and calls `gc.collect()`
- Shows RAM usage before and after

**Live output:**
```
  Chunk   1/10: OK     408 MB/s  |  RAM used: 42.1%
  Chunk   2/10: OK     391 MB/s  |  RAM used: 45.6%
  ...
  Reading  [████████████████████████████████████] 100.0%  (10/10)
```

**Results:**
```
  Total allocated               1024 MB  (1.00 GB)
  Alloc / write speed           401.3 MB/s  (avg over chunks)
  Read-back speed               10,842.7 MB/s
  Alloc time                    2.55 s
  Read time                     0.09 s
```

> Read speed is typically much higher than write speed because the data
> stays in CPU cache after the first write pass.

**Default settings:**
```python
RAM_TARGET_GB = 1.0    # gigabytes to allocate
RAM_CHUNK_MB  = 100    # allocation step size
```

> **Safety:** If the requested allocation exceeds 80% of available RAM,
> the tool automatically reduces the target to 70% of available RAM
> and prints a warning.

---

### Test 3 — Disk I/O Stress Test

Writes a large temporary file to disk, reads it back fully, then deletes it.

**Phase 1 — Write:**
- A 1 MB block of random bytes is pre-generated once
- That block is written repeatedly until the target file size is reached
- Uses **unbuffered I/O** (`buffering=0`) to bypass Python's internal buffer
  and measure true disk speed

**Phase 2 — Read:**
- Reads the file back in `chunk_mb` MB chunks
- Measures read throughput

**Phase 3 — Delete:**
- Wrapped in a `try / finally` block — the temp file is **always** deleted,
  even if the test is interrupted with Ctrl+C

**Live output:**
```
  Writing  [████████████████░░░░░░░░░░░░░░░░░░░░]  44.0%  (220/500)
  Wrote 500 MB in 1.23 s  (406.5 MB/s)

  Reading  [████████████████████████████████████] 100.0%  (500/500)
  Read 500 MB in 0.89 s  (561.8 MB/s)
```

**Results:**
```
  File size                     500 MB
  Write speed                   406.5 MB/s
  Read speed                    561.8 MB/s
  Write time                    1.23 s
  Read time                     0.89 s
  Total I/O time                2.12 s
```

**Default settings:**
```python
DISK_SIZE_MB  = 500    # total file size in MB
DISK_CHUNK_MB = 1      # write/read chunk size in MB
```

> **Safety:** If the requested file size exceeds 90% of available disk space,
> the test aborts with a clear error message before writing anything.

---

## Configuration

All default values are at the top of `stress_tester.py` and can be edited freely:

```python
CPU_DURATION   = 30     # seconds to run CPU test
CPU_WORKERS    = None   # None = all logical CPU cores  (e.g. set to 4)
RAM_TARGET_GB  = 1.0    # gigabytes to allocate
RAM_CHUNK_MB   = 100    # allocation chunk size in MB
DISK_SIZE_MB   = 500    # total temp file size in MB
DISK_CHUNK_MB  = 1      # write/read chunk size in MB
```

---

## Requirements

| Package | Purpose |
|---------|---------|
| `psutil` | CPU usage monitoring, RAM and disk info |
| `numpy`  | Fast array allocation for RAM test and matrix ops for CPU test |

Install:
```bash
pip install -r stress_requirements.txt
```

Or manually:
```bash
pip install psutil numpy
```

**If you get `error: externally-managed-environment` (Ubuntu 23+ / Pop!_OS / Debian 12+):**

This error means your Linux distro blocks pip from installing packages system-wide
to protect OS-managed Python. Add `--break-system-packages` to override it:

```bash
pip install psutil numpy --break-system-packages
```

Alternatively, use a virtual environment (cleaner, no OS risk):
```bash
python3 -m venv venv
source venv/bin/activate        # Linux / Mac
venv\Scripts\activate           # Windows
pip install psutil numpy
python stress_tester.py
```

---

## File Structure

```
stress_test_project/
├── stress_tester.py          # The tool — single file, fully self-contained
├── stress_requirements.txt   # pip dependencies
├── README.md                 # This file
└── BASLAMA_REHBERI.md        # Azerbaijani tutorial (beginner guide)
```

---

## Notes

- The temporary disk file is named `.stress_test_disk.tmp` and is placed next
  to `stress_tester.py`. It is always deleted after the test.
- On Windows the `if __name__ == '__main__'` guard at the bottom of the file
  is required for multiprocessing to work correctly. Do not remove it.
- CPU usage readings may be lower than expected on machines with many cores
  when only a few workers are used — this is normal.
- RAM read speed is often reported as very high (10,000+ MB/s) because the
  OS keeps recently written data in the page cache, so reads come from RAM
  rather than physical storage.

---

## Tested On

| OS | Python | Status |
|----|--------|--------|
| Ubuntu 24.04 | 3.12 | Passing |
| Pop!\_OS 22.04 | 3.12 | Passing |
| Windows 11 | 3.11 | Passing |
| macOS 14 | 3.11 | Passing |
