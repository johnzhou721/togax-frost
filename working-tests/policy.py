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
    "system_version": lambda: 18,
    "UIDevice": NS(currentDevice=device),
    "UIUserInterfaceIdiomPad": 1,
    "supports_liquid_glass": lambda: device.glass,
}
for module in ("appearance.py", "safe_area.py", "base.py"):
    tree = ast.parse((root / module).read_text())
    if module == "base.py":
        # Exercise the scaffold's actual layout baseline without loading UIKit.
        tree.body.extend(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.FunctionDef) and node.name == "apply_page_edges"
        )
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
        native=NS(window=None, safeAreaInsets=safe, bounds=NS(size=NS(width=400))),
    )
    assert scope["bind_page"](p)
    assert not scope["bind_page"](p)
    stack = NS(
        container=p if detail == "root" else object(),
        navigation_bar_hidden=hidden,
        interface=NS(window=window, bleed_top=base, safe_mode=safe_mode),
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
        scope["apply_page_edges"](stack, p)
        assert p.bleed_top == expected_bleed
        if not expected_bleed and not hide:
            assert p.allow_top_blur and not p.relay_top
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


def check_keyboard(enabled):
    # A page with a 34-point system inset and 12 points already added by the app.
    safe = NS(top=0, left=0, right=0, bottom=46)
    extra = NS(top=3, left=4, right=5, bottom=12)
    changes = []

    def set_extra(value):
        changes.append(value.bottom)
        safe.bottom = 34 + value.bottom

    keyboard = NS(height=0)
    page = NS(
        native=NS(window=window, safeAreaInsets=safe),
        controller=NS(
            additionalSafeAreaInsets=extra, setAdditionalSafeAreaInsets=set_extra
        ),
        original_top_inset=0,
        bleed_top=False,
        _keyboard_guide=NS(layoutFrame=NS(size=keyboard)),
        top_inset=86,
    )
    stack = NS(
        container=page, navigation_bar_hidden=False, interface=NS(safe_mode=enabled)
    )
    for height in (0, 20, 46, 336, 336, 290, 0, 0):
        keyboard.height = height
        scope["apply_page_edges"](stack, page)
        expected = height if height > 46 else (46 if enabled else 0)
        assert page.bottom_inset == expected
        assert page.allow_bottom_blur == page.relay_bottom == bool(expected)
        assert safe.bottom == max(46, height)
        assert (extra.top, extra.left, extra.right) == (3, 4, 5)
    assert changes == [302, 256, 12]


check_keyboard(True)
check_keyboard(False)
print("Keyboard growth, shrink, repeated layout and dismissal passed in both modes")

# A measured toolbar blocks extension. The sidebar keeps its own permissions.
page = NS(
    native=NS(window=None, safeAreaInsets=NS(top=44, bottom=64, left=20, right=0)),
    top_inset=86,
    original_top_inset=0,
    bleed_top=False,
)
stack = NS(container=page, navigation_bar_hidden=False, interface=NS())
scope["apply_page_edges"](stack, page)
page.bottom_inset = 48
page.left_inset = 320
page.allow_left_blur = page.relay_left = True
scope["apply_safe_area"](page, True)
assert (page.bottom_inset, page.allow_bottom_blur, page.relay_bottom) == (
    64,
    False,
    False,
)
assert (page.left_inset, page.allow_left_blur, page.relay_left) == (320, True, True)
assert (page.top_inset, page.allow_top_blur, page.relay_top) == (86, True, False)

# Hide the sidebar and toolbar and turn off safe mode on the same page.
stack.interface.safe_mode = False
scope["apply_page_edges"](stack, page)
assert page.bottom_inset == page.left_inset == page.right_inset == 0
assert not (page.allow_left_blur or page.relay_left)
print("Measured toolbar, sidebar and fresh edge baseline passed")
