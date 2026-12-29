# Frost iOS smoke test

Budget **36 minutes** with the apps installed. Use one build from the image branch. Allow eight minutes per simulator and four minutes total for notes. Skip 26.5. If a step fails, record the device, app, switch states and what you saw, then move on. Leave skipped checks open.

| Simulator | Sidebar images · 3 min | Safe Area · 2 min | Bleed · 2 min | PageEntry · 1 min |
| --- | --- | --- | --- | --- |
| iPhone 16 Pro · 18.3 | ☐ | ☐ | ☐ | ☐ |
| iPad Air 13-inch M3 · 18.3 | ☐ | ☐ | ☐ | ☐ |
| iPhone 18 Pro · 27 | ☐ | ☐ | ☐ | ☐ |
| iPad Pro 13-inch M5 · 27 | ☐ | ☐ | ☐ | ☐ |

Use a single orientation on iPad. Start phones in landscape. If Library opens first, tap **Color studies**.

## 1. Frost Sidebar

On version 18 expect a regular Toga image throughout. On version 27 check the native extensions below.

1. Leave **Gallery top bleed** off and **Safe mode** on. Look at the painting, scroll it partway offscreen and return. Expect a sharp center. Any side extensions should move with the painting and stop at its bottom. The image adds no top blur.
2. Tap **Open static image** below **Open Coast study**. Toggle **Safe mode** off and back on. On a landscape phone running 27, expect the side extensions to disappear and return. The sharp image should align with ordinary content, with no extra top or bottom padding. Rotate to the opposite landscape. Check both edges for a seam or leftover strip. On iPad show and hide Library. On 27, only an overlapping sidebar should have artwork beneath it. A separate column or a zero inset needs no blur.
3. Tap Back. On iPad, resize once if supported. Check that the gallery image and the first horizontal strip still line up. Tap **Disable sidebar**, then **Enable sidebar**. Expect no stale gap. On a phone return to portrait.

## 2. Frost Safe Area

1. In **Static**, glance at all four edges of the frame. Toggle **Navigation bar**, **Sidebar** and **Safe mode** off and back on once each. Expect the frame to return and the controls to remain reachable.
2. Tap **V**, **H**, **Nested V** and **Nested H**. Check the first band or column in each. Give one nested strip a short swipe. The parent should stay on its own axis. No endpoint checks.

## 3. Frost Bleed

1. With **MainWindow**, **Scroll** and **Bleed top** on, toggle **Fullscreen** on. Scroll slightly and return. Expect Band 01 behind the title. Turn **Fullscreen** off. On 18 the embedded band starts below the bar. On 27 a top-aligned band can still bleed.
2. Turn **Scroll** off. Toggle **Bleed top** off and on. Check that ordinary spacing returns and then the band reaches behind the title again. Tap **Inherit**, then **Inset**. Expect bleed on the first detail and normal spacing on the second. Go back twice.

## 4. Frost PageEntry

Open **Fixed columns** and scroll the third column. Rotate the phone or resize the iPad once if supported. Check that the content remains reachable and the columns line up. Record the previously observed iOS 27 top fade separately if it disappears.
