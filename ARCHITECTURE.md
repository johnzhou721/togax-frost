# Frost architecture

Frost supplies optional Toga widgets. PageEntry lets a native scrolling surface reach beneath navigation chrome while keeping the first and last items readable. UIKit draws the visual effect. Toga owns layout, controller containment and navigation. Frost decides which physical edges each opt-in widget may cover.

This guide describes [PageEntry at b6b68d3](https://github.com/johnzhou721/togax-frost/tree/b6b68d3585030403c53f185e898ffcd672c38766) with [the Toga fork at 12f592f0a](https://github.com/johnzhou721/toga/tree/12f592f0a932a362b7bf1f02fdb88c2feebffd3f). The [Sidebar example](https://github.com/johnzhou721/togax-frost/tree/257265768f3daf3b6a8f44d3024daeacf710d7c0/examples/sidebar) is on a separate branch. Its split scaffold and one later document positioning correction are identified below.

## Top bleed and the legacy navigation scrim

1. The scaffold measures the normal inset. [Bleed policy](src/togax_frost/page_entry/ios/scaffolds/appearance.py) resolves the detail override, saves that measurement and sets the layout inset to zero for a bleeding page. A hidden root retains its normal inset unless a Liquid Glass iPad window has a top safe-area inset smaller than its status bar height.
2. [Edge tracking](src/togax_frost/page_entry/ios/container.py) identifies the vertical viewport that actually reaches the top. The scroll document compensates for UIKit's adjusted inset once. Embedded legacy viewports stay below the bar.
3. The [scrim](src/togax_frost/page_entry/ios/scrim.py) belongs to the page, directly below navigation chrome. Only its mask changes with vertical distance from rest. The proxy observes scrolling and adjusted insets, forwarding optional callbacks to the original delegate. Releasing that edge restores the original delegate and the full gradient.

## Where to make a change

| Concern | Code and responsibility |
| --- | --- |
| Public API | [Exports](src/togax_frost/__init__.py) and [PageEntry classes](src/togax_frost/page_entry/__init__.py) inherit Toga's constructors, properties and events. |
| Platform selection | [Package metadata](pyproject.toml) maps the `togax_frost.backend.toga_iOS` group to [the iOS backend](src/togax_frost/page_entry/ios/__init__.py). |
| Runtime and SDK | [iOS compatibility](src/togax_frost/libs/ios.py) selects a design path. [UIKit bindings](src/togax_frost/libs/uikit.py) hold native names and constants. |
| Page ownership | [Standard scaffold wrappers](src/togax_frost/page_entry/ios/scaffolds/base.py) mark root and pushed pages. [Container extensions](src/togax_frost/page_entry/ios/container.py) store permissions and bind legacy scroll views. |
| Geometry | [`_NavigationEdge`](src/togax_frost/page_entry/ios/base.py) chooses edges, manages tracking and expands native bounds. [Widget implementations](src/togax_frost/page_entry/ios/widgets.py) decide which information crosses a viewport boundary. |
| Swipe behavior | [DetailedList](src/togax_frost/page_entry/ios/detailedlist.py) installs a table controller subclass and an independent pan observer. |
| Desktop export | [RenderCanvas](src/togax_frost/auxiliary/render_canvas.py) has its own backend implementations. It shares package discovery with PageEntry and has no role in page layout. |

### Import and installation boundaries

The public classes use `_PageEntry._create()` to resolve the class named by `_entry_point` via `get_factory("togax_frost")`. A `NotImplementedError` from lookup or construction falls back to the ordinary Toga implementation. This assumes Toga implements the widget on that platform. When debugging an unexpected stock view, inspect the resolved implementation and installed entry points first.

The **iOS backend import** installs extensions on Toga's `Container` and wraps four standard `Scaffold` methods. This is process-wide. Ordinary containers inherit false flags and no owner. Ordinary Toga widgets continue using their own implementations. The backend imports these hooks before loading the concrete widgets. Avoid reloading the hook modules in a live app because the wrappers capture the previously installed methods.

The [example requirements](examples/pageentry/pyproject.toml) take Travertino, core and iOS together from the fork's moving `dev` branch. The package's core version floor alone cannot guarantee the requisite backend hooks. Record the resolved revisions for comparisons. Refresh the installed requirements when entry points, Frost or the fork change. See the [build instructions](README.md).

## Page, controller and viewport boundaries

A **page** is a controlled container for one root or pushed screen. A **context** is the content shown before a detail opens. A **document** holds a scroll view's laid-out children. These objects can have different geometry even when they share a controller.

```text
Scene window
└── Scaffold navigation controller
    ├── Root page controller                     scaffold_page = root
    │   └── DetailContainer context              scaffold_page = root
    │       └── DetailedList table controller    child of root
    └── Pushed page controller                   scaffold_page = pushed page
        └── ScrollContainer viewport
            └── Document                         separate layout
```

There are two independent ownership questions.

1. **Who is the UIKit parent?** Toga's [container](https://github.com/johnzhou721/toga/blob/12f592f0a932a362b7bf1f02fdb88c2feebffd3f/iOS/src/toga_iOS/container.py) propagates the nearest controlled container through ordinary contexts and documents. A prebuilt subtree may acquire its parent later. When the owner changes, Toga rebinds existing content so [controller widgets](https://github.com/johnzhou721/toga/blob/12f592f0a932a362b7bf1f02fdb88c2feebffd3f/iOS/src/toga_iOS/widgets/base.py) can detach and attach in order. A tab owns its own children.
2. **Who owns an edge effect?** Frost's `scaffold_page` points at the page to which a legacy tracking call belongs. Only that page points to itself. A Frost detail context forwards the page reference. A plain document can inherit a controller for its children without inheriting page blur. The special Glass sidebar relay forwards side geometry independently.

For a controller-backed child, add the child controller before its view and finish with `didMoveToParentViewController:`. On removal call `willMoveToParentViewController:nil`, detach the view and constraints, then remove the controller. Toga performs these operations. Repeating them in Frost would give two layers responsibility for the same lifecycle.

### Standard scaffold lifecycle

| Point | Frost work | Toga work |
| --- | --- | --- |
| After `Scaffold.__init__` | Mark the root as its own page. | Construct the root, navigation controller and delegate. |
| After `Scaffold.push` | Mark and return the newly created page. | Attach the widget, assign the title and pop callback, and initiate the push. |
| Before `notify_resize` | Reassert the root reference. Permit top coverage only if the bar is visible. | The native layout has calculated the top inset. Notify and refresh when available size changes. |
| Before `pushed_native_layout` | Reassert that page's reference and permit top coverage. | Measure the bar's lower edge and refresh the pushed page on size change. |

A hidden root can still have a status-bar inset. This reserves readable space without granting permission to extend. A pushed page shows a navigation bar even in that window. The [Toga navigation delegate](https://github.com/johnzhou721/toga/blob/12f592f0a932a362b7bf1f02fdb88c2feebffd3f/iOS/src/toga_iOS/scaffolds/base.py) updates the bar again after interactive navigation and detaches popped pages. An interactive Back can be cancelled. Both pages need valid independent state while visible.

## From layout to native bounds

Keep three measurements distinct.

| Quantity | Meaning |
| --- | --- |
| Container insets and permissions | How much space Pack reserves and which of those edges a child can use. A distance alone does not authorize extension. |
| Native bounds and safe area | Where the actual view draws and which part UIKit considers unobscured. Read them on the relevant view after layout. |
| `adjustedContentInset` | The effective adjustment on one scroll view. It affects native offsets and available scroll extent. It can change during a write to `contentSize`. |

Toga computes the available width by subtracting left and right insets from `layout_native.bounds.size.width`, and similarly for height. Pack produces a widget rectangle in that layout. `_NavigationEdge.set_bounds` independently tests every side and passes an expanded rectangle to the native implementation.

```text
eligible top       = allow_top_blur    AND vertical   AND y == 0
eligible bottom    = allow_bottom_blur AND vertical   AND y + height + 1 >= available height
eligible left      = allow_left_blur   AND side(left) AND x == 0
eligible right     = allow_right_blur  AND side(right) AND x + width + 1 >= available width

side(edge)         = horizontal capability OR permitted sidebar relay for this edge
L, T, R, B         = corresponding container inset for each eligible edge, else zero
native rectangle   = (x - L, y - T, width + L + R, height + T + B)
```

The view must have positive width and height. Hidden or undisplayed widgets are ineligible. The one-point tolerance on the far edges accommodates fractional layout. A real top margin or a preceding header stops coverage. The mixin updates tracking, calls `_prepare_viewport` with the selected distances, then lets the inherited implementation apply constraints. Pack's rectangle remains available for sibling layout and future passes.

**Example.** A page is 844 pt high with a 101 pt top reservation and no other vertical deductions. A vertical child at y = 0 with height 743 gets y = −101 and height 844 in the inset layout, which places its native top at the page origin. If UIKit reports 101 pt adjusted top, native y offset −101 means logical position zero. The first row rests below the bar and can slide beneath it. A missing parent controller can leave adjusted top at zero even when the frame looks perfect.

### What crosses each boundary

| Implementation | Behavior |
| --- | --- |
| ScrollContainer | Read `vertical` and `horizontal` from the interface. Only a vertically enabled viewport can take the top. Horizontal-only columns stay below the bar. A viewport without horizontal scrolling can relay a marked sidebar on Glass, even when both axes are off. |
| DetailContainer | Expand the native context, restore the same four logical distances inside it and forward only the permissions actually taken. Copy the sidebar markers for covered sides and the page reference. Clear `last_refreshed_size` and call `setNeedsLayout`. There is no scroll view to bind. |
| DetailedList | Use the table as the scrolling surface. Horizontal eligibility allows swipe-action presentation beneath a sidebar. It does not grant horizontal content panning. |
| WebView | Extend the outer widget and bind its public `native.scrollView` where manual tracking applies. |
| MapView | Use the stock map on the legacy path. On Glass the map can extend and handle its own safe area. No private MapKit scroll view is accessed. |

For nested details, use PageEntry at each context boundary that should pass coverage. A context restores the reservation so a label remains clear while an eligible child can cancel it again. A pushed detail is evaluated from its new page. A vertical scroll document does not pass its top effect down a second time.

## Legacy tracking and Liquid Glass

`supports_liquid_glass()` is cached. It returns false below system major 26, with a truthy `UIDesignRequiresCompatibility`, or with a parsed `DTSDKName` major below 26. If the SDK name is unavailable or unparsable, the other two checks decide. Test design changes after a fresh launch.

- **Glass.** Multiple eligible vertical panes can touch the same top edge. Frost leaves native scroll discovery to UIKit. A row of three vertical lists and a horizontal-only scrolling parent containing three lists therefore have different expectations.
- **Legacy design.** Walk from the candidate to `container.content`. Each intervening parent must be visible, displayed and have exactly one child. This avoids assigning an ambiguous bar to one of several siblings. Before iOS 15 leave discovery to UIKit.
- **Legacy design from iOS 15.** Translate physical left and right to leading and trailing using the owning controller's effective direction. `track_scroll_view` stores a weak reference to the previous page and a set of edges on the widget. Unbind departed edges only if `contentScrollViewForEdge` still returns this view. Bind newly acquired ones. A page change releases all old edges before binding the new set.

Calling `track_scroll_view(widget)` with no distances requests an empty edge set. This is how `_stop_tracking` releases bindings on hide or detach without erasing a successor. Showing a widget with a container explicitly refreshes it, because a visibility change can occur without a Pack pass.

## Documents, offsets and the sidebar relay

### Ordinary scrolling

Toga uses `ScrollableAxes` for the native adjustment policy. Its [scroll delegate](https://github.com/johnzhou721/toga/blob/12f592f0a932a362b7bf1f02fdb88c2feebffd3f/iOS/src/toga_iOS/widgets/scrollcontainer.py) calls the implementation's `update_insets()` when the adjusted values change. The ordinary implementation records both horizontal deductions in `right_inset` and both vertical deductions in `bottom_inset`. UIKit already positions the origin. Splitting the same adjustment into additional logical top and left shifts would apply it twice.

The document fills the usable area. Enabled axes can grow to fit the content layout. The frame must also grow so controls outside the starting viewport receive touches. Directional bounce is independent of persistent scroll range. For an enabled axis, logical position is native offset plus adjusted left or top, and writing it uses the inverse. The maximum is the nonnegative difference between content extent and usable extent, converted to an integer. The current horizontal API measures from the physical left even in RTL.

### A vertical gallery containing horizontal strips

A single adjustment cannot describe both an overlapping sidebar and a nested scroll view's actual native travel. On Glass the parent can mark the affected edge with `left_is_sidebar` or `right_is_sidebar`.

1. In `_prepare_viewport` a non-horizontal viewport writes its received sidebar widths to the document. Ordinary children such as buttons stay in the readable region. A strip that reaches the same side can draw through it.
2. A horizontal scroller takes the side itself and passes zero to its document. A nested child must not subtract the same sidebar again.
3. In `update_insets` read each marked side from the current parent. Write zero for a missing or no-longer-marked side. Apply the native top and bottom deduction and then refresh. On leaving relay mode clear the left offset and use the inherited method to restore the normal deductions.
4. In `content_refreshed` the relay document has full viewport width. Only UIKit's adjusted sides determine the scrollable width. Height is the available document height, enlarged to the content height when vertical scrolling requires it.

```text
viewport width W = 1,032
logical sidebar L = 330, R = 0
ordinary Pack width = 702
native document width = 1,032
scroll width = max(0, W - adjusted.left - adjusted.right)
document origin x = -adjusted.left
```

If the native adjustment is zero, the document starts at zero and scroll width is 1,032. If UIKit contributes 330 pt on the left, the origin is −330 and scroll width is 702. The logical sidebar is 330 in both examples. This prevents an unwanted extra sidebar of horizontal travel while keeping the drawing surface full width.

**Revision boundary.** In this PageEntry revision `content_refreshed` captures the adjusted inset before assigning `contentSize` and uses that snapshot for the frame. The [Sidebar correction at 2572657](https://github.com/johnzhou721/togax-frost/commit/257265768f3daf3b6a8f44d3024daeacf710d7c0) reads the left inset again immediately after the write. UIKit can change it synchronously as scrollability changes. Carry that ordering when integrating the two branches. A stable logical sidebar value cannot substitute for the live native measurement.

## Adding a scaffold

The [split implementation](https://github.com/johnzhou721/togax-frost/blob/257265768f3daf3b6a8f44d3024daeacf710d7c0/examples/sidebar/sidebar/scaffold.py) and [its adapter](https://github.com/johnzhou721/togax-frost/blob/257265768f3daf3b6a8f44d3024daeacf710d7c0/examples/sidebar/sidebar/page_entry.py) are example-local. A new scaffold has to supply the page contract itself.

- Give each page a controller and distinct owner reference. Set `page.scaffold_page = page`. Measure the actual bar in the content stack and set permissions before deciding whether the available size has changed. The standard wrappers only cover Toga’s standard scaffold.
- Distinguish a visible overlapping sidebar from a phone cutout. In the example, require Glass, regular width, the child in an expanded split environment, an uncollapsed split showing the primary beside the secondary, and measurable leading overlap. Apply only that leading side. In RTL it is the right side. Write zero to both sides when collapsed or hidden. Preserve a zero overlap for tiled layouts.
- When permissions change, invalidate the page's layout cache even if the effective dimensions match. On column visibility or mode changes schedule layout for root and pushed pages. Avoid forcing layout inside a navigation transition.
- The example's window installs the split controller. The secondary owns the Toga navigation stack. Keep pop cleanup tied to actual controller membership, release content before reuse and run pop callbacks once. A compact stack can include a primary controller. Depth alone is insufficient.
- Test collapse during an animated push in addition to normal resize. An intermittent navigation bar assertion remains under investigation in the example. A successful settled layout does not certify transition safety.

## DetailedList interaction rules

Frost overrides `create()` because Toga constructs its table controller directly. Compare the [base implementation](https://github.com/johnzhou721/toga/blob/12f592f0a932a362b7bf1f02fdb88c2feebffd3f/iOS/src/toga_iOS/widgets/detailedlist.py) when updating the dependency. Preserve controller and interface references, delegate, separator, action flags, default cell colors, detail indicator and constraints. The subclass inherits Toga's data, action and selection callbacks. Scope new interaction policy to the Frost table.

**Selection, highlight and editing are independent.** A cell can still look gray after its selected flag is clear. An editing session can end and restart during the same pan. A legitimate selection on a different row should survive.

| Event | Required state change |
| --- | --- |
| Touchdown | Let the table supply ordinary feedback. No custom tap recognizer. |
| Pan begins | Mark `panActive`. The observer accepts simultaneous recognition, observes both axes and does not delay or cancel touches. |
| Row editing begins | Deselect the edited path if it is the selected path. Mark `rowEditing`. |
| Either state active | Cancel pending restoration. Disable `allowsSelection` and clear transient highlights on all visible cells, including a previously selected one. `allowsSelectionDuringEditing` stays false. |
| Pan ends or cancels / row editing ends | Clear the corresponding flag. If both are idle, schedule restoration after 15 ms. Cancel stale requests on each new transition. Recheck both flags in the delayed callback. |
| Safe area changes | Call super. End active editing without animation. If UIKit skips the end callback and editing has stopped, reconcile the flag and run the same restoration logic. |

The short delay bridges closely spaced callbacks. The separate pan flag covers longer gaps while the finger is still moving. The observer does not log motion. A tap immediately inside the delay can be lost. Closing an action on a safe area change avoids carrying an obsolete action frame through a resize. Fresh RTL action alignment remains [an open issue](https://github.com/johnzhou721/togax-frost/issues/3).

### When changing refresh timing

Toga schedules a scroll content refresh after updating constraints. UIKit can also report changed insets synchronously. Prepare logical deductions before asking children to refresh. If refreshes are ever coalesced on the main thread, preserve parent-before-child order and allow invalidations raised during a pass to schedule another one. A queued refresh must recheck the current owner, visibility and page attachment. An already popped view can still receive a last layout callback.

## Regression checks by symptom

Use the [PageEntry gallery](examples/pageentry/pageentry/__main__.py). For a control, substitute stock Toga at the widget import while holding the backend, runtime, SDK and window geometry fixed. Test motion and rest separately.

| Symptom | First comparison |
| --- | --- |
| First item behind a title | Compare a direct list with **Two pushes → Volume 40**. Check controller parentage, page top, context frame, adjusted top and offset. Scroll to the end, cancel Back and then return twice. |
| Wrong bar owns a view | On legacy iOS compare one child and multiple siblings, then hide, show, pop and reparent. On Glass scroll only Violin in **Fixed columns**, rotate before another tap and inspect the fade. The iOS 27 phone case is under investigation. |
| Missing edge or excess range | Rotate **Single strip** in both directions. Check Start and End at rest and full width in motion. In **Nested strips** check independent offsets. Compare **Scrolling columns** at widths above and below 810 pt. The outer row should stay below the bar. |
| Wrong effect after Back | Scroll **Article** from 01 to 40, then **Web** from Chapter 1 to 60. Verify the menu takes over after each pop. On Glass pan **Map** and check the controls. |
| Sidebar jumps or hides buttons | Compare parent markers, logical document sides, native adjusted insets on both sides of the `contentSize` assignment, document frame and content offset. Try a side swap and a viewport with both axes off. |
| Gray row or misplaced action | Compare inline, nested and pushed lists. Try both actions, partial cancellation, rapid reversal, preselection followed by a hold and a normal tap afterward. Hide or resize with an action exposed, then start a fresh swipe. Capture highlight, selected path, editing and callback count independently. |

## RenderCanvas

Desktop canvas export has a separate lifecycle. Omitting `size` delegates to Toga's native export. A positive target size scales an existing drawing without emitting `on_resize`. Finish layout first. [Cocoa](src/togax_frost/auxiliary/cocoa/render_canvas.py) caches the native display into a bitmap. [GTK](src/togax_frost/auxiliary/gtk/render_canvas.py) scales a Cairo context. [Qt](src/togax_frost/auxiliary/qt/render_canvas.py) renders with a painter window. [WinForms](src/togax_frost/auxiliary/winforms/render_canvas.py) initializes drawing imports after the backend and scales the graphics context. Avoid `reset_transform` for portable scaled drawings. Several implementations explicitly reject it.
