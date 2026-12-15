from views.logs import LogsScreen

import flet as ft


@ft.component
def HomeScreen():
    return LogsScreen("hourly")
