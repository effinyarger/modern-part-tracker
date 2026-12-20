"""Create and maintain reusable work setups from the Data screen."""

from dataclasses import replace
import logging

import flet as ft
import theme
from entries import validate_draft
from models import EntryDraft
from state import StateContext
from views.entry_form import JobOperationFields, PartDetailsFields, _draft_from_setup

log = logging.getLogger(f"app.{__name__}")


@ft.component
def WorkSetupEditor(state, selected, setup, draft, errors, message, message_error, busy,
                    on_choose, on_edit, on_save, on_delete):
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.Surface.CARD,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.L,
        content=ft.Column(
            spacing=theme.Space.M,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text(f"Saved work setups · {len(state.work_setups)}", theme_style=theme.Text.TITLE),
                ft.Text(
                    "Choose a saved setup to edit, or start a new one. Saved setups can be loaded from Add Parts.",
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                ft.Dropdown(
                    label="Select a saved work setup",
                    value=selected or "__new__",
                    expand=True,
                    options=[
                        ft.DropdownOption(key="__new__", text="＋ Add new work setup"),
                        *[
                            ft.DropdownOption(
                                key=item.setup_id,
                                text=f"{item.customer_name} · Job {item.job_number} · Op {item.operation_number} · {item.part_name or 'Part not specified'}",
                            )
                            for item in state.work_setups
                        ],
                    ],
                    on_select=on_choose,
                ),
                JobOperationFields(draft, state, on_edit, errors),
                PartDetailsFields(draft, state, on_edit, errors),
                ft.Row(
                    wrap=True,
                    controls=[
                        ft.FilledButton(
                            "Save changes" if selected else "Create work",
                            icon=ft.Icons.SAVE if selected else ft.Icons.ADD,
                            on_click=on_save,
                            disabled=busy,
                        ),
                        ft.OutlinedButton(
                            "Delete saved work",
                            icon=ft.Icons.DELETE_OUTLINE,
                            on_click=on_delete,
                            disabled=busy or not selected or setup is None,
                        ),
                    ],
                ),
                ft.Text(
                    message,
                    color=ft.Colors.ERROR if message_error else ft.Colors.PRIMARY,
                )
                if message
                else ft.Container(height=0),
            ],
        ),
    )


@ft.component
def WorkSetupManager():
    state = ft.use_context(StateContext)
    page = ft.context.page
    selected, set_selected = ft.use_state("")
    draft, set_draft = ft.use_state(lambda: EntryDraft())
    message, set_message = ft.use_state("")
    message_error, set_message_error = ft.use_state(False)
    busy, set_busy = ft.use_state(False)
    submitted, set_submitted = ft.use_state(False)
    confirming_delete, set_confirming_delete = ft.use_state(False)
    setup = next((item for item in state.work_setups if item.setup_id == selected), None)
    active_draft = EntryDraft(
        **{**draft.__dict__, "operator_id": str(state.active_operator_id or 0)}
    )
    errors = validate_draft(active_draft) if submitted else {}

    def edit(**changes):
        set_draft(lambda current: replace(current, **changes))

    def choose(value):
        value = value or ""
        set_selected(value if value != "__new__" else "")
        chosen = next((item for item in state.work_setups if item.setup_id == value), None)
        set_draft(_draft_from_setup(chosen, state) if chosen else EntryDraft())
        set_message("")
        set_message_error(False)
        set_submitted(False)

    async def save():
        set_submitted(True)
        set_message("")
        set_message_error(False)
        validation_errors = validate_draft(active_draft)
        if validation_errors:
            set_message(next(iter(validation_errors.values())))
            set_message_error(True)
            return
        set_busy(True)
        return_to_add_parts = False
        try:
            saved = await state.add_work_setup(draft, setup_id=selected or None)
            if state.return_to_add_parts_after_work:
                state.return_to_add_parts_after_work = False
                return_to_add_parts = True
            else:
                set_selected(saved.setup_id)
                set_message("Work setup created" if not selected else "Work setup updated")
                set_message_error(False)
                set_submitted(False)
        except Exception as exc:
            log.exception("couldn't save work setup")
            set_message(str(exc) or "Couldn't save this work setup")
            set_message_error(True)
        finally:
            set_busy(False)
        if return_to_add_parts:
            page.navigate("/")

    async def delete():
        set_confirming_delete(False)
        set_busy(True)
        try:
            await state.delete_saved_work_setup(selected)
            choose("__new__")
            set_message("Saved work deleted")
            set_message_error(False)
        except Exception:
            log.exception("couldn't delete work setup")
            set_message("Couldn't delete this work setup")
            set_message_error(True)
        finally:
            set_busy(False)

    ft.use_dialog(
        ft.AlertDialog(
            title=ft.Text("Delete this work setup?"),
            content=ft.Text("This permanently deletes the saved work setup. Production entries already logged remain."),
            actions=[
                ft.TextButton("Cancel", on_click=lambda: set_confirming_delete(False)),
                ft.FilledButton("Delete", icon=ft.Icons.DELETE_OUTLINE, on_click=delete),
            ],
            on_dismiss=lambda: set_confirming_delete(False),
        ) if confirming_delete else None
    )

    return WorkSetupEditor(
        state,
        selected,
        setup,
        draft,
        errors,
        message,
        message_error,
        busy,
        lambda e: choose(e.control.value),
        edit,
        save,
        lambda: set_confirming_delete(True),
    )
