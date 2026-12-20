"""Add, edit, and remove customer, machine, and part catalog records."""

import logging

import theme
from models import Part
from state import StateContext

import flet as ft

log = logging.getLogger(f"app.{__name__}")


@ft.component
def CatalogFields(kind: str, items: list, selected: str, creating: bool, choose, first: str, second: str, third: str, fourth: str, set_first, set_second, set_third, set_fourth):
    if kind == "machine":
        options = [ft.DropdownOption(key=str(x.machine_id), text=f"{x.machine_id}" + (f" · {x.name}" if x.name else "")) for x in items]
        fields = [
            ft.TextField(label="Machine ID", value=first, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_first(e.control.value)),
            ft.TextField(label="Name / label (optional)", value=second, on_change=lambda e: set_second(e.control.value)),
        ]
    elif kind == "customer":
        options = [ft.DropdownOption(key=x.name, text=x.name) for x in items]
        fields = [ft.TextField(label="Customer name", value=first, on_change=lambda e: set_first(e.control.value))]
    else:
        options = [ft.DropdownOption(key=x.name, text=x.name) for x in items]
        fields = [
            ft.TextField(label="Part name", value=first, on_change=lambda e: set_first(e.control.value)),
            ft.TextField(label="Customer part number (optional)", value=second, on_change=lambda e: set_second(e.control.value)),
            ft.TextField(label="Revision (optional)", value=third, on_change=lambda e: set_third(e.control.value)),
            ft.TextField(label="Modern part number (optional)", value=fourth, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_fourth(e.control.value)),
        ]
    return ft.Column(spacing=theme.Space.S, controls=[
        ft.Dropdown(label="Select a saved item to edit", value=selected if not creating else "__new__", expand=True,
                    options=[ft.DropdownOption(key="__new__", text="＋ Add new"), *options], on_select=lambda e: choose(e.control.value)),
        *fields,
    ])


@ft.component
def CatalogAdder(kind: str, items: list):
    state = ft.use_context(StateContext)
    creating, set_creating = ft.use_state(True)
    selected, set_selected = ft.use_state("")
    first, set_first = ft.use_state("")
    second, set_second = ft.use_state("")
    third, set_third = ft.use_state("")
    fourth, set_fourth = ft.use_state("")
    message, set_message = ft.use_state("")
    busy, set_busy = ft.use_state(False)
    confirming_delete, set_confirming_delete = ft.use_state(False)

    def choose(value):
        set_selected(value or "")
        set_creating(value == "__new__" or not value)
        if kind == "machine":
            item = next((x for x in items if str(x.machine_id) == value), None)
            values = (str(item.machine_id), item.name, "", "") if item else ("", "", "", "")
        elif kind == "customer":
            item = next((x for x in items if x.name == value), None)
            values = (item.name, "", "", "") if item else ("", "", "", "")
        else:
            item = next((x for x in items if x.name == value), None)
            values = (item.name, item.customer_part_number or "", item.revision, str(item.modern_part_number or "")) if item else ("", "", "", "")
        set_first(values[0]); set_second(values[1]); set_third(values[2]); set_fourth(values[3])
        set_message("")

    async def save():
        set_busy(True)
        set_message("")
        try:
            if kind == "customer":
                await state.add_customer(first) if creating else await state.update_customer(selected, first)
            elif kind == "machine":
                if not first.strip().isdigit():
                    raise ValueError("Enter a whole-number machine ID")
                await state.add_machine(int(first), second) if creating else await state.update_machine(int(selected), int(first), second)
            else:
                if not first.strip():
                    raise ValueError("Enter a part name")
                if fourth.strip() and not fourth.strip().isdigit():
                    raise ValueError("Modern part number must be a whole number")
                part = Part(first.strip(), second.strip() or None, third.strip(), int(fourth) if fourth.strip() else None)
                if creating:
                    await state.add_part(part)
                else:
                    await state.update_part(selected, part)
            choose("__new__")
            set_message(f"{kind.title()} {'added' if creating else 'saved'}")
        except ValueError as exc:
            set_message(str(exc))
        except Exception:
            log.exception("couldn't save %s", kind)
            set_message(f"Couldn't save this {kind}")
        finally:
            set_busy(False)

    async def delete():
        set_confirming_delete(False)
        set_busy(True)
        try:
            if kind == "customer":
                await state.delete_customer(selected)
            elif kind == "machine":
                await state.delete_machine(int(selected))
            else:
                await state.delete_part(selected)
            choose("__new__")
            set_message(f"{kind.title()} deleted")
        except Exception:
            log.exception("couldn't delete %s", kind)
            set_message(f"Couldn't delete this {kind}")
        finally:
            set_busy(False)

    title = {"machine": "Machines", "customer": "Customers", "part": "Parts"}[kind]

    deletion_note = {
        "customer": "This also removes the customer's jobs and their operations. Existing production entries remain.",
        "machine": "This removes the machine from assigned operations. Operations with no remaining machines are removed.",
        "part": "Existing production entries will not be changed.",
    }[kind]
    ft.use_dialog(
        ft.AlertDialog(
            title=ft.Text(f"Delete this {kind}?"),
            content=ft.Text(deletion_note),
            actions=[
                ft.TextButton("Cancel", on_click=lambda: set_confirming_delete(False)),
                ft.FilledButton("Delete", icon=ft.Icons.DELETE_OUTLINE, on_click=delete),
            ],
            on_dismiss=lambda: set_confirming_delete(False),
        ) if confirming_delete else None
    )

    return ft.Container(
        padding=theme.Space.M, bgcolor=theme.Surface.CARD, border=ft.Border.all(1, ft.Colors.OUTLINE), border_radius=theme.Radius.L,
        content=ft.Column(spacing=theme.Space.S, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Text(f"{title} · {len(items)}", theme_style=theme.Text.TITLE),
            CatalogFields(kind, items, selected, creating, choose, first, second, third, fourth, set_first, set_second, set_third, set_fourth),
            ft.Row(wrap=True, controls=[
                ft.FilledButton("Add new" if creating else "Save changes", icon=ft.Icons.ADD if creating else ft.Icons.SAVE, on_click=save, disabled=busy),
                ft.OutlinedButton("Delete", icon=ft.Icons.DELETE_OUTLINE, on_click=lambda: set_confirming_delete(True), disabled=busy or creating or not selected),
            ]),
            ft.Text(message, color=ft.Colors.ERROR if message.startswith(("Enter", "Couldn't", "That", "Modern")) else ft.Colors.PRIMARY) if message else ft.Container(height=0),
            ft.Text(f"{len(items)} saved", color=ft.Colors.ON_SURFACE_VARIANT),
        ]),
    )
