"""One persistent operator identity shared by every screen."""

import logging

import flet as ft

import theme
from state import StateContext

log = logging.getLogger(f"app.{__name__}")


@ft.component
def CurrentOperator():
    state = ft.use_context(StateContext)
    message, set_message = ft.use_state("")

    async def select(e):
        try:
            await state.select_operator(int(e.control.value))
            set_message("")
        except Exception:
            log.exception("couldn't save current operator")
            set_message("Couldn't save your operator selection. Try again.")

    if state.status != "ready":
        return ft.Container(height=0)
    return ft.Container(
        padding=ft.Padding.symmetric(vertical=theme.Space.S),
        content=ft.Column(
            tight=True,
            spacing=theme.Space.XS,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Dropdown(
                    label="Current operator · you",
                    value=str(state.active_operator_id) if state.active_operator_id is not None else None,
                    expand=True,
                    options=[ft.DropdownOption(key=str(x.operator_id), text=f"{x.operator_id}" + (f" · {x.name}" if x.name else "")) for x in state.operators],
                    disabled=not state.operators,
                    helper_text="Applies to all new part entries" if state.operators else "Add yourself under Operators in Lists & sync",
                    error_text=message or None,
                    on_select=select,
                ),
            ],
        ),
    )
