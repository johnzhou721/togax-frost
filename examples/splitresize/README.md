# Split Resize

This standalone Briefcase app uses UIKit through Rubicon-ObjC. It mirrors the [Sidebar demo](../sidebar/) with two navigation controllers and the secondary column on top after collapse. UIKit handles the transition. There is no Toga, PageEntry, custom animation or manual transfer of view controllers.

On a Mac with Xcode and Briefcase, run the following and choose a resizable iPad.

```sh
cd examples/splitresize
briefcase run iOS -ur
```

1. Start wide enough to see **Library** and **Color studies** side by side. Bring the window close to the width at which the sidebar collapses.
2. Tap **Open Dusk with a 1 s stall** and immediately drag the window narrower through the collapse threshold. A one-second pause is intentional. The app should stay open on an indigo page titled **Dusk**.
3. Expand again and go back. Repeat with **Open Dusk with 1536 labels** for synchronous Auto Layout work and **Open Dusk** for an ordinary animated push. The label grid is deliberately clipped to the page.
4. Also try collapsing during Back and expanding during a push from compact width. Check that Back returns to the gallery and that selecting **Color studies** from the compact library still works.

If the app terminates, compare the exception reason with the Sidebar crash. Look for `UINavigationBar` reporting that the top item belongs to a different navigation bar. Record the iPad model, OS version, row and resize direction. A matching crash would reproduce the failure without Toga or PageEntry.
