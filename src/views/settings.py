"""Manage reusable shop catalogs and the optional Sheets connection."""

import logging
from importlib.metadata import PackageNotFoundError, version as package_version

import theme
from components.screen import Screen
from state import StateContext
from views.settings_operator import OperatorProfile

import flet as ft

log = logging.getLogger(f"app.{__name__}")

try:
    APP_VERSION = package_version("parts-shift-log")
except PackageNotFoundError:
    APP_VERSION = "1.0.12"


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
                set_message(f"Settings saved. {state.sync_message}")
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
        bgcolor=theme.Surface.CARD,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[
                ft.Text("Google Sheets", theme_style=theme.Text.TITLE),
                ft.Text("The Apps Script endpoint is built into this app. Customers, your employee profile, and Parts sync with the configured spreadsheet when the app opens, and local additions sync automatically. Each Part Name is linked to its customer part number, revision, and modern part number. New entries also upload automatically. Configure SHEET_ID and SHARED_TOKEN in Apps Script Properties; the app stores only the shared token here.", color=ft.Colors.ON_SURFACE_VARIANT),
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
    feedback, set_feedback = ft.use_state("")

    async def change(e):
        try:
            await state.set_keep_screen_on(e.control.value)
            set_error("")
            set_feedback("Screen setting updated")
        except Exception:
            log.exception("couldn't change screen awake setting")
            set_error("Couldn't update this setting. Try again.")

    message = error or state.screen_awake_error or feedback
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.Surface.CARD,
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
                    color=ft.Colors.ERROR if error or state.screen_awake_error else ft.Colors.PRIMARY,
                ) if message else ft.Container(height=0),
            ],
        ),
    )


@ft.component
def AppVersionCard():
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.Surface.CARD,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.XS,
            controls=[
                ft.Text("App version", theme_style=theme.Text.TITLE),
                ft.Text(APP_VERSION, color=ft.Colors.ON_SURFACE_VARIANT),
            ],
        ),
    )


@ft.component
def SettingsScreen():
    state = ft.use_context(StateContext)
    sections = ft.Tabs(
        length=3,
        expand=True,
        content=ft.Column(
            expand=True,
            spacing=theme.Space.S,
            controls=[
                ft.TabBar(
                    scrollable=True,
                    indicator_color=ft.Colors.PRIMARY,
                    label_color=ft.Colors.PRIMARY,
                    unselected_label_color=ft.Colors.ON_SURFACE_VARIANT,
                    divider_color=ft.Colors.TRANSPARENT,
                    indicator_thickness=3,
                    tabs=[
                        ft.Tab(label="Employee", icon=ft.Icons.BADGE),
                        ft.Tab(label="Sync", icon=ft.Icons.CLOUD_SYNC),
                        ft.Tab(label="App", icon=ft.Icons.INFO_OUTLINE),
                    ],
                ),
                ft.TabBarView(
                    expand=True,
                    controls=[
                        ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=[OperatorProfile()]),
                        ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=[SheetsSettings()]),
                        ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=[ScreenAwakeSettings(), AppVersionCard()]),
                    ],
                ),
            ],
        ),
    )
    body = ft.Column(
        expand=True,
        spacing=theme.Space.S,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Manage your employee profile, sync, and app behavior. Jobs and operations are in Data.", color=ft.Colors.ON_SURFACE_VARIANT),
            sections,
        ],
    )
    return Screen("Settings", body, tab="/settings")
