"""Max-priority queue helper built on Python's min-heap heapq."""
import heapq

def priority_order(records):
    """Return records ordered by descending demo priority, then insertion time.

    Each record is a mapping with priority and created_at keys.
    This is a software demonstration only, not a clinical triage algorithm.
    """
    heap = []
    for index, record in enumerate(records):
        heapq.heappush(heap, (-int(record["priority"]), str(record.get("created_at","")), index, record))
    ordered = []
    while heap:
        ordered.append(heapq.heappop(heap)[-1])
    return ordered
