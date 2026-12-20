"""Part quantity and submission form for the Add Parts screen."""

from dataclasses import replace
import logging

import flet as ft
import theme
from entries import validate_draft
from models import EntryDraft
from state import StateContext
from views.add_parts_count import AddPartButton, PartCountForm
from views.entry_form import _draft_from_setup

log = logging.getLogger(f"app.{__name__}")


@ft.component
def AddPartEntryForm(on_feedback):
    state = ft.use_context(StateContext)
    haptics = ft.use_ref(ft.HapticFeedback)
    quantity, set_quantity = ft.use_state("1")
    quality, set_quality = ft.use_state("Good")
    extra_info, set_extra_info = ft.use_state("")
    draft, set_draft = ft.use_state(lambda: EntryDraft(operator_id=str(state.active_operator_id or "")))
    added_count, set_added_count = ft.use_state(0)
    selected = next(
        (item for item in state.work_setups if item.setup_id == state.active_work_id), None
    )

    def load_selected_setup():
        if selected:
            loaded = _draft_from_setup(selected, state)
            set_draft(loaded)
            set_quantity(loaded.quantity)
            set_quality(loaded.quality)
            set_extra_info(loaded.extra_info)

    ft.use_effect(load_selected_setup, [selected.setup_id if selected else ""])

    async def change_quantity(e):
        value = e.control.value or ""
        set_quantity(value)
        set_draft(lambda current: replace(current, quantity=value))
        if selected and selected.part_name and value.isdigit() and int(value) > 0:
            await state.set_part_default_quantity(selected.part_name, int(value))

    async def add_part():
        try:
            await haptics.current.heavy_impact()
        except Exception:
            log.debug("haptic feedback is unavailable on this platform", exc_info=True)
        if selected is None:
            on_feedback("Load saved work or add new work first")
            return
        active_draft = replace(
            draft,
            operator_id=str(state.active_operator_id) if state.active_operator_id is not None else "",
            quantity=quantity,
            quality=quality,
            extra_info=extra_info,
        )
        errors = validate_draft(active_draft)
        if errors:
            on_feedback(next(iter(errors.values())))
            return
        try:
            on_feedback("Saving part…", status="saving")
            await state.add_entry(active_draft)
            set_added_count(lambda count: count + 1)
            on_feedback(
                f"Part added · {quantity} · {quality} · Job {selected.job_number}, Op {selected.operation_number}",
                status="success",
            )
            set_extra_info("")
            set_draft(lambda current: replace(current, extra_info=""))
        except Exception as exc:
            log.exception("couldn't add part entry")
            on_feedback(str(exc) or "Couldn't save this part entry")

    return ft.Column(
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Container(
                padding=theme.Space.M,
                bgcolor=theme.Surface.CARD,
                border=ft.Border.all(1, ft.Colors.OUTLINE),
                border_radius=theme.Radius.L,
                content=PartCountForm(
                    quantity,
                    quality,
                    extra_info,
                    change_quantity,
                    lambda e: set_quality(e.control.value or "Good"),
                    lambda e: set_extra_info(e.control.value),
                ),
            ),
            AddPartButton(
                added_count,
                add_part,
                selected is None or state.active_operator_id is None,
            ),
        ],
    )
