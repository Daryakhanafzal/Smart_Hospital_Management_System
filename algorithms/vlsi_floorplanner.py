import math
import random

def compute_wirelength(layout, flow_matrix):
    total_cost = 0.0
    for (u, v), weight in flow_matrix.items():
        if u in layout and v in layout:
            x1, y1, w1, h1 = layout[u]
            x2, y2, w2, h2 = layout[v]
            cx1, cy1 = x1 + w1 / 2.0, y1 + h1 / 2.0
            cx2, cy2 = x2 + w2 / 2.0, y2 + h2 / 2.0
            total_cost += (abs(cx1 - cx2) + abs(cy1 - cy2)) * weight
    return round(total_cost, 2)

def optimize_ward_floorplan(wards, flow_matrix, iterations=1200, seed=42):
    rng = random.Random(seed)
    current = {}
    cols = 2
    for idx, (name, (w, h)) in enumerate(wards.items()):
        r, c = divmod(idx, cols)
        current[name] = (c * 12, r * 10, w, h)

    initial_layout = dict(current)
    initial_cost = compute_wirelength(current, flow_matrix)
    best = dict(current)
    best_cost = initial_cost
    current_cost = initial_cost

    ward_names = list(wards.keys())
    T = 100.0
    cooling = 0.995

    for _ in range(iterations):
        candidate = dict(current)
        if len(ward_names) >= 2 and rng.random() < 0.7:
            a, b = rng.sample(ward_names, 2)
            xa, ya, wa, ha = candidate[a]
            xb, yb, wb, hb = candidate[b]
            candidate[a] = (xb, yb, wa, ha)
            candidate[b] = (xa, ya, wb, hb)
        else:
            target = rng.choice(ward_names)
            x, y, w, h = candidate[target]
            candidate[target] = (max(0, x + rng.choice([-2, 2])), max(0, y + rng.choice([-2, 2])), w, h)

        new_cost = compute_wirelength(candidate, flow_matrix)
        delta = new_cost - current_cost
        if delta < 0 or rng.random() < math.exp(-delta / max(T, 1e-5)):
            current = candidate
            current_cost = new_cost
            if new_cost < best_cost:
                best = dict(candidate)
                best_cost = new_cost
        T *= cooling

    reduction = round(((initial_cost - best_cost) / initial_cost * 100), 1) if initial_cost > 0 else 0.0
    return {
        "initial_layout": initial_layout,
        "optimized_layout": best,
        "initial_wirelength": initial_cost,
        "optimized_wirelength": best_cost,
        "reduction_pct": reduction
    }