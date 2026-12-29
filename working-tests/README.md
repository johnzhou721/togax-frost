# PageEntry layout probe

Run these checks from the repository root. The policy test uses Python stand-ins for UIKit measurements. It exercises 512 combinations of device, bar visibility, inset height, safe mode, bleed and detail overrides. It also checks that a detail context cannot take ownership of another page.

```sh
python3 working-tests/policy.py
```

## Simulator run

Use macOS, Python 3.11 or later, Xcode with simulator orientation support in devicectl, and a Briefcase **simulator** build of the Bleed example. Build it with the Toga dependencies in `examples/bleed/pyproject.toml`. The host supplies the Python runtime, Rubicon and Toga. Rebuild the host if those dependencies change.

```sh
(cd examples/bleed && briefcase build iOS)
xcrun simctl list devices available
# Set UDID to one simulator identifier and APP to the built .app directory.
xcrun simctl bootstatus "$UDID" -b
python3 working-tests/run.py "$APP" "$UDID"
```

Start upright in a full-screen window. Leave the simulator alone while the probe is running. Run one device at a time. The runner copies the app into a temporary directory, replaces the examples and Frost code with this checkout, signs the copy and installs it as `org.example.frostlocal.LayoutProbe`. It leaves the simulator running. The host app and its installed data remain separate.

| Suite | Checks |
| --- | --- |
| bleed-edges-rotate | Changes insets without changing width, checks scroll endpoints and legacy scrim opacity, pushes twice with a hidden root bar, changes the detail override, rotates left, right and upright. |
| safe | Exercises static, vertical, horizontal and nested layouts with both scaffolds and both safe-mode settings. |
| split | Switches between split and single navigation, toggles the bar, pushes studies, images and lists, and hides and shows the primary column on expanded iPads. |
| live-plain | Attaches Frost content to a visible Toga window created after registration. Checks context ownership and inset propagation before and after navigation. |
| late-plain | Creates a plain scaffold before importing PageEntry, checks that its implementation stays untouched, then verifies registration on a fresh scaffold. |

For a short run, append `--suite quick --suite live-plain`. These cases also simulate a late native layout callback after popping a page. The probe invalidates the detached page's last size to force the old refresh path. This tests the guard deterministically without trying to reproduce UIKit timing. Use `--suite bleed-edges` for the main layout suite without rotation.

The runner prints the log directory. Use `--output` with a new directory to keep results at a chosen path. Each suite starts a fresh process. Read the JSON records prefixed with `PROBE` in the .log file and the corresponding .err and .native diagnostics. A failed check, missing completion, detected traceback or incorrect rotation sequence stops the run with a nonzero exit status. Counts include repeated layout observations.

The probe changes app state and native offsets programmatically. It cannot verify the rendered blur, text contrast, real swipe gestures, or divider motion between sampled layouts.
