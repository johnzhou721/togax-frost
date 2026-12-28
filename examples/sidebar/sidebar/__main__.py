import toga
from toga.constants import COLUMN, ROW
from togax_frost import page_entry as widgets

from . import page_entry  # noqa: F401 - install this demo's sidebar patch
from .scaffold import SplitScaffold

PALETTES = (
    ("Coast", ("#075985", "#0284C7", "#06B6D4", "#0D9488")),
    ("Orchard", ("#365314", "#4D7C0F", "#15803D", "#047857")),
    ("Dusk", ("#4338CA", "#7E22CE", "#A21CAF", "#BE185D")),
    ("Clay", ("#9A3412", "#C2410C", "#DC2626", "#9F1239")),
)


def star(widget, row, **kwargs):
    if not row.subtitle.startswith("★ "):
        row.subtitle = "★ " + row.subtitle


def unstar(widget, row, **kwargs):
    row.subtitle = row.subtitle.removeprefix("★ ")


def detailed_list(data, **style):
    return widgets.DetailedList(
        data=data,
        primary_action="Star",
        on_primary_action=star,
        secondary_action="Unstar",
        on_secondary_action=unstar,
        **style,
    )


def strip(name, colors, row):
    return toga.Box(
        direction=ROW,
        children=[
            toga.Label(
                f"   {name}  /  {row + 1:02}.{i + 1:02}",
                width=172,
                height=112,
                color="white",
                background_color=colors[(i + row) % len(colors)],
            )
            for i in range(16)
        ],
    )


def show_study(widget, selection, **kwargs):
    name, colors = selection
    widget.detail_title = name
    # Both axes belong to one scroll view on the pushed page.
    widget.detail = widgets.ScrollContainer(
        content=toga.Box(
            direction=COLUMN,
            children=[strip(name, colors, row) for row in range(24)],
        )
    )


def swatches(name, **style):
    return detailed_list(
        data=[(f"{name} {i:02}", "Swatch") for i in range(1, 41)],
        **style,
    )


def show_swatches(widget, selection, **kwargs):
    widget.detail_title = selection.title
    widget.detail = swatches(selection.title)


def collection(toggle):
    # At the root a vertical scroller relays sidebar coverage to horizontal rows.
    gallery = toga.Box(direction=COLUMN)
    library = widgets.DetailContainer(
        context=widgets.ScrollContainer(horizontal=False, content=gallery),
        on_show_detail=show_study,
    )
    for row in range(12):
        name, colors = PALETTES[row % len(PALETTES)]
        gallery.add(
            widgets.ScrollContainer(
                vertical=False, height=112, content=strip(name, colors, row)
            ),
            toga.Button(
                f"Open {name} study",
                on_press=lambda button, study=(name, colors), **kw: library.show_detail(
                    study
                ),
                height=48,
            ),
        )
        if row == 0:
            gallery.add(
                toggle,
                widgets.DetailContainer(
                    height=180,
                    context=detailed_list(
                        data=[(title, "View swatches") for title, _ in PALETTES],
                    ),
                    on_show_detail=show_swatches,
                ),
            )
        elif row == 1:
            gallery.add(swatches(name, height=180))
    return library


class SidebarDemo(toga.App):
    def startup(self):
        self.main_window = toga.MainWindow(title="Color studies")
        self.split = SplitScaffold(
            collection(toga.Button("Disable sidebar", on_press=self.toggle_sidebar))
        )
        self.single = None
        self.main_window.content = self.split
        self.main_window.show()

    def toggle_sidebar(self, widget, **kwargs):
        # Each navigation controller observes its own scroll views. Moving
        # one gallery between them leaves UIKit with duplicate observers.
        if self.single is None:
            self.single = widgets.Scaffold(
                collection(toga.Button("Enable sidebar", on_press=self.toggle_sidebar))
            )
        self.main_window.content = (
            self.single if self.main_window.scaffold is self.split else self.split
        )


if __name__ == "__main__":
    SidebarDemo("Sidebar", "org.example.sidebar").main_loop()
