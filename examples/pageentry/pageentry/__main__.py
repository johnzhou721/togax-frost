import toga
from toga.constants import CENTER, COLUMN, LEFT, RIGHT, ROW
from togax_frost import page_entry as widgets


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


def article(name):
    return widgets.ScrollContainer(
        horizontal=False,
        content=toga.Box(
            direction=COLUMN,
            children=[
                toga.Label(
                    f"  {name}   /   {index:02}",
                    height=72,
                    color="#102A43",
                    background_color=("#9DE3D7", "#FDD6AF", "#BBD4FC")[index % 3],
                )
                for index in range(1, 41)
            ],
        ),
    )


def horizontal_scroller(**style):
    # Align the endpoint labels flush with the edges to expose any clipping.
    labels = ["Start", *(f"{n:02}" for n in range(1, 15)), "End"]
    return widgets.ScrollContainer(
        **style,
        horizontal=True,
        vertical=False,
        content=toga.Box(
            direction=ROW,
            children=[
                toga.Label(
                    text,
                    width=180,
                    font_size=24,
                    text_align={"Start": LEFT, "End": RIGHT}.get(text, CENTER),
                    color="#102A43",
                    background_color=("#9DE3D7", "#FDD6AF", "#BBD4FC")[i % 3],
                )
                for i, text in enumerate(labels)
            ],
        ),
    )


def nested_scroller():
    return widgets.ScrollContainer(
        horizontal=False,
        content=toga.Box(
            direction=COLUMN,
            children=[horizontal_scroller(height=120) for _ in range(10)],
        ),
    )


def columns(*, scrolling):
    # Both examples scroll each list vertically. Only the second row pans.
    sizing = {"width": 270} if scrolling else {"flex": 1}
    row = toga.Box(
        direction=ROW,
        children=[
            detailed_list(
                data=[(name, f"Track {i}") for i in range(1, 51)],
                **sizing,
            )
            for name in ("Piano", "Cello", "Violin")
        ],
    )
    if scrolling:
        return widgets.ScrollContainer(horizontal=True, vertical=False, content=row)
    return row


def library():
    return widgets.DetailContainer(
        context=detailed_list(
            data=[(f"Volume {n}", "Read chapters") for n in range(1, 41)]
        ),
        on_show_detail=show_volume,
    )


def show_volume(widget, selection, **kwargs):
    widget.detail_title = selection.title
    widget.detail = article(selection.title)


def horizontal_demos():
    return menu(
        {
            "Single strip": horizontal_scroller,
            "Nested strips": nested_scroller,
        }
    )


def menu(pages, *, collections=1):
    def open_page(widget, selection, **kwargs):
        widget.detail_title = selection.title
        widget.detail = pages[selection.title]()

    return widgets.DetailContainer(
        context=detailed_list(
            data=[
                (name, f"Collection {n}" if collections > 1 else "")
                for n in range(1, collections + 1)
                for name in pages
            ]
        ),
        on_show_detail=open_page,
    )


class Demo(toga.App):
    def startup(self):
        pages = {
            "Article": lambda: article("Article"),
            "Horizontal scrollers": horizontal_demos,
            "Two pushes": library,
            "Fixed columns": lambda: columns(scrolling=False),
            "Scrolling columns": lambda: columns(scrolling=True),
            "Map": widgets.MapView,
            "Web": lambda: widgets.WebView(
                content='<meta name="viewport" content="width=device-width">'
                + "".join(f"<h1>Chapter {i}</h1>" for i in range(1, 61))
            ),
        }
        self.main_window = toga.MainWindow(title="PageEntry")
        self.main_window.content = menu(pages, collections=8)
        self.main_window.show()


if __name__ == "__main__":
    Demo("PageEntry", "org.example.pageentry").main_loop()
