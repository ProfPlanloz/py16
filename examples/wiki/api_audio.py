import py16

def update():
    if py16.btnp('z'):
        py16.tone(440, 180, py16.WAVE_SQUARE,
                  pulse_width=0.25, attack_ms=15,
                  decay_ms=30, sustain=0.6, release_ms=50)

def draw():
    py16.cls(0)
    py16.text("Z: SOUND", 8, 8)

py16.run(update, draw)
