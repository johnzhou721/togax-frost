import asyncio

import toga
from toga.constants import CENTER, COLUMN, LEFT, RIGHT, ROW


def article(name):
    return toga.ScrollContainer(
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
    return toga.ScrollContainer(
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
    return toga.ScrollContainer(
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
            toga.DetailedList(
                data=[(name, f"Track {i}") for i in range(1, 51)],
                **sizing,
            )
            for name in ("Piano", "Cello", "Violin")
        ],
    )
    if scrolling:
        return toga.ScrollContainer(horizontal=True, vertical=False, content=row)
    return row


def library():
    return toga.DetailContainer(
        context=toga.DetailedList(
            data=[(f"Volume {n}", "Read chapters") for n in range(1, 41)]
        ),
        on_show_detail=show_volume,
    )


def show_volume(widget, selection, **kwargs):
    widget.detail_title = selection.title
    widget.detail = article(selection.title)


class Demo(toga.App):
    def startup(self):
        self.pages = {
            "Horizontal scroller": horizontal_scroller,
            "Nested scroller": nested_scroller,
            "Article": lambda: article("Article"),
            "Two pushes": library,
            "Fixed columns": lambda: columns(scrolling=False),
            "Scrolling columns": lambda: columns(scrolling=True),
            "Map": toga.MapView,
            "Web": lambda: toga.WebView(
                content='<meta name="viewport" content="width=device-width">'
                + "".join(f"<h1>Chapter {i}</h1>" for i in range(1, 61))
            ),
        }
        self.main_window = toga.MainWindow(title="PageEntry")
        self.root_strip = horizontal_scroller(height=96)
        menu = toga.DetailContainer(
            flex=1,
            context=toga.DetailedList(
                data=[
                    (name, f"Collection {n}")
                    for n in range(1, 9)
                    for name in self.pages
                ]
            ),
            on_show_detail=self.open_page,
        )
        self.main_window.content = toga.Box(
            direction=COLUMN, children=[self.root_strip, menu]
        )
        self.main_window.show()

    async def on_running(self):
        if toga.platform.current_platform != "iOS":
            return

        from .insets import device, snapshot

        device.beginGeneratingDeviceOrientationNotifications()
        try:
            previous = printed = None
            while True:
                await asyncio.sleep(0.25)
                current = snapshot(self.main_window, self.root_strip)
                # Wait for two matching samples after a push, rotation or scroll.
                if current == previous and current != printed:
                    if current:
                        print(current, flush=True)
                    printed = current
                previous = current
        finally:
            device.endGeneratingDeviceOrientationNotifications()

    def open_page(self, widget, selection, **kwargs):
        widget.detail_title = selection.title
        widget.detail = self.pages[selection.title]()


if __name__ == "__main__":
    Demo("PageEntry", "org.example.pageentry").main_loop()
