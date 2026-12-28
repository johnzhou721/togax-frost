# Frost iOS smoke test

Use the Frost-prefixed apps from the same Sidebar build. Check a box only after completing that app’s steps on that device. A successful install or launch alone is insufficient.

| Simulator | Bleed | Sidebar | PageEntry | Split Resize |
| --- | --- | --- | --- | --- |
| iPhone 16 Pro · 18.3 | ☐ | ☐ | ☐ | ☐ |
| iPad Air 13-inch M3 · 18.3 | ☐ | ☐ | ☐ | ☐ |
| iPhone 17 Pro · 26.5 | ☐ | ☐ | ☐ | ☐ |
| iPad Pro 13-inch M5 · 26.5 | ☐ | ☐ | ☐ | ☐ |
| iPhone 18 Pro · 27.0 | ☐ | ☐ | ☐ | ☐ |
| iPad Pro 13-inch M5 · 27.0 | ☐ | ☐ | ☐ | ☐ |

Start phones in portrait. For the orientation checks below, glance at both landscapes and return to portrait. On iPad use one orientation and narrow then widen the window where supported.

## Frost Bleed

1. Turn Scroll off. Toggle Bleed top with MainWindow on, then off. Band 01 starts behind the bars only with bleed. An opaque bar can cover its label. MainWindow off simulates a hidden root bar.
2. Enable MainWindow, Scroll and Bleed. Toggle Fullscreen on, then off. Controls scroll after Band 02 only in fullscreen. On iOS 18, Band 01 should move behind the title in fullscreen and return below it when embedded. On 26 and 27 both top-aligned layouts can bleed. Reach Band 30 and return to 01. Check for extra blank travel after bounce settles. Turn MainWindow on and Bleed off. Normal spacing returns.
3. Enable Fullscreen. Push **Inherit → Bleed → Inset**. Expect normal, under bar, normal. Rotate or resize. Cancel a Back swipe and then go back three times. Each page should recover its own spacing and position.

## Frost Sidebar

1. Start in split mode. Pan Coast sideways. On iPad show Library, drag the divider where available, then hide Library. On compact layouts go to Library and reopen Color studies. Check for jumps and leftover gaps.
2. Below Open Coast study, tap **Disable sidebar**. Library navigation should disappear. Open Coast study, pan, rotate or resize and go back once. Check both landscape edges for a blank sidebar strip.
3. Tap **Enable sidebar**. Verify Library works. Open Coast swatches and go back. Star and Unstar an Orchard row. Reverse a partial swipe. Check for unintended selection or a stuck highlight. Dismiss actions before resizing.
4. With Sidebar enabled, tap **Hide navigation bar**. Check the gallery stays visible without a title-sized gap. Open Coast study and go Back. The study shows its bar and the gallery hides it again. Disable Sidebar, rotate or resize, then open Coast swatches and go Back. The same rule applies. Tap **Show navigation bar** and re-enable Sidebar. Check for one title and working Library navigation.

## Frost PageEntry

1. Open **Two pushes → Volume 1**. Scroll and rotate or resize. Check both ends, one title, and two Back steps to the original menu position.
2. Open **Web**. Check Chapter 1 at rest and reach Chapter 60. Open **Fixed columns**, scroll column three, and rotate or resize. Record the known iOS 27 top fade separately from new clipping or spacing issues.

## Frost Split Resize

Open Color studies if needed. Choose plain **Open Dusk**, rotate or resize, and go back. Check that the indigo page opens once and navigation recovers. Skip the two intentional stress modes.

## If anything fails

Record the device, OS, app, switch states, gesture, expected and observed result. For existing behavior, compare with the previous unprefixed app on the same simulator. Keep untested steps open.
