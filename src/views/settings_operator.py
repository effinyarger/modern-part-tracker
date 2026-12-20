"""Edit the one employee identity associated with this app installation."""

import logging

import flet as ft

import theme
from state import StateContext

log = logging.getLogger(f"app.{__name__}")


@ft.component
def OperatorProfile():
    state = ft.use_context(StateContext)
    saved = state.operators[0] if state.operators else None
    employee_id, set_employee_id = ft.use_state(str(saved.operator_id) if saved else "")
    name, set_name = ft.use_state(saved.name if saved else "")
    message, set_message = ft.use_state("")
    busy, set_busy = ft.use_state(False)

    def sync_saved_profile():
        set_employee_id(str(saved.operator_id) if saved else "")
        set_name(saved.name if saved else "")

    ft.use_effect(sync_saved_profile, [saved.operator_id if saved else None, saved.name if saved else None])

    async def save():
        set_message("")
        if not employee_id.strip().isdigit():
            set_message("Employee ID must be a whole number")
            return
        if not name.strip():
            set_message("Enter your name")
            return
        set_busy(True)
        try:
            await state.save_operator_profile(int(employee_id.strip()), name)
            set_message("Employee profile saved")
        except Exception:
            log.exception("couldn't save employee profile")
            set_message("Couldn't save the employee profile")
        finally:
            set_busy(False)

    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.Surface.CARD,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("Employee profile", theme_style=theme.Text.TITLE),
                ft.Text("This app belongs to one employee. New entries use this ID; older entries keep their recorded employee ID.", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.TextField(
                    label="Employee ID",
                    value=employee_id,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=lambda e: set_employee_id(e.control.value),
                ),
                ft.TextField(
                    label="Name",
                    value=name,
                    on_change=lambda e: set_name(e.control.value),
                ),
                ft.FilledButton("Save employee profile", icon=ft.Icons.SAVE, on_click=save, disabled=busy),
                ft.Text(message, color=ft.Colors.ERROR if "saved" not in message.lower() else ft.Colors.PRIMARY) if message else ft.Container(height=0),
            ],
        ),
    )
