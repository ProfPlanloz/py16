import json
from pathlib import Path
import os
import tempfile
import py16

SAVE = Path.home()/'.py16'/'tutorial-save.json'
scene, items, status = 'menu', 0, ''

def init():
    global scene, items, status
    scene, items, status = 'menu', 0, ''

def save():
    global status
    temp = None
    try:
        SAVE.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=SAVE.parent, delete=False) as f:
            temp = Path(f.name)
            json.dump({'version': 1, 'items': items}, f)
        os.replace(temp, SAVE)
        status = 'SAVED'
    except OSError:
        status = 'SAVE ERROR'
    finally:
        if temp is not None:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass

def load():
    global items, status
    try:
        with SAVE.open(encoding='utf-8') as f:
            raw = f.read(4097)
        if len(raw) > 4096:
            raise ValueError('too large')
        data = json.loads(raw)
        if not isinstance(data, dict) or data.get('version') != 1:
            raise ValueError('bad version')
        value = data.get('items')
        if type(value) is not int or not 0 <= value <= 99:
            raise ValueError('bad count')
        items, status = value, 'LOADED'
    except (OSError, ValueError, RecursionError):
        status = 'NO VALID SAVE'

def update():
    global scene, items, status
    if scene == 'menu':
        if py16.btnp('enter'):
            scene = 'game'
        return
    if py16.btnp('z'):
        items = min(99, items+1)
    if py16.btnp('x'):
        save()
    if py16.btnp('a'):
        load()
    if py16.btnp('s'):
        scene = 'menu'

def draw():
    py16.cls(0)
    if scene == 'menu':
        py16.text('MY GAME', 104, 80, 11)
        py16.text('ENTER: START', 96, 100)
    else:
        py16.text('ITEMS: '+str(items), 8, 8, 10)
        py16.text('Z: COLLECT  X: SAVE  A: LOAD', 8, 24)
        py16.text('S: MENU', 8, 36)
        py16.text(status, 8, 56, 11)

if __name__ == '__main__':
    py16.run(update, draw, init)
