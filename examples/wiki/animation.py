import py16

x, facing, moving, ticks = 120, False, False, 0
FRAMES = [2, 4, 6, 8]


def init():
    # Four 16x16 frames, each starting on an even tile ID.
    for i, sid in enumerate(FRAMES):
        sx = (sid % 32) * 8
        sy = (sid // 32) * 8
        for yy in range(16):
            for xx in range(16):
                c = 0
                if 4 <= xx < 12 and 1 <= yy < 8:
                    c = 10 if xx == 10 and yy == 3 else 7
                elif 3 <= xx < 13 and 8 <= yy < 12:
                    c = 12
                elif 12 <= yy < 15 and (3+i <= xx < 6+i or 10-i <= xx < 13-i):
                    c = 8
                py16.sset(sx+xx, sy+yy, c)


def update():
    global x, facing, moving, ticks
    dx = int(py16.btn('right')) - int(py16.btn('left'))
    moving = dx != 0
    if moving:
        facing = dx < 0
        x = max(0, min(240, x + dx * 2))
        ticks += 1
    else:
        ticks = 0


def draw():
    py16.cls(1)
    py16.rectfill(0, 144, 256, 80, 3)
    py16.spr(FRAMES[(ticks // 5) % 4], x, 128, 2, 2, flip_x=facing)
    py16.text('LEFT/RIGHT: WALK', 8, 8)


if __name__ == '__main__':
    py16.run(update, draw, init)
