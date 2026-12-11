"""Stable message IDs and ASCII labels for PY16's tiny font."""
MESSAGES = {
    'en': {'title': 'LANGUAGE LAB', 'points': 'SCORE: {n}',
           'hint': 'Z: POINT  X: LANGUAGE'},
    'de': {'title': 'SPRACHLABOR', 'points': 'PUNKTE: {n}',
           'hint': 'Z: PUNKT  X: SPRACHE'},
}


def tr(lang, key, **values):
    template = MESSAGES.get(lang, {}).get(key, MESSAGES['en'].get(key, key))
    return template.format(**values)


lang, score = 'en', 0


def init():
    global lang, score
    lang, score = 'en', 0


def update():
    import py16
    global lang, score
    if py16.btnp('x'):
        lang = 'de' if lang == 'en' else 'en'
    if py16.btnp('z'):
        score += 1


def draw():
    import py16
    py16.cls(1)
    py16.text(tr(lang, 'title'), 8, 12, 7)
    py16.text(tr(lang, 'points', n=score), 8, 32, 10)
    py16.text(tr(lang, 'hint'), 8, 52, 7)


if __name__ == '__main__':
    import py16
    py16.run(update, draw, init)
