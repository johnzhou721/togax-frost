# Report on the final stage of the PageEntry sublibrary

## API

https://github.com/johnzhou721/togax-frost/blob/image-edges/src/togax_frost/page_entry/__init__.py

The API for PageEntry consists of a copy of that of upstream Scaffold, all the scroll widgets, as well as DetailContainer.

The API is expected to include every upstream scaffold variant as well later in the process. The Scaffold API consists of
- `safe_mode`, to opt into entirely safe areas, and
- `bleed_top`, to let softer forms of content, preferrably images, extend into the top area.

DetailContainer contains an additional `detail_bleed_top` API to override the global `bleed_top` on each scaffold.

There is an additional interface, ImageView, described below.

## Design specifications

The base behavior of the updated widgets essentially mandate that all scrolling can extend into unsafe areas, except in nested cases, EXCEPT again in cases where:
- The occluded of the nested is either a sidebar, or has no other bars at all.  In this case, no effects will be lost because of the cross-axis nesting.

In `safe_mode`, even edges without bars that contains a notch, etc. will be inset.

In `bleed_top`, after the hierarchial resolution to a container, all cases, with or without a scrollview, except:
- Ineligible scrollviews in iOS 18 (described below), and
- Root pages with the navigation bar hidden, EXCEPT on a Liquid Glass iPad when the top safe area inset is smaller than the status bar height.  Pushed pages still have their own navigation bar.
- DetailedList and WebView content.

... will bleed into the top.  When a ScrollContainer bleeds into the top, its top will be unable to be pulled down to line up with the navigaion bar.

An ImageView will scale to fill instead of scale to fit; on iOS 26+, if the ImageView was treated purely as a scrolling widget and is deemed eligible to extend into left/right, it'll reflect and blur into left and right paddings only.

The philosophy behind all modes except `safe_mode` and `bleed_top`, in 1 line:  **If it's valid Pack, it's valid PageEntry.**  PageEntry should only influence the parts that gets scrolled away, and the main window area layout MUST be pixel-by-pixel identical, modulo native bugs that have no easy workaround.

## Monkey-patching and subclassing Toga

### Containers

Containers must be patched to include lots and lots of states that will be used throughout the rest of the bookkeeping.

https://github.com/johnzhou721/togax-frost/blob/image-edges/src/togax_frost/page_entry/ios/container.py#L15-L26

- `Container.scaffold_page` points to the root or pushed page responsible for scroll tracking.
    - Set to the page itself by `bind_page` in the scaffold subclass.
    - Propagated to the context in `DetailContainer._prepare_viewport`.  A ScrollContainer document leaves it at `None`.
- `Container.bleed_top`: The result of stacking and translating a scaffold and DetailContainer's top bleed onto the container.
- `Container.top_scrim`: A reference to a Scrim proto-widgetm, described in last section of scaffold subclassing
- `Container.allow_top_blur`, etc: Whether extending views into top, botton, left, or right is allowed.
- `Container.relay_left`, etc: Whether extending **nested** views into top, bottom, left, or right, is allowed.
    - Last few states kept track in native relayout handlers of scaffold machinery to dynamically authorize/deauthorize.

https://github.com/johnzhou721/togax-frost/blob/image-edges/src/togax_frost/page_entry/ios/container.py#L29C5-L68

Scroll-view tracking is done by a monkeypatch, `Container.track_scroll_view`.  Its job is to ensure that both the native controller and a scrim proto-widget, if existing, keeps track of the current eligible scroller.

The function
```
def track_scroll_view(self, widget, *, top=0, bottom=0):
```
- invokes and sets `Widget._prev_scaffold_page` to manage proper tracking of the last scaffold page, to remove old tracking when moving between controllers.
- Invokes and sets `Widget._tracked_edges` to cache what edge your widget is currently hooked up to.
- Also uses `Container.top_scrim` to ensure the scrims get the correct state of scroll views; checks `widget._track_bleeding_scroll` to ensure that your widget will indeed influence whether you need a top scrim.

**REFACTOR**  Be careful if we simplify this when bottom toolbars come along.  A different scroll view might have taken over an edge during navigation, so we only clear the binding if it still belongs to us.

### Scaffold registration

https://github.com/johnzhou721/togax-frost/blob/image-edges/src/togax_frost/page_entry/ios/scaffolds/base.py

On iOS we use `@toga.register_impl("Scaffold")` to register one subclass for both Toga and Frost.  Import PageEntry before creating the scaffold since existing instances keep their original implementation.  The Sidebar example does the same thing for `SplitScaffold`.

A push function upstream
```
    def push(self, widget, title, on_pop):
```
pushes an additional container!  After `super().push(...)` we call `bind_page` on the returned container, just like we do for the root after initialization.

Upstream sets content, but propagation to the context happens later in `DetailContainer._prepare_viewport` during layout.

On `notify_resize` and `notify_pushed_resize`, which are functions for when the native layout of either the root page or any pushed pages change upstream, we call `bind_page` and set `allow_top_blur` to authorize the extension before Toga lays out and set_bounds in Widget subsequently reads it.

Why call `bind_page` again?  UIKit can lay out the pushed page before `push` returns.  Whichever call gets there first sets `scaffold_page`, and the rest assert that the page owns itself.

### Scaffold: subclassing

We use `hasattr` on the interface to decide whether to run each of the two transformers.  Plain Toga scaffolds still get the initial blur permissions.

The new safe area functionality demands additional checks in layout; i.e. flipping a phone can result in the same area to be laid out in, but different margin parameters.  In particular, several helpers are used.

#### notify_resize

- First set `container.allow_top_blur = not self.navigation_bar_hidden`.  The split scaffold also checks which side the visible sidebar is on.
- Next, if the interface has `safe_mode`, `safe_area.apply_safe_area` modifies the insets and blur permissions for the container based on safe mode.
- If the interface has `bleed_top`, `appearance.apply_bleed` modifies the container in a way such that permissions, insets, and scrims are correct.
- `appearance.page_edges` packs together all the page edges of a container so the layout parameters can be compared.  If they changed, clear `self.last_refreshed_size` before calling `super().notify_resize(container)`.

Then come all the usual shenanigans of upstream.

#### notify_pushed_resize

Basically same as `notify_resize` EXCEPT we set `container.allow_top_blur = True` since a pushed page always shows the navigation bar.  We clear `container.last_refreshed_size` on an edge change and skip detached pages.

Upstream Toga now measures the bar in `pushed_native_layout` and calls `notify_pushed_resize`.  So we get to run the same two transformers here and leave the actual refresh to `super().notify_pushed_resize(container)`.


#### push_detail

push_detail is an alternative implementation of the pushing of a container, that additionally attaches `page.detail_container` as a property.  That property is then used in getattr for `appearance.py`, described below

#### The behavior of all the helpers

`appearance.page_edges` our additional cache builder of edge properties that needs to be compared for a refresh.

`appearance.apply_bleed` takes a page, and modifies its permissions, insets, as well as scrim if needed to support bleeding.  **Here comes the getattr for detail_container of a page** to determine whether it should bleed, falling back to the scaffold's bleed_top property.  Then we check the hidden root bar exception described above.
- Next, `page.bleed_top` is assigned for widgets to do the assignment and when bleeding we set `top_inset` to zero and both `allow_top_blur` and `relay_top` to `False`, so widgets can take over the handling.  Then comes some trivial logic to update the scrim proto-widget.


#### The scrims

https://github.com/johnzhou721/togax-frost/blob/image-edges/src/togax_frost/page_entry/ios/scrim.py

So scrolling and content inset changes are proxied-delegated to update fade.  The fade appearance gets lighter as you go down and when the full height of the navbar has been scrolled, disappear.  Rest is some logic we don't need to care about, `track` hooks up the swizzling.




## Widget Implementations

Widget state includes:
- `Widget.set_bounds` reads `self.container.scaffold_page`.  Propagated in `DetailContainer._prepare_viewport` and must be propagated for any more container widgets that does not introduce another coordinate system.  DetailContainer counts because it's essentially the same page of layout going on...
- `Widget._prev_scaffold_page` — which keeps track of its previous `scaffold_page` property.  Despite its state on widget, it is reassigned **exclusively by `track_scroll_view`!**
- `Widget._tracked_edges`, used by `track_scroll_view` to do bokkeeping.
- `scroll_vertical` and `scroll_horizontal` — really flags for extension, self-explanatory
- Widget-level `_bleed_top` documents whether current widget can bleed.  Modified in set_bounds.
- `_track_bleeding_scroll` is class property for if you need a scrim to track you for bleed.
- `_can_relay` classvar

### Base
``_eligible`` returns if it's fine to extend.  Tracks legacy bar behavior and walks up the unambiguous chain of widgets; exceptions made for nested scrollviews which are fine; since sidebar blurring doesn't exist pre-iOS 26, nested extensions are only permitted over no bars at all so it's fine.

``set_bounds`` is the meat of this.  Essentialy, first if you reach the edge, your container allows it, and you either scroll on that axis or can relay that edge, you can extend.  Then, if you extended into top or are currently bleeding and need a track, we track you.  Finally prpare viewport—self.explanatory, reassign bounds.

### DetailContainer

show_detail overriden so scaffold can get proper context about detailcontainer config.

refresh_detail_bleed called by interface to notify changes on bleed property.

`_prepare_viewport` viewport prep essentially copies all the properties in to a subcontext, and delegates the `scaffold_page`. Insets put in, refresh... last_refreshed_size manages context pane!

### ScrollContainer
In `set_bounds` If you're bleeding top but you can't then apply a patch so the scroll view bounds no longer overlaps.

`_prepare_viewport`: Easy enough, relay is also set to bool because if you can't relay this widget wouldn't have extended cross-axis anyways.

`_set_document_insets` takes inset values, and then on consumed axis where we dont interfere (left == right == 0) use UIKit values, on non-consumed axes use our own.  And then handling for bleed_top through offsetting the native top_inset away.

`update_insets` is upstream entry point for inset change.  When UIKit calls `scrollViewDidChangeAdjustedContentInset_` on the delegate, `_set_document_insets` can read new values for those, and then the parameters given to it for non-consumed axes essentially replicates prepare_viewport, where the inner document params are changed.

`content_refreshed` starts by saying if we aint doing anything with non-consumed and aren't bleeding then we just delegate to super.
- Then we first calculate width and height regularly, but then if bleeding top subtract the top value, then if we're relaying we have to use the native parameters not our own.
- Then it's content size setting, and adjusting the insets etc. to all line up with frame basically simplifying beccause you're doing -left and -top, BUT... gotta be careful and use newly adjusted fresh insets else it'll jitter during split resizing...


### ImageView

All pretty easy, just gotta wrap the iamge up and pretend it's a scroll view.  Horizontal only, over sidebars, vertcial people go bleed your tops.

### Other widgets

Trivial.  DetailedList patch is local!