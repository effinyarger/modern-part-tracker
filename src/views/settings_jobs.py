"""Separate setup forms for jobs and their operations."""

import logging

import theme
from state import StateContext

import flet as ft

log = logging.getLogger(f"app.{__name__}")


@ft.component
def JobAdder():
    state = ft.use_context(StateContext)
    number, set_number = ft.use_state("")
    customer, set_customer = ft.use_state("")
    message, set_message = ft.use_state("")

    async def add_job():
        set_message("")
        if not number.strip().isdigit():
            set_message("Enter a whole-number job number")
            return
        if not customer:
            set_message("Choose the job's customer")
            return
        try:
            await state.add_job(int(number), customer)
            set_number("")
            set_message("Job added")
        except ValueError as exc:
            set_message(str(exc))
        except Exception:
            log.exception("couldn't add job")
            set_message("Couldn't save this job")

    saved = [f"{job.job_number} · {job.customer_name}" for job in state.jobs]
    return ft.Container(
        padding=theme.Space.M,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("Jobs", theme_style=theme.Text.TITLE),
                ft.Text("Each job belongs to one customer.", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Dropdown(label="Customer", value=customer or None, expand=True, options=[ft.DropdownOption(key=x.name, text=x.name) for x in state.customers], disabled=not state.customers, helper_text="Add a customer first" if not state.customers else None, on_select=lambda e: set_customer(e.control.value or "")),
                ft.TextField(label="Job number", value=number, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_number(e.control.value)),
                ft.FilledButton("Add job", icon=ft.Icons.ADD, on_click=add_job),
                ft.Text(message, color=ft.Colors.ERROR if message and message != "Job added" else ft.Colors.PRIMARY),
                ft.Text("Saved: " + (", ".join(saved) if saved else "none yet"), color=ft.Colors.ON_SURFACE_VARIANT, max_lines=3),
            ],
        ),
    )


@ft.component
def OperationAdder():
    state = ft.use_context(StateContext)
    job_number, set_job_number = ft.use_state("")
    operation_number, set_operation_number = ft.use_state("")
    machine_ids, set_machine_ids = ft.use_state(tuple())
    message, set_message = ft.use_state("")

    def toggle_machine(machine_id: int, selected: bool):
        set_machine_ids(lambda current: tuple(sorted(set(current) | {machine_id})) if selected else tuple(x for x in current if x != machine_id))

    async def add_operation():
        set_message("")
        if not job_number:
            set_message("Choose a job")
            return
        if not operation_number.strip().isdigit():
            set_message("Enter a whole-number operation number")
            return
        try:
            await state.add_operation(int(job_number), int(operation_number), machine_ids)
            set_operation_number("")
            set_machine_ids(tuple())
            set_message("Operation added")
        except ValueError as exc:
            set_message(str(exc))
        except Exception:
            log.exception("couldn't add operation")
            set_message("Couldn't save this operation")

    saved = [
        f"Job {op.job_number} · Op {op.operation_number} · Machines {', '.join(str(x) for x in op.machine_ids)}"
        for op in state.operations
    ]
    machine_checks = [
        ft.Checkbox(
            label=f"{machine.machine_id}" + (f" · {machine.name}" if machine.name else ""),
            value=machine.machine_id in machine_ids,
            on_change=lambda e, mid=machine.machine_id: toggle_machine(mid, e.control.value),
        )
        for machine in state.machines
    ]
    return ft.Container(
        padding=theme.Space.M,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("Operations", theme_style=theme.Text.TITLE),
                ft.Text("Add operations separately from jobs. An operation can be assigned to several machines.", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Dropdown(label="Job number", value=job_number or None, expand=True, options=[ft.DropdownOption(key=str(x.job_number), text=f"{x.job_number} · {x.customer_name}") for x in state.jobs], disabled=not state.jobs, helper_text="Add a job first" if not state.jobs else None, on_select=lambda e: set_job_number(e.control.value or "")),
                ft.TextField(label="Operation number", value=operation_number, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_operation_number(e.control.value)),
                ft.Text("Machines for this operation", theme_style=theme.Text.LABEL),
                *(machine_checks or [ft.Text("Add machines first", color=ft.Colors.ON_SURFACE_VARIANT)]),
                ft.FilledButton("Add operation", icon=ft.Icons.ADD, on_click=add_operation),
                ft.Text(message, color=ft.Colors.ERROR if message and message != "Operation added" else ft.Colors.PRIMARY),
                ft.Text("Saved: " + ("; ".join(saved) if saved else "none yet"), color=ft.Colors.ON_SURFACE_VARIANT, max_lines=4),
            ],
        ),
    )
