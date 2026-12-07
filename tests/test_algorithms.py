"""Automated unit test suite for core DSA and VLSI optimization modules."""
from algorithms.merge_sort import merge_sort
from algorithms.department_graph import build_department_graph, bfs_order
from algorithms.emergency_heap import priority_order
from algorithms.vlsi_floorplanner import optimize_ward_floorplan
from algorithms.vlsi_maze_router import lee_maze_route
from algorithms.vlsi_partitioner import kernighan_lin_partition
from algorithms.benchmark import run_complexity_benchmark


def test_merge_sort():
    assert merge_sort([5, 1, 3]) == [1, 3, 5]


def test_bfs():
    graph = build_department_graph(["A", "B", "C"])
    assert bfs_order(graph, "A") == ["A", "B", "C"]


def test_priority_order():
    records = [
        {"priority": 2, "created_at": "b", "id": 1},
        {"priority": 5, "created_at": "a", "id": 2},
        {"priority": 3, "created_at": "c", "id": 3},
    ]
    assert [r["priority"] for r in priority_order(records)] == [5, 3, 2]


def test_lee_maze_router():
    grid = [
        [0, 0, 0],
        [1, 1, 0],
        [0, 0, 0],
    ]
    res = lee_maze_route(grid, (0, 0), (2, 0))
    assert res["distance"] == 6
    assert res["path"][0] == (0, 0) and res["path"][-1] == (2, 0)


def test_vlsi_floorplanner():
    wards = {"ER": (10, 8), "ICU": (10, 8), "Lab": (8, 6)}
    flows = {("ER", "ICU"): 10.0}
    res = optimize_ward_floorplan(wards, flows, iterations=200)
    assert res["optimized_wirelength"] <= res["initial_wirelength"]


def test_kl_partition():
    nodes = ["Emergency", "ICU", "Maternity", "Pediatrics"]
    edges = [("Emergency", "ICU", 10), ("Maternity", "Pediatrics", 9)]
    res = kernighan_lin_partition(nodes, edges)
    assert res["optimized_cut_size"] <= res["initial_cut_size"]


def test_benchmark_runner():
    bench = run_complexity_benchmark((100, 500))
    assert len(bench) == 2
    assert bench[0]["Dataset Size (N)"] == 100
