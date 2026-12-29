"""Photographs and five representative colors sampled from each print."""

from dataclasses import dataclass
from functools import cache
from pathlib import Path

import toga


@dataclass(frozen=True)
class Print:
    slug: str
    title: str
    author: str
    palette: str

    @property
    def colors(self):
        return ["#" + value for value in self.palette.split()]


COVER = Print(
    "grass", "After the rain", "Jono Hislop", "335710 6A9329 98BA4F C5DC9B 7F9892"
)
GARDEN = (
    Print("sakura", "First bloom", "indah nur", "231E06 5D3922 AD4E49 D26B8F F5A8B5"),
    Print(
        "lavender",
        "On the wing",
        "Antonina Bukowska",
        "3A2C37 675556 8E7266 99778A C2AAB1",
    ),
    Print(
        "sky",
        "Spring canopy",
        "Karolien Brughmans",
        "583838 A55C5D C3B6BB 868E9D A8D1E1",
    ),
    Print(
        "garden",
        "Afternoon light",
        "Samantha Gades",
        "473C30 5A5930 B39E44 9F6848 B58180",
    ),
    Print(
        "sun", "Facing the sun", "Rodion Kutsaev", "4D4C43 B64C45 AB8286 B6B3C3 F5F4FB"
    ),
)
WATER = (
    Print(
        "lake", "Still water", "Jonas Verstuyft", "033E5E 046B99 459BBD 65AAC5 A2C7D6"
    ),
    Print(
        "thread",
        "A thread of light",
        "Carmine De Fazio",
        "322E27 433D34 4A443B 696355 8C8578",
    ),
    Print(
        "drop",
        "Surface tension",
        "Pixelmaniac pictures",
        "4F665C 6E8571 8B8D70 6E9192 C1C2C0",
    ),
    Print("mist", "Silver mist", "Joaquim Salat", "292826 61605D 7F857E 939BA7 B3BCCD"),
    COVER,
)
PRINTS = GARDEN + WATER


@cache
def image(photo):
    return toga.Image(Path(__file__).parent / "art" / f"{photo.slug}.jpg")
