import py16
from time import perf_counter

last_ms = 0.0

def update():
    global last_ms
    start = perf_counter()
    # Put game logic here.
    last_ms = (perf_counter() - start) * 1000

def draw():
    py16.cls(0)
    py16.text('UPDATE MS: %.2f' % last_ms, 8, 8)
    py16.text('FPS: %.1f' % py16.fps(), 8, 16)

py16.run(update, draw)
