# Sidebar

Run this iOS example on a Mac with Git, Xcode and Briefcase. Use the iOS 26 SDK or newer to see Liquid Glass.

```sh
cd examples/sidebar
briefcase run iOS -u -r
```

The split view has one selected library item. Each column has its own navigation controller. UIKit manages collapse and expansion. The [scaffold](sidebar/scaffold.py) and its [PageEntry patch](sidebar/page_entry.py) live entirely in this example. The scaffold owns navigation and measures the normal top inset. Importing the PageEntry adapter patches the base measurement method to support sidebar underlap. The demo uses its SplitScaffold subclass to opt into top bleed and scrim handling.

Tap **Disable sidebar** below **Open Coast study** to use a single PageEntry stack. Tap **Enable sidebar** to restore split navigation. Each mode keeps its own gallery, scroll position and starred rows. The native Library button only reveals or hides the primary column while split navigation is enabled.

Use **Hide navigation bar** to hide the gallery bar. The choice follows you between split and single modes. Studies and swatch lists still show Back. Returning to the gallery restores the choice. Tap **Show navigation bar** to restore the title and Library controls. This demo uses the iOS window implementation to simulate a hidden root bar.

**Gallery top bleed** lets the first strip extend behind the top bars in either mode. Each study has its own **Study top bleed** switch after row 02 at the leading edge. Both start off. Gallery and per-palette settings last until the app quits and carry across sidebar changes. Swatch lists retain normal spacing.

## What to try

1. On a wide iPad, drag a color strip sideways. Where the sidebar covers the secondary view, the colors should slide beneath it. Scroll vertically to check the title bar. The buttons should stay clear of the sidebar.
2. Tap **Open Coast study**. Pan the grid in both directions and toggle the sidebar. The first swatch should remain reachable. Swipe back to the same gallery position.
3. Narrow the window while a study is open. UIKit should collapse the columns into navigation, with no reserved sidebar gap. Go back to **Library**, select **Color studies**, then widen the window again.
4. On iPhone or iOS 18, check that navigation still works and the sideways scroll range excludes any extra sidebar space.
5. Compare the lists below the Coast and Orchard buttons with the sidebar open and closed. The first is a DetailContainer context. Tap a palette to open its 40 swatches, then go back. The second is a standalone list. Scroll it to Orchard 40 and check that the labels stay clear of the sidebar.
6. Swipe a list row to reveal **Star** on the trailing edge. Tap it, then use **Unstar** on the leading edge. Repeat with the sidebar open and check that row labels remain readable at rest.
7. Tap **Open Dusk study** and immediately narrow the window while the grid is still opening. The study should finish opening once. Also try opening a study while compact and immediately expanding. Expand again while going back. Check for a blank column, an extra Back step, a stale title or a crash. Repeat with a cancelled back swipe and a rapid reversal of the resize.

The patch uses the secondary page’s actual safe area. If UIKit places the views side by side with no overlap, the page keeps its normal width. In a right-to-left layout the sidebar follows the leading edge.

## Known bug in collapsed navigation on iOS 18

Launch Sidebar on an iPhone 16 Pro running iOS 18.3 with the split enabled. The gallery could open blank because the secondary navigation bar ended 56⅓ points above its parent’s origin. Passing that negative inset to PageEntry triggered a layout assertion.

Upstream Toga computes the visible bar’s bottom from its frame. This example diverges only when a page expects a navigation bar and the secondary bar ends at or above zero. It then uses the page’s top safe area as a workaround. The underlying bug remains open. A lasting fix should measure the bar that actually covers the page during collapse and expansion. We have reproduced this in the split example only.

For a plain iPad window with the root bar hidden, rounded corners can contribute to the top safe area. Keep Toga’s status bar check there. Use the status bar height only if the safe area accommodates it, otherwise use zero. Pushed pages show their own navigation bar.

## Horizontal background extension

The gallery uses Frost ImageView inside a vertical scroll view. Tap **Open static image** below **Open Coast study** to view the same artwork without a scroll view. Toggle **Safe mode** there or in the gallery. On iOS 26 and later, UIKit extends the image background into the landscape phone’s side insets when safe mode is on. Earlier systems fill the available row without extensions. An overlapping Library sidebar reserves its edge even when safe mode is off. The sharp area follows the ordinary content bounds.

## Header artwork

The gallery and studies include public-domain JPEGs from The Metropolitan Museum of Art. They load offline. Study headers use regular Toga ImageViews and scroll with the content on both axes.

| Header | Artist | Met collection record |
| --- | --- | --- |
| Gallery | Vincent van Gogh | [Wheat Field with Cypresses](https://www.metmuseum.org/art/collection/search/436535) |
| Coast | Katsushika Hokusai | [The Great Wave](https://www.metmuseum.org/art/collection/search/45434) |
| Orchard | Vincent van Gogh | [The Flowering Orchard](https://www.metmuseum.org/art/collection/search/436527) |
| Dusk | Winslow Homer | [Moonlight, Wood Island Light](https://www.metmuseum.org/art/collection/search/11127) |
| Clay | Katsushika Hokusai | [Red Fuji](https://www.metmuseum.org/art/collection/search/55736) |
