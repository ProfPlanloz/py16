import py16
x = y = vy = 0
grounded = won = False

def init():
    global x, y, vy, grounded, won
    x, y, vy, grounded, won = 16, 200, 0, False, False
    py16.mclear()
    py16.fset(1, 0, True)
    for j in range(8):
        for i in range(8):
            py16.sset(8+i, j, 5 if (i+j)%2 else 6)
    for i in range(32):
        py16.mset(i, 27, 1)
    for start, row in [(5, 23), (12, 19), (19, 15), (26, 11)]:
        for i in range(start, start+6):
            py16.mset(i, row, 1)

def solid(px, py):
    if not (0 <= px < 256 and 0 <= py < 224):
        return True
    return py16.fget(py16.mget(px//8, py//8), 0)

def blocked(nx, ny):
    return any(solid(px, py) for px in (nx, nx+7) for py in (ny, ny+7))

def update():
    global x, y, vy, grounded, won
    if py16.btnp('enter'):
        init()
    if won:
        return
    dx = int(py16.btn('right')) - int(py16.btn('left'))
    for _ in range(2):
        if dx and not blocked(x+dx, y):
            x += dx
    grounded = blocked(x, y+1)
    if grounded and py16.btnp('z'):
        vy = -9
    else:
        vy = min(7, vy+1)
    direction = 1 if vy > 0 else -1
    for _ in range(abs(vy)):
        if blocked(x, y+direction):
            vy = 0
            break
        y += direction
    won = x+8 > 232 and x < 240 and y+8 > 80 and y < 88

def draw():
    py16.cls(12)
    py16.draw_map(0, 0, 0, 0, 32, 28)
    py16.rectfill(232, 80, 8, 8, 11)
    py16.rectfill(x, y, 8, 8, 8)
    py16.text('Z: JUMP  ENTER: RESET', 4, 4)
    if won:
        py16.text('YOU WIN!', 108, 40)

if __name__ == '__main__':
    py16.run(update, draw, init)
