"""Algorithmic Complexity & VLSI Performance Benchmarking."""
import time
import random
from algorithms.merge_sort import merge_sort
from algorithms.emergency_heap import priority_order


def run_complexity_benchmark(sizes=(100, 500, 1000, 2500, 5000)):
    """
    Measure execution latency (in milliseconds) across synthetic dataset sizes N
    for Hash Lookup O(1), Linear Search O(n), Max-Heap Queue O(n log n),
    and Merge Sort O(n log n).
    """
    results = []
    if not sizes:
        return results

    rng = random.Random(42)
    for raw_n in sizes:
        n = int(raw_n)
        if n <= 0:
            continue

        records = [
            {
                "patient_id": f"P{i:05d}",
                "priority": rng.randint(1, 100),
                "created_at": f"2026-12-04 10:{i % 60:02d}",
            }
            for i in range(n)
        ]
        target_id = f"P{n - 1:05d}"

        # Linear search O(n)
        t0 = time.perf_counter()
        _ = next((r for r in records if r["patient_id"] == target_id), None)
        linear_ms = (time.perf_counter() - t0) * 1000

        # Hash table lookup O(1)
        index = {r["patient_id"]: r for r in records}
        t0 = time.perf_counter()
        _ = index.get(target_id)
        hash_ms = (time.perf_counter() - t0) * 1000

        # Max-Heap priority ordering O(n log n)
        t0 = time.perf_counter()
        _ = priority_order(records)
        heap_ms = (time.perf_counter() - t0) * 1000

        # Merge Sort O(n log n)
        t0 = time.perf_counter()
        _ = merge_sort(records, key=lambda x: x["priority"])
        sort_ms = (time.perf_counter() - t0) * 1000

        results.append({
            "Dataset Size (N)": n,
            "Hash Lookup O(1) [ms]": round(hash_ms, 5),
            "Linear Search O(n) [ms]": round(linear_ms, 5),
            "Max-Heap Queue [ms]": round(heap_ms, 3),
            "Merge Sort O(n log n) [ms]": round(sort_ms, 3),
        })

    return results
