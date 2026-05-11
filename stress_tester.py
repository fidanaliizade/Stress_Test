#!/usr/bin/env python3
"""
stress_tester.py — System Hardware Stress Test Tool
====================================================

Tests three hardware subsystems:
    1. CPU   — multiprocessing workers doing sqrt / matrix / prime tasks
    2. RAM   — allocate, write, and read back large numpy arrays
    3. Disk  — write then read a large temporary file

Works on Windows, Linux, and macOS.

Usage:
    python3 stress_tester.py

Dependencies:
    pip install psutil numpy
"""

# ── Standard library ──────────────────────────────────────────────────────
import gc
import math
import multiprocessing
import os
import random
import sys
import threading
import time

# ── Third-party ───────────────────────────────────────────────────────────
import numpy as np
import psutil

# ─────────────────────────────────────────────────────────────────────────
# DEFAULT CONFIGURATION
# Change these values to make tests shorter/longer or use more/less memory.
# ─────────────────────────────────────────────────────────────────────────
CPU_DURATION   = 30     # seconds to run CPU test
CPU_WORKERS    = None   # None = use ALL logical CPU cores
RAM_TARGET_GB  = 3.0    # how much RAM to allocate (gigabytes)
RAM_CHUNK_MB   = 100    # allocate in these sized chunks (megabytes)
DISK_SIZE_MB   = 500    # total temporary file size (megabytes)
DISK_CHUNK_MB  = 1      # write / read in these sized chunks (megabytes)

# ─────────────────────────────────────────────────────────────────────────
# DISPLAY HELPERS
# ─────────────────────────────────────────────────────────────────────────

LINE = "─" * 56


def _banner(title: str) -> None:
    """Print a prominent section banner."""
    print()
    print("╔" + "═" * 56 + "╗")
    print(f"║  {title:<54}║")
    print("╚" + "═" * 56 + "╝")


def _section(label: str) -> None:
    """Print a sub-section header."""
    print(f"\n  ── {label} {'─' * (51 - len(label))}")


def _result_row(label: str, value: str) -> None:
    """Print one results table row."""
    print(f"  {label:<28}  {value}")


def _progress(current: int, total: int, prefix: str = "", bar_width: int = 36) -> None:
    """
    Print an in-place progress bar using carriage return.
    Overwrites the current line — call print() after the loop to move on.

        [████████████░░░░░░░░░░] 55.0%  (275/500)
    """
    pct    = current / max(total, 1)
    filled = int(bar_width * pct)
    bar    = "█" * filled + "░" * (bar_width - filled)
    line   = f"\r  {prefix:<8} [{bar}] {pct * 100:5.1f}%  ({current}/{total})"
    print(line, end="", flush=True)


# ─────────────────────────────────────────────────────────────────────────
# MODULE 1 — CPU STRESS TEST
# ─────────────────────────────────────────────────────────────────────────

def _find_primes(limit: int) -> list:
    """
    Find all prime numbers up to `limit` using trial division.

    This is intentionally CPU-intensive pure-Python code — no shortcuts.
    Each call to this function exercises the integer arithmetic pipeline.

    For limit=10 000 this takes roughly 0.01–0.05 s per call in CPython.
    """
    primes = []
    for n in range(2, limit + 1):
        is_prime = True
        ceiling  = int(n ** 0.5) + 1   # only need to check up to sqrt(n)
        for divisor in range(2, ceiling):
            if n % divisor == 0:
                is_prime = False
                break
        if is_prime:
            primes.append(n)
    return primes


def _cpu_worker(worker_id: int, duration: float, result_queue) -> None:
    """
    Worker PROCESS (not thread): runs a mixed CPU workload until `duration`
    seconds have passed, then reports the total iteration count.

    Each iteration does three tasks:
        1. 100 × math.sqrt   — stresses the FPU
        2. 96×96 matrix dot  — stresses cache and SIMD via numpy/BLAS
        3. Primes up to 10k  — stresses integer pipeline

    We force numpy to use a single thread per worker so each process
    occupies exactly one CPU core.
    """
    # Prevent numpy from spawning extra threads inside each worker process
    os.environ["OMP_NUM_THREADS"]     = "1"
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["MKL_NUM_THREADS"]     = "1"

    ops      = 0
    end_time = time.monotonic() + duration

    while time.monotonic() < end_time:
        # ── Task 1: 100 square-root operations ──────────────────────────
        for _ in range(100):
            math.sqrt(random.random() * 1_000_000 + 1.0)

        # ── Task 2: 96×96 random matrix multiplication ──────────────────
        a = np.random.rand(96, 96)
        b = np.random.rand(96, 96)
        np.dot(a, b)

        # ── Task 3: Trial-division prime search up to 10,000 ────────────
        _find_primes(10_000)

        ops += 1   # one "operation" = all three tasks above completed once

    result_queue.put(ops)


def _cpu_monitor(readings: list, stop_event: threading.Event,
                 start_ref: list, interval: float = 2.0) -> None:
    """
    Daemon THREAD: samples overall CPU usage every `interval` seconds
    and appends each reading to `readings`.

    psutil.cpu_percent(interval=N) blocks for N seconds and returns the
    fraction of CPU time used across ALL cores during that window.
    The first call is discarded because it always returns 0.0.
    """
    psutil.cpu_percent()   # discard the first always-zero reading
    while not stop_event.is_set():
        pct     = psutil.cpu_percent(interval=interval)
        elapsed = time.monotonic() - start_ref[0]
        readings.append(pct)
        print(f"  [{elapsed:6.1f}s]  System CPU: {pct:5.1f}%", flush=True)


def run_cpu_test(duration: float = CPU_DURATION,
                 n_workers: int  = CPU_WORKERS) -> None:
    """
    Run the CPU stress test.

    Spawns N worker PROCESSES (default: all logical cores) each running
    an infinite loop of sqrt / matrix-dot / prime-finding. A monitor
    thread prints CPU usage every 2 seconds from the main process.

    Parameters
    ----------
    duration  : how many seconds to run [default: 30]
    n_workers : number of parallel worker processes [default: all cores]
    """
    if n_workers is None:
        n_workers = multiprocessing.cpu_count()

    _banner(f"MODULE 1 — CPU STRESS TEST")
    print(f"  Workers   : {n_workers}  (logical cores available: {multiprocessing.cpu_count()})")
    print(f"  Duration  : {duration} seconds")
    print(f"  Tasks/iter: sqrt×100  |  96×96 matrix dot  |  primes up to 10 000")

    # ── Set up result collection ─────────────────────────────────────────
    result_q = multiprocessing.Queue()
    workers  = []

    for i in range(n_workers):
        p = multiprocessing.Process(
            target=_cpu_worker,
            args=(i, duration, result_q),
            daemon=True,    # auto-killed if main process exits
        )
        workers.append(p)

    # ── Set up CPU monitor thread ────────────────────────────────────────
    readings    = []
    stop_evt    = threading.Event()
    start_ref   = [time.monotonic()]   # mutable container so thread can read it

    monitor = threading.Thread(
        target=_cpu_monitor,
        args=(readings, stop_evt, start_ref, 2.0),
        daemon=True,
    )

    # ── Start everything ─────────────────────────────────────────────────
    print(f"\n  Spawning {n_workers} worker processes ...\n")
    t0 = time.monotonic()
    start_ref[0] = t0

    for p in workers:
        p.start()

    monitor.start()

    # Wait for all workers to finish (they self-terminate after `duration`)
    for p in workers:
        p.join()

    # Signal monitor to stop and wait briefly for its last print
    stop_evt.set()
    monitor.join(timeout=3)

    total_time = time.monotonic() - t0
    total_ops  = sum(result_q.get() for _ in range(n_workers))

    # ── Print results ────────────────────────────────────────────────────
    _section("RESULTS")
    if readings:
        avg_cpu  = sum(readings) / len(readings)
        peak_cpu = max(readings)
        _result_row("Average CPU usage",  f"{avg_cpu:.1f}%")
        _result_row("Peak CPU usage",     f"{peak_cpu:.1f}%")
    _result_row("Total iterations",       f"{total_ops:,}  (across {n_workers} workers)")
    _result_row("Iterations / worker",    f"{total_ops // n_workers:,}")
    _result_row("Total elapsed time",     f"{total_time:.1f} s")


# ─────────────────────────────────────────────────────────────────────────
# MODULE 2 — RAM STRESS TEST
# ─────────────────────────────────────────────────────────────────────────

def run_ram_test(target_gb: float = RAM_TARGET_GB,
                 chunk_mb:  int   = RAM_CHUNK_MB) -> None:
    """
    Run the RAM stress test.

    Phase 1 — Allocate:
        Allocates `chunk_mb` MB chunks of float64 numpy arrays filled with
        random values. Measures allocation + write speed per chunk.

    Phase 2 — Read back:
        Sums every chunk (forces full memory read). Measures read speed.

    Phase 3 — Free:
        Deletes all arrays and calls gc.collect() to return memory to OS.

    Parameters
    ----------
    target_gb : total RAM to allocate in gigabytes [default: 1.0]
    chunk_mb  : size of each allocation step in megabytes [default: 100]
    """
    target_mb   = int(target_gb * 1024)
    n_chunks    = max(target_mb // chunk_mb, 1)
    # float64 is 8 bytes → chunk_mb * 1024*1024 / 8 = number of float64 elements
    chunk_elems = chunk_mb * 1024 * 1024 // 8

    _banner("MODULE 2 — RAM STRESS TEST")

    # Safety check: warn if requested allocation > 80% of available RAM
    avail_mb = psutil.virtual_memory().available // (1024 * 1024)
    total_mb = psutil.virtual_memory().total     // (1024 * 1024)
    print(f"  Target     : {target_mb} MB  ({target_gb:.1f} GB)")
    print(f"  Chunk size : {chunk_mb} MB  ×  {n_chunks} chunks")
    print(f"  Total RAM  : {total_mb} MB  |  Available: {avail_mb} MB")

    if target_mb > avail_mb * 0.8:
        print(f"\n  WARNING: Requested {target_mb} MB but only {avail_mb} MB available.")
        print(f"  Reducing target to 70% of available RAM ({int(avail_mb * 0.7)} MB).")
        target_mb   = int(avail_mb * 0.7)
        n_chunks    = max(target_mb // chunk_mb, 1)

    chunks      = []
    alloc_times = []

    # ── Phase 1: Allocate ────────────────────────────────────────────────
    _section("Phase 1: Allocating and writing random data")
    print()

    for i in range(n_chunks):
        prefix = f"Chunk {i+1:3d}/{n_chunks}"
        print(f"  {prefix}: ", end="", flush=True)

        t0  = time.perf_counter()
        # np.random.rand fills the array with random floats — this WRITES to every byte
        arr = np.random.rand(chunk_elems)
        t1  = time.perf_counter()

        elapsed = t1 - t0
        speed   = chunk_mb / max(elapsed, 1e-9)
        alloc_times.append(elapsed)
        chunks.append(arr)

        mem_pct = psutil.virtual_memory().percent
        print(f"OK  {speed:6.0f} MB/s  |  RAM used: {mem_pct:.1f}%")

    total_alloc_s   = sum(alloc_times)
    avg_alloc_speed = target_mb / max(total_alloc_s, 1e-9)
    print(f"\n  Total allocated: {target_mb} MB  in {total_alloc_s:.2f} s"
          f"  ({avg_alloc_speed:.1f} MB/s avg)")

    # ── Phase 2: Read back ───────────────────────────────────────────────
    _section("Phase 2: Reading back all chunks")
    total_sum = 0.0
    t0 = time.perf_counter()

    for i, arr in enumerate(chunks):
        # np.sum() reads every element in the array — measures true read speed
        total_sum += float(np.sum(arr))
        _progress(i + 1, n_chunks, prefix="Reading")

    t1          = time.perf_counter()
    read_time   = t1 - t0
    read_speed  = target_mb / max(read_time, 1e-9)
    print()   # move off the progress bar line
    print(f"  Read {target_mb} MB in {read_time:.2f} s  ({read_speed:.1f} MB/s)")
    print(f"  Checksum (sum of all values): {total_sum:.4e}")

    # ── Phase 3: Free memory ─────────────────────────────────────────────
    _section("Phase 3: Freeing memory")
    before_pct = psutil.virtual_memory().percent
    del chunks
    gc.collect()
    after_pct  = psutil.virtual_memory().percent
    print(f"  Memory freed.  RAM usage: {before_pct:.1f}% → {after_pct:.1f}%")

    # ── Results ──────────────────────────────────────────────────────────
    _section("RESULTS")
    _result_row("Total allocated",    f"{target_mb} MB  ({target_mb/1024:.2f} GB)")
    _result_row("Alloc / write speed", f"{avg_alloc_speed:.1f} MB/s  (avg over chunks)")
    _result_row("Read-back speed",    f"{read_speed:.1f} MB/s")
    _result_row("Alloc time",         f"{total_alloc_s:.2f} s")
    _result_row("Read time",          f"{read_time:.2f} s")


# ─────────────────────────────────────────────────────────────────────────
# MODULE 3 — DISK I/O STRESS TEST
# ─────────────────────────────────────────────────────────────────────────

def run_disk_test(size_mb:  int = DISK_SIZE_MB,
                  chunk_mb: int = DISK_CHUNK_MB) -> None:
    """
    Run the Disk I/O stress test.

    Phase 1 — Write:
        Writes a temporary binary file of `size_mb` MB in `chunk_mb` MB
        chunks. Uses unbuffered I/O (buffering=0) so Python's buffer does
        not hide the true disk write speed.

    Phase 2 — Read:
        Reads the entire file back in `chunk_mb` MB chunks.

    Phase 3 — Delete:
        Deletes the temporary file (inside a finally block so it always runs,
        even if the test is interrupted by Ctrl+C).

    Parameters
    ----------
    size_mb  : total file size in megabytes [default: 500]
    chunk_mb : chunk size in megabytes [default: 1]
    """
    chunk_bytes = chunk_mb * 1024 * 1024
    n_chunks    = size_mb // chunk_mb

    # Place temp file next to this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    tmp_path   = os.path.join(script_dir, ".stress_test_disk.tmp")

    _banner("MODULE 3 — DISK I/O STRESS TEST")

    # Check available disk space
    disk_info  = psutil.disk_usage(script_dir)
    free_mb    = disk_info.free // (1024 * 1024)
    print(f"  File size  : {size_mb} MB  (chunk: {chunk_mb} MB × {n_chunks})")
    print(f"  Temp file  : {tmp_path}")
    print(f"  Free disk  : {free_mb} MB")

    if size_mb > free_mb * 0.9:
        print(f"\n  ERROR: Not enough free disk space!")
        print(f"  Need {size_mb} MB but only {free_mb} MB available.")
        print(f"  Reduce DISK_SIZE_MB at the top of the file and retry.")
        return

    # Pre-generate one chunk of random bytes ONCE.
    # We reuse it for every write to avoid random-number-generation time
    # contaminating the disk speed measurement.
    print(f"\n  Pre-generating {chunk_mb} MB random chunk ...", flush=True)
    chunk_data = os.urandom(chunk_bytes)

    write_speed = 0.0
    read_speed  = 0.0
    write_time  = 0.0
    read_time   = 0.0

    try:
        # ── Phase 1: Write ───────────────────────────────────────────────
        _section("Phase 1: Writing to disk")
        print()

        t0 = time.perf_counter()
        # buffering=0 → unbuffered I/O, bypasses Python's internal buffer.
        # This forces every write() call to reach the OS immediately.
        with open(tmp_path, "wb", buffering=0) as f:
            for i in range(n_chunks):
                f.write(chunk_data)
                _progress(i + 1, n_chunks, prefix="Writing")
        t1 = time.perf_counter()

        write_time  = t1 - t0
        write_speed = size_mb / max(write_time, 1e-9)
        print()   # move off progress bar line
        print(f"  Wrote {size_mb} MB in {write_time:.2f} s  "
              f"({write_speed:.1f} MB/s)")

        # ── Phase 2: Read ────────────────────────────────────────────────
        _section("Phase 2: Reading from disk")
        print()

        bytes_read = 0
        i          = 0
        t0 = time.perf_counter()

        with open(tmp_path, "rb", buffering=0) as f:
            while True:
                block = f.read(chunk_bytes)
                if not block:
                    break
                bytes_read += len(block)
                i          += 1
                _progress(i, n_chunks, prefix="Reading")

        t1 = time.perf_counter()

        read_time  = t1 - t0
        read_mb    = bytes_read // (1024 * 1024)
        read_speed = read_mb / max(read_time, 1e-9)
        print()
        print(f"  Read {read_mb} MB in {read_time:.2f} s  ({read_speed:.1f} MB/s)")

    finally:
        # ── Phase 3: Cleanup — runs even on Ctrl+C ───────────────────────
        _section("Phase 3: Cleanup")
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
            print(f"  Temp file deleted: {tmp_path}")

    # ── Results ──────────────────────────────────────────────────────────
    _section("RESULTS")
    _result_row("File size",       f"{size_mb} MB")
    _result_row("Write speed",     f"{write_speed:.1f} MB/s")
    _result_row("Read speed",      f"{read_speed:.1f} MB/s")
    _result_row("Write time",      f"{write_time:.2f} s")
    _result_row("Read time",       f"{read_time:.2f} s")
    _result_row("Total I/O time",  f"{write_time + read_time:.2f} s")


# ─────────────────────────────────────────────────────────────────────────
# MAIN MENU
# ─────────────────────────────────────────────────────────────────────────

def _system_info_line() -> str:
    """Build a one-line system summary for the menu header."""
    cores = multiprocessing.cpu_count()
    ram   = psutil.virtual_memory().total / 1024 ** 3
    return f"Cores: {cores}   RAM: {ram:.1f} GB   Python {sys.version.split()[0]}"


def main_menu() -> None:
    """
    Display the main menu and dispatch to the selected test.
    Loops until the user chooses to exit.
    """
    while True:
        info = _system_info_line()
        print()
        print("╔" + "═" * 56 + "╗")
        print("║" + "  SYSTEM STRESS TESTER v1.0".center(56) + "║")
        print("║" + f"  {info}".ljust(56) + "║")
        print("╠" + "═" * 56 + "╣")
        print("║" + "  [1]  CPU Stress Test".ljust(56) + "║")
        print("║" + "  [2]  RAM Stress Test".ljust(56) + "║")
        print("║" + "  [3]  Disk I/O Stress Test".ljust(56) + "║")
        print("║" + "  [4]  Run All Tests".ljust(56) + "║")
        print("║" + "  [0]  Exit".ljust(56) + "║")
        print("╚" + "═" * 56 + "╝")

        try:
            choice = input("  Select test [0-4]: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n  Interrupted. Goodbye!")
            sys.exit(0)

        if choice == "1":
            run_cpu_test()
        elif choice == "2":
            run_ram_test()
        elif choice == "3":
            run_disk_test()
        elif choice == "4":
            print("\n  Running ALL tests in sequence ...\n")
            run_cpu_test()
            run_ram_test()
            run_disk_test()
            print("\n  All tests complete.")
        elif choice == "0":
            print("  Goodbye!")
            sys.exit(0)
        else:
            print("  Invalid choice. Please enter 0, 1, 2, 3, or 4.")

        input("\n  Press ENTER to return to menu ...")


# ─────────────────────────────────────────────────────────────────────────
# ENTRY POINT
# The `if __name__ == '__main__'` guard is REQUIRED on Windows.
# Without it, every spawned worker process would try to run the menu
# again, causing infinite process spawning.
# ─────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    multiprocessing.freeze_support()   # needed for frozen executables (e.g. PyInstaller)
    main_menu()
