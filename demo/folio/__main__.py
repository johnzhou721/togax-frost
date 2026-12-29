"""Folio, a pocket exhibition using the Sidebar example’s split scaffold."""

import toga
from toga.constants import BOLD, COLUMN, ROW
from toga_iOS.widgets.box import Box as IOSBox
from togax_frost import page_entry as frost
from togax_frost.page_entry.ios.base import _NavigationEdge
from togax_frost.page_entry.ios.widgets import ScrollContainer as IOSScrollContainer

from .collection import COVER, GARDEN, PRINTS, WATER, Print, image
from .page_entry import SplitScaffold

COVER_HEIGHT = 348


class FolioScrollContainerImpl(IOSScrollContainer):
    def set_bounds(self, x, y, width, height):
        super().set_bounds(x, y, width, height)
        self.native.layoutIfNeeded()
        self.native.refreshContent()


class FolioScrollContainer(frost.ScrollContainer):
    def _create(self):
        return FolioScrollContainerImpl(interface=self)


class EdgeBoxImpl(_NavigationEdge, IOSBox):
    scroll_horizontal = True
    _scroll_view = None


class EdgeBox(toga.Box):
    """Extend the background while keeping children in their Pack bounds."""

    def __init__(
        self, *, scroll_vertical=False, ignore_edge_permissions=False, **kwargs
    ):
        self.ignore_edge_permissions = ignore_edge_permissions
        self.scroll_vertical = scroll_vertical
        super().__init__(**kwargs)

    def _create(self):
        impl = EdgeBoxImpl(interface=self)
        impl.scroll_vertical = self.scroll_vertical
        impl.ignore_edge_permissions = self.ignore_edge_permissions
        return impl


def button(text, action, **style):
    return toga.Button(text, on_press=lambda widget, **kw: action(), height=46, **style)


def picture(photo, **style):
    return frost.ImageView(image(photo), alt_label=photo.title, **style)


def ribbon(photo):
    # Equal flex widths can leave a few points after the last stripe.
    stripes = EdgeBox(
        direction=ROW,
        flex=1,
        background_color=photo.colors[-1],
        children=[
            EdgeBox(background_color=color, flex=1, height=6) for color in photo.colors
        ],
    )
    return toga.Box(direction=ROW, children=[stripes])


def heading(label, title):
    return toga.Box(
        direction=COLUMN,
        margin=(22, 22, 10, 22),
        gap=4,
        children=[
            toga.Label(label, font_size=12, font_weight=BOLD, color="#43867B"),
            toga.Label(title, font_size=27, font_weight=BOLD),
        ],
    )


def rail(photos, page):
    strip = toga.Box(direction=ROW, gap=16, margin=(0, 22))
    for photo in photos:
        strip.add(
            toga.Box(
                direction=COLUMN,
                width=236,
                children=[
                    picture(photo, width=236, height=158),
                    ribbon(photo),
                    button(photo.title + "  ›", lambda p=photo: page.show_detail(p)),
                ],
            )
        )
    return FolioScrollContainer(
        content=strip, horizontal=True, vertical=False, height=210
    )


def atlas():
    page = frost.DetailContainer(
        on_show_detail=light_table, detail_bleed_top=False, height=52 * len(PRINTS) + 20
    )
    rows = toga.Box(direction=COLUMN, margin=(0, 22, 26, 22), gap=6)
    for photo in PRINTS:
        row = toga.Box(direction=ROW)
        row.add(
            button(
                photo.title,
                lambda p=photo: page.show_detail(p),
                width=164,
                font_size=15,
            )
        )
        for color in photo.colors:
            row.add(toga.Box(background_color=color, flex=1, height=46))
        rows.add(row)
    page.context = rows
    return page


def light_table(page, selection, **kwargs):
    """Change the mat around an uncropped photograph using its own colors."""
    photo = selection
    page.detail_title = "Light table"
    mat = EdgeBox(
        scroll_vertical=True,
        ignore_edge_permissions=True,
        direction=COLUMN,
        flex=1,
        background_color=photo.colors[0],
        children=[
            toga.ImageView(image(photo), alt_label=photo.title, flex=1, margin=28)
        ],
    )
    value = toga.Label(photo.colors[0], font_weight=BOLD, margin=(14, 22))
    swatches = toga.Box(direction=ROW, margin=(0, 22, 20, 22), gap=6)

    def choose(color):
        value.text = color
        mat.style.background_color = color
        for tile, shade in zip(swatches.children, photo.colors, strict=True):
            tile.text = "●" if shade == color else ""

    for color in photo.colors:
        swatches.add(
            button(
                "",
                lambda c=color: choose(c),
                background_color=color,
                flex=1,
                color="white" if int(color[3:5], 16) < 145 else "black",
            )
        )
    choose(photo.colors[0])
    page.detail = toga.Box(direction=COLUMN, children=[mat, value, swatches])


class Folio(toga.App):
    def startup(self):
        self.bookmarks = self.paths.data / "favorites.txt"
        self.saved = (
            set(self.bookmarks.read_text().splitlines())
            if self.bookmarks.exists()
            else set()
        )
        self.main_window = toga.MainWindow(title="Folio")
        self.main_window.content = SplitScaffold(self.gallery(), bleed_top=True)
        self.main_window.show()

    def gallery(self):
        page = frost.DetailContainer(on_show_detail=self.open_page)
        self.favorites = button(
            "Favorites", lambda: page.show_detail("Favorites"), flex=1
        )
        self.update_favorites()
        cover = picture(COVER, flex=1, height=COVER_HEIGHT)

        def parallax(scroller, **kwargs):
            # Keep the bottom anchored to the ribbon. On pull-down the
            # negative margin fills the space above the gallery.
            offset = scroller.vertical_position
            shift = offset if offset < 0 else min(offset, COVER_HEIGHT) // 2
            if cover.style.margin_top != shift:
                cover.style.update(margin_top=shift, height=COVER_HEIGHT - shift)

        gallery = toga.Box(
            direction=COLUMN,
            children=[
                toga.Box(direction=ROW, children=[cover]),
                ribbon(COVER),
                heading("FEATURED PRINT", COVER.title),
                toga.Box(
                    direction=ROW,
                    margin=(0, 22),
                    children=[
                        toga.Label(COVER.author, flex=1, font_size=16),
                        button("View print  ›", lambda: page.show_detail(COVER)),
                    ],
                ),
                heading("01     /     BLOOM", "In the garden"),
                rail(GARDEN, page),
                heading("02     /     WATER", "Between raindrops"),
                rail(WATER, page),
                heading("03     /     COLOR", "Open the light table"),
                atlas(),
                toga.Box(
                    direction=ROW,
                    margin=(0, 12, 24, 12),
                    children=[
                        button(
                            "All prints", lambda: page.show_detail("All prints"), flex=1
                        ),
                        self.favorites,
                    ],
                ),
            ],
        )
        page.context = FolioScrollContainer(
            content=gallery, horizontal=False, on_scroll=parallax
        )
        return page

    def update_favorites(self):
        self.favorites.enabled = bool(self.saved)
        self.favorites.text = f"Favorites  ({len(self.saved)})"

    def save(self, photo, saved):
        if saved:
            self.saved.add(photo.slug)
        else:
            self.saved.discard(photo.slug)
        self.bookmarks.parent.mkdir(parents=True, exist_ok=True)
        self.bookmarks.write_text("\n".join(sorted(self.saved)))
        self.update_favorites()

    def open_page(self, widget, selection, **kwargs):
        if isinstance(selection, Print):
            widget.detail_bleed_top = True
            widget.detail_title = selection.title
            widget.detail = self.print_view(selection)
        else:
            widget.detail_bleed_top = False
            widget.detail_title = selection
            widget.detail = self.index(selection == "Favorites")

    def print_note(self, photo):
        path = self.paths.data / f"{photo.slug}.txt"

        def save_note(field, **kwargs):
            if field.value.strip():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(field.value, encoding="utf-8")
            else:
                path.unlink(missing_ok=True)

        def finish(field, **kwargs):
            # Losing focus saves the note, whether by Return or a tap outside.
            field._impl.native.resignFirstResponder()

        return toga.TextInput(
            value=path.read_text(encoding="utf-8") if path.exists() else "",
            placeholder="Add a note to this print…",
            on_confirm=finish,
            on_lose_focus=save_note,
            margin=(0, 22, 8, 22),
            height=44,
        )

    def print_view(self, photo):
        page = frost.DetailContainer(on_show_detail=light_table, detail_bleed_top=False)

        def toggle():
            self.save(photo, photo.slug not in self.saved)
            favorite.text = label()

        def label():
            return "♥  Saved" if photo.slug in self.saved else "♡  Save"

        favorite = button(label(), toggle, flex=1)
        page.context = toga.Box(
            direction=COLUMN,
            children=[
                toga.Box(direction=ROW, flex=1, children=[picture(photo, flex=1)]),
                ribbon(photo),
                heading("PHOTOGRAPH BY", photo.author),
                self.print_note(photo),
                toga.Box(
                    direction=ROW,
                    margin=(0, 12, 12, 12),
                    children=[
                        favorite,
                        button(
                            "Light table  ›", lambda: page.show_detail(photo), flex=1
                        ),
                    ],
                ),
            ],
        )
        return page

    def index(self, favorites):
        photos = {p.title: p for p in PRINTS if not favorites or p.slug in self.saved}

        def subtitle(photo):
            return ("♥  " if photo.slug in self.saved else "") + photo.author

        def mark(row, saved):
            photo = photos[row.title]
            self.save(photo, saved)
            if favorites and not saved:
                rows.data.remove(row)
            else:
                row.subtitle = subtitle(photo)

        def open_print(widget, selection, **kwargs):
            self.open_page(widget, photos[selection.title])

        def sync(widget, **kwargs):
            for row in list(rows.data):
                photo = photos[row.title]
                if favorites and photo.slug not in self.saved:
                    rows.data.remove(row)
                else:
                    row.subtitle = subtitle(photo)

        rows = frost.DetailedList(
            data=[(p.title, subtitle(p)) for p in photos.values()],
            primary_action="Save",
            on_primary_action=lambda w, row, **kw: mark(row, True),
            secondary_action="Remove",
            on_secondary_action=lambda w, row, **kw: mark(row, False),
        )
        return frost.DetailContainer(
            context=rows,
            on_show_detail=open_print,
            on_hide_detail=sync,
            detail_bleed_top=True,
        )


if __name__ == "__main__":
    Folio("Folio", "org.example.frostlocal.FrostFolio").main_loop()
