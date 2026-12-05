from collections import deque

def lee_maze_route(grid, start, end):
    rows, cols = len(grid), len(grid[0])
    sr, sc = start
    er, ec = end

    if grid[sr][sc] == 1 or grid[er][ec] == 1:
        return {"path": [], "explored": [], "distance": -1}

    dist = [[-1] * cols for _ in range(rows)]
    dist[sr][sc] = 0
    queue = deque([(sr, sc)])
    explored = []
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    found = False

    while queue:
        r, c = queue.popleft()
        explored.append((r, c))
        if (r, c) == (er, ec):
            found = True
            break
        for dr, dc in directions:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and grid[nr][nc] == 0 and dist[nr][nc] == -1:
                dist[nr][nc] = dist[r][c] + 1
                queue.append((nr, nc))

    if not found:
        return {"path": [], "explored": explored, "distance": -1}

    path = [(er, ec)]
    cr, cc = er, ec
    while (cr, cc) != (sr, sc):
        for dr, dc in directions:
            pr, pc = cr + dr, cc + dc
            if 0 <= pr < rows and 0 <= pc < cols and dist[pr][pc] == dist[cr][cc] - 1:
                path.append((pr, pc))
                cr, cc = pr, pc
                break
    path.reverse()
    return {"path": path, "explored": explored, "distance": len(path) - 1}