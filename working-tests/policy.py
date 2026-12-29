"""Test the real Python branches with stand-in UIKit measurements on this Mac."""

import ast
from itertools import product
from pathlib import Path
from types import SimpleNamespace as NS

root = (
    Path(__file__).resolve().parent.parent / "src/togax_frost/page_entry/ios/scaffolds"
)
device = NS()
scope = {
    "UIDevice": NS(currentDevice=device),
    "UIUserInterfaceIdiomPad": 1,
    "supports_liquid_glass": lambda: device.glass,
}
for module in ("appearance.py", "safe_area.py", "base.py"):
    tree = ast.parse((root / module).read_text())
    tree.body = [
        n for n in tree.body if isinstance(n, ast.FunctionDef) and not n.decorator_list
    ]
    exec(compile(tree, module, "exec"), scope)  # noqa: S102 - isolated local functions


class Scrim:
    def __init__(self, page):
        self.page = page

    def resize(self, width, height):
        self.height = height

    def remove(self):
        pass


scope["NavigationScrim"] = Scrim
status = NS(statusBarFrame=NS(size=NS(height=32)))
window = NS(_impl=NS(native=NS(windowScene=NS(statusBarManager=status))))
cases = 0
for glass, pad, top, hidden, safe_mode, base, detail in product(
    [True, False],
    [True, False],
    [0, 12, 32, 44],
    [True, False],
    [True, False],
    [True, False],
    ["root", None, True, False],
):
    device.glass = glass
    device.userInterfaceIdiom = int(pad)
    safe = NS(top=top, left=24, right=0, bottom=20)
    p = NS(
        scaffold_page=None,
        top_scrim=None,
        native=NS(safeAreaInsets=safe, bounds=NS(size=NS(width=400))),
    )
    assert scope["bind_page"](p)
    assert not scope["bind_page"](p)
    stack = NS(
        container=p if detail == "root" else object(),
        navigation_bar_hidden=hidden,
        interface=NS(window=window, bleed_top=base),
    )
    if detail != "root":
        p.detail_container = NS(detail_bleed_top=detail)
    hide = hidden and detail == "root"
    raw = (32 if top >= 32 else 0) if hide else 86
    expected_base = max(raw, top) if safe_mode else raw
    expected_bleed = base if detail in ("root", None) else detail
    if hide:
        expected_bleed = expected_bleed and glass and pad and top < 32
    previous = None
    for cycle in range(2):
        p.top_inset = raw
        p.allow_top_blur = not hide
        scope["apply_safe_area"](p, safe_mode)
        scope["apply_bleed"](stack, p)
        assert p.bleed_top == expected_bleed
        assert p.original_top_inset == expected_base
        assert p.top_inset == (0 if expected_bleed else expected_base)
        assert (not expected_bleed) or not (p.relay_top or p.allow_top_blur)
        assert bool(p.top_scrim) == bool(not glass and expected_bleed and expected_base)
        if p.top_scrim:
            assert p.top_scrim.height == expected_base
        key = scope["page_edges"](p)
        if cycle:
            assert key == previous
        previous = key
    p.top_inset += 1
    assert scope["page_edges"](p) != previous
    cases += 1
context = NS(scaffold_page=p)
try:
    scope["bind_page"](context)
except AssertionError:
    assert context.scaffold_page is p
else:
    raise AssertionError("accepted foreign page")
print(f"{cases} synthetic policy combinations passed, plus the foreign-owner guard")
