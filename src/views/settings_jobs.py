"""Job data form, available from the Data screen."""

import logging

import flet as ft
import theme
from state import StateContext

log = logging.getLogger(f"app.{__name__}")


@ft.component
def JobFields(creating, jobs, customers, selected, number, customer, busy, message,
              on_choose, on_customer, on_number, on_save, on_delete):
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.Surface.CARD,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.L,
        content=ft.Column(
            spacing=theme.Space.S,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text(f"Jobs · {len(jobs)}", theme_style=theme.Text.TITLE),
                ft.Text(
                    "Jobs are linked to customers. Deleting a job also removes its operations.",
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                ft.Dropdown(
                    label="Select a saved job to edit",
                    value=selected if not creating else "__new__",
                    expand=True,
                    options=[
                        ft.DropdownOption(key="__new__", text="＋ Add new"),
                        *[
                            ft.DropdownOption(
                                key=str(item.job_number),
                                text=f"{item.job_number} · {item.customer_name}",
                            )
                            for item in jobs
                        ],
                    ],
                    on_select=on_choose,
                ),
                ft.Dropdown(
                    label="Customer",
                    value=customer or None,
                    expand=True,
                    options=[ft.DropdownOption(key=item.name, text=item.name) for item in customers],
                    disabled=not customers,
                    helper_text="Add a customer first" if not customers else None,
                    on_select=on_customer,
                ),
                ft.TextField(
                    label="Job number",
                    value=number,
                    keyboard_type=ft.KeyboardType.NUMBER,
                    on_change=on_number,
                ),
                ft.Row(
                    wrap=True,
                    controls=[
                        ft.FilledButton(
                            "Add new" if creating else "Save changes",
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
                    if message.startswith(("Enter", "Couldn't", "Choose", "That"))
                    else ft.Colors.PRIMARY,
                )
                if message
                else ft.Container(height=0),
            ],
        ),
    )


@ft.component
def JobAdder():
    state = ft.use_context(StateContext)
    selected, set_selected = ft.use_state("")
    creating, set_creating = ft.use_state(True)
    number, set_number = ft.use_state("")
    customer, set_customer = ft.use_state("")
    message, set_message = ft.use_state("")
    busy, set_busy = ft.use_state(False)
    confirming_delete, set_confirming_delete = ft.use_state(False)

    def choose(value):
        set_selected(value or "")
        set_creating(value == "__new__" or not value)
        job = next((item for item in state.jobs if str(item.job_number) == value), None)
        set_number(str(job.job_number) if job else "")
        set_customer(job.customer_name if job else "")
        set_message("")

    async def save():
        set_message("")
        if not number.strip().isdigit():
            set_message("Enter a whole-number job number")
            return
        set_busy(True)
        try:
            if creating:
                await state.add_job(int(number), customer)
            else:
                await state.update_job(int(selected), int(number), customer)
            set_message("Job added" if creating else "Job saved")
            choose("__new__")
        except ValueError as exc:
            set_message(str(exc))
        except Exception:
            log.exception("couldn't save job")
            set_message("Couldn't save this job")
        finally:
            set_busy(False)

    async def delete():
        set_confirming_delete(False)
        set_busy(True)
        try:
            await state.delete_job(int(selected))
            choose("__new__")
            set_message("Job deleted")
        except Exception:
            log.exception("couldn't delete job")
            set_message("Couldn't delete this job")
        finally:
            set_busy(False)

    ft.use_dialog(
        ft.AlertDialog(
            title=ft.Text("Delete this job?"),
            content=ft.Text(
                "This also deletes its operation assignments. Existing production entries remain."
            ),
            actions=[
                ft.TextButton("Cancel", on_click=lambda: set_confirming_delete(False)),
                ft.FilledButton("Delete job", icon=ft.Icons.DELETE_OUTLINE, on_click=delete),
            ],
            on_dismiss=lambda: set_confirming_delete(False),
        )
        if confirming_delete
        else None
    )
    return JobFields(
        creating,
        state.jobs,
        state.customers,
        selected,
        number,
        customer,
        busy,
        message,
        lambda e: choose(e.control.value),
        lambda e: set_customer(e.control.value or ""),
        lambda e: set_number(e.control.value),
        save,
        lambda: set_confirming_delete(True),
    )
