# Wiki examples

Every complete code example from the [PY16 wiki](https://github.com/ProfPlanloz/py16/wiki) as a file.
The wiki is the source: do not edit these files by hand, edit the wiki page and export again.

## Run an example

```bash
python pong.py
```

`wiki_counter_app.py`, `wiki_network_app.py` and `wiki_pixel_app.py` are PY16OS plugins:
copy them into the `apps/` folder and type `RELOAD` in the PY16OS terminal.
`inspect_cart.py` is a command-line tool: `python inspect_cart.py my_game.p16`.

## Tests

```bash
# logic tests (no Pygame needed), from this folder
python -m unittest -v test_wiki_examples

# run every game headless in the real engine, from the repository root
python tools/wiki_examples.py smoke examples/wiki
```

## Update after a wiki edit

```bash
git clone https://github.com/ProfPlanloz/py16.wiki.git ../py16.wiki
python tools/wiki_examples.py export ../py16.wiki examples/wiki
python tools/wiki_examples.py check  ../py16.wiki examples/wiki
```

A code block is exported when the line directly above it links to
`examples/wiki/<name>.py`. German and English pages must contain the same code.
The GitHub Action `.github/workflows/wiki-examples.yml` runs all of this on every
engine change and every wiki edit.
