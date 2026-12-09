# Changelog

All notable changes to py-16 are documented in this file.

Format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- PDF manual spans as many pages as it needs: long lines are word-wrapped,
  a full page continues on the next one, pages are numbered
  ("MANUAL (2/3)", "MANUAL PAGE 2 OF 3")
- `# @page` inside the `@manual` block forces a page break
- Manual images: new **MANUAL** tab in the PDF editor (F7) for up to 16
  images per cart, embedded in the cart (`meta.manual_images`)
  - add via path + Enter, drag & drop onto the window, or **Ctrl+G** to
    add the current game frame as a screenshot
  - per-image caption (printed below the image), reorder with left/right,
    remove with Del, live preview
  - large images are downscaled / stored as JPEG automatically
    (max ~300 KB each), transparent areas become white
- `# @image 2`, `# @image name.png` and `# @image 2 50%` place a manual
  image inside the `@manual` block; images that are not placed are
  appended at the end of the manual under "IMAGES"
- Pixel-art images and screenshots are upscaled with nearest neighbour
  in the PDF, so they stay crisp
- PDF editor shows the manual's page and image count and warns about
  `@image` references that point to no image
- Drag & drop of image files in the PDF editor: on the IMAGE tab the
  file becomes the cover image, on all other tabs a manual image
- PDF editor text fields: **Ctrl+V** pastes, **Ctrl+Backspace** clears
  the field, **Enter** in an image path field loads the image

### Changed

- PDF editor text input follows the keyboard layout (pygame TEXTINPUT),
  so `/`, `:`, `\`, `~` and umlauts can be typed on non-US keyboards
  such as German QWERTZ
- PDF editor tabs: **Tab / Shift+Tab** switch tabs everywhere; **Q/W**
  only switch tabs outside text fields (they can now be typed in title,
  author, paths and captions)
- The PDF editor grabs a fresh game frame every time it is opened
  (before: only the first time per cart)

### Fixed

- Cover style "screenshot" showed the PDF editor itself instead of the
  game when saving with Ctrl+S inside the PDF editor
- Manual text that did not fit on one page was cut off silently
- AltGr (reported as Ctrl+Alt on Windows) no longer triggers PDF editor
  shortcuts

## [1.1.0] - 2026

second public release.

### Added

- 256x224 engine running at 60 FPS
- 256-color freely-assignable palette
- 256x256 sprite sheet (1024 sprites of 8x8) with multi-cel sprites and flipping
- 128x128 tile map with multi-layer rendering via sprite flags
- 8-channel audio system with 4 waveforms (Square, Triangle, Saw, Noise)
- Per-SFX-patch ADSR envelope (attack, decay, sustain, release)
- Pulse-width modulation for square waves (12.5%, 25%, 50%, 75%)
- SFX patches with tracker effects: slide, vibrato, drop, fade in/out,
  arpeggio fast/slow
- Music tracks built from pattern sequences, plays in background
- Built-in sprite editor (F1) with mouse pixel painter
- Map editor (F2) with scrollable map view and tile picker
- SFX editor (F3) with tracker grid, piano keyboard, and ADSR/PW panel
- Music editor (F4) for pattern and track composition
- Code editor (F6) with cursor, selection, clipboard, undo/redo, search,
  auto-indent
- Live reload (F9) for cart code without program restart
- `.p16` cart format (JSON with base64 sheet)
- `.pdf` cart format with cover, manual, asset overview and code listing -
  game cart and manual in one file
- Manual sections extracted from `# @manual ... # @end` comments
- BIOS screen with cart list, power menu, config management
- Auto-boot cart with countdown
- Cart stack (`run_cart`, `push_cart`, `pop_cart`) for runtime cart switching
- PDF cover previews in the boot-cart browser (with cache)
- Fullscreen mode (F11) with automatic scaling and letterboxing
- Linux power commands (poweroff/reboot) configurable
- Example boot cart with cover browser in 2x3 grid
- PDF metadata editor (F7) with live cover preview, color/font/image
  customization
- Demo cart with platformer, parallax, multi-layer map, sound demos

### Known limitations

- Cart code runs without sandbox - only load trusted carts
- Audio effects are simulated tick-by-tick, not streaming-smooth
  (16-bit character)
- Code editor displays lowercase letters as uppercase glyphs (original
  case is preserved in storage)
