import py16

def update():
    if py16.btnp('z'):
        py16.burst_confetti(128, 90)
    py16.particles_update()

def draw():
    py16.cls(0)
    py16.particles_draw()
    py16.text("Z: CONFETTI", 8, 8)

py16.run(update, draw)
