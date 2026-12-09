"""
py16.editor_pdf
================
PDF-Editor (F7). Live-preview plus editierbare Cover-data.

Tab METADATA: Titel, Autor, Cover-Stil
Tab STYLE:     4 colors (BG, band, title text, author text) + font
Tab IMAGE:     Path to custom cover image (PNG/JPG, embedded in cart)
Tab MANUAL:    Images for the manual pages (PNG/JPG/screenshot,
               embedded in cart, placed with "# @image N" in @manual)

controls:
  Tab / Shift+Tab    Switch tab (Q / W too, when not in a text field)
  Arrow up/down       Choose field
  Arrow left/right    Adjust value (style/font/colors)
                      MANUAL tab, image selected: move image up/down
  Letters/digits      Text input (keyboard layout aware)
  Backspace           Delete character (Ctrl+Backspace: clear field)
  Ctrl+V             Paste into text field
  Enter / Ctrl+L     Load image from path (cover or manual image)
  Ctrl+G             Add game screenshot as manual image
  Del                MANUAL tab: remove selected image
  Drag & drop        Drop image files onto the window
  Ctrl+S             Save as .p16 AND .pdf
  ESC / F7           Close editor
"""

import os
import io
import base64
import pygame

from . import state
from .core import WIDTH, HEIGHT, SHEET_SIZE
from .graphics import cls, rectfill, rect, line, text
from .input import btn, btnp

# ----------------------------------------------------------------------
# KONSTANTEN
# ----------------------------------------------------------------------

COVER_STYLES = ["sheet", "map", "screenshot", "custom"]
FONTS = ["helvetica", "courier", "times", "pixel"]
TITLE_SIZES  = [14, 18, 22, 26, 30, 34, 38, 42, 48]
AUTHOR_SIZES = [8, 10, 12, 14, 16, 18, 20, 24]

TABS = ["META", "STYLE", "IMAGE", "MANUAL"]
TAB_IMAGE  = 2
TAB_MANUAL = 3

FIELDS_META  = ["title", "author", "cover_style"]
FIELDS_STYLE = ["color_bg", "color_band",
                "color_title_text", "color_author_text", "font",
                "title_size", "title_bold", "title_italic", "title_underline",
                "author_size", "author_bold", "author_italic", "author_underline"]
FIELDS_IMAGE = ["custom_image_path"]
# MANUAL tab: path field + one row per image ("img:0", "img:1", ...)
FIELDS_MANUAL_FIXED = ["manual_image_path"]

# Text fields and their max length (image rows edit the caption)
TEXT_FIELDS = {"title": 32, "author": 32,
               "custom_image_path": 200, "manual_image_path": 200}
CAPTION_MAX = 60

MAX_IMAGE_BYTES = 200 * 1024

MAX_MANUAL_IMAGES      = 16
MAX_MANUAL_IMAGE_BYTES = 300 * 1024
MANUAL_IMAGE_MAX_DIM   = 1000     # px, longest side
LIST_ROWS              = 6        # visible image rows in the MANUAL tab

# ----------------------------------------------------------------------
# STATE
# ----------------------------------------------------------------------

def _ensure_state():
    defaults = {
        "pe_title":             "",
        "pe_author":            "",
        "pe_cover_style":       "sheet",
        "pe_color_bg":          1,
        "pe_color_band":        14,
        "pe_color_title_text":  0,
        "pe_color_author_text": 7,
        "pe_font":              "helvetica",
        "pe_custom_image":      None,
        "pe_custom_image_path": "",
        "pe_manual_image_path": "",
        "pe_list_scroll":       0,
        # Title styling
        "pe_title_size":        32,
        "pe_title_bold":        True,
        "pe_title_italic":      False,
        "pe_title_underline":   False,
        # Author styling
        "pe_author_size":       10,
        "pe_author_bold":       True,
        "pe_author_italic":     False,
        "pe_author_underline":  False,

        "pe_tab":               0,
        "pe_field":             0,
        "pe_status":            "",
        "pe_status_color":      7,
        "pe_status_time":       0,
        "pe_screenshot":        None,
        "pe_initialized_for":   None,
    }
    for k, v in defaults.items():
        if not hasattr(state, k):
            setattr(state, k, v)

def _on_open():
    _ensure_state()
    # Grab the game frame on every open (cover style "screenshot" and
    # Ctrl+G use it; later frames show the editor itself)
    if state.screen is not None:
        state.pe_screenshot = state.screen.copy()
    state.dropped_files = []

    cur_file = getattr(state, "cart_code_file", None)
    if state.pe_initialized_for == cur_file:
        return

    meta = getattr(state, "cart_meta", {}) or {}
    state.pe_title         = meta.get("title", _derive_default_title())
    state.pe_author        = meta.get("author", "")
    state.pe_cover_style   = meta.get("cover_style", "sheet")
    state.pe_color_bg          = meta.get("color_bg",          1)
    state.pe_color_band        = meta.get("color_band",        14)
    state.pe_color_title_text  = meta.get("color_title_text",  0)
    state.pe_color_author_text = meta.get("color_author_text", 7)
    state.pe_font          = meta.get("font", "helvetica")
    state.pe_custom_image  = meta.get("custom_image", None)
    state.pe_custom_image_path = ""
    # Text styling (backward-compat: default values if absent)
    state.pe_title_size       = meta.get("title_size", 32)
    state.pe_title_bold       = meta.get("title_bold", True)
    state.pe_title_italic     = meta.get("title_italic", False)
    state.pe_title_underline  = meta.get("title_underline", False)
    state.pe_author_size      = meta.get("author_size", 10)
    state.pe_author_bold      = meta.get("author_bold", True)
    state.pe_author_italic    = meta.get("author_italic", False)
    state.pe_author_underline = meta.get("author_underline", False)
    state.pe_initialized_for = cur_file

def _derive_default_title():
    src = getattr(state, "cart_code_file", None) or "untitled"
    base = os.path.splitext(os.path.basename(src))[0]
    return base.upper().replace("_", " ").replace("-", " ")

def _set_status(msg, color=7):
    state.pe_status = msg
    state.pe_status_color = color
    state.pe_status_time = state.frame_count

def _current_tab_fields():
    if state.pe_tab == TAB_MANUAL:
        n = len(_manual_images_list())
        return FIELDS_MANUAL_FIXED + [f"img:{i}" for i in range(n)]
    return [FIELDS_META, FIELDS_STYLE, FIELDS_IMAGE][state.pe_tab]

def _is_text_field(field):
    return field in TEXT_FIELDS or field.startswith("img:")

def _manual_images_list():
    """The manual images live directly in cart_meta["manual_images"],
    so F5 and Ctrl+S both save them right away."""
    meta = getattr(state, "cart_meta", None)
    if not isinstance(meta, dict):
        meta = {}
        state.cart_meta = meta
    imgs = meta.get("manual_images")
    if not isinstance(imgs, list):
        imgs = []
        meta["manual_images"] = imgs
    return imgs

def _selected_image_index():
    """Index of the selected image row in the MANUAL tab, or -1."""
    if state.pe_tab != TAB_MANUAL:
        return -1
    i = state.pe_field - len(FIELDS_MANUAL_FIXED)
    return i if 0 <= i < len(_manual_images_list()) else -1

def _just_pressed(key):
    return state.keys.get(key, False) and not state.keys_prev.get(key, False)

def _nearest_index(sizes, value):
    """Returns the index of the size closest to value (for cycling sizes)."""
    best_i = 0
    best_d = abs(sizes[0] - value)
    for i, s in enumerate(sizes):
        d = abs(s - value)
        if d < best_d:
            best_d = d
            best_i = i
    return best_i

# ----------------------------------------------------------------------
# UPDATE
# ----------------------------------------------------------------------

def _ctrl_held():
    """Ctrl, but not AltGr (Windows reports AltGr as Ctrl+Alt; on German
    keyboards AltGr types \\ ~ @ { } and must not trigger shortcuts)."""
    ctrl = state.keys.get(pygame.K_LCTRL, False) or state.keys.get(pygame.K_RCTRL, False)
    return ctrl and not state.keys.get(pygame.K_RALT, False)

def pdf_editor_update():
    _ensure_state()
    ctrl  = _ctrl_held()
    shift = state.keys.get(pygame.K_LSHIFT, False) or state.keys.get(pygame.K_RSHIFT, False)

    _handle_dropped_files()

    if ctrl and _just_pressed(pygame.K_s):
        _save_with_meta()
        return
    if ctrl and _just_pressed(pygame.K_l):
        if state.pe_tab == TAB_MANUAL:
            _add_manual_image_from_path()
        else:
            _load_custom_image()
        return
    if ctrl and _just_pressed(pygame.K_g):
        _add_screenshot_as_manual_image()
        return

    fields = _current_tab_fields()
    state.pe_field = max(0, min(state.pe_field, len(fields) - 1))
    field_name = fields[state.pe_field]

    if ctrl and _just_pressed(pygame.K_v):
        _paste_into_field(field_name)
        return

    if _just_pressed(pygame.K_TAB):
        state.pe_tab = (state.pe_tab + (-1 if shift else 1)) % len(TABS)
        state.pe_field = 0
        return
    # Q/W switch tabs only outside text fields, so they can be typed
    if not _is_text_field(field_name) and not ctrl:
        if _just_pressed(pygame.K_q):
            state.pe_tab = (state.pe_tab - 1) % len(TABS)
            state.pe_field = 0
            return
        if _just_pressed(pygame.K_w):
            state.pe_tab = (state.pe_tab + 1) % len(TABS)
            state.pe_field = 0
            return

    if btnp('up'):
        state.pe_field = max(0, state.pe_field - 1)
        return
    if btnp('down'):
        state.pe_field = min(len(fields) - 1, state.pe_field + 1)
        return

    _handle_field_input(field_name, shift)

def _handle_field_input(field, shift):
    enter = _just_pressed(pygame.K_RETURN) or _just_pressed(pygame.K_KP_ENTER)

    if field == "cover_style":
        if btnp('left'):
            i = COVER_STYLES.index(state.pe_cover_style)
            state.pe_cover_style = COVER_STYLES[(i - 1) % len(COVER_STYLES)]
        elif btnp('right'):
            i = COVER_STYLES.index(state.pe_cover_style)
            state.pe_cover_style = COVER_STYLES[(i + 1) % len(COVER_STYLES)]
        return

    if field == "font":
        if btnp('left'):
            i = FONTS.index(state.pe_font)
            state.pe_font = FONTS[(i - 1) % len(FONTS)]
        elif btnp('right'):
            i = FONTS.index(state.pe_font)
            state.pe_font = FONTS[(i + 1) % len(FONTS)]
        return

    if field.startswith("color_"):
        attr = "pe_" + field
        cur = getattr(state, attr)
        if btnp('left'):
            setattr(state, attr, (cur - 1) % 256)
        elif btnp('right'):
            setattr(state, attr, (cur + 1) % 256)
        if _just_pressed(pygame.K_PAGEUP):
            setattr(state, attr, (cur - 16) % 256)
        elif _just_pressed(pygame.K_PAGEDOWN):
            setattr(state, attr, (cur + 16) % 256)
        return

    # Title/author size: cycle through preset sizes with left/right
    if field == "title_size":
        cur = state.pe_title_size
        if btnp('left'):
            sizes = TITLE_SIZES
            idx = max(0, _nearest_index(sizes, cur) - 1)
            state.pe_title_size = sizes[idx]
        elif btnp('right'):
            sizes = TITLE_SIZES
            idx = min(len(sizes) - 1, _nearest_index(sizes, cur) + 1)
            state.pe_title_size = sizes[idx]
        return
    if field == "author_size":
        cur = state.pe_author_size
        if btnp('left'):
            sizes = AUTHOR_SIZES
            idx = max(0, _nearest_index(sizes, cur) - 1)
            state.pe_author_size = sizes[idx]
        elif btnp('right'):
            sizes = AUTHOR_SIZES
            idx = min(len(sizes) - 1, _nearest_index(sizes, cur) + 1)
            state.pe_author_size = sizes[idx]
        return

    # Boolean toggles for bold/italic/underline
    if field in ("title_bold", "title_italic", "title_underline",
                 "author_bold", "author_italic", "author_underline"):
        attr = "pe_" + field
        if btnp('left') or btnp('right') or _just_pressed(pygame.K_SPACE):
            setattr(state, attr, not getattr(state, attr))
        return

    # Image rows in the MANUAL tab: typing edits the caption
    if field.startswith("img:"):
        idx = int(field[4:])
        imgs = _manual_images_list()
        if not (0 <= idx < len(imgs)):
            return
        if _just_pressed(pygame.K_DELETE):
            _remove_manual_image(idx)
            return
        if btnp('left'):
            _move_manual_image(idx, -1)
            return
        if btnp('right'):
            _move_manual_image(idx, +1)
            return
        cap = imgs[idx].get("caption", "") or ""
        new = _edit_text(cap, CAPTION_MAX, shift)
        if new != cap:
            imgs[idx]["caption"] = new
        return

    if field in TEXT_FIELDS:
        if enter and field == "custom_image_path":
            _load_custom_image()
            return
        if enter and field == "manual_image_path":
            _add_manual_image_from_path()
            return
        attr = "pe_" + field
        val = getattr(state, attr)
        new = _edit_text(val, TEXT_FIELDS[field], shift)
        if new != val:
            setattr(state, attr, new)
        return

# ---------------- TEXT INPUT ----------------

def _typed_text(shift):
    """Characters typed this frame. Uses pygame TEXTINPUT (respects the
    keyboard layout: '/', ':', '\\', umlauts ...); falls back to the
    keycode table on systems that send no TEXTINPUT events."""
    if getattr(state, "text_input_seen", False):
        s = getattr(state, "text_input", "") or ""
        return "".join(ch for ch in s if ch.isprintable())
    out = ""
    for k in list(state.keys.keys()):
        if state.keys.get(k, False) and not state.keys_prev.get(k, False):
            ch = _key_to_char(k, shift)
            if ch:
                out += ch
    return out

def _edit_text(value, max_len, shift):
    if _just_pressed(pygame.K_BACKSPACE):
        return "" if _ctrl_held() else value[:-1]
    typed = _typed_text(shift)
    if typed:
        value = (value + typed)[:max_len]
    return value

def _paste_into_field(field):
    if not _is_text_field(field):
        return
    try:
        from .code_editor import _clipboard_get
        if not hasattr(state, "ce_clipboard"):
            state.ce_clipboard = ""
        txt = _clipboard_get() or ""
    except Exception:
        txt = ""
    txt = txt.replace("\r", "").split("\n")[0].strip()
    if txt.startswith("file://"):          # paths copied from file managers
        from urllib.parse import unquote
        txt = unquote(txt[7:])
    if not txt:
        _set_status("CLIPBOARD EMPTY", 8)
        return
    if field.startswith("img:"):
        imgs = _manual_images_list()
        idx = int(field[4:])
        if 0 <= idx < len(imgs):
            imgs[idx]["caption"] = ((imgs[idx].get("caption") or "") + txt)[:CAPTION_MAX]
        return
    attr = "pe_" + field
    setattr(state, attr, (getattr(state, attr) + txt)[:TEXT_FIELDS[field]])

def _key_to_char(key, shift):
    if pygame.K_a <= key <= pygame.K_z:
        ch = chr(key)
        return ch.upper() if shift else ch
    if pygame.K_0 <= key <= pygame.K_9:
        if shift:
            return ")!@#$%^&*("[key - pygame.K_0]
        return chr(key)
    special = {
        pygame.K_SPACE:  ' ',
        pygame.K_MINUS:  '_' if shift else '-',
        pygame.K_PERIOD: '.',
        pygame.K_COMMA:  ',',
        pygame.K_SLASH:  '/',
    }
    return special.get(key)

# ----------------------------------------------------------------------
# CUSTOM-BILD LADEN
# ----------------------------------------------------------------------

def _load_custom_image():
    path = state.pe_custom_image_path.strip()
    path = os.path.expanduser(path)
    if not path:
        _set_status("NO PATH GIVEN", 8)
        return
    if not os.path.exists(path):
        _set_status(f"NOT FOUND: {os.path.basename(path)}", 8)
        return

    try:
        with open(path, "rb") as f:
            raw = f.read()
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(raw)).convert("RGB")
            if img.width > 600 or img.height > 800:
                img.thumbnail((600, 800), Image.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            png_bytes = buf.getvalue()
        except ImportError:
            png_bytes = raw

        if len(png_bytes) > MAX_IMAGE_BYTES:
            _set_status(f"IMAGE TOO LARGE: {len(png_bytes)//1024}KB > {MAX_IMAGE_BYTES//1024}KB", 8)
            return

        state.pe_custom_image = base64.b64encode(png_bytes).decode("ascii")
        state.pe_cover_style = "custom"
        _set_status(f"IMAGE LOADED: {len(png_bytes)//1024}KB", 11)
    except Exception as e:
        _set_status(f"LOAD ERROR: {e}", 8)

# ----------------------------------------------------------------------
# MANUAL-BILDER (Tab MANUAL)
# ----------------------------------------------------------------------

def _handle_dropped_files():
    """Files dragged onto the window: on the IMAGE tab they become the
    cover image, everywhere else they are added as manual images."""
    files = getattr(state, "dropped_files", None)
    if not files:
        return
    state.dropped_files = []
    if state.pe_tab == TAB_IMAGE:
        state.pe_custom_image_path = files[0]
        _load_custom_image()
        return
    state.pe_tab = TAB_MANUAL
    for path in files:
        if not _add_manual_image_from_path(path):
            break

def _unique_image_name(name):
    names = {(im.get("name") or "").lower() for im in _manual_images_list()}
    base, ext = os.path.splitext(name or "image.png")
    base = base or "image"
    cand = base + ext
    n = 2
    while cand.lower() in names:
        cand = f"{base}_{n}{ext}"
        n += 1
    return cand

def _encode_manual_image(img):
    """PIL image -> (bytes, (w, h)) small enough for the cart, or
    (None, size). Transparent areas become white (manual pages are white).
    Pixel art stays PNG; photos fall back to JPEG / smaller sizes."""
    from PIL import Image
    if img.mode in ("RGBA", "LA", "PA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.getchannel("A"))
        img = bg
    else:
        img = img.convert("RGB")
    if max(img.size) > MANUAL_IMAGE_MAX_DIM:
        img.thumbnail((MANUAL_IMAGE_MAX_DIM, MANUAL_IMAGE_MAX_DIM), Image.LANCZOS)

    is_photo = img.getcolors(maxcolors=4096) is None
    formats = ["JPEG", "PNG"] if is_photo else ["PNG", "JPEG"]
    for _ in range(8):
        for fmt in formats:
            buf = io.BytesIO()
            if fmt == "JPEG":
                img.save(buf, format="JPEG", quality=85, optimize=True)
            else:
                img.save(buf, format="PNG", optimize=True)
            if buf.tell() <= MAX_MANUAL_IMAGE_BYTES:
                return buf.getvalue(), img.size
        if min(img.size) <= 32:
            break
        img = img.resize((max(16, img.width * 3 // 4),
                          max(16, img.height * 3 // 4)), Image.LANCZOS)
    return None, img.size

def _kb(nbytes):
    """Size label for the UI: '<1' for tiny pixel-art images."""
    return str(nbytes // 1024) if nbytes >= 1024 else "<1"

def _append_manual_image(pil_img, name):
    imgs = _manual_images_list()
    if len(imgs) >= MAX_MANUAL_IMAGES:
        _set_status(f"MAX {MAX_MANUAL_IMAGES} MANUAL IMAGES", 8)
        return False
    data, size = _encode_manual_image(pil_img)
    if data is None:
        _set_status(f"IMAGE TOO LARGE (MAX {MAX_MANUAL_IMAGE_BYTES // 1024}KB)", 8)
        return False
    imgs.append({
        "name":    _unique_image_name(name),
        "data":    base64.b64encode(data).decode("ascii"),
        "caption": "",
        "w":       size[0],
        "h":       size[1],
    })
    n = len(imgs)
    state.pe_tab = TAB_MANUAL
    state.pe_field = len(FIELDS_MANUAL_FIXED) + n - 1   # select it
    _set_status(f"IMAGE {n} ADDED ({_kb(len(data))}KB) - # @IMAGE {n}", 11)
    return True

def _add_manual_image_from_path(path=None):
    from_field = path is None
    if from_field:
        path = state.pe_manual_image_path
    path = os.path.expanduser(path.strip().strip('"').strip("'"))
    if not path:
        _set_status("NO PATH GIVEN", 8)
        return False
    if not os.path.isfile(path):
        _set_status(f"NOT FOUND: {os.path.basename(path)}", 8)
        return False
    try:
        from PIL import Image
    except ImportError:
        _set_status("NEEDS PILLOW (PIP INSTALL PILLOW)", 8)
        return False
    try:
        img = Image.open(path)
        img.load()
    except Exception:
        _set_status(f"NOT AN IMAGE: {os.path.basename(path)}", 8)
        return False
    ok = _append_manual_image(img, os.path.basename(path))
    if ok and from_field:
        state.pe_manual_image_path = ""
    return ok

def _add_screenshot_as_manual_image():
    surf = getattr(state, "pe_screenshot", None)
    if surf is None:
        _set_status("NO SCREENSHOT - RUN GAME, THEN F7", 8)
        return False
    try:
        from PIL import Image
    except ImportError:
        _set_status("NEEDS PILLOW (PIP INSTALL PILLOW)", 8)
        return False
    to_bytes = getattr(pygame.image, "tobytes", None) or pygame.image.tostring
    img = Image.frombytes("RGB", surf.get_size(), to_bytes(surf, "RGB"))
    return _append_manual_image(img, "screenshot.png")

def _remove_manual_image(idx):
    imgs = _manual_images_list()
    if not (0 <= idx < len(imgs)):
        return
    imgs.pop(idx)
    _forget_preview_cache()
    state.pe_field = min(state.pe_field, len(FIELDS_MANUAL_FIXED) + len(imgs) - 1)
    msg = f"IMAGE {idx + 1} REMOVED"
    if idx < len(imgs):
        msg += " - CHECK @IMAGE NUMBERS"
    _set_status(msg, 10)

def _move_manual_image(idx, delta):
    imgs = _manual_images_list()
    j = idx + delta
    if not (0 <= j < len(imgs)):
        return
    imgs[idx], imgs[j] = imgs[j], imgs[idx]
    state.pe_field += delta
    _set_status(f"NOW IMAGE {j + 1} - CHECK @IMAGE NUMBERS", 10)

# ----------------------------------------------------------------------
# SAVE
# ----------------------------------------------------------------------

def _slugify_for_filename(title):
    """Convert a cart title to a safe filename slug.
    'Tux Adventure!' -> 'tux_adventure'
    """
    import re
    if not title:
        return "untitled"
    # Lowercase, replace whitespace with underscore, drop unsafe chars
    s = title.lower().strip()
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^a-z0-9_\-]", "", s)
    s = s.strip("_-")
    return s or "untitled"


def _save_with_meta():
    # Start from the existing meta so keys edited elsewhere
    # (e.g. manual_images) are kept
    meta = dict(getattr(state, "cart_meta", None) or {})
    meta.update({
        "title":             state.pe_title,
        "author":            state.pe_author,
        "cover_style":       state.pe_cover_style,
        "color_bg":          state.pe_color_bg,
        "color_band":        state.pe_color_band,
        "color_title_text":  state.pe_color_title_text,
        "color_author_text": state.pe_color_author_text,
        "font":              state.pe_font,
        "custom_image":      state.pe_custom_image,
        "title_size":        state.pe_title_size,
        "title_bold":        state.pe_title_bold,
        "title_italic":      state.pe_title_italic,
        "title_underline":   state.pe_title_underline,
        "author_size":       state.pe_author_size,
        "author_bold":       state.pe_author_bold,
        "author_italic":     state.pe_author_italic,
        "author_underline":  state.pe_author_underline,
    })
    state.cart_meta = meta
    from . import core, cart, cart_pdf, code_editor, config as _cfg

    # Safety: if the user is saving a PDF without any code in the cart
    # yet, decide how to handle the empty state. There are two cases:
    #   1) Fresh blank cart, no real source file -> seed with template so
    #      the resulting PDF is at least openable when shared.
    #   2) A real .py source IS attached but cart_code stayed empty
    #      (the .py forgot to call py16.set_code_file(__file__) and the
    #      engine's auto-detect didn't catch it). Don't overwrite the
    #      empty state with the template - that would silently replace
    #      the user's real code in the PDF. Warn loudly instead.
    if not (getattr(state, "cart_code", "") or "").strip():
        code_file = getattr(state, "cart_code_file", None) or ""
        has_real_source = (code_file.endswith(".py")
                           and os.path.exists(code_file))
        if has_real_source:
            _set_status("WARN: source .py exists but cart_code is empty - "
                        "add py16.set_code_file(__file__) to init()", 8)
        else:
            state.cart_code = code_editor.DEFAULT_CART_TEMPLATE
            code_editor._ensure_state()
            if hasattr(state, "ce_lines"):
                state.ce_lines = code_editor._text_to_lines(state.cart_code)
            _set_status("NOTE: empty cart - added default template", 10)

    # Filename derivation: prefer the cart title (so 'Tux Adventure' becomes
    # 'tux_adventure.pdf'), fall back to cart_code_file's basename, fall back
    # to "untitled".
    title_slug = _slugify_for_filename(state.pe_title)
    if title_slug and title_slug != "untitled":
        # Use the title-derived name in the carts directory
        carts_dir = _cfg.carts_dir()
        p16_path = os.path.join(carts_dir, title_slug + ".p16")
        pdf_path = os.path.join(carts_dir, title_slug + ".pdf")
        # Update cart_code_file so subsequent saves stay consistent
        state.cart_code_file = os.path.join(carts_dir, title_slug + ".py")
    else:
        # Fall back to the existing path-derivation logic (uses code_file
        # or "untitled" inside carts_dir)
        p16_path = core._derive_cart_save_path(".p16")
        pdf_path = core._derive_cart_save_path(".pdf")

    cart.save_cart(p16_path)
    try:
        cart_pdf.export_pdf(pdf_path,
                            title=state.pe_title or None,
                            author=state.pe_author or None)
        _set_status(f"SAVED: {os.path.basename(pdf_path)}", 11)
    except Exception as e:
        _set_status(f"PDF ERROR: {e}", 8)

# ----------------------------------------------------------------------
# DRAW
# ----------------------------------------------------------------------

def pdf_editor_draw():
    _ensure_state()
    cls(0)

    rectfill(0, 0, WIDTH, 12, 13)
    text("PDF EDITOR", 4, 3, 7)
    text("CTRL-S SAVE", WIDTH - 56, 3, 11)

    tab_y = 14
    rectfill(0, tab_y, WIDTH, 10, 5)
    for i, name in enumerate(TABS):
        tx = 8 + i * 42
        active = (i == state.pe_tab)
        col = 7 if active else 6
        if active:
            rectfill(tx - 3, tab_y, len(name) * 4 + 5, 10, 1)
        text(name, tx, tab_y + 2, col)
    text("TAB: NEXT", WIDTH - 40, tab_y + 2, 6)

    main_y = 26
    main_h = 124

    if state.pe_tab == 0:
        _draw_meta_fields(8, main_y, 116, main_h)
    elif state.pe_tab == 1:
        _draw_style_fields(8, main_y, 116, main_h)
    elif state.pe_tab == TAB_IMAGE:
        _draw_image_fields(8, main_y, 116, main_h)
    else:
        _draw_manual_fields(8, main_y, 116, main_h)

    if state.pe_tab == TAB_MANUAL:
        _draw_manual_image_panel(132, main_y, 116, main_h)
    else:
        _draw_cover_preview(132, main_y, 116, main_h)
    _draw_manual_preview(8, main_y + main_h + 4, WIDTH - 16, 50)

    sy = HEIGHT - 16
    rectfill(0, sy, WIDTH, 16, 13)
    if state.pe_status and (state.frame_count - state.pe_status_time) < 180:
        text(state.pe_status, 4, sy + 1, state.pe_status_color)
    else:
        text("ARROWS NAV  TAB NEXT TAB  CTRL-S SAVE", 4, sy + 1, 6)
    if state.pe_tab == TAB_MANUAL:
        text("ENTER ADD  DEL REMOVE  <> MOVE  CTRL-G SHOT", 4, sy + 9, 6)
    else:
        text("CTRL-L LOAD IMAGE  DRAG&DROP OK  ESC EXIT", 4, sy + 9, 6)

# ---------------- TAB 0: META ----------------

def _draw_meta_fields(x, y, w, h):
    rect(x - 2, y - 2, w + 4, h + 4, 5)
    text("METADATA", x, y, 11)

    fy = y + 12
    _draw_input_field(x, fy, w, "TITLE",
                      state.pe_title, state.pe_field == 0)
    fy = y + 42
    _draw_input_field(x, fy, w, "AUTHOR",
                      state.pe_author, state.pe_field == 1)
    fy = y + 72
    _draw_select_field(x, fy, w, "COVER STYLE",
                       state.pe_cover_style, COVER_STYLES,
                       state.pe_field == 2)

    text("LEFT/RIGHT", x, y + 102, 6)
    text("CHANGES VALUE", x, y + 110, 6)

# ---------------- TAB 1: STYLE ----------------

def _draw_style_fields(x, y, w, h):
    rect(x - 2, y - 2, w + 4, h + 4, 5)
    text("COLORS & FONT", x, y, 11)

    # Two-column layout: left column = colors+font+title styles
    #                    right column = author styles
    # The fields are ordered in FIELDS_STYLE the same way, but we draw
    # them in two columns to fit them all.
    fields = FIELDS_STYLE
    row_h = 14
    list_start_y = y + 10

    # Column split: first 9 fields (colors, font, title styles) on the left,
    # last 4 (author styles) on the right.
    # Wait, that's uneven (9 vs 4). Better:
    #   Left:  4 colors + font = 5 fields
    #   Right: title (4 fields) + author (4 fields) = 8 fields - too many.
    # Compromise: left = colors + font (5), right = title+author styles (8).
    # 8 * 14 = 112, fits in 124px panel height.
    # Asymmetric columns: left wider (color labels), right narrower (style toggles)
    LEFT_COUNT = 5
    col_w_left  = (w * 60) // 100
    col_w_right = (w * 40) // 100 - 4
    gap = 4

    for i, fname in enumerate(fields):
        if i < LEFT_COUNT:
            fx = x
            fy = list_start_y + i * row_h
            col_w = col_w_left
        else:
            fx = x + col_w_left + gap
            fy = list_start_y + (i - LEFT_COUNT) * row_h
            col_w = col_w_right

        active = (state.pe_field == i)

        if fname.startswith("color_"):
            label = {
                "color_bg":          "BACKGROUND",
                "color_band":        "TITLE BAND",
                "color_title_text":  "TITLE TEXT",
                "color_author_text": "AUTHOR TEXT",
            }[fname]
            cur = getattr(state, "pe_" + fname)
            _draw_color_field_compact(fx, fy, col_w, label, cur, active)
        elif fname == "font":
            _draw_select_field_compact(fx, fy, col_w, "FONT",
                                       state.pe_font, FONTS, active)
        elif fname == "title_size":
            _draw_size_field(fx, fy, col_w, "T.SIZE",
                             state.pe_title_size, active)
        elif fname == "author_size":
            _draw_size_field(fx, fy, col_w, "A.SIZE",
                             state.pe_author_size, active)
        elif fname in ("title_bold", "title_italic", "title_underline",
                       "author_bold", "author_italic", "author_underline"):
            label = {
                "title_bold":       "T.BOLD",
                "title_italic":     "T.ITALIC",
                "title_underline":  "T.UNDER",
                "author_bold":      "A.BOLD",
                "author_italic":    "A.ITALIC",
                "author_underline": "A.UNDER",
            }[fname]
            cur = getattr(state, "pe_" + fname)
            _draw_bool_field(fx, fy, col_w, label, cur, active)

def _draw_color_field_compact(x, y, w, label, color_idx, active):
    """Compact (one-line) color field for the style tab."""
    bg_color = 13 if active else 0
    rectfill(x, y, w, 11, bg_color)
    # Truncate label if needed to fit narrower column
    max_label = max(2, (w - 36) // 4)
    text(label[:max_label], x + 2, y + 2, 7 if active else 6)

    swatch_x = x + w - 28
    rectfill(swatch_x, y + 2, 10, 7, color_idx)
    rect(swatch_x, y + 2, 10, 7, 7 if active else 5)

    if active:
        text("<>", x + w - 12, y + 2, 7)

def _draw_select_field_compact(x, y, w, label, value, options, active):
    """Compact one-line select field."""
    bg_color = 13 if active else 0
    rectfill(x, y, w, 11, bg_color)
    max_label = max(2, (w - 50) // 4)
    text(label[:max_label], x + 2, y + 2, 7 if active else 6)
    val_str = str(value).upper()
    text(val_str[:10], x + w - 44, y + 2, 11 if active else 7)
    if active:
        text("<>", x + w - 12, y + 2, 7)

def _draw_size_field(x, y, w, label, size, active):
    """Compact one-line numeric size field."""
    bg_color = 13 if active else 0
    rectfill(x, y, w, 11, bg_color)
    max_label = max(2, (w - 36) // 4)
    text(label[:max_label], x + 2, y + 2, 7 if active else 6)
    text(f"{size}", x + w - 24, y + 2, 11 if active else 7)
    if active:
        text("<>", x + w - 12, y + 2, 7)

def _draw_bool_field(x, y, w, label, value, active):
    """Compact one-line on/off toggle."""
    bg_color = 13 if active else 0
    rectfill(x, y, w, 11, bg_color)
    max_label = max(2, (w - 16) // 4)
    text(label[:max_label], x + 2, y + 2, 7 if active else 6)
    marker = "X" if value else "."
    marker_color = 11 if value else 5
    text(marker, x + w - 8, y + 2, marker_color)

def _draw_color_field(x, y, w, label, color_idx, active):
    text(label, x, y, 6)
    box_y = y + 7
    rect(x, box_y, w, 11, 8 if active else 5)
    rectfill(x + 1, box_y + 1, w - 2, 9, 1)

    swatch_w = 16
    rectfill(x + 2, box_y + 2, swatch_w, 7, color_idx)
    rect(x + 2, box_y + 2, swatch_w, 7, 7)

    text(f"#{color_idx:03d}", x + swatch_w + 6, box_y + 3, 7)
    if active:
        text("<", x + w - 14, box_y + 3, 7)
        text(">", x + w - 6, box_y + 3, 7)

# ---------------- TAB 2: IMAGE ----------------

def _draw_image_fields(x, y, w, h):
    rect(x - 2, y - 2, w + 4, h + 4, 5)
    text("CUSTOM IMAGE", x, y, 11)

    fy = y + 12
    _draw_input_field(x, fy, w, "PATH TO PNG/JPG",
                      state.pe_custom_image_path,
                      state.pe_field == 0,
                      max_visible=22)

    fy2 = y + 50
    if state.pe_custom_image:
        text("IMAGE EMBEDDED", x, fy2, 11)
        kb = len(state.pe_custom_image) * 3 // 4 // 1024
        text(f"GROESSE: {kb:3d}KB", x, fy2 + 8, 6)
    else:
        text("NO IMAGE LOADED", x, fy2, 8)

    text("ENTER/CTRL-L LOADS IMAGE", x, y + 78, 6)
    text("FROM PATH (OR DRAG&DROP)", x, y + 86, 6)
    text("MAX 200KB", x, y + 96, 6)
    text("EXAMPLE:", x, y + 108, 6)
    text("~/COVER.PNG", x, y + 116, 7, upper=False)

# ---------------- COVER PREVIEW ----------------

def _draw_cover_preview(x, y, w, h):
    rect(x - 2, y - 2, w + 4, h + 4, 5)
    text("LIVE COVER", x, y, 11)

    cy = y + 12
    cw = w
    ch = h - 12

    rectfill(x, cy, cw, ch, state.pe_color_bg)
    rectfill(x, cy, cw, 14, state.pe_color_band)
    title = state.pe_title or "UNTITLED"
    short = title[:18]
    title_x = x + (cw - len(short) * 4) // 2
    text(short, title_x, cy + 4, state.pe_color_title_text)

    inner_x = x + 6
    inner_y = cy + 18
    inner_w = cw - 12
    inner_h = ch - 32

    if state.pe_cover_style == "sheet":
        _preview_sheet(inner_x, inner_y, inner_w, inner_h)
    elif state.pe_cover_style == "map":
        _preview_map(inner_x, inner_y, inner_w, inner_h)
    elif state.pe_cover_style == "screenshot":
        _preview_screenshot(inner_x, inner_y, inner_w, inner_h)
    elif state.pe_cover_style == "custom":
        _preview_custom(inner_x, inner_y, inner_w, inner_h)

    author = state.pe_author or "ANONYMOUS"
    author_text = f"BY {author}"[:22]
    ax = x + (cw - len(author_text) * 4) // 2
    text(author_text, ax, cy + ch - 9, state.pe_color_author_text)

def _preview_sheet(x, y, w, h):
    if state.sprite_sheet is None:
        return
    sheet_size = min(SHEET_SIZE, 64)
    sub = state.sprite_sheet.subsurface((0, 0, sheet_size, sheet_size // 2))
    scaled = pygame.transform.scale(sub, (w, h))
    state.screen.blit(scaled, (x, y))

def _preview_map(x, y, w, h):
    cell_w = max(1, w // 32)
    cell_h = max(1, h // 16)
    for cy in range(16):
        for cx in range(32):
            sid = state.map_data[cy + 8][cx] if state.map_data else 0
            if sid == 0:
                continue
            sx0 = (sid % 32) * 8
            sy0 = (sid // 32) * 8
            r = state.sprite_sheet.get_at((sx0 + 4, sy0 + 4))[:3]
            from .core import PALETTE
            best, bd = 0, 1 << 30
            for i, (pr, pg, pb) in enumerate(PALETTE):
                d = (r[0]-pr)**2 + (r[1]-pg)**2 + (r[2]-pb)**2
                if d < bd:
                    bd, best = d, i
            rectfill(x + cx * cell_w, y + cy * cell_h, cell_w, cell_h, best)

def _preview_screenshot(x, y, w, h):
    if state.pe_screenshot is None:
        _preview_sheet(x, y, w, h)
        rectfill(x, y + h - 10, w, 10, 0)
        text("RUN GAME FIRST", x + 2, y + h - 7, 6)
        return
    scaled = pygame.transform.scale(state.pe_screenshot, (w, h))
    state.screen.blit(scaled, (x, y))

def _preview_custom(x, y, w, h):
    if not state.pe_custom_image:
        text("NO CUSTOM IMAGE", x, y + h//2 - 4, 6)
        text("CTRL-L LOADS ONE", x, y + h//2 + 4, 6)
        return
    try:
        from PIL import Image
        raw = base64.b64decode(state.pe_custom_image)
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        img = img.resize((w, h), Image.LANCZOS)
        surf = pygame.image.fromstring(img.tobytes(), img.size, img.mode)
        state.screen.blit(surf, (x, y))
    except Exception:
        text("IMAGE ERROR", x, y + h//2, 8)

def _draw_manual_preview(x, y, w, h):
    rect(x - 2, y - 2, w + 4, h + 4, 5)
    text("MANUAL (TEXT: F6 # @MANUAL)", x, y, 11)
    try:
        from .cart_pdf import _extract_manual, manual_layout_info
        sections = _extract_manual(getattr(state, "cart_code", "") or "")
        info = manual_layout_info()
    except Exception:
        sections, info = None, None

    if info and info["pages"]:
        pages = info["pages"]
        summary = f"{pages} PAGE{'S' if pages != 1 else ''}"
        if info["images"]:
            summary += f"  {info['images']} IMG"
        text(summary, x + w - len(summary) * 4, y, 7)

    cy = y + 8
    if not sections:
        text("NO @MANUAL BLOCK", x + 4, cy + 4, 8)
        text("ADD  # @MANUAL ... # @END", x + 4, cy + 12, 6)
        n_img = len(_manual_images_list())
        if n_img:
            text(f"MANUAL WILL ONLY SHOW THE {n_img} IMAGE(S)", x + 4, cy + 22, 6)
        return

    rows = []
    for key, label in (("description", "DESC"), ("controls", "CTRL"),
                       ("credits", "CRED")):
        content = [ln for ln in sections.get(key, []) if ln.strip()]
        for i, ln in enumerate(content):
            rows.append((label if i == 0 else "", ln))

    for i, (label, ln) in enumerate(rows[:4]):
        ry = cy + 1 + i * 8
        if label:
            text(label, x + 2, ry, 11)
        col = 12 if ln.strip().lower().startswith(("@image", "@page")) else 7
        text(ln[:52], x + 24, ry, col, upper=False)

    if info and info["missing"]:
        miss = ", ".join(str(m) for m in info["missing"][:4])
        text(f"@IMAGE {miss} NOT FOUND (SEE MANUAL TAB)"[:60], x + 2, cy + 33, 8)
    elif len(rows) > 4:
        text(f"... {len(rows) - 4} MORE LINES", x + 24, cy + 33, 6)

# ---------------- TAB 3: MANUAL IMAGES ----------------

def _draw_manual_fields(x, y, w, h):
    rect(x - 2, y - 2, w + 4, h + 4, 5)
    text("MANUAL IMAGES", x, y, 11)

    _draw_input_field(x, y + 9, w, "ADD: PATH TO PNG/JPG",
                      state.pe_manual_image_path, state.pe_field == 0,
                      max_visible=28)
    text("ENTER ADD  CTRL-G SCREENSHOT", x, y + 31, 6)
    text("OR DRAG FILES ONTO WINDOW", x, y + 38, 6)

    imgs = _manual_images_list()
    total = sum(len(im.get("data", "")) * 3 // 4 for im in imgs)
    text(f"IMAGES {len(imgs)}/{MAX_MANUAL_IMAGES}", x, y + 48, 11)
    kb_txt = f"{_kb(total)}KB"
    text(kb_txt, x + w - len(kb_txt) * 4, y + 48, 6)

    sel = _selected_image_index()
    list_y = y + 56
    row_h = 8
    # keep the selection visible
    if sel >= 0:
        if sel < state.pe_list_scroll:
            state.pe_list_scroll = sel
        elif sel >= state.pe_list_scroll + LIST_ROWS:
            state.pe_list_scroll = sel - LIST_ROWS + 1
    state.pe_list_scroll = max(0, min(state.pe_list_scroll,
                                      max(0, len(imgs) - LIST_ROWS)))

    if not imgs:
        text("NO IMAGES YET", x + 2, list_y + 2, 5)
    try:
        from .cart_pdf import manual_layout_info
        used = (manual_layout_info() or {}).get("used", set())
    except Exception:
        used = set()
    for r in range(LIST_ROWS):
        i = state.pe_list_scroll + r
        if i >= len(imgs):
            break
        im = imgs[i]
        ry = list_y + r * row_h
        active = (i == sel)
        if active:
            rectfill(x - 1, ry - 1, w + 2, row_h, 13)
        text(f"{i + 1:2d}", x, ry, 11 if i in used else 6)
        text((im.get("name") or "?")[:18], x + 12, ry, 7 if active else 6,
             upper=False)
        kb_s = f"{_kb(len(im.get('data', '')) * 3 // 4)}K"
        text(kb_s, x + w - len(kb_s) * 4, ry, 6)
    if state.pe_list_scroll > 0:
        text("^", x + w - 26, list_y, 7)
    if state.pe_list_scroll + LIST_ROWS < len(imgs):
        text("V", x + w - 26, list_y + (LIST_ROWS - 1) * row_h, 7)

    cy = y + 104
    if sel >= 0:
        _draw_input_field(x, cy, w, f"CAPTION OF IMAGE {sel + 1}",
                          imgs[sel].get("caption", "") or "", True,
                          max_visible=28)
    else:
        text("PLACE IN @MANUAL (F6):", x, cy + 1, 6)
        text("# @IMAGE 1", x, cy + 10, 7)

def _draw_manual_image_panel(x, y, w, h):
    rect(x - 2, y - 2, w + 4, h + 4, 5)
    imgs = _manual_images_list()
    sel = _selected_image_index()

    if sel < 0:
        text("HOW TO PLACE IMAGES", x, y, 11)
        tips = [
            ("IN THE @MANUAL BLOCK:", 6),
            ("# @IMAGE 2", 7),
            ("  IMAGE 2 AT THIS SPOT", 6),
            ("# @IMAGE 2 50%", 7),
            ("  HALF PAGE WIDTH", 6),
            ("# @IMAGE LEVEL.PNG", 7),
            ("  BY NAME INSTEAD OF NUMBER", 6),
            ("# @PAGE", 7),
            ("  START A NEW PAGE", 6),
            ("", 6),
            ("UNPLACED IMAGES ARE PUT", 6),
            ("AT THE END OF THE MANUAL", 6),
        ]
        for i, (s, col) in enumerate(tips):
            text(s, x, y + 10 + i * 9, col)
        return

    im = imgs[sel]
    text(f"IMAGE {sel + 1}", x, y, 11)
    dims = f"{im.get('w', '?')}X{im.get('h', '?')}"
    text(dims, x + w - len(dims) * 4, y, 6)

    box_y, box_h = y + 9, 78
    rectfill(x, box_y, w, box_h, 7)          # white like the manual page
    _blit_fit(im.get("data", ""), x + 1, box_y + 1, w - 2, box_h - 2)

    cap = (im.get("caption") or "").strip()
    text(cap[:29] if cap else "(NO CAPTION - TYPE ONE)", x, y + 91,
         7 if cap else 5, upper=False)

    try:
        from .cart_pdf import manual_layout_info
        used = (manual_layout_info() or {}).get("used", set())
    except Exception:
        used = set()
    if sel in used:
        text(f"PLACED VIA # @IMAGE {sel + 1}", x, y + 101, 11)
    else:
        text("NOT PLACED: GOES TO END", x, y + 101, 6)
    text("<> MOVE  DEL REMOVE", x, y + 111, 6)

# ---------------- IMAGE PREVIEW CACHE ----------------

_preview_cache = {}

def _forget_preview_cache():
    _preview_cache.clear()

def _blit_fit(data_b64, x, y, w, h):
    """Draws a base64 image scaled to fit (w, h), keeping aspect ratio.
    The scaled surface is cached, so this is cheap every frame."""
    key = (data_b64, w, h)
    surf = _preview_cache.get(key)
    if surf is None and key not in _preview_cache:
        surf = None
        try:
            from .cart_pdf import _decode_b64_image
            from PIL import Image
            img = _decode_b64_image(data_b64)
            if img is not None:
                scale = min(w / img.width, h / img.height)
                nw = max(1, int(img.width * scale))
                nh = max(1, int(img.height * scale))
                # enlarge pixel art crisply, shrink photos smoothly
                resample = Image.NEAREST if scale >= 1 else Image.LANCZOS
                small = img.resize((nw, nh), resample)
                surf = pygame.image.fromstring(small.tobytes(), small.size, "RGB")
        except Exception:
            surf = None
        if len(_preview_cache) > 32:
            _preview_cache.clear()
        _preview_cache[key] = surf
    if surf is None:
        text("IMAGE ERROR", x + 2, y + h // 2, 8)
        return
    sw, sh = surf.get_size()
    state.screen.blit(surf, (x + (w - sw) // 2, y + (h - sh) // 2))

# ---------------- INPUT FIELD HELPERS ----------------

def _draw_input_field(x, y, w, label, value, active, max_visible=24):
    text(label, x, y, 6)
    box_y = y + 7
    rect(x, box_y, w, 11, 8 if active else 5)
    rectfill(x + 1, box_y + 1, w - 2, 9, 1)
    display = value
    if active and (state.frame_count // 30) % 2 == 0:
        display = value + "_"
    if len(display) > max_visible:
        display = display[-max_visible:]
    text(display, x + 2, box_y + 3, 7, upper=False)

def _draw_select_field(x, y, w, label, value, options, active):
    text(label, x, y, 6)
    box_y = y + 7
    rect(x, box_y, w, 11, 8 if active else 5)
    rectfill(x + 1, box_y + 1, w - 2, 9, 1)
    arrow_color = 7 if active else 5
    text("<", x + 2, box_y + 3, arrow_color)
    text(">", x + w - 6, box_y + 3, arrow_color)
    label_x = x + (w - len(value) * 4) // 2
    text(value.upper(), label_x, box_y + 3, 7)

# ---------------- ACTIVATION ----------------

def open_editor():
    _ensure_state()
    _on_open()
    state.editor_mode = "pdf"

def toggle():
    _ensure_state()
    if state.editor_mode == "pdf":
        state.editor_mode = None
    else:
        _on_open()
        state.editor_mode = "pdf"
