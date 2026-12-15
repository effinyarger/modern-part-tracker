"""Manage reusable shop catalogs and the optional Sheets connection."""

import logging

import theme
from components.screen import Screen
from models import Part
from state import StateContext
from views.settings_jobs import JobAdder, OperationAdder

import flet as ft

log = logging.getLogger(f"app.{__name__}")


@ft.component
def CatalogAdder(kind: str, items: list):
    state = ft.use_context(StateContext)
    first, set_first = ft.use_state("")
    second, set_second = ft.use_state("")
    third, set_third = ft.use_state("")
    fourth, set_fourth = ft.use_state("")
    message, set_message = ft.use_state("")

    titles = {"machine": "Machines", "operator": "Operators", "customer": "Customers", "part": "Parts"}
    title = titles[kind]

    async def add():
        set_message("")
        try:
            if kind in ("machine", "operator"):
                if not first.strip().isdigit():
                    set_message("Enter a whole-number ID")
                    return
                if kind == "machine":
                    await state.add_machine(int(first), second)
                else:
                    await state.add_operator(int(first), second)
            elif kind == "customer":
                if not first.strip():
                    set_message("Enter a customer name")
                    return
                await state.add_customer(first)
            else:
                if not first.strip():
                    set_message("Enter a part name")
                    return
                for label, value in (("Modern part number", fourth),):
                    if value.strip() and not value.strip().isdigit():
                        set_message(f"{label} must be a whole number")
                        return
                await state.add_part(Part(
                    name=first.strip(),
                    customer_part_number=second.strip() or None,
                    revision=third.strip(),
                    modern_part_number=int(fourth) if fourth.strip() else None,
                ))
            set_first("")
            set_second("")
            set_third("")
            set_fourth("")
            set_message(f"{title[:-1]} added")
        except ValueError as exc:
            set_message(str(exc))
        except Exception:
            log.exception("couldn't add %s", kind)
            set_message(f"Couldn't save this {kind}")

    if kind in ("machine", "operator"):
        fields = [
            ft.TextField(label=f"{kind.title()} ID", value=first, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_first(e.control.value)),
            ft.TextField(label="Name / label (optional)", value=second, on_change=lambda e: set_second(e.control.value)),
        ]
    elif kind == "customer":
        fields = [ft.TextField(label="Customer name", value=first, on_change=lambda e: set_first(e.control.value))]
    else:
        fields = [
            ft.TextField(label="Part name", value=first, on_change=lambda e: set_first(e.control.value)),
            ft.TextField(label="Customer part number (optional)", value=second, on_change=lambda e: set_second(e.control.value)),
            ft.TextField(label="Revision (optional)", value=third, on_change=lambda e: set_third(e.control.value)),
            ft.TextField(label="Modern part number (optional)", value=fourth, keyboard_type=ft.KeyboardType.NUMBER, on_change=lambda e: set_fourth(e.control.value)),
        ]

    if kind == "machine":
        existing = [f"{x.machine_id}" + (f" · {x.name}" if x.name else "") for x in items]
    elif kind == "operator":
        existing = [f"{x.operator_id}" + (f" · {x.name}" if x.name else "") for x in items]
    elif kind == "customer":
        existing = [x.name for x in items]
    else:
        existing = [x.name for x in items]

    return ft.Container(
        padding=theme.Space.M,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text(title, theme_style=theme.Text.TITLE),
                *fields,
                ft.FilledButton(f"Add {kind}", icon=ft.Icons.ADD, on_click=add),
                ft.Text(message, color=ft.Colors.ERROR if message.startswith("Enter") or message.startswith("Couldn't") or "already" in message else ft.Colors.PRIMARY) if message else ft.Container(height=0),
                ft.Text("Saved: " + (", ".join(existing) if existing else "none yet"), color=ft.Colors.ON_SURFACE_VARIANT, max_lines=3),
            ],
        ),
    )


@ft.component
def SheetsStatus(message: str, feedback: str, on_copy):
    is_connection_error = "failed" in message.lower() or "302" in message
    return ft.Column(
        tight=True,
        spacing=theme.Space.XS,
        controls=[
            ft.Row(
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text(message, color=ft.Colors.ERROR if is_connection_error else ft.Colors.PRIMARY, expand=True),
                    ft.TextButton("Copy error", icon=ft.Icons.CONTENT_COPY, on_click=on_copy) if is_connection_error else ft.Container(width=0),
                ],
            ),
            ft.Text(feedback, color=ft.Colors.ON_SURFACE_VARIANT) if feedback else ft.Container(height=0),
        ],
    )


@ft.component
def SheetsSettings():
    state = ft.use_context(StateContext)
    token, set_token = ft.use_state("")
    message, set_message = ft.use_state("")
    copy_feedback, set_copy_feedback = ft.use_state("")
    busy, set_busy = ft.use_state(False)

    def load_saved():
        set_token(state.sheets_token)

    ft.use_effect(load_saved, [state.sheets_token])

    async def save():
        set_busy(True)
        try:
            await state.save_sheets_settings(token)
            if token.strip():
                await state.sync_catalogs()
                set_message(state.sync_message)
            else:
                set_message("Shared token cleared; Sheets sync is disabled")
        except Exception:
            log.exception("couldn't save Sheets settings")
            set_message("Couldn't save the connection settings")
        finally:
            set_busy(False)

    async def test():
        set_busy(True)
        try:
            await state.save_sheets_settings(token)
            await state.check_sheets()
            set_message(state.sync_message)
            set_copy_feedback("")
        finally:
            set_busy(False)

    async def sync_lists():
        set_busy(True)
        try:
            await state.save_sheets_settings(token)
            await state.sync_catalogs()
            set_message(state.sync_message)
            set_copy_feedback("")
        except Exception:
            log.exception("couldn't sync shop lists")
            set_message("Couldn't sync lists. Check your connection settings.")
        finally:
            set_busy(False)

    async def copy_error():
        error_text = message or state.sync_message
        try:
            await ft.Clipboard().set(error_text)
            set_copy_feedback("Error copied to clipboard")
        except Exception:
            log.exception("couldn't copy Sheets error")
            set_copy_feedback("Copy failed; select the error text to copy it")

    return ft.Container(
        padding=theme.Space.M,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("Google Sheets", theme_style=theme.Text.TITLE),
                ft.Text("The Apps Script endpoint is built into this app. Customers, Operators, and Parts sync from the configured spreadsheet when the app opens, and local additions sync automatically. Each Part Name is linked to its customer part number, revision, and modern part number. New entries also upload automatically. Configure SHEET_ID and SHARED_TOKEN in Apps Script Properties; the app stores only the shared token here.", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.TextField(label="Shared token", value=token, password=True, can_reveal_password=True, on_change=lambda e: set_token(e.control.value)),
                ft.Row(wrap=True, controls=[
                    ft.FilledButton("Save settings", icon=ft.Icons.SAVE, on_click=save, disabled=busy),
                    ft.OutlinedButton("Test connection", icon=ft.Icons.CLOUD_SYNC, on_click=test, disabled=busy),
                    ft.OutlinedButton("Sync now", on_click=sync_lists, disabled=busy),
                ]),
                SheetsStatus(message or state.sync_message, copy_feedback, copy_error),
                ft.Text("Setup: deploy google_sheets_backend/Code.gs as a web app, then set SHEET_ID to the spreadsheet ID and SHARED_TOKEN to the value saved above in Apps Script Properties. Redeploy the web app after script changes. A token stored in a client app is not a strong security boundary; use this for a trusted shop deployment.", theme_style=theme.Text.LABEL, color=ft.Colors.ON_SURFACE_VARIANT),
            ],
        ),
    )


@ft.component
def ScreenAwakeSettings():
    state = ft.use_context(StateContext)
    error, set_error = ft.use_state("")

    async def change(e):
        try:
            await state.set_keep_screen_on(e.control.value)
            set_error("")
        except Exception:
            log.exception("couldn't change screen awake setting")
            set_error("Couldn't update this setting. Try again.")

    message = error or state.screen_awake_error
    return ft.Container(
        padding=theme.Space.M,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            controls=[
                ft.Text("Screen", theme_style=theme.Text.TITLE),
                ft.Switch(
                    label="Prevent screen from going to sleep",
                    value=state.keep_screen_on,
                    on_change=change,
                ),
                ft.Text(
                    message,
                    color=ft.Colors.ERROR,
                ) if message else ft.Container(height=0),
            ],
        ),
    )


@ft.component
def SettingsScreen():
    state = ft.use_context(StateContext)
    body = ft.Column(
        expand=True,
        scroll=ft.ScrollMode.AUTO,
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Build your shop lists once; saved items become quick picks in the entry form.", color=ft.Colors.ON_SURFACE_VARIANT),
            CatalogAdder("machine", state.machines, key="machines"),
            CatalogAdder("operator", state.operators, key="operators"),
            CatalogAdder("customer", state.customers, key="customers"),
            CatalogAdder("part", state.parts, key="parts"),
            JobAdder(),
            OperationAdder(),
            ScreenAwakeSettings(),
            SheetsSettings(),
        ],
    )
    return Screen("Lists & sync", body, tab="/settings")
