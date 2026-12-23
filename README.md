# The Frost Component Library

Optional widgets for Toga by @johnzhou721. Importing Frost leaves the standard Toga widgets and backend registrations alone.

## PageEntry

PageEntry lets moving content show through the iOS navigation bar. UIKit supplies the blur and scroll edge effects. To opt in, replace the scrolling widget where it is constructed. Keep the same window, scaffold and styles. If the scroller is in a detail context, use `PageEntry.DetailContainer` around it.

```python
import toga
from toga.constants import COLUMN
from togax_frost import PageEntry

# Inside App.startup(), after creating self.main_window
self.main_window.content = PageEntry.ScrollContainer(
    horizontal=False,
    content=toga.Box(
        direction=COLUMN,
        children=[toga.Label(f"Row {i}", height=60) for i in range(80)],
    ),
)
```

You can also import individual classes from `togax_frost.pageentry`.

| Widget | iOS behavior |
| --- | --- |
| `PageEntry.ScrollContainer` | Extends a vertical viewport beneath the bar. The document uses Toga's inset-aware positioning. |
| `PageEntry.DetailContainer` | Passes the navigation inset through the context and preserves its logical layout height. |
| `PageEntry.DetailedList` | Lets rows scroll under the bar, including in a detail context. |
| `PageEntry.WebView` | Uses the web view's own scroll view for navigation tracking. |
| `PageEntry.MapView` | Extends under the title bar only with Liquid Glass. Uses the stock Toga map on iOS 18 and earlier and in compatibility mode. |

Other platforms use the corresponding stock widget wherever Toga implements it. Each class inherits the Toga constructor, events and public API. You can freely mix opt-in and ordinary widgets.

### Navigation and nesting

PageEntry uses the **owning screen's** top inset. It adjusts only the native view's top and height, keeping the bottom edge and Pack layout unchanged. UIKit accounts for the covered area with adjusted content insets. Leave the top margin at zero to meet the bar. A header, spacer or positive top margin above the scroller keeps it below the bar.

- The root of a window with a hidden navigation bar stays unchanged. A pushed detail has its own navigation bar and can use PageEntry even in that window.
- Use `PageEntry.DetailContainer` at each level of a nested context. A stock `toga.DetailContainer` stops the effect at its context boundary. The context stays on its original screen. Each pushed detail is evaluated separately, including during a swipe back. Nested detail containers use the same rule.
- On iOS 18 and earlier, or in design compatibility mode, use a single path to the scrolling view. Single-child boxes and detail contexts can wrap it. On iOS 15 and later in this mode, PageEntry tells the screen controller which scroll view to track. Older systems use UIKit's own discovery.
- With Liquid Glass on iOS 26+, several panes can meet the same edge. Place vertical panes directly in a horizontal Box to let each scroll beneath the title bar. A horizontal-only ScrollContainer keeps its original height and clips its columns below the bar. A vertical scroller owns the edge and its children cannot claim it a second time.
- A stock scroll viewport or a separate tab controller is a boundary. PageEntry does not change bottom bars, navigation delegates or a window's safe area.

### Run the iOS example

Briefcase fetches Travertino, Toga core and the iOS backend from [johnzhou721/toga on dev](https://github.com/johnzhou721/toga/tree/dev). It builds Frost from this checkout. On a Mac with Xcode and Git, start at the root of the Frost repository.

```sh
cd examples/pageentry
python3 -m venv .venv
source .venv/bin/activate
python -m pip install briefcase
briefcase run iOS
```

Scroll the first list, open **Two pushes**, select a volume, then swipe back. On iOS 26 and 27 with Liquid Glass, compare **Fixed columns** and **Scrolling columns**. Scroll each list vertically. In the fixed row, each list should fade under the title bar. In the horizontally scrolling row, all lists should stop below it. To compare layouts, change `widgets = PageEntry` to `widgets = toga` in [the demo](examples/pageentry/pageentry/__main__.py) and run `briefcase run iOS -u`. Compare first and last rows, scroll range and the position of the list on return. Use the iOS 26 SDK for Liquid Glass.

For your own Briefcase project, copy the Git requirements from [the example configuration](examples/pageentry/pyproject.toml) and replace `../..` with the path to your Frost checkout. Install Frost as a package so Toga can discover the `togax_frost.backend.toga_iOS` entry points. A new platform can supply any subset of these names in its own Frost backend group.

## RenderCanvas

```python
from togax_frost import RenderCanvas

canvas = RenderCanvas()
# After layout and drawing
image = canvas.as_image(size=(1200, 800))
```

RenderCanvas is a Toga Canvas with an optional pixel size for image export. Pass a `toga.Size` or a pair of positive integers. Omitting the size uses the backend's normal export. Sized export scales the existing drawing without a resize event. It is available on Cocoa, GTK, Qt and WinForms. Avoid `reset_transform` in drawings intended for scaled export.
