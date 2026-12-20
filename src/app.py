"""App component: initializes shared state and declares the routes."""

import flet as ft

import theme
from components.screen import CompactContext
from state import AppState, StateContext
from storage import Storage
from views.add_parts import AddPartsScreen
from views.settings import SettingsScreen
from views.reports import ReportsScreen
from views.data import DataScreen
from views.data_entry_editor import DataEntryEditor

ROUTES = [
    ft.Route(component=AddPartsScreen),
    ft.Route(path="reports", component=ReportsScreen),
    ft.Route(path="data", component=DataScreen, children=[
        ft.Route(path="entries/:entry_id", component=DataEntryEditor, modal=True),
    ]),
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
