"""Deterministic depth-first maze, playable with the arrow keys."""
import random
W, H = 31, 25
START, EXIT = (1, 1), (W-2, H-2)


def generate(seed):
    rng = random.Random(seed)
    grid = [[1]*W for _ in range(H)]
    stack = [START]
    grid[1][1] = 0
    while stack:
        x, y = stack[-1]
        choices = [(x+dx, y+dy) for dx, dy in
                   ((2,0),(-2,0),(0,2),(0,-2))
                   if 0 < x+dx < W-1 and 0 < y+dy < H-1
                   and grid[y+dy][x+dx] == 1]
        if not choices:
            stack.pop()
            continue
        nx, ny = rng.choice(choices)
        grid[(y+ny)//2][(x+nx)//2] = 0
        grid[ny][nx] = 0
        stack.append((nx, ny))
    return grid


seed = 42
grid = generate(seed)
player = START
won = False


def init():
    global grid, player, won
    grid, player, won = generate(seed), START, False


def update():
    import py16
    global player, seed, won
    if py16.btnp('z'):
        seed += 1
        init()
        return
    if won:
        return
    x, y = player
    for key, dx, dy in [('left',-1,0), ('right',1,0),
                        ('up',0,-1), ('down',0,1)]:
        if py16.btnp(key):
            nx, ny = x+dx, y+dy
            if 0 <= nx < W and 0 <= ny < H and grid[ny][nx] == 0:
                player = nx, ny
            break
    won = player == EXIT


def draw():
    import py16
    py16.cls(0)
    for y, row in enumerate(grid):
        for x, tile in enumerate(row):
            if tile:
                py16.rectfill(4+x*8, 4+y*8, 8, 8, 5)
    py16.rectfill(4+EXIT[0]*8, 4+EXIT[1]*8, 8, 8, 11)
    py16.rectfill(5+player[0]*8, 5+player[1]*8, 6, 6, 8)
    py16.text('WIN! Z: NEW' if won else f'SEED {seed}  Z: NEW', 4, 212, 7)


if __name__ == '__main__':
    import py16
    py16.run(update, draw, init)
