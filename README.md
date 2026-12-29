# The Frost Component Library

Optional widgets for Toga by @johnzhou721. Importing Frost leaves the standard Toga widgets and backend registrations alone.

## PageEntry

PageEntry lets moving content show through the iOS navigation bar. UIKit supplies the blur and scroll edge effects. To opt in, replace the scrolling widget where it is constructed. Keep the same window, scaffold and styles. If the scroller is in a detail context, use `page_entry.DetailContainer` around it.

```python
import toga
from toga.constants import COLUMN
from togax_frost import page_entry

# Inside App.startup(), after creating self.main_window
self.main_window.content = page_entry.ScrollContainer(
    horizontal=False,
    content=toga.Box(
        direction=COLUMN,
        children=[toga.Label(f"Row {i}", height=60) for i in range(80)],
    ),
)
```

You can also use `from togax_frost.page_entry import ScrollContainer`. The top-level `togax_frost` package exports all five widgets and `RenderCanvas` from `togax_frost.auxiliary`.

| Widget | iOS behavior |
| --- | --- |
| `page_entry.ScrollContainer` | Extends a vertical viewport beneath the bar. The document uses Toga's inset-aware positioning. |
| `page_entry.DetailContainer` | Passes the navigation inset through the context and preserves its logical layout height. |
| `page_entry.DetailedList` | Lets rows scroll under the bar, including in a detail context. An open swipe action closes when the list's safe area changes. |
| `page_entry.WebView` | Uses the web view's own scroll view for navigation tracking. |
| `page_entry.MapView` | Extends under the title bar only with Liquid Glass. Uses the stock Toga map on iOS 18 and earlier and in compatibility mode. |

Other platforms use the corresponding stock widget wherever Toga implements it. Each class inherits the Toga constructor, events and public API. You can freely mix opt-in and ordinary widgets.

### Navigation and nesting

On iOS, loading the PageEntry backend adds `allow_top_blur`, `allow_bottom_blur`, `allow_left_blur` and `allow_right_blur` to Toga containers. They default to false. PageEntry hooks the scaffold’s root and pushed layouts to enable top blur for visible navigation bars. Other owners can set the flags and corresponding insets on their own containers before layout. Owners can also set `relay_top`, `relay_bottom`, `relay_left` or `relay_right` to let a scroll view pass that edge to its document when the corresponding axis does not scroll. Leave relay disabled for navigation bars and toolbars.

PageEntry uses the **owning screen's** top inset. It adjusts only the native view's top and height, keeping the bottom edge and Pack layout unchanged. UIKit accounts for the covered area with adjusted content insets. Leave the top margin at zero to meet the bar. A header, spacer or positive top margin above the scroller keeps it below the bar.

- The root of a window with a hidden navigation bar stays unchanged. A pushed detail has its own navigation bar and can use PageEntry even in that window.
- Use `page_entry.DetailContainer` at each level of a nested context. A stock `toga.DetailContainer` stops the effect at its context boundary. The context stays on its original screen. Each pushed detail is evaluated separately, including during a swipe back. Nested detail containers use the same rule.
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

Scroll the first list, open **Two pushes**, select a volume, then swipe back. On iOS 26 and 27 with Liquid Glass, compare **Fixed columns** and **Scrolling columns**. Scroll each list vertically. In the fixed row, each list should fade under the title bar. In the horizontally scrolling row, all lists should stop below it. To compare layouts, change `widgets = page_entry` to `widgets = toga` in [the demo](examples/pageentry/pageentry/__main__.py) and run `briefcase run iOS -u`. Compare first and last rows, scroll range and the position of the list on return. Use the iOS 26 SDK for Liquid Glass.

Frost and the [demo](examples/pageentry/) share the [MIT license](LICENSE). After updating the package or its entry points, run `briefcase run iOS -u -r` from the example directory.

## Development

Install `pre-commit` and run `pre-commit install` from the checkout. Use `pre-commit run --all-files` to run the same checks as Frost’s lint workflow.

## RenderCanvas

```python
from togax_frost import RenderCanvas

canvas = RenderCanvas()
# After layout and drawing
image = canvas.as_image(size=(1200, 800))
```

RenderCanvas is a Toga Canvas with an optional pixel size for image export. Pass a `toga.Size` or a pair of positive integers. Omitting the size uses the backend's normal export. Sized export scales the existing drawing without a resize event. It is available on Cocoa, GTK, Qt and WinForms. Avoid `reset_transform` in drawings intended for scaled export.

## Top bleed on iOS

Use a PageEntry scaffold to start the whole page behind the navigation or status bar, including static content. The default is `False`.

```python
from togax_frost import page_entry

stack = page_entry.Scaffold(content=gallery, bleed_top=True)
window.content = stack
```

Set `stack.bleed_top` at runtime to change the default for the root and all inheriting details. Set `page_entry.DetailContainer(..., detail_bleed_top=False)` to reserve space on its pushed page, `True` to bleed or `None` to follow the scaffold. Each push resolves independently, including nested pushes.

On iOS 18 a bleeding page with a visible navigation bar gets a noninteractive blur and adaptive tint beneath UIKit’s navigation bar. The gradient spans the original top inset and ends at the bar’s lower edge. Its opacity decreases continuously from the top. It stays fixed behind the navigation bar. Every PageEntry scroll view tracked at the top edge fades the mask over one original top inset, regardless of viewport size. Horizontal panning has no effect. It stays in place on static pages and when an embedded scroll view cannot drive the native material. Such a viewport remains below the bar. A hidden root bar suppresses bleed without discarding the preference inherited by pushed pages. The same policy applies to the legacy compatibility design. On Liquid Glass iPads only, a hidden root may still bleed when its top safe-area inset is strictly smaller than the scene’s status bar height.

Use PageEntry scroll and detail containers along the top edge. A vertical PageEntry scroll view compensates for the top adjustment in its document layout. DetailedList and WebView retain UIKit's automatic content adjustment. Keep important text and controls clear of system bars. Other platforms fall back to Toga's ordinary scaffold.

See the [Bleed demo](examples/bleed/README.md).

## Safe mode on iOS

Use `togax_frost.Scaffold(content, safe_mode=True)` for a navigation stack that reserves all four safe edges on the root and on pushed pages. This is the Frost default. Set `scaffold.safe_mode = False` to keep only the original navigation and sidebar measurements. Plain Toga scaffolds are unchanged.

An edge-touching Frost scroll view can extend its viewport through an inset. On a scrolling axis UIKit handles the offset. On the other axis the document keeps the inset for its children, so a nested strip can reach the same edge without moving neighboring controls. A navigation bar or toolbar stops this handoff. A sidebar permits it.

## ImageView on iOS

Use `togax_frost.ImageView(image, height=196)` for an aspect-fill image on iOS 26 and later. Frost disables automatic content placement on Apple’s [UIBackgroundExtensionView](https://developer.apple.com/documentation/uikit/uibackgroundextensionview). The image fills its original Pack rectangle. Only the wrapper extends into the left and right insets. UIKit supplies the continuation without stretching the image across those insets. A parent page can still opt into top bleed independently.

The widget works directly on a page or inside a Frost vertical scroll view. A horizontal scroller consumes its own side insets, so images inside it receive no second extension. Earlier iOS releases use aspect fill within the same Pack rectangle, without background extension. Other platforms use Toga's standard ImageView.
