from collections import deque
import py16

W, H = 16, 12
walls = {(7, y) for y in range(H) if y != 5}
player, enemy = (13, 9), (2, 2)
ticks = 0


def find_path(start, goal, blocked, width, height):
    if start in blocked or goal in blocked:
        return []
    if not all(0 <= x < width and 0 <= y < height for x, y in (start, goal)):
        return []
    queue = deque([start])
    parent = {start: None}
    while queue:
        cell = queue.popleft()
        if cell == goal:
            path = []
            while cell is not None:
                path.append(cell)
                cell = parent[cell]
            return path[::-1]
        x, y = cell
        for nxt in ((x+1,y), (x-1,y), (x,y+1), (x,y-1)):
            nx, ny = nxt
            if 0 <= nx < width and 0 <= ny < height and nxt not in blocked and nxt not in parent:
                parent[nxt] = cell
                queue.append(nxt)
    return []


def update():
    global player, enemy, ticks
    if py16.btnp('z'):
        player, enemy, ticks = (13,9), (2,2), 0
        return
    if player == enemy:
        return
    for key, dx, dy in [('left',-1,0), ('right',1,0), ('up',0,-1), ('down',0,1)]:
        if py16.btnp(key):
            nx, ny = player[0]+dx, player[1]+dy
            if 0 <= nx < W and 0 <= ny < H and (nx,ny) not in walls:
                player = (nx,ny)
            break
    ticks += 1
    if ticks % 20 == 0:
        path = find_path(enemy, player, walls, W, H)
        if len(path) > 1:
            enemy = path[1]


def draw():
    py16.cls(0)
    for x, y in walls:
        py16.rectfill(8+x*12, 24+y*12, 12, 12, 5)
    for x, y in find_path(enemy, player, walls, W, H):
        py16.rectfill(12+x*12, 28+y*12, 4, 4, 10)
    for (x,y), color in [(player,11), (enemy,8)]:
        py16.rectfill(9+x*12, 25+y*12, 10, 10, color)
    py16.text('ARROWS: MOVE  Z: RESET', 8, 8)
    if player == enemy:
        py16.text('CAUGHT! Z: RESET', 8, 180)


if __name__ == '__main__':
    py16.run(update, draw)
