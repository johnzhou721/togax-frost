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


def collection():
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
    return library


class SidebarDemo(toga.App):
    def startup(self):
        self.main_window = toga.MainWindow(title="Color studies")
        self.main_window.content = SplitScaffold(collection())
        self.main_window.show()


if __name__ == "__main__":
    SidebarDemo("Sidebar", "org.example.sidebar").main_loop()
