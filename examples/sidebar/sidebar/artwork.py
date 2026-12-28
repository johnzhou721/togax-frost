"""Decorative Met Open Access artwork for the iOS Sidebar demo."""

from pathlib import Path

import toga
from toga_iOS.libs import NSLayoutConstraint, UIColor, UIImageView, UIViewContentMode
from togax_frost import page_entry as widgets
from togax_frost.page_entry.ios.widgets import ScrollContainer

ART = Path(__file__).parent / "art"


class IllustratedScroll(ScrollContainer):
    def install_art(self, holder, name):
        image = toga.Image(ART / f"{name.lower()}.jpg")
        view = UIImageView.alloc().initWithImage(image._impl.native)
        view.contentMode = UIViewContentMode.ScaleAspectFill
        view.clipsToBounds = True
        view.translatesAutoresizingMaskIntoConstraints = False
        holder.backgroundColor = UIColor.systemBackgroundColor()
        view.alpha = 0.75
        holder.addSubview(view)
        # The grid is 16 swatches wide. Pan the painting with the viewport.
        self.art_width = view.widthAnchor.constraintEqualToConstant(0)
        self.leading = view.leftAnchor.constraintEqualToAnchor(holder.leftAnchor)
        NSLayoutConstraint.activateConstraints(
            [
                view.topAnchor.constraintEqualToAnchor(holder.topAnchor),
                view.bottomAnchor.constraintEqualToAnchor(holder.bottomAnchor),
                self.leading,
                self.art_width,
            ]
        )

    def set_bounds(self, x, y, width, height):
        super().set_bounds(x, y, width, height)
        if hasattr(self, "art_width"):
            self.art_width.constant = width


class ArtScroll(widgets.ScrollContainer):
    def _create(self):
        return IllustratedScroll(interface=self)


def illustrated_scroll(name, content, *, horizontal):
    banner = toga.Box(height=196)
    content.insert(0, banner)
    scroll = ArtScroll(content=content, horizontal=horizontal)
    scroll._impl.install_art(banner._impl.native, name)
    if horizontal:

        def follow(view, **kwargs):
            view._impl.leading.constant = view._impl.native.contentOffset.x

        scroll.on_scroll = follow
    return scroll
