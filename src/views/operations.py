"""Manage operations under a selected job."""

import logging

import flet as ft
import theme
from state import StateContext

log = logging.getLogger(f"app.{__name__}")


async def save_operation(state, job_number, selected_operation, operation_number, machine_ids):
    if not job_number or not operation_number.strip().isdigit():
        raise ValueError("Choose a job and enter a whole-number operation number")
    number = int(operation_number)
    if selected_operation == "__new__":
        await state.add_operation(int(job_number), number, machine_ids)
        return str(number), "Operation added"
    await state.update_operation(
        int(job_number), int(selected_operation), int(job_number), number, machine_ids
    )
    return str(number), "Operation saved"


async def delete_operation(state, job_number, operation_number):
    await state.delete_operation(int(job_number), int(operation_number))


@ft.component
def OperationFields(
    selected_operation: str,
    operation_options: list,
    on_operation_select,
    operation_number: str,
    on_number_change,
    machine_checks: list,
    message: str,
    busy: bool,
    creating: bool,
    on_save,
    on_delete,
    delete_dialog,
):
    return ft.Column(
        spacing=theme.Space.S,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Dropdown(
                label="Select an operation",
                value=selected_operation,
                expand=True,
                options=operation_options,
                on_select=on_operation_select,
            ),
            ft.TextField(
                label="Operation number",
                value=operation_number,
                keyboard_type=ft.KeyboardType.NUMBER,
                on_change=on_number_change,
            ),
            ft.Text("Machines for this operation", theme_style=theme.Text.LABEL),
            *(machine_checks or [ft.Text("Add machines first", color=ft.Colors.ON_SURFACE_VARIANT)]),
            ft.Row(
                wrap=True,
                controls=[
                    ft.FilledButton(
                        "Add operation" if creating else "Save changes",
                        icon=ft.Icons.ADD if creating else ft.Icons.SAVE,
                        on_click=on_save,
                        disabled=busy,
                    ),
                    ft.OutlinedButton(
                        "Delete",
                        icon=ft.Icons.DELETE_OUTLINE,
                        on_click=on_delete,
                        disabled=busy or creating,
                    ),
                ],
            ),
            ft.Text(
                message,
                color=ft.Colors.ERROR
                if message.startswith(("Choose", "Enter", "Couldn't", "That"))
                else ft.Colors.PRIMARY,
            )
            if message
            else ft.Container(height=0),
            delete_dialog,
        ],
    )


@ft.component
def OperationDeleteDialog(open: bool, job_number: str, operation_number: str, on_delete, on_close):
    ft.use_dialog(
        ft.AlertDialog(
            title=ft.Text("Delete this operation?"),
            content=ft.Text(
                f"Delete operation {operation_number} from job {job_number}? Existing production entries remain."
            ),
            actions=[
                ft.TextButton("Cancel", on_click=on_close),
                ft.FilledButton("Delete operation", icon=ft.Icons.DELETE_OUTLINE, on_click=on_delete),
            ],
            on_dismiss=on_close,
        )
        if open
        else None
    )
    return ft.Container(height=0)


@ft.component
def JobOperations(job_number: str):
    state = ft.use_context(StateContext)
    selected_operation, set_selected_operation = ft.use_state("__new__")
    operation_number, set_operation_number = ft.use_state("")
    machine_ids, set_machine_ids = ft.use_state(tuple())
    message, set_message = ft.use_state("")
    busy, set_busy = ft.use_state(False)
    confirming_delete, set_confirming_delete = ft.use_state(False)
    creating = selected_operation == "__new__"
    operations = [item for item in state.operations if str(item.job_number) == job_number]

    def reset_for_job():
        set_selected_operation("__new__")
        set_operation_number("")
        set_machine_ids(tuple())
        set_message("")

    ft.use_effect(reset_for_job, [job_number])

    def choose_operation(value):
        value = value or "__new__"
        operation = next(
            (item for item in operations if str(item.operation_number) == value), None
        )
        set_selected_operation(value)
        set_operation_number(str(operation.operation_number) if operation else "")
        set_machine_ids(operation.machine_ids if operation else tuple())
        set_message("")

    def toggle_machine(machine_id: int, checked: bool):
        set_machine_ids(
            lambda current: tuple(sorted(set(current) | {machine_id}))
            if checked
            else tuple(machine for machine in current if machine != machine_id)
        )

    async def save():
        set_busy(True)
        set_message("")
        try:
            key, result = await save_operation(
                state, job_number, selected_operation, operation_number, machine_ids
            )
            set_selected_operation(key)
            set_message(result)
        except ValueError as exc:
            set_message(str(exc))
        except Exception:
            log.exception("couldn't save operation")
            set_message("Couldn't save this operation")
        finally:
            set_busy(False)

    async def remove():
        set_confirming_delete(False)
        set_busy(True)
        try:
            await delete_operation(state, job_number, selected_operation)
            set_selected_operation("__new__")
            set_operation_number("")
            set_machine_ids(tuple())
            set_message("Operation deleted")
        except Exception:
            log.exception("couldn't delete operation")
            set_message("Couldn't delete this operation")
        finally:
            set_busy(False)

    options = [
        ft.DropdownOption(key="__new__", text="＋ Add operation"),
        *[
            ft.DropdownOption(
                key=str(item.operation_number),
                text=f"Operation {item.operation_number} · machines {', '.join(map(str, item.machine_ids))}",
            )
            for item in operations
        ],
    ]
    machine_checks = [
        ft.Checkbox(
            label=f"{item.machine_id}" + (f" · {item.name}" if item.name else ""),
            value=item.machine_id in machine_ids,
            on_change=lambda e, mid=item.machine_id: toggle_machine(mid, e.control.value),
        )
        for item in state.machines
    ]
    return OperationFields(
        selected_operation,
        options,
        lambda e: choose_operation(e.control.value),
        operation_number,
        lambda e: set_operation_number(e.control.value),
        machine_checks,
        message,
        busy,
        creating,
        save,
        lambda: set_confirming_delete(True),
        OperationDeleteDialog(
            confirming_delete,
            job_number,
            selected_operation,
            remove,
            lambda: set_confirming_delete(False),
        ),
    )


@ft.component
def OperationAdder():
    state = ft.use_context(StateContext)
    job_number, set_job_number = ft.use_state("")

    def choose_job(value):
        set_job_number(value or "")

    controls = [
        ft.Text(f"Operations · {len(state.operations)}", theme_style=theme.Text.TITLE),
        ft.Text(
            "Choose a job first to add, edit, or delete its operations.",
            color=ft.Colors.ON_SURFACE_VARIANT,
        ),
        ft.Dropdown(
            label="Select a job",
            value=job_number or None,
            expand=True,
            options=[
                ft.DropdownOption(
                    key=str(item.job_number),
                    text=f"{item.job_number} · {item.customer_name}",
                )
                for item in state.jobs
            ],
            disabled=not state.jobs,
            helper_text="Add a job first in the Jobs tab" if not state.jobs else None,
            on_select=lambda e: choose_job(e.control.value),
        ),
    ]
    if job_number:
        controls.append(JobOperations(job_number))
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.Surface.CARD,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.L,
        content=ft.Column(
            spacing=theme.Space.S,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=controls,
        ),
    )
