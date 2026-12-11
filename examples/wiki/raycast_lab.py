"""Educational grid raycaster, independent of the native Mode 7 renderer."""

import math

GRID = (
    '11111111',
    '10000001',
    '10110001',
    '10000101',
    '10000101',
    '10000001',
    '11111111',
)


def solid(x, y):
    return not (0 <= x < len(GRID[0]) and 0 <= y < len(GRID)) or GRID[y][x] == '1'


def cast(x, y, angle):
    # Grid DDA: distances are in map cells; input position must be empty.
    dx, dy = math.cos(angle), math.sin(angle)
    ix, iy = math.floor(x), math.floor(y)
    if solid(ix, iy):
        return 0.0, 0
    sx = 1 if dx > 0 else -1
    sy = 1 if dy > 0 else -1
    ddx = abs(1 / dx) if abs(dx) > 1e-12 else math.inf
    ddy = abs(1 / dy) if abs(dy) > 1e-12 else math.inf
    tx = (ix + 1 - x if sx > 0 else x - ix) * ddx if math.isfinite(ddx) else math.inf
    ty = (iy + 1 - y if sy > 0 else y - iy) * ddy if math.isfinite(ddy) else math.inf
    for _ in range(32):
        if tx < ty:
            dist = tx
            tx += ddx
            ix += sx
            side = 0
        else:
            dist = ty
            ty += ddy
            iy += sy
            side = 1
        if solid(ix, iy):
            return dist, side
    return 32.0, 0


def main():
    import py16

    x, y, a = 1.5, 1.5, 0.0

    def update():
        nonlocal x, y, a
        a += (int(py16.btn('right')) - int(py16.btn('left'))) * 0.04
        speed = (int(py16.btn('up')) - int(py16.btn('down'))) * 0.05
        nx, ny = x + speed * math.cos(a), y + speed * math.sin(a)
        if not solid(math.floor(nx), math.floor(y)):
            x = nx
        if not solid(math.floor(x), math.floor(ny)):
            y = ny

    def draw():
        py16.cls(1)
        py16.rectfill(0, 112, 256, 112, 5)
        for col in range(64):
            offset = (col / 63 - 0.5) * math.pi / 3
            dist, side = cast(x, y, a + offset)
            depth = max(0.05, dist * math.cos(offset))
            h = min(224, int(140 / depth))
            py16.rectfill(col * 4, (224 - h) // 2, 4, h, 6 if side else 13)
        py16.text('ARROWS: TURN / WALK', 4, 4, 7)

    py16.run(update, draw)


if __name__ == '__main__':
    main()
