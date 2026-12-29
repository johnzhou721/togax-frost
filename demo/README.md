# Frost Folio

Folio is an offline gallery of ten [CC0 photographs](CREDITS.md). The app uses Frost and Toga widgets with a local copy of the Sidebar example’s iOS split scaffold. All photographs ship with the app.

## A 30-second tour

1. On a wide iPad, show Library and check that the cover extends behind the sidebar while its subject stays in the gallery. Hide Library to restore the full width. Scroll slowly and pull down to stretch the cover. Watch the cover pass beneath the navigation bar, then swipe across **In the garden**.
2. Tap **First bloom** below its photograph. Tap **Add a note to this print…** and type a few words. The photo should shrink to keep the note and controls above the docked keyboard. Press Return or tap outside to save the note locally. Clear the text to delete it. Save the print, then tap **Light table**. Tap the color swatches to change the surround and read each hex value.
3. Go back twice. Scroll down to the color index. Tap a title to move directly to its light table.
4. Open **Favorites** at the bottom of the gallery. Favorites persist locally. Both lists support Save and Remove swipe actions.

## Run on iOS

From this directory, use Briefcase with Xcode and an installed simulator runtime.

```sh
briefcase run iOS
```

The example uses the local Frost checkout and the Toga fork specified in pyproject.toml. The latter must include the pushed resize hook from johnzhou721/toga#22.

The gallery and print pages use top bleed. The light table and lists use standard insets. The print uses Frost ImageView to fill the screen, while the light table uses Toga ImageView to fit the whole photograph inside a colored mat.
