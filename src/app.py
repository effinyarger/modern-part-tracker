"""App component: initializes shared state and declares the routes."""

import flet as ft

import theme
from components.screen import CompactContext
from state import AppState, StateContext
from storage import Storage
from views.add_parts import AddPartsScreen
from views.daily_log import DailyLogScreen
from views.entry_form import WorkSetupFormScreen
from views.home import HomeScreen
from views.settings import SettingsScreen
from views.shift_log import ShiftLogScreen

ROUTES = [
    ft.Route(component=AddPartsScreen, children=[
        ft.Route(path="work/new", component=WorkSetupFormScreen, modal=True),
    ]),
    ft.Route(path="hourly", component=HomeScreen),
    ft.Route(path="shifts", component=ShiftLogScreen),
    ft.Route(path="days", component=DailyLogScreen),
    ft.Route(path="settings", component=SettingsScreen),
]


def is_compact(width) -> bool:
    return not width or width < theme.COMPACT_BREAKPOINT


@ft.component
def App():
    page = ft.context.page
    compact, set_compact = ft.use_state(lambda: is_compact(page.width))
    state, _ = ft.use_state(lambda: AppState(Storage()))

    def watch_width():
        def on_resize(e):
            set_compact(is_compact(e.width))
        page.on_resize = on_resize
        return lambda: setattr(page, "on_resize", None)

    ft.use_effect(watch_width, [])
    ft.use_effect(state.load, [])

    return StateContext(
        state,
        lambda: CompactContext(compact, lambda: ft.Router(ROUTES, manage_views=True)),
    )
