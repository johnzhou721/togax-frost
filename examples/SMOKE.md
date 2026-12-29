# Frost iOS smoke test

**31 minutes** including four minutes for notes and one minute per device for Keyboard. Use the Frost apps from the same build. Start phones in landscape. Keep iPads in one orientation. If Library opens first, tap **Color studies**.

| Simulator | Sidebar | Safe Area | Bleed | PageEntry | Keyboard | Budget |
| --- | --- | --- | --- | --- | --- | --- |
| iPhone 18 Pro · 27 | ☐ | ☐ | ☐ | ☐ | ☐ | 8 min |
| iPad Pro 13-inch M5 · 27 | ☐ | ☐ | ☐ | ☐ | ☐ | 9 min |
| iPhone 16 Pro · 18.3 | ☐ | ☐ | ☐ | Skip | ☐ | 5 min |
| iPad Air 13-inch M3 · 18.3 | ☐ | ☐ | ☐ | Skip | ☐ | 5 min |

For every endpoint, lift your finger and let the bounce settle. The last item must remain fully visible without holding the scroll view past its limit. Check for clipping behind a bar or a persistent blank gap beyond the content.

## Frost Keyboard

Use **Frost Keyboard** with the software keyboard docked. If typing uses the Mac keyboard alone, show the simulator’s software keyboard. These checks cover viewport space and scroll endpoints. Scroll manually to reveal lower fields.

1. Start upright with **Safe mode** on. Tap **Note 01**. The mint footer should rest directly above the docked keyboard. Tap **Dismiss**. Check that the footer returns to its original position.
2. Turn **Safe mode** off. Tap **Note 01** again. The footer should still clear the keyboard. Press Return. The keyboard gap should disappear. Compare with the starting position for this mode.
3. Tap **Full scroll ›** with safe mode off. Tap **Note 01** and scroll to **Note 30**. Release and check that **Tap at end** stays fully above the keyboard. Tap it and expect **Reached the end**.
4. Scroll to the top. Turn **Safe mode** on, focus a field and rotate the phone or resize the iPad window. Scroll to the end and check the button again. Tap Back with the keyboard up. Check that the root footer settles without a leftover gap.

## Frost Sidebar

On 18.3, first launch Sidebar in portrait. Without tapping inside the app, rotate to landscape left, portrait, landscape right and portrait. Check that Sidebar stays open and responds. This exercises the removal of side insets while legacy bar tracking is active. Return phones to landscape for the checks below.

1. Leave **Gallery top bleed** off and **Safe mode** on. Scroll the painting halfway offscreen and back. On 27, expect the sharp image inside the content bounds and a continuation into any overlapping side insets. No extra extension above or below the painting. On 18, expect the image to fill the safe width without side extensions.
2. Tap **Open static image** below **Open Coast study**. Turn **Safe mode** off and on. On a landscape phone running 27, the side extensions should disappear and return. On both phones, rotate to the opposite landscape. Check for a stale strip, then return to portrait. On iPad, hide and show Library. A separate column needs no extension. Tap Back.
3. On iPhone 27, open **Coast study**. Drag diagonally and tap Back. Expect both axes to move and the gallery to return.
4. On iPad Pro 27, show Library. Drag the divider once if available and watch for jumps. Scroll the gallery to the very bottom. Swipe the last strip left to **Clay / 12.16**. Check that the entire label and **Open Clay study** button remain visible.
5. Tap that bottom button. Turn **Study top bleed** on and pan to the bottom-right corner. Check **Clay / 24.16** after release. Return to the top-left and check **Clay / 01.01**. Tap Back and confirm the gallery is still at the bottom.

## Frost Safe Area

1. In **Static**, toggle **Navigation bar**, **Sidebar** and **Safe mode** off and back on, one at a time. Check that all four frame edges return and controls stay reachable.
2. Tap **V**, **H**, **Nested V**, **Nested H**. Glance at the first band or column in each. Swipe one nested strip briefly. Expect no sideways drift of the vertical parent. On iPhone 27 only, stay in **Nested H**. Swipe left to column **08**, then swipe up inside it to **08 / 16**. Check the last label and confirm the parent stays on column 08.

## Frost Bleed

1. Turn **MainWindow**, **Scroll** and **Bleed top** on. Turn **Fullscreen** on. Expect Band 01 behind the title. On iPhone 16 Pro and iPhone 18 Pro, scroll to **Band 30**, release, then tap **Tap at bottom**. Expect **Tapped**. Return to **Band 01** and check that it still reaches behind the title. On iPads, scroll slightly and return.
2. Turn **Fullscreen** off. On 18 the embedded band starts below the bar. On 27 it can still bleed.
3. Turn **Scroll** off. Toggle **Bleed top** off and on. Normal spacing should return, then the band should reach behind the title again. Tap **Inherit**, then **Inset**. Expect bleed on the first detail and normal spacing on the second. Tap Back twice.

## Frost PageEntry on 27 only

Open **Fixed columns**. Scroll the third column and rotate the phone or resize the iPad once. Check alignment and reachability. Note any recurrence of the known missing top fade separately.

## Notes

Record the device, app, switches, gesture and unexpected result. Move on after one attempt. Leave incomplete checks open.
