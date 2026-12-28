# Sidebar

Run this iOS example on a Mac with Git, Xcode and Briefcase. Use the iOS 26 SDK or newer to see Liquid Glass.

```sh
cd examples/sidebar
briefcase run iOS -u -r
```

The split view has one selected library item. Each column has its own navigation controller. UIKit manages collapse and expansion. The [scaffold](sidebar/scaffold.py) and its [PageEntry patch](sidebar/page_entry.py) live entirely in this example. To compare with stock Toga, remove the patch import in [the app](sidebar/__main__.py) and replace `from togax_frost import page_entry as widgets` with `import toga as widgets`.

Tap **Disable sidebar** below **Open Coast study** to use a single PageEntry stack. Tap **Enable sidebar** to restore split navigation. Each mode keeps its own gallery, scroll position and starred rows. The native Library button only reveals or hides the primary column while split navigation is enabled.

## What to try

1. On a wide iPad, drag a color strip sideways. Where the sidebar covers the secondary view, the colors should slide beneath it. Scroll vertically to check the title bar. The buttons should stay clear of the sidebar.
2. Tap **Open Coast study**. Pan the grid in both directions and toggle the sidebar. The first swatch should remain reachable. Swipe back to the same gallery position.
3. Narrow the window while a study is open. UIKit should collapse the columns into navigation, with no reserved sidebar gap. Go back to **Library**, select **Color studies**, then widen the window again.
4. On iPhone or iOS 18, check that navigation still works and the sideways scroll range excludes any extra sidebar space.
5. Compare the lists below the Coast and Orchard buttons with the sidebar open and closed. The first is a DetailContainer context. Tap a palette to open its 40 swatches, then go back. The second is a standalone list. Scroll it to Orchard 40 and check that the labels stay clear of the sidebar.
6. Swipe a list row to reveal **Star** on the trailing edge. Tap it, then use **Unstar** on the leading edge. Repeat with the sidebar open and check that row labels remain readable at rest.
7. Tap **Open Dusk study** and immediately narrow the window while the grid is still opening. The study should finish opening once. Also try opening a study while compact and immediately expanding. Expand again while going back. Check for a blank column, an extra Back step, a stale title or a crash. Repeat with a cancelled back swipe and a rapid reversal of the resize.

The patch uses the secondary page’s actual safe area. If UIKit places the views side by side with no overlap, the page keeps its normal width. In a right-to-left layout the sidebar follows the leading edge.
