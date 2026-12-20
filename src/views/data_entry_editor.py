"""Edit the quantity and outcome of a saved production record."""

import logging

import theme
from components.screen import Screen
from entries import entry_datetime
from state import StateContext

import flet as ft

log = logging.getLogger(f"app.{__name__}")
QUALITY_OPTIONS = ("Good", "Bad", "Scrap", "Porosity")


@ft.component
def DataEntryEditor():
    state = ft.use_context(StateContext)
    page = ft.context.page
    entry_id = ft.use_route_params().get("entry_id", "")
    entry = next((item for item in state.entries if item.id == entry_id), None)
    quantity, set_quantity = ft.use_state(str(entry.quantity) if entry else "")
    quality, set_quality = ft.use_state(entry.quality if entry else "Good")
    extra_info, set_extra_info = ft.use_state(entry.extra_info if entry else "")
    message, set_message = ft.use_state("")
    busy, set_busy = ft.use_state(False)
    confirming_delete, set_confirming_delete = ft.use_state(False)

    async def save():
        set_busy(True)
        try:
            synced = await state.update_entry(entry_id, quantity, quality, extra_info)
            set_message(state.sync_message if not synced else "Saved locally and updated in Google Sheets")
        except ValueError as exc:
            set_message(str(exc))
        except Exception:
            log.exception("couldn't edit stored production record")
            set_message("Couldn't save this production entry")
        finally:
            set_busy(False)

    async def delete_entry():
        set_busy(True)
        try:
            await state.delete_entry(entry_id)
            page.navigate("/data")
        except Exception as exc:
            log.exception("couldn't delete stored production record")
            set_message(str(exc) or "Couldn't delete this production entry")
        finally:
            set_busy(False)
            set_confirming_delete(False)

    async def retry_sync():
        set_busy(True)
        try:
            await state.push_entry_update(entry_id)
            set_message(state.sync_message)
        finally:
            set_busy(False)

    ft.use_dialog(
        ft.AlertDialog(
            title=ft.Text("Delete this production entry?"),
            content=ft.Text("This removes the record from this device and, when connected, Google Sheets."),
            actions=[
                ft.TextButton("Cancel", on_click=lambda: set_confirming_delete(False)),
                ft.FilledButton("Delete entry", icon=ft.Icons.DELETE_OUTLINE, on_click=delete_entry),
            ],
            on_dismiss=lambda: set_confirming_delete(False),
        ) if confirming_delete else None
    )

    if entry is None:
        body = ft.Column(
            spacing=theme.Space.M,
            controls=[
                ft.Text("This production entry could not be found.", color=ft.Colors.ERROR),
                ft.OutlinedButton("Back to data", on_click=lambda: page.navigate("/data")),
            ],
        )
    else:
        entry_summary = (
            f"{entry.customer_name} · Job {entry.job_number} · {entry.part_name}\n"
            f"{entry_datetime(entry).strftime('%b %d, %Y · %H:%M')} · Machine {entry.machine} · Op {entry.operation_number} · Operator {entry.operator_id}"
        )
        local_only = "Saved locally; Sheets sync failed" in message or "Saved on this device" in message
        body = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=theme.Space.M,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("Update the saved production result. Original job, part, machine, and operator details are retained.", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(
                    padding=theme.Space.M,
                    bgcolor=theme.Surface.CARD,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
                    border_radius=theme.Radius.M,
                    content=ft.Text(entry_summary, selectable=True),
                ),
                ft.TextField(label="Quantity", value=quantity, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_quantity(e.control.value)),
                ft.Dropdown(label="Quality", value=quality, options=[ft.DropdownOption(key=item, text=item) for item in QUALITY_OPTIONS], on_select=lambda e: set_quality(e.control.value or "Good")),
                ft.TextField(label="Extra info", value=extra_info, multiline=True, min_lines=2, max_lines=5, on_change=lambda e: set_extra_info(e.control.value)),
                ft.Text(message, color=ft.Colors.ERROR if "couldn't" in message.lower() or "must" in message.lower() else ft.Colors.PRIMARY) if message else ft.Container(height=0),
                ft.FilledButton("Save changes", icon=ft.Icons.SAVE, on_click=save, disabled=busy),
                ft.OutlinedButton("Delete entry", icon=ft.Icons.DELETE_OUTLINE, on_click=lambda: set_confirming_delete(True), disabled=busy),
                ft.OutlinedButton("Retry Google Sheets sync", icon=ft.Icons.CLOUD_SYNC, on_click=retry_sync, disabled=busy) if local_only else ft.Container(height=0),
            ],
        )
    return Screen("Edit production entry", body, modal=True)
