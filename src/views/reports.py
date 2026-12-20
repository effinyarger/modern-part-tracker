"""Shift summaries and performance reports."""

from views.logs import LogsScreen

import flet as ft


@ft.component
def ReportsScreen():
    return LogsScreen()
