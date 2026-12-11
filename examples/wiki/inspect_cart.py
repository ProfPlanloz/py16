import argparse
import base64
import json
from pathlib import Path

MAX_BYTES = 16 * 1024 * 1024

def inspect_cart(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("File exceeds inspection limit")
    cart = json.loads(raw)
    if not isinstance(cart, dict):
        raise ValueError("Expected a JSON object")
    if cart.get("version") != 3 or cart.get("engine") != "py-16":
        raise ValueError("This tool supports native schema 3 only")
    if (cart.get("width"), cart.get("height")) != (256, 256):
        raise ValueError("Unexpected sprite sheet dimensions")
    sheet = base64.b64decode(cart["sheet"], validate=True)
    if len(sheet) != 65536:
        raise ValueError("Incorrect sprite sheet byte count")
    def valid_map(rows):
        return (isinstance(rows, list) and len(rows) == 128
                and all(isinstance(row, list) and len(row) == 128
                        and all(type(v) is int and 0 <= v < 1024 for v in row)
                        for row in rows))
    if not valid_map(cart.get("map")):
        raise ValueError("Invalid layer 0")
    layers = cart.get("map_layers", [])
    if (not isinstance(layers, list) or len(layers) > 3
            or any(v is not None and not valid_map(v) for v in layers)):
        raise ValueError("Invalid extra map layers")
    flags = cart.get("flags")
    if (not isinstance(flags, list) or len(flags) != 1024
            or any(type(v) is not int or not 0 <= v <= 255 for v in flags)):
        raise ValueError("Invalid sprite flags")
    code = cart.get("code", "")
    if not isinstance(code, str):
        raise ValueError("Code must be text")
    return {"schema": 3, "sheet_bytes": len(sheet),
            "extra_layers": sum(v is not None for v in layers),
            "code_chars": len(code), "external_path_present": bool(cart.get("code_file"))}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect .p16 without running its code")
    parser.add_argument("cart")
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_cart(args.cart), indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"Inspection failed: {exc}\n")
