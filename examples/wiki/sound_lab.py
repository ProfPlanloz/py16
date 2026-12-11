import py16


def update():
    if py16.btnp('z'):
        py16.tone(660, 100, py16.WAVE_SQUARE, channel=4,
                  pulse_width=.25, decay_ms=35, sustain=.4, release_ms=20)
    if py16.btnp('x'):
        py16.tone(160, 180, py16.WAVE_NOISE, channel=5,
                  attack_ms=2, decay_ms=80, sustain=.25, release_ms=60)
    if py16.btnp('a'):
        py16.tone(330, 300, py16.WAVE_TRIANGLE, channel=6,
                  attack_ms=40, decay_ms=50, sustain=.6, release_ms=90)


def draw():
    py16.cls(1)
    py16.text('SOUND LAB', 8, 8, 7)
    py16.text('Z: PICKUP   CH 4', 8, 40, 10)
    py16.text('X: IMPACT   CH 5', 8, 60, 8)
    py16.text('A: SOFT TONE CH 6', 8, 80, 11)


if __name__ == '__main__':
    py16.run(update, draw)
