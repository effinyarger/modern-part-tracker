"""Fields and setup form for reusable shift work configurations."""

from dataclasses import replace
import logging

import theme
from components.screen import Screen
from entries import validate_draft
from models import EntryDraft
from state import StateContext

import flet as ft

log = logging.getLogger(f"app.{__name__}")


@ft.component
def JobOperationFields(draft: EntryDraft, state, edit, errors: dict):
    jobs = [job for job in state.jobs if job.customer_name == draft.customer_name]
    selected_operation = next(
        (op for op in state.operations if str(op.job_number) == draft.job_number and str(op.operation_number) == draft.operation_number),
        None,
    )
    allowed_machines = [m for m in state.machines if selected_operation and m.machine_id in selected_operation.machine_ids]

    def select_customer(e):
        edit(customer_name=e.control.value or "", job_number="", operation_number="", machine="")

    def select_job(e):
        edit(job_number=e.control.value or "", operation_number="", machine="")

    def select_operation(e):
        value = e.control.value or ""
        operation = next((x for x in state.operations if x.job_number == int(draft.job_number or 0) and str(x.operation_number) == value), None)
        machine_id = str(operation.machine_ids[0]) if operation and len(operation.machine_ids) == 1 else ""
        edit(operation_number=value, machine=machine_id)

    return ft.Column(
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Customer · job · operation", theme_style=theme.Text.TITLE),
            ft.Dropdown(label="Customer", value=draft.customer_name or None, expand=True, options=[ft.DropdownOption(key=x.name, text=x.name) for x in state.customers], disabled=not state.customers, helper_text="Add a customer in Lists & sync" if not state.customers else None, error_text=errors.get("customer_name"), on_select=select_customer),
            ft.Dropdown(label="Job number", value=draft.job_number or None, expand=True, options=[ft.DropdownOption(key=str(x.job_number), text=str(x.job_number)) for x in jobs], disabled=not jobs, helper_text="Choose a customer, then add a job in Lists & sync" if not jobs else None, error_text=errors.get("job_number"), on_select=select_job),
            ft.Dropdown(label="Operation number", value=draft.operation_number or None, expand=True, options=[ft.DropdownOption(key=str(x.operation_number), text=str(x.operation_number)) for x in state.operations if str(x.job_number) == draft.job_number], disabled=not draft.job_number or not any(str(x.job_number) == draft.job_number for x in state.operations), helper_text="Add an operation for this job in Lists & sync" if not any(str(x.job_number) == draft.job_number for x in state.operations) else None, error_text=errors.get("operation_number"), on_select=select_operation),
            ft.Dropdown(label="Machine", value=draft.machine or None, expand=True, options=[ft.DropdownOption(key=str(x.machine_id), text=f"{x.machine_id}" + (f" · {x.name}" if x.name else "")) for x in allowed_machines], disabled=not allowed_machines, helper_text="Choose an operation to see its assigned machines" if not allowed_machines else None, error_text=errors.get("machine"), on_select=lambda e: edit(machine=e.control.value or "")),
        ],
    )


@ft.component
def PartDetailsFields(draft: EntryDraft, state, edit, errors: dict):
    parts = list(state.parts)

    def select_part(e):
        part = next((x for x in parts if x.name == e.control.value), None)
        if part:
            edit(
                part_name=part.name,
                customer_part_number=str(part.customer_part_number or ""),
                part_revision_number=part.revision,
                modern_part_number=str(part.modern_part_number or ""),
            )

    def selected_key_for(field: str, draft_value: str):
        matches = [part for part in parts if str(getattr(part, field) or "") == draft_value and draft_value]
        preferred = next((part for part in matches if part.name == draft.part_name), None)
        return (preferred or (matches[0] if matches else None))

    part_control = (
        ft.Dropdown(
            label="Part name",
            value=draft.part_name or None,
            expand=True,
            options=[ft.DropdownOption(key=x.name, text=x.name) for x in parts],
            error_text=errors.get("part_name"),
            on_select=select_part,
        )
        if parts
        else ft.TextField(
            label="Part name",
            value=draft.part_name,
            error=errors.get("part_name"),
            on_change=lambda e: edit(part_name=e.control.value),
        )
    )

    if parts:
        customer_number_parts = [part for part in parts if part.customer_part_number is not None]
        modern_number_parts = [part for part in parts if part.modern_part_number is not None]
        customer_number_part = selected_key_for("customer_part_number", draft.customer_part_number)
        modern_number_part = selected_key_for("modern_part_number", draft.modern_part_number)
        customer_number_control = ft.Dropdown(
            label="Customer part number",
            value=customer_number_part.name if customer_number_part else None,
            expand=True,
            options=[
                ft.DropdownOption(
                    key=part.name,
                    text=f"{part.customer_part_number} · {part.name}",
                )
                for part in customer_number_parts
            ],
            disabled=not customer_number_parts,
            helper_text="No customer part numbers in the parts catalog" if not customer_number_parts else None,
            error_text=errors.get("customer_part_number"),
            on_select=select_part,
        )
        modern_number_control = ft.Dropdown(
            label="Modern part number",
            value=modern_number_part.name if modern_number_part else None,
            expand=True,
            options=[
                ft.DropdownOption(
                    key=part.name,
                    text=f"{part.modern_part_number} · {part.name}",
                )
                for part in modern_number_parts
            ],
            disabled=not modern_number_parts,
            helper_text="No modern part numbers in the parts catalog" if not modern_number_parts else None,
            error_text=errors.get("modern_part_number"),
            on_select=select_part,
        )
    else:
        customer_number_control = ft.TextField(
            label="Customer part number",
            value=draft.customer_part_number,
            keyboard_type=ft.KeyboardType.NUMBER,
            error=errors.get("customer_part_number"),
            on_change=lambda e: edit(customer_part_number=e.control.value),
        )
        modern_number_control = ft.TextField(
            label="Modern part number",
            value=draft.modern_part_number,
            keyboard_type=ft.KeyboardType.NUMBER,
            error=errors.get("modern_part_number"),
            on_change=lambda e: edit(modern_part_number=e.control.value),
        )

    return ft.Column(
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Part details", theme_style=theme.Text.TITLE),
            part_control,
            customer_number_control,
            ft.TextField(
                label="Part revision number",
                value=draft.part_revision_number,
                on_change=lambda e: edit(part_revision_number=e.control.value),
            ),
            modern_number_control,
        ],
    )


@ft.component
def WorkSetupFormScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    draft, set_draft = ft.use_state(EntryDraft)
    submitted, set_submitted = ft.use_state(False)
    saving, set_saving = ft.use_state(False)
    message, set_message = ft.use_state("")
    active_draft = replace(draft, operator_id=str(state.active_operator_id) if state.active_operator_id is not None else "")
    errors = validate_draft(active_draft) if submitted else {}

    def edit(**changes):
        set_draft(lambda current: replace(current, **changes))

    async def save_setup():
        set_submitted(True)
        if state.active_operator_id is None:
            set_message("Choose your current operator above")
            return
        if validate_draft(active_draft):
            return
        set_saving(True)
        set_message("")
        try:
            await state.add_work_setup(draft)
            page.navigate("/")
        except Exception as exc:
            log.exception("couldn't save shift work setup")
            set_message(str(exc) or "Couldn't save this work setup")
        finally:
            set_saving(False)

    body = ft.Column(
        expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Save a work setup to switch between operations or jobs without re-entering details.", color=ft.Colors.ON_SURFACE_VARIANT),
            JobOperationFields(draft, state, edit, errors),
            PartDetailsFields(draft, state, edit, errors),
            ft.Text(message, color=ft.Colors.ERROR) if message else ft.Container(height=0),
            ft.FilledButton("Save work setup", icon=ft.Icons.SAVE, on_click=save_setup, disabled=saving),
        ],
    )
    return Screen("New work setup", body, modal=True, actions=[ft.TextButton("Save", on_click=save_setup, disabled=saving)])
