"""Shared hourly, shift, and daily production log screens."""

from datetime import date, datetime, timedelta

import theme
from components.screen import PrimaryAction, Screen
from components.states import EmptyState, ErrorState, LoadingState
from entries import entry_datetime, entries_for_shift, shift_start_date
from state import StateContext

import flet as ft

QUALITY_COLOR = {
    "Good": ft.Colors.PRIMARY,
    "Bad": ft.Colors.SECONDARY,
    "Scrap": ft.Colors.ERROR,
    "Porosity": ft.Colors.ERROR,
}
SHIFT_NAMES = ("Shift 1 · 07:00–15:00", "Shift 2 · 15:00–23:00", "Shift 3 · 23:00–07:00")


def _quantity(entries: list) -> int:
    return sum(item.quantity for item in entries)


def _entry_card(entry):
    fields = [f"Machine {entry.machine}", f"Operator {entry.operator_id}", f"Op {entry.operation_number}"]
    if entry.part_name:
        fields.append(entry.part_name)
    if entry.job_number is not None:
        fields.append(f"Job {entry.job_number}")
    detail = " · ".join(fields)
    when = entry_datetime(entry).strftime("%H:%M")
    sub = f"{when}  ·  {entry.customer_name}" if entry.customer_name else when
    if entry.extra_info:
        sub += f"  ·  {entry.extra_info}"
    return ft.ListTile(
        title=ft.Text(detail, weight=ft.FontWeight.W_600),
        subtitle=ft.Text(sub, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=2),
        trailing=ft.Column(
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.END,
            controls=[
                ft.Text(f"×{entry.quantity}", weight=ft.FontWeight.BOLD),
                ft.Text(entry.quality, color=QUALITY_COLOR.get(entry.quality, ft.Colors.PRIMARY), theme_style=theme.Text.LABEL),
            ],
        ),
        content_padding=ft.Padding.symmetric(horizontal=theme.Space.M, vertical=theme.Space.XS),
    )


@ft.component
def BucketCard(title: str, entries: list):
    expanded, set_expanded = ft.use_state(False)

    def toggle():
        set_expanded(not expanded)

    details = []
    if expanded:
        details = (
            [
                ft.Divider(color=ft.Colors.OUTLINE),
                *[_entry_card(entry) for entry in entries],
            ]
            if entries
            else [ft.Text("No parts logged", color=ft.Colors.ON_SURFACE_VARIANT)]
        )
    return ft.Container(
        padding=theme.Space.M,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Column(
            spacing=theme.Space.S,
            controls=[
                ft.Container(
                    on_click=toggle,
                    content=ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Column(
                                tight=True,
                                spacing=theme.Space.XS,
                                controls=[
                                    ft.Text(title, theme_style=theme.Text.TITLE),
                                    ft.Text(
                                        f"{len(entries)} entries · {_quantity(entries)} parts",
                                        color=ft.Colors.ON_SURFACE_VARIANT,
                                    ),
                                ],
                            ),
                            ft.Icon(
                                ft.Icons.EXPAND_MORE if not expanded else ft.Icons.EXPAND_LESS,
                                color=ft.Colors.ON_SURFACE_VARIANT,
                            ),
                        ],
                    ),
                ),
                *details,
            ],
        ),
    )


@ft.component
def LogsScreen(mode: str):
    state = ft.use_context(StateContext)
    page = ft.context.page
    selected_day, set_selected_day = ft.use_state(date.today)
    title, tab = {
        "hourly": ("Hourly Log", "/hourly"),
        "shift": ("Shift Log", "/shifts"),
        "daily": ("Daily Log", "/days"),
    }[mode]

    def previous_day():
        set_selected_day(selected_day - timedelta(days=1))

    def next_day():
        set_selected_day(selected_day + timedelta(days=1))

    def add_entry():
        page.navigate("/")

    date_bar = ft.Row(
        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
        controls=[
            ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Previous day", on_click=previous_day),
            ft.Column(
                tight=True,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                controls=[
                    ft.Text("Today" if selected_day == date.today() else selected_day.strftime("%A"), theme_style=theme.Text.TITLE),
                    ft.Text(selected_day.strftime("%b %d, %Y"), color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
            ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Next day", on_click=next_day, disabled=selected_day >= date.today()),
        ],
    )

    if state.status == "loading":
        body = LoadingState()
    elif state.status == "error":
        body = ErrorState("Saved production data couldn't be loaded.", on_retry=state.load)
    else:
        if mode == "shift":
            selected = [entry for entry in state.entries if shift_start_date(entry_datetime(entry)) == selected_day]
        else:
            selected = [entry for entry in state.entries if entry_datetime(entry).date() == selected_day]
        groups = []
        if mode == "hourly":
            for hour in sorted({entry_datetime(x).hour for x in selected}, reverse=True):
                hour_entries = sorted(
                    [x for x in selected if entry_datetime(x).hour == hour],
                    key=lambda x: entry_datetime(x), reverse=True,
                )
                groups.append(BucketCard(f"{hour:02d}:00–{hour:02d}:59", hour_entries, key=hour))
        elif mode == "shift":
            shift_groups = []
            for index, label in enumerate(SHIFT_NAMES):
                records = entries_for_shift(state.entries, selected_day, index)
                shift_groups.append(
                    BucketCard(
                        label,
                        sorted(records, key=lambda x: entry_datetime(x), reverse=True),
                        key=index,
                    )
                )
            groups = shift_groups
        else:
            selected.sort(key=lambda x: entry_datetime(x), reverse=True)
            groups = [BucketCard("Day total", selected, key="day")] if selected else []

        if groups:
            body = ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                spacing=theme.Space.M,
                controls=[
                    ft.Container(padding=ft.Padding.only(top=theme.Space.S)),
                    date_bar,
                    ft.Row(
                        controls=[
                            ft.Text(f"{_quantity(selected)} parts logged", theme_style=theme.Text.DISPLAY),
                            ft.Text(f"{len(selected)} entries", color=ft.Colors.ON_SURFACE_VARIANT),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.BASELINE,
                    ),
                    *groups,
                ],
            )
        else:
            body = ft.Column(
                expand=True,
                scroll=ft.ScrollMode.AUTO,
                horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                spacing=theme.Space.M,
                controls=[date_bar, EmptyState(ft.Icons.INBOX, "No parts logged", "Add the first production entry for this date.")],
            )

    return Screen(
        title,
        body,
        tab=tab,
        primary=PrimaryAction("Add Parts", ft.Icons.ADD, add_entry),
    )
