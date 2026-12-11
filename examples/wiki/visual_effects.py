import py16

def update():
    if py16.btnp('z'):
        py16.burst(128, 110, count=35, color=10,
                   life=45, speed=2, ay=0.07, blend="add")
    py16.particles_update()

def draw():
    py16.cls(0)
    py16.particles_draw()
    offsets = py16.scanline_wave(py16.t(), amplitude=2, y_start=70)
    py16.scanline_apply(offsets)
    py16.text("Z: SPARKS", 8, 8)

py16.run(update, draw)
