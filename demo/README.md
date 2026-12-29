# Frost Folio

Folio is an offline gallery of ten [CC0 photographs](CREDITS.md). The app uses a single Frost scaffold, public Frost and Toga widgets, and the standard library. All photographs ship with the app.

## A 30-second tour

1. Scroll the gallery slowly. Watch the cover pass beneath the navigation bar, then swipe across **In the garden**.
2. Tap **First bloom** below its photograph. Save the print, then tap **Light table**. Tap the color swatches to change the surround and read each hex value.
3. Go back twice. Scroll down to the color index. Tap a title to move directly to its light table.
4. Open **Favorites** at the bottom of the gallery. Favorites persist locally. Both lists support Save and Remove swipe actions.

## Run on iOS

From this directory, use Briefcase with Xcode and an installed simulator runtime.

```sh
briefcase run iOS
```

The example uses the local Frost checkout and the Toga fork specified in pyproject.toml. The latter must include the pushed resize hook from johnzhou721/toga#22.

The gallery and print pages use top bleed. The light table and lists use standard insets. The print uses Frost ImageView to fill the screen, while the light table uses Toga ImageView to fit the whole photograph inside a colored mat.
