"""Fast part logging from reusable work setups."""

import asyncio
from datetime import datetime
import logging

import flet as ft
import theme
from components.screen import CompactContext, Screen
from components.states import ErrorState, LoadingState
from entries import shift_key
from state import StateContext
from views.add_parts_count import AddPartFeedback
from views.add_parts_form import AddPartEntryForm
from views.work_setup_grid import shift_work_grid

log = logging.getLogger(f"app.{__name__}")


def work_setup_dialog(confirm_remove, load_open, saved_work_options, on_remove, on_close_remove, on_close_load):
    if confirm_remove:
        return ft.AlertDialog(
            title=ft.Text("Remove work from this shift?"),
            content=ft.Text(
                "This setup will remain in Saved work and can be loaded again later. Production entries already logged will remain."
            ),
            actions=[
                ft.TextButton("Cancel", on_click=on_close_remove),
                ft.FilledButton(
                    "Remove from shift",
                    icon=ft.Icons.DELETE_OUTLINE,
                    on_click=on_remove,
                ),
            ],
            on_dismiss=on_close_remove,
        )
    if load_open:
        return ft.AlertDialog(
            title=ft.Text("Load saved work"),
            content=ft.Column(
                tight=True,
                controls=saved_work_options or [ft.Text("No saved work yet. Add a setup from here.")],
            ),
            scrollable=True,
            on_dismiss=on_close_load,
        )
    return None


@ft.component
def WorkSetupActions():
    state = ft.use_context(StateContext)
    page = ft.context.page
    compact = ft.use_context(CompactContext)
    load_open, set_load_open = ft.use_state(False)
    confirm_remove, set_confirm_remove = ft.use_state(False)
    remove_message, set_remove_message = ft.use_state("")
    remove_message_error, set_remove_message_error = ft.use_state(False)

    def add_new_work():
        state.return_to_add_parts_after_work = True
        state.data_tab_index = 0
        page.navigate("/data")

    def load_handler(setup_id: str):
        async def load():
            await state.select_work_setup(setup_id)
            set_load_open(False)
            set_remove_message("")
        return load

    async def remove_selected_work():
        setup_id = state.active_work_id
        setup_to_remove = next((item for item in state.work_setups if item.setup_id == setup_id), None)
        set_confirm_remove(False)
        if setup_to_remove is None:
            return
        try:
            await state.remove_work_from_shift(setup_id)
            set_remove_message(f"Removed {setup_to_remove.part_name or 'work setup'} from this shift")
            set_remove_message_error(False)
        except Exception:
            log.exception("couldn't remove work setup")
            set_remove_message("Couldn't remove this work setup")
            set_remove_message_error(True)

    saved_work_options = [
        ft.ListTile(
            title=ft.Text(
                f"{item.customer_name} · Job {item.job_number} · {item.part_name or 'Part not specified'}"
            ),
            subtitle=ft.Text(f"Op {item.operation_number} · Machine {item.machine}"),
            on_click=load_handler(item.setup_id),
        )
        for item in state.work_setups
    ]
    current_shift = shift_key(datetime.now())
    shift_work = [item for item in state.work_setups if item.shift_key == current_shift]
    window_width = float(page.width or 400) - (0 if compact else 80)
    grid = shift_work_grid(shift_work, state.active_work_id, load_handler, window_width)
    selected_setup = next(
        (item for item in state.work_setups if item.setup_id == state.active_work_id), None
    )
    ft.use_dialog(
        work_setup_dialog(
            confirm_remove,
            load_open,
            saved_work_options,
            remove_selected_work,
            lambda: set_confirm_remove(False),
            lambda: set_load_open(False),
        )
    )
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.Surface.CARD,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.L,
        content=ft.Column(
            spacing=theme.Space.S,
            controls=[
            ft.Row(
                spacing=theme.Space.XS,
                controls=[
                    ft.FilledButton(
                        "Add", icon=ft.Icons.ADD, tooltip="Add new work", expand=True,
                        style=ft.ButtonStyle(
                            padding=ft.Padding.symmetric(horizontal=theme.Space.XS, vertical=theme.Space.S),
                            icon_size=16,
                            text_style=ft.TextStyle(size=12),
                        ),
                        on_click=add_new_work,
                    ),
                    ft.OutlinedButton(
                        "Load", icon=ft.Icons.FOLDER_OPEN, tooltip="Load saved work", expand=True,
                        style=ft.ButtonStyle(
                            padding=ft.Padding.symmetric(horizontal=theme.Space.XS, vertical=theme.Space.S),
                            icon_size=16,
                            text_style=ft.TextStyle(size=12),
                        ),
                        on_click=lambda: set_load_open(True), disabled=not state.work_setups,
                    ),
                    ft.OutlinedButton(
                        "Remove", icon=ft.Icons.DELETE_OUTLINE,
                        tooltip="Remove work from this shift", expand=True,
                        style=ft.ButtonStyle(
                            padding=ft.Padding.symmetric(horizontal=theme.Space.XS, vertical=theme.Space.S),
                            icon_size=16,
                            text_style=ft.TextStyle(size=12),
                        ),
                        on_click=lambda: set_confirm_remove(True), disabled=selected_setup is None,
                    ),
                ],
            ),
            ft.Text("This shift's work · tap to switch", theme_style=theme.Text.TITLE),
            grid
            if shift_work
            else ft.Text("No work setups for this shift yet.", color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Text(
                remove_message,
                color=ft.Colors.ERROR if remove_message_error else ft.Colors.PRIMARY,
            )
            if remove_message
            else ft.Container(height=0),
            ],
        ),
    )


@ft.component
def AddPartsScreen():
    state = ft.use_context(StateContext)
    message, set_message = ft.use_state("")
    feedback_status, set_feedback_status = ft.use_state("error")
    feedback_opacity, set_feedback_opacity = ft.use_state(1.0)
    feedback_generation = ft.use_ref(0)

    async def fade_feedback(generation: int):
        await asyncio.sleep(2.5)
        if feedback_generation.current == generation:
            set_feedback_opacity(0.0)
            await asyncio.sleep(0.4)
            if feedback_generation.current == generation:
                set_message("")

    def show_feedback(text: str, status: str = "error"):
        feedback_generation.current += 1
        generation = feedback_generation.current
        set_message(text)
        set_feedback_status(status)
        set_feedback_opacity(1.0)
        asyncio.create_task(fade_feedback(generation))

    if state.status == "loading":
        body = LoadingState()
    elif state.status == "error":
        body = ErrorState("Saved production data couldn't be loaded.", on_retry=state.load)
    else:
        body = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=theme.Space.M,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Container(
                    padding=theme.Space.M,
                    bgcolor=theme.Surface.INFO,
                    border_radius=theme.Radius.M,
                    content=ft.Row(
                        spacing=theme.Space.S,
                        vertical_alignment=ft.CrossAxisAlignment.CENTER,
                        controls=[
                            ft.Icon(ft.Icons.INFO_OUTLINE, color=ft.Colors.PRIMARY),
                            ft.Text(
                                "Load saved work or add new work before logging parts.",
                                color=ft.Colors.ON_SURFACE_VARIANT,
                                expand=True,
                            ),
                        ],
                    ),
                ),
                WorkSetupActions(),
                AddPartEntryForm(show_feedback),
            ],
        )
    body = ft.Stack(
        expand=True,
        fit=ft.StackFit.EXPAND,
        controls=[
            body,
            ft.Container(
                left=0,
                right=0,
                bottom=theme.Space.L,
                content=AddPartFeedback(message, feedback_status, feedback_opacity),
            ),
        ],
    )
    return Screen("Add Parts", body, tab="/")
