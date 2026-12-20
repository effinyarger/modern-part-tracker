"""Show the single employee profile used by new entries throughout the app."""

import flet as ft

import theme
from state import StateContext


@ft.component
def CurrentOperator():
    state = ft.use_context(StateContext)
    if state.status != "ready":
        return ft.Container(height=0)
    profile = state.operators[0] if state.operators else None
    label = (
        f"Employee · {profile.operator_id} · {profile.name}"
        if profile
        else "Employee profile not set · Configure it in Settings"
    )
    return ft.Container(
        padding=ft.Padding.symmetric(vertical=theme.Space.S),
        content=ft.Text(label, color=ft.Colors.ON_SURFACE_VARIANT),
    )
