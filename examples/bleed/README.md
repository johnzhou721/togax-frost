# Top bleed

From this directory run `briefcase run iOS -u -r`. The example uses Frost from this checkout and Toga from the fork’s dev branch.

- Switch **MainWindow** off to emulate Window by hiding the root navigation bar. The app keeps one scene and pushed pages retain their Back button.
- Switch **Bleed top** on to start the color bands at the top of the page, including the space behind system bars. Hiding the root bar suspends bleed except on Liquid Glass iPads when the window’s top safe-area inset is below the status bar height. Pushed pages still use the requested setting. On legacy iOS, check for a light or dark gradient when the bar is visible. Turn bleed off to reserve that space. Compare the first band at rest.
- Switch **Scroll** off for five fixed bands or on for thirty scrollable bands. Check the last band for extra travel. The demo keeps both previews alive.
- With **Scroll** on, switch **Fullscreen** on to move the controls into the document after Band 02. The scroll view fills the page. Switch it off to pin the controls below the preview. On iOS 18 the embedded scroll view has a sibling, so Band 01 stays below the title even with bleed on. Fullscreen permits bleed. Switch back and check that the original inset returns. On Liquid Glass a top-aligned scroller can extend under the bar in either layout.
- Push **Inherit**, **Bleed** or **Inset** to choose the scaffold default, force bleed or force normal layout. Try a second push with a different setting. Rotate, cancel Back, then complete Back twice. Check the first band and scroll position on each page.

On older designs an opaque bar may cover the first label. Bleeding content can be obscured. Keep essential controls outside that region.
