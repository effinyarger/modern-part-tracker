"""Reusable fields for work setups and production entry forms."""

from models import EntryDraft

import flet as ft
import theme


def _catalog_input(label, value, suggestions, on_change, on_select, error=None):
    controls = [
        ft.Text(label, theme_style=theme.Text.LABEL),
        ft.AutoComplete(
            value=value,
            suggestions=suggestions,
            on_change=on_change,
            on_select=on_select,
        ),
    ]
    if error:
        controls.append(ft.Text(error, color=ft.Colors.ERROR))
    return ft.Column(
        spacing=theme.Space.XS,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=controls,
    )


@ft.component
def JobOperationFields(draft: EntryDraft, state, edit, errors: dict):
    jobs = [
        job for job in state.jobs
        if job.customer_name.casefold() == draft.customer_name.strip().casefold()
    ]
    operations = [
        item for item in state.operations if str(item.job_number) == draft.job_number
    ]
    selected_operation = next(
        (item for item in operations if str(item.operation_number) == draft.operation_number),
        None,
    )
    machines = [
        item for item in state.machines
        if selected_operation is None or item.machine_id in selected_operation.machine_ids
    ]

    def select_customer(e):
        value = e.selection.key
        edit(customer_name=value, job_number="", operation_number="", machine="")

    def select_job(e):
        value = e.selection.key
        job = next((item for item in state.jobs if str(item.job_number) == value), None)
        edit(
            customer_name=job.customer_name if job else draft.customer_name,
            job_number=value,
            operation_number="",
            machine="",
        )

    def select_operation(e):
        value = e.selection.key
        operation = next(
            (item for item in operations if str(item.operation_number) == value),
            None,
        )
        machine_id = str(operation.machine_ids[0]) if operation and len(operation.machine_ids) == 1 else ""
        edit(operation_number=value, machine=machine_id)

    return ft.Column(
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Customer · job · operation", theme_style=theme.Text.TITLE),
            _catalog_input(
                "Customer", draft.customer_name,
                [ft.AutoCompleteSuggestion(key=item.name, value=item.name) for item in state.customers],
                lambda e: edit(customer_name=e.control.value), select_customer,
                errors.get("customer_name"),
            ),
            _catalog_input(
                "Job number", draft.job_number,
                [ft.AutoCompleteSuggestion(key=str(item.job_number), value=str(item.job_number)) for item in jobs],
                lambda e: edit(job_number=e.control.value), select_job,
                errors.get("job_number"),
            ),
            _catalog_input(
                "Operation number", draft.operation_number,
                [ft.AutoCompleteSuggestion(key=str(item.operation_number), value=str(item.operation_number)) for item in operations],
                lambda e: edit(operation_number=e.control.value), select_operation,
                errors.get("operation_number"),
            ),
            _catalog_input(
                "Machine", draft.machine,
                [ft.AutoCompleteSuggestion(key=str(item.machine_id), value=str(item.machine_id)) for item in machines],
                lambda e: edit(machine=e.control.value),
                lambda e: edit(machine=e.selection.key), errors.get("machine"),
            ),
            ft.Text(
                "Type a new value or choose a saved suggestion. New values are added when this work is saved.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
        ],
    )


@ft.component
def PartDetailsFields(draft: EntryDraft, state, edit, errors: dict):
    parts = list(state.parts)

    def select_part(e):
        part = next((item for item in parts if item.name == e.selection.key), None)
        if part:
            edit(
                part_name=part.name,
                customer_part_number=str(part.customer_part_number or ""),
                part_revision_number=part.revision,
                modern_part_number=str(part.modern_part_number or ""),
                quantity=str(part.default_quantity),
            )

    return ft.Column(
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Part details", theme_style=theme.Text.TITLE),
            _catalog_input(
                "Part name", draft.part_name,
                [ft.AutoCompleteSuggestion(key=item.name, value=item.name) for item in parts],
                lambda e: edit(part_name=e.control.value), select_part,
                errors.get("part_name"),
            ),
            ft.TextField(
                label="Customer part number",
                value=draft.customer_part_number,
                on_change=lambda e: edit(customer_part_number=e.control.value),
            ),
            ft.TextField(
                label="Part revision number",
                value=draft.part_revision_number,
                on_change=lambda e: edit(part_revision_number=e.control.value),
            ),
            ft.TextField(
                label="Modern part number",
                value=draft.modern_part_number,
                keyboard_type=ft.KeyboardType.NUMBER,
                error=errors.get("modern_part_number"),
                on_change=lambda e: edit(modern_part_number=e.control.value),
            ),
        ],
    )


def _draft_from_setup(setup, state):
    if setup is None:
        return EntryDraft(operator_id=str(state.active_operator_id or ""))
    part = next((item for item in state.parts if item.name.casefold() == setup.part_name.casefold()), None)
    return EntryDraft(
        operator_id=str(state.active_operator_id or ""),
        machine=str(setup.machine),
        operation_number=str(setup.operation_number),
        quality="Good",
        quantity=str(part.default_quantity if part else 1),
        customer_name=setup.customer_name,
        customer_part_number=str(setup.customer_part_number or ""),
        part_revision_number=setup.part_revision_number,
        part_name=setup.part_name,
        modern_part_number=str(setup.modern_part_number or ""),
        job_number=str(setup.job_number),
    )
