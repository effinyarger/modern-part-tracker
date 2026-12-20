"""Browse and edit saved part catalog records."""

import logging

import theme
from models import Part
from state import StateContext

import flet as ft

log = logging.getLogger(f"app.{__name__}")


@ft.component
def PartCatalogManager():
    state = ft.use_context(StateContext)
    selected_name, set_selected_name = ft.use_state(lambda: state.parts[0].name if state.parts else "")
    part_name, set_part_name = ft.use_state("")
    customer_part_number, set_customer_part_number = ft.use_state("")
    revision, set_revision = ft.use_state("")
    modern_part_number, set_modern_part_number = ft.use_state("")
    message, set_message = ft.use_state("")
    busy, set_busy = ft.use_state(False)

    def load_selected():
        selected = next((item for item in state.parts if item.name == selected_name), None)
        set_part_name(selected.name if selected else "")
        set_customer_part_number(selected.customer_part_number or "" if selected else "")
        set_revision(selected.revision if selected else "")
        set_modern_part_number(str(selected.modern_part_number or "") if selected else "")
        set_message("")

    ft.use_effect(load_selected, [selected_name])

    async def save():
        if modern_part_number.strip() and not modern_part_number.strip().isdigit():
            set_message("Modern part number must be a whole number")
            return
        set_busy(True)
        try:
            synced = await state.update_part(
                selected_name,
                Part(
                    name=part_name,
                    customer_part_number=customer_part_number,
                    revision=revision,
                    modern_part_number=int(modern_part_number) if modern_part_number.strip() else None,
                ),
            )
            set_message(state.sync_message if not synced else "Part saved and synced to Google Sheets")
            set_selected_name(part_name.strip())
        except ValueError as exc:
            set_message(str(exc))
        except Exception:
            log.exception("couldn't update part catalog record")
            set_message("Couldn't save this part")
        finally:
            set_busy(False)

    if not state.parts:
        return ft.Container(
            padding=theme.Space.M,
            bgcolor=theme.Surface.CARD,
            border=ft.Border.all(1, ft.Colors.OUTLINE),
            border_radius=theme.Radius.L,
            content=ft.Text("No parts saved yet. Add a part below to start a catalog.", color=ft.Colors.ON_SURFACE_VARIANT),
        )

    return ft.Container(
        padding=theme.Space.M,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text(f"Parts catalog · {len(state.parts)}", theme_style=theme.Text.TITLE),
                ft.Dropdown(
                    label="Choose a part to review or edit",
                    value=selected_name or None,
                    options=[ft.DropdownOption(key=item.name, text=item.name) for item in state.parts],
                    on_select=lambda e: set_selected_name(e.control.value or ""),
                ),
                ft.TextField(label="Part name", value=part_name, on_change=lambda e: set_part_name(e.control.value)),
                ft.TextField(label="Customer part number", value=customer_part_number, on_change=lambda e: set_customer_part_number(e.control.value)),
                ft.TextField(label="Revision", value=revision, on_change=lambda e: set_revision(e.control.value)),
                ft.TextField(label="Modern part number", value=modern_part_number, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_modern_part_number(e.control.value)),
                ft.FilledButton("Save part", icon=ft.Icons.SAVE, on_click=save, disabled=busy or not selected_name),
                ft.Text(message, color=ft.Colors.ERROR if "failed" in message.lower() or "couldn't" in message.lower() or "must" in message.lower() else ft.Colors.PRIMARY) if message else ft.Container(height=0),
            ],
        ),
    )
