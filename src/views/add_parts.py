"""Fast part logging from persistent, switchable shift work setups."""

from datetime import datetime
import logging

import theme
from components.screen import Screen
from components.states import ErrorState, LoadingState
from entries import QUALITY_OPTIONS, shift_key, validate_draft
from models import EntryDraft, WorkSetup
from state import StateContext

import flet as ft

log = logging.getLogger(f"app.{__name__}")


@ft.component
def WorkSetupCard(setup: WorkSetup, selected: bool):
    state = ft.use_context(StateContext)

    async def select():
        await state.select_work_setup(setup.setup_id)

    async def remove():
        await state.remove_work_setup(setup.setup_id)

    part_label = setup.part_name or "Part not specified"
    return ft.ListTile(
        selected=selected,
        selected_color=ft.Colors.PRIMARY,
        selected_tile_color=ft.Colors.with_opacity(0.12, ft.Colors.PRIMARY),
        title=ft.Text(f"{setup.customer_name} · Job {setup.job_number} · {part_label}"),
        subtitle=ft.Text(f"Op {setup.operation_number} · Machine {setup.machine}"),
        trailing=ft.IconButton(ft.Icons.CLOSE, tooltip="Remove setup", on_click=remove),
        on_click=select,
    )


@ft.component
def AddPartsScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    quantity, set_quantity = ft.use_state("1")
    quality, set_quality = ft.use_state("Good")
    extra_info, set_extra_info = ft.use_state("")
    message, set_message = ft.use_state("")
    current_shift = shift_key(datetime.now())
    shift_setups = [item for item in state.work_setups if item.shift_key == current_shift]
    selected = next((item for item in shift_setups if item.setup_id == state.active_work_id), None)

    def add_setup():
        page.navigate("/work/new")

    async def add_part():
        if not selected:
            set_message("Add a work setup before logging parts")
            return
        draft = EntryDraft(
            machine=str(selected.machine),
            operator_id=str(state.active_operator_id) if state.active_operator_id is not None else "",
            operation_number=str(selected.operation_number),
            quality=quality,
            quantity=quantity,
            customer_name=selected.customer_name,
            customer_part_number=str(selected.customer_part_number or ""),
            part_revision_number=selected.part_revision_number,
            part_name=selected.part_name,
            modern_part_number=str(selected.modern_part_number or ""),
            job_number=str(selected.job_number),
            extra_info=extra_info,
        )
        errors = validate_draft(draft)
        if errors:
            set_message(next(iter(errors.values())))
            return
        try:
            await state.add_entry(draft)
            set_message(f"Added {quantity} · {quality} · Job {selected.job_number}, Op {selected.operation_number}")
            set_quantity("1")
            set_extra_info("")
        except Exception as exc:
            log.exception("couldn't add parts from active work setup")
            set_message(str(exc) or "Couldn't save this part entry")

    if state.status == "loading":
        body = LoadingState()
    elif state.status == "error":
        body = ErrorState("Saved production data couldn't be loaded.", on_retry=state.load)
    else:
        work_list = [
            WorkSetupCard(item, item.setup_id == state.active_work_id, key=item.setup_id)
            for item in shift_setups
        ]
        body = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=theme.Space.M,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("Choose a work setup and log parts. Keep multiple jobs or operations here, then tap one to switch.", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.FilledButton("Add work setup", icon=ft.Icons.ADD, on_click=add_setup, disabled=state.active_operator_id is None),
                ft.Text("This shift's work", theme_style=theme.Text.TITLE),
                *(work_list or [ft.Text("No work setup yet. Add one for the customer, job, operation, and machine you are working on.", color=ft.Colors.ON_SURFACE_VARIANT)]),
                ft.Divider(color=ft.Colors.OUTLINE),
                ft.Text("Part count", theme_style=theme.Text.TITLE),
                ft.TextField(label="Quantity", value=quantity, keyboard_type=ft.KeyboardType.NUMBER, disabled=not selected, on_change=lambda e: set_quantity(e.control.value)),
                ft.Dropdown(label="Quality", value=quality, expand=True, disabled=not selected, options=[ft.DropdownOption(key=value, text=value) for value in QUALITY_OPTIONS], on_select=lambda e: set_quality(e.control.value or "Good")),
                ft.TextField(label="Extra info (optional)", value=extra_info, multiline=True, min_lines=1, max_lines=3, disabled=not selected, on_change=lambda e: set_extra_info(e.control.value)),
                ft.Text(message, color=ft.Colors.PRIMARY if message.startswith("Added ") else ft.Colors.ERROR) if message else ft.Container(height=0),
                ft.FilledButton("Add Part", icon=ft.Icons.ADD, on_click=add_part, disabled=not selected or state.active_operator_id is None),
            ],
        )
    return Screen("Add Parts", body, tab="/")
