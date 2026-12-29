# Frost iOS smoke test

**25 minutes** including four minutes for notes. Use the Frost apps from the same build. Start phones in landscape. Keep iPads in one orientation. If Library opens first, tap **Color studies**.

| Simulator | Sidebar | Safe Area | Bleed | PageEntry | Budget |
| --- | --- | --- | --- | --- | --- |
| iPhone 18 Pro · 27 | ☐ | ☐ | ☐ | ☐ | 6 min |
| iPad Pro 13-inch M5 · 27 | ☐ | ☐ | ☐ | ☐ | 7 min |
| iPhone 16 Pro · 18.3 | ☐ | ☐ | ☐ | Skip | 4 min |
| iPad Air 13-inch M3 · 18.3 | ☐ | ☐ | ☐ | Skip | 4 min |

## Frost Sidebar

1. Leave **Gallery top bleed** off and **Safe mode** on. Scroll the painting halfway offscreen and back. On 27, expect the sharp image inside the content bounds and a continuation into any overlapping side insets. No extra extension above or below the painting. On 18, expect an ordinary image.
2. Tap **Open static image** below **Open Coast study**. Turn **Safe mode** off and on. On a landscape phone running 27, the side extensions should disappear and return. On both phones, rotate to the opposite landscape. Check for a stale strip, then return to portrait. On iPad, hide and show Library. A separate column needs no extension. Tap Back.
3. On 27, open **Coast study**. Drag diagonally and tap Back. Expect both axes to move and the gallery to return. On iPad Pro, drag the sidebar divider once if available. Check for jumps or a leftover gap.

## Frost Safe Area

1. In **Static**, toggle **Navigation bar**, **Sidebar** and **Safe mode** off and back on, one at a time. Check that all four frame edges return and controls stay reachable.
2. Tap **V**, **H**, **Nested V**, **Nested H**. Glance at the first band or column in each. Swipe one nested strip briefly. Expect no sideways drift of the vertical parent. Skip endpoint checks.

## Frost Bleed

1. Turn **MainWindow**, **Scroll** and **Bleed top** on. Turn **Fullscreen** on. Scroll slightly and return. Expect Band 01 behind the title. Turn **Fullscreen** off. On 18 the embedded band starts below the bar. On 27 it can still bleed.
2. Turn **Scroll** off. Toggle **Bleed top** off and on. Normal spacing should return, then the band should reach behind the title again. Tap **Inherit**, then **Inset**. Expect bleed on the first detail and normal spacing on the second. Tap Back twice.

## Frost PageEntry on 27 only

Open **Fixed columns**. Scroll the third column and rotate the phone or resize the iPad once. Check alignment and reachability. Note any recurrence of the known missing top fade separately.

## Notes

Record the device, app, switches, gesture and unexpected result. Move on after one attempt. Leave incomplete checks open.
