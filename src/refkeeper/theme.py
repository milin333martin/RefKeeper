"""Colours, fonts and ttk styling for the interface."""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass
from tkinter import font as tkfont
from tkinter import ttk


@dataclass(frozen=True)
class Palette:
    name: str
    background: str  # window
    surface: str  # panes and inputs
    code: str  # BibTeX block
    ink: str  # primary text
    muted: str  # labels and secondary text
    line: str  # borders
    hover: str  # button hover
    accent: str
    accent_hover: str
    on_accent: str
    selection: str
    review: str  # "needs checking" marker
    danger: str


LIGHT = Palette(
    name="light",
    background="#EEF1F3",
    surface="#FFFFFF",
    code="#F3F6F7",
    ink="#16242C",
    muted="#5F6F78",
    line="#D5DCE0",
    hover="#E3E8EB",
    accent="#17606F",
    accent_hover="#124D59",
    on_accent="#FFFFFF",
    selection="#D9EAEE",
    review="#D98A0B",
    danger="#B3372B",
)

DARK = Palette(
    name="dark",
    background="#12191D",
    surface="#1A2429",
    code="#0F1518",
    ink="#E6ECEF",
    muted="#8FA0A8",
    line="#2C3A41",
    hover="#24323A",
    accent="#56B8CA",
    accent_hover="#74C9D9",
    on_accent="#0B1418",
    selection="#1F4650",
    review="#F0A830",
    danger="#F08A7E",
)

PALETTES = {"light": LIGHT, "dark": DARK}

# The typeset reference uses a book face; the first installed family is taken.
_SERIF_CANDIDATES = (
    "Iowan Old Style",
    "Charter",
    "Bitstream Charter",
    "Georgia",
    "Cambria",
    "DejaVu Serif",
    "Liberation Serif",
    "Times New Roman",
)
ROW_HEIGHT = 32


def make_fonts(root: tk.Misc) -> dict[str, tkfont.Font]:
    """Create the named fonts once per application."""
    default = tkfont.nametofont("TkDefaultFont")
    family = default.actual("family")
    size = max(abs(int(default.actual("size"))), 10)
    installed = {name.lower(): name for name in tkfont.families(root)}
    serif = next(
        (installed[name.lower()] for name in _SERIF_CANDIDATES if name.lower() in installed),
        family,
    )
    mono = tkfont.nametofont("TkFixedFont").actual("family")
    return {
        "ui": tkfont.Font(root, family=family, size=size),
        "small": tkfont.Font(root, family=family, size=size - 1),
        "bold": tkfont.Font(root, family=family, size=size, weight="bold"),
        "heading": tkfont.Font(root, family=family, size=size + 4, weight="bold"),
        "serif": tkfont.Font(root, family=serif, size=size + 4),
        "serif_italic": tkfont.Font(root, family=serif, size=size + 4, slant="italic"),
        "mono": tkfont.Font(root, family=mono, size=size),
    }


def bookmark_image(root: tk.Misc, colour: str) -> tk.PhotoImage:
    """A small ribbon, echoing the application icon; marks entries to check."""
    width, height, notch = 10, 15, 4
    image = tk.PhotoImage(master=root, width=width, height=height)
    image.put(colour, to=(0, 0, width, height))
    for row in range(notch):
        # Cut a V out of the bottom edge.
        half = (notch - row) * (width // 2) // notch
        y = height - 1 - row
        for x in range(width // 2 - half, width // 2 + half):
            image.transparency_set(x, y, True)
    return image


def _checkbox_images(root: tk.Misc, p: Palette) -> tuple[tk.PhotoImage, tk.PhotoImage]:
    """Unchecked and checked boxes. The stock indicator draws a cross, not a tick."""
    size = 16
    unchecked = tk.PhotoImage(master=root, width=size, height=size)
    unchecked.put(p.line, to=(0, 0, size, size))
    unchecked.put(p.surface, to=(1, 1, size - 1, size - 1))
    checked = tk.PhotoImage(master=root, width=size, height=size)
    checked.put(p.accent, to=(0, 0, size, size))
    tick = [(3, 8), (4, 9), (5, 10), (6, 11), (7, 10), (8, 9), (9, 8), (10, 7), (11, 6), (12, 5)]
    for x, y in tick:
        checked.put(p.on_accent, to=(x, y, x + 1, y + 2))
    return unchecked, checked


def apply(
    root: tk.Misc, palette: Palette, fonts: dict[str, tkfont.Font]
) -> tuple[tk.PhotoImage, ...]:
    """Style every ttk widget class for ``palette``.

    Returns the images used by the styles; the caller must keep a reference to
    them for as long as the theme is in use.
    """
    p = palette
    style = ttk.Style(root)
    style.theme_use("clam")  # the one built-in theme that honours custom colours everywhere

    style.configure(
        ".",
        background=p.background,
        foreground=p.ink,
        font=fonts["ui"],
        bordercolor=p.line,
        lightcolor=p.line,
        darkcolor=p.line,
        troughcolor=p.background,
        focuscolor=p.accent,
        insertcolor=p.ink,
    )
    style.configure("Surface.TFrame", background=p.surface)
    style.configure("Rule.TFrame", background=p.line)
    style.configure("TLabel", background=p.background)
    style.configure("Surface.TLabel", background=p.surface)
    style.configure("Field.TLabel", background=p.surface, foreground=p.muted, font=fonts["small"])
    style.configure("Muted.TLabel", foreground=p.muted)
    style.configure("Hint.TLabel", background=p.surface, foreground=p.muted)
    style.configure("Heading.TLabel", background=p.surface, font=fonts["heading"])

    style.configure(
        "TButton",
        background=p.surface,
        foreground=p.ink,
        bordercolor=p.line,
        lightcolor=p.surface,
        darkcolor=p.surface,
        relief="raised",  # with equal light and dark colours this is a 1px outline
        padding=(12, 6),
        focusthickness=1,
    )
    style.map(
        "TButton",
        background=[("pressed", p.line), ("active", p.hover)],
        lightcolor=[("pressed", p.line), ("active", p.hover)],
        darkcolor=[("pressed", p.line), ("active", p.hover)],
        foreground=[("disabled", p.muted)],
    )
    style.configure(
        "Primary.TButton",
        background=p.accent,
        foreground=p.on_accent,
        bordercolor=p.accent,
        lightcolor=p.accent,
        darkcolor=p.accent,
        font=fonts["bold"],
    )
    style.map(
        "Primary.TButton",
        background=[("active", p.accent_hover)],
        lightcolor=[("active", p.accent_hover)],
        darkcolor=[("active", p.accent_hover)],
        bordercolor=[("active", p.accent_hover)],
    )
    style.configure(
        "Quiet.TButton",
        background=p.surface,
        bordercolor=p.surface,
        foreground=p.muted,
        relief="flat",
        padding=(8, 6),
    )
    style.configure(
        "Danger.TButton",
        background=p.surface,
        bordercolor=p.surface,
        foreground=p.danger,
        relief="flat",
    )
    style.configure(
        "Toolbar.TButton",
        background=p.background,
        bordercolor=p.line,
        lightcolor=p.background,
        darkcolor=p.background,
    )

    style.configure(
        "Toolbar.TMenubutton",
        background=p.background,
        foreground=p.ink,
        bordercolor=p.line,
        lightcolor=p.background,
        darkcolor=p.background,
        arrowcolor=p.muted,
        relief="raised",
        padding=(12, 6),
    )
    style.map(
        "Toolbar.TMenubutton",
        background=[("active", p.hover)],
        lightcolor=[("active", p.hover)],
        darkcolor=[("active", p.hover)],
    )

    for widget in ("TEntry", "TCombobox"):
        style.configure(
            widget,
            fieldbackground=p.surface,
            foreground=p.ink,
            bordercolor=p.line,
            lightcolor=p.surface,
            darkcolor=p.surface,
            selectbackground=p.selection,
            selectforeground=p.ink,
            padding=(7, 5),
        )
        style.map(
            widget,
            bordercolor=[("focus", p.accent)],
            lightcolor=[("focus", p.accent)],
            darkcolor=[("focus", p.accent)],
        )
    style.configure("Key.TEntry", font=fonts["mono"])
    style.configure("TCombobox", arrowcolor=p.muted, background=p.surface, arrowsize=14)
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", p.surface)],
        selectbackground=[("readonly", p.surface)],
        selectforeground=[("readonly", p.ink)],
        background=[("active", p.hover)],
    )
    root.option_add("*TCombobox*Listbox.background", p.surface)
    root.option_add("*TCombobox*Listbox.foreground", p.ink)
    root.option_add("*TCombobox*Listbox.selectBackground", p.selection)
    root.option_add("*TCombobox*Listbox.selectForeground", p.ink)
    root.option_add("*TCombobox*Listbox.font", fonts["ui"])

    unchecked, checked = _checkbox_images(root, p)
    indicator = f"Tick.{p.name}.indicator"
    if indicator not in style.element_names():
        style.element_create(
            indicator, "image", unchecked, ("selected", checked), width=24, sticky="w"
        )
    style.layout(
        "TCheckbutton",
        [
            (
                "Checkbutton.padding",
                {
                    "sticky": "nswe",
                    "children": [
                        (indicator, {"side": "left", "sticky": ""}),
                        ("Checkbutton.label", {"side": "left", "sticky": "nswe"}),
                    ],
                },
            )
        ],
    )
    style.configure("TCheckbutton", background=p.background, foreground=p.ink, padding=(4, 2))
    style.map("TCheckbutton", background=[("active", p.background)])

    style.configure(
        "Treeview",
        background=p.surface,
        fieldbackground=p.surface,
        foreground=p.ink,
        rowheight=ROW_HEIGHT,
        borderwidth=0,
        relief="flat",
        lightcolor=p.surface,
        darkcolor=p.surface,
        bordercolor=p.surface,
    )
    style.map(
        "Treeview",
        background=[("selected", p.selection)],
        foreground=[("selected", p.ink)],
    )
    style.configure(
        "Treeview.Heading",
        background=p.surface,
        foreground=p.muted,
        font=fonts["small"],
        relief="flat",
        bordercolor=p.surface,
        lightcolor=p.surface,
        darkcolor=p.surface,
        padding=(8, 8),
    )
    style.map("Treeview.Heading", background=[("active", p.surface)])
    # Rows are flat list items: drop the expand/collapse indicator.
    style.layout(
        "Treeview.Item",
        [
            (
                "Treeitem.padding",
                {
                    "sticky": "nswe",
                    "children": [
                        ("Treeitem.image", {"side": "left", "sticky": ""}),
                        ("Treeitem.text", {"side": "left", "sticky": ""}),
                    ],
                },
            )
        ],
    )

    style.configure(
        "Vertical.TScrollbar",
        background=p.line,
        troughcolor=p.surface,
        bordercolor=p.surface,
        lightcolor=p.line,
        darkcolor=p.line,
        arrowcolor=p.muted,
        arrowsize=11,
        relief="flat",
    )
    style.map("Vertical.TScrollbar", background=[("active", p.muted)])
    return unchecked, checked


def style_text(widget: tk.Text, palette: Palette, background: str) -> None:
    """Classic Tk text widgets are not covered by ttk styles."""
    widget.configure(
        background=background,
        foreground=palette.ink,
        insertbackground=palette.ink,
        selectbackground=palette.selection,
        selectforeground=palette.ink,
        inactiveselectbackground=palette.selection,
        highlightthickness=0,
        borderwidth=0,
        relief="flat",
    )


def style_menu(menu: tk.Menu, palette: Palette, fonts: dict[str, tkfont.Font]) -> None:
    """Classic Tk menus are not covered by ttk styles. macOS draws its own."""
    menu.configure(
        background=palette.surface,
        foreground=palette.ink,
        activebackground=palette.selection,
        activeforeground=palette.ink,
        disabledforeground=palette.muted,
        borderwidth=1,
        relief="flat",
        font=fonts["ui"],
    )
