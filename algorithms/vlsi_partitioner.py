"""VLSI Kernighan-Lin (KL) Bi-Partitioning for Hospital Department Netlist."""

def kernighan_lin_partition(nodes, weighted_edges):
    unique_nodes = list(dict.fromkeys(nodes))
    mid = len(unique_nodes) // 2
    part_a = set(unique_nodes[:mid])
    part_b = set(unique_nodes[mid:])

    def cut_cost(a_set, b_set):
        cost = 0
        for u, v, w in weighted_edges:
            if (u in a_set and v in b_set) or (u in b_set and v in a_set):
                cost += w
        return cost

    initial_cut = cut_cost(part_a, part_b)

    improved = True
    while improved:
        improved = False
        best_gain = 0
        best_pair = None
        current_cut = cut_cost(part_a, part_b)

        for u in list(part_a):
            for v in list(part_b):
                new_a = (part_a - {u}) | {v}
                new_b = (part_b - {v}) | {u}
                new_cut = cut_cost(new_a, new_b)
                gain = current_cut - new_cut
                if gain > best_gain:
                    best_gain = gain
                    best_pair = (u, v)

        if best_pair:
            u, v = best_pair
            part_a.remove(u)
            part_a.add(v)
            part_b.remove(v)
            part_b.add(u)
            improved = True

    final_cut = cut_cost(part_a, part_b)
    return {
        "cluster_a": sorted(part_a),
        "cluster_b": sorted(part_b),
        "initial_cut_size": initial_cut,
        "optimized_cut_size": final_cut
    }
    