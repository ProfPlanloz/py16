import py16

x = 128
WORLD_W = 1024


def init():
    for j in range(8):
        for i in range(8):
            py16.sset(8+i, j, 3 if j < 2 else 4)
    for tx in range(128):
        for ty in range(22, 28):
            py16.mset(tx, ty, 1, layer=0)


def update():
    global x
    x += 2 * (int(py16.btn('right')) - int(py16.btn('left')))
    x = max(0, min(WORLD_W-8, x))


def draw():
    cam = max(0, min(WORLD_W-256, x-124))
    py16.camera()
    py16.cls(12)
    # Repeating scenery in screen coordinates, at one quarter camera speed.
    for i in range(4):
        px = i*96 - (cam//4 % 96)
        py16.rectfill(px, 96, 48, 80, 5)
    py16.camera(cam, 0)
    first = cam//8
    py16.draw_map(first, 0, first*8, 0, min(33, 128-first), 28, layer=0)
    py16.rectfill(x, 168, 8, 8, 8)
    py16.camera()
    py16.text('CAMERA: '+str(cam), 8, 8)


if __name__ == '__main__':
    py16.run(update, draw, init)
