from views.logs import LogsScreen

import flet as ft


@ft.component
def DailyLogScreen():
    return LogsScreen("daily")
