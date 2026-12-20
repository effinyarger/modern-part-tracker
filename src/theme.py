"""Design tokens. Views use these names, never raw colours, sizes or paddings."""

import flet as ft

SEED = "#11756F"  # teal for shop-floor production logging


class Space:
    XS = 4
    S = 8
    M = 12
    L = 16
    XL = 24
    XXL = 32
    ACTION_HEIGHT = 64


class Radius:
    S = 8
    M = 12
    L = 16


class Surface:
    CARD = ft.Colors.with_opacity(0.06, ft.Colors.PRIMARY)
    ACCENT = ft.Colors.with_opacity(0.12, ft.Colors.PRIMARY)
    INFO = ft.Colors.with_opacity(0.08, ft.Colors.PRIMARY)


class Text:
    DISPLAY = ft.TextThemeStyle.DISPLAY_SMALL  # big numbers
    TITLE = ft.TextThemeStyle.TITLE_MEDIUM  # section and row titles
    BODY = ft.TextThemeStyle.BODY_MEDIUM
    LABEL = ft.TextThemeStyle.LABEL_MEDIUM  # captions, secondary info
    ACTION = ft.TextStyle(size=18, weight=ft.FontWeight.W_700)  # prominent primary action


MAX_CONTENT_WIDTH = 720  # content column on wide screens
COMPACT_BREAKPOINT = 600  # below: bottom NavigationBar + FAB; above: NavigationRail


def build_theme() -> ft.Theme:
    return ft.Theme(color_scheme_seed=SEED)


def build_dark_theme() -> ft.Theme:
    return ft.Theme(color_scheme_seed=SEED)
