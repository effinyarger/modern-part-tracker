"""Shared shift log and shift reports."""

from datetime import date, datetime, timedelta

import theme
from components.screen import PrimaryAction, Screen
from components.states import EmptyState, ErrorState, LoadingState
from entries import QUALITY_OPTIONS, entry_datetime, entries_for_shift, shift_start_date
from state import StateContext
from views.hourly_summary import HourlySummary
from views.performance import PerformanceDashboard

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


def _quality_counts(entries: list) -> dict[str, int]:
    return {
        quality: sum(entry.quantity for entry in entries if entry.quality == quality)
        for quality in QUALITY_OPTIONS
    }


@ft.component
def QualityBreakdown(entries: list):
    counts = _quality_counts(entries)
    return ft.Row(
        wrap=True,
        spacing=theme.Space.S,
        run_spacing=theme.Space.XS,
        controls=[
            ft.Text(
                f"{quality} {counts[quality]}",
                color=QUALITY_COLOR.get(quality, ft.Colors.PRIMARY),
                theme_style=theme.Text.LABEL,
            )
            for quality in QUALITY_OPTIONS
        ],
    )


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
            [ft.Divider(color=ft.Colors.OUTLINE), *[_entry_card(entry) for entry in entries]]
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
                                    ft.Text(f"{len(entries)} entries · {_quantity(entries)} parts", color=ft.Colors.ON_SURFACE_VARIANT),
                                    QualityBreakdown(entries),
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
def ReportPageSwitch(selected_page: str, on_change):
    def show_shifts():
        on_change("shifts")

    def show_performance():
        on_change("performance")

    return ft.Container(
        padding=theme.Space.XS,
        bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.PRIMARY),
        border_radius=theme.Radius.L,
        content=ft.Row(
            spacing=theme.Space.S,
            controls=[
                ft.FilledButton(
                    content="Shifts", icon=ft.Icons.VIEW_WEEK, expand=True, on_click=show_shifts,
                    style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=theme.Space.M, vertical=theme.Space.S)),
                )
                if selected_page == "shifts"
                else ft.OutlinedButton(
                    content="Shifts", icon=ft.Icons.VIEW_WEEK, expand=True, on_click=show_shifts,
                    style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=theme.Space.M, vertical=theme.Space.S)),
                ),
                ft.FilledButton(
                    content="Performance", icon=ft.Icons.INSIGHTS, expand=True, on_click=show_performance,
                    style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=theme.Space.M, vertical=theme.Space.S)),
                )
                if selected_page == "performance"
                else ft.OutlinedButton(
                    content="Performance", icon=ft.Icons.INSIGHTS, expand=True, on_click=show_performance,
                    style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=theme.Space.M, vertical=theme.Space.S)),
                ),
            ],
        ),
    )


@ft.component
def LogToolbar(selected_day: date, previous_day, next_day, max_day: date):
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
            ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Next day", on_click=next_day, disabled=selected_day >= max_day),
        ],
    )
    return ft.Container(
        padding=theme.Space.XS,
        bgcolor=ft.Colors.with_opacity(0.04, ft.Colors.PRIMARY),
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=date_bar,
    )


@ft.component
def LogTotals(entries: list):
    return ft.Column(
        spacing=theme.Space.XS,
        controls=[
            ft.Row(
                controls=[
                    ft.Text(f"{_quantity(entries)} parts logged", theme_style=theme.Text.DISPLAY),
                    ft.Text(f"{len(entries)} entries", color=ft.Colors.ON_SURFACE_VARIANT),
                ],
                vertical_alignment=ft.CrossAxisAlignment.BASELINE,
                wrap=True,
                spacing=theme.Space.S,
            ),
            QualityBreakdown(entries),
        ],
    )


def _shift_groups(entries, selected_day: date):
    return [
        BucketCard(
            label,
            sorted(entries_for_shift(entries, selected_day, index), key=entry_datetime, reverse=True),
            key=f"shift-{index}",
        )
        for index, label in enumerate(SHIFT_NAMES)
    ]


@ft.component
def LogsScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    selected_day, set_selected_day = ft.use_state(lambda: shift_start_date(datetime.now()))
    report_page, set_report_page = ft.use_state("shifts")

    def previous_day():
        set_selected_day(selected_day - timedelta(days=1))

    def next_day():
        set_selected_day(selected_day + timedelta(days=1))

    def add_entry():
        page.navigate("/")

    toolbar = LogToolbar(selected_day, previous_day, next_day, shift_start_date(datetime.now()))
    if state.status == "loading":
        body = LoadingState()
    elif state.status == "error":
        body = ErrorState("Saved production data couldn't be loaded.", on_retry=state.load)
    elif report_page == "performance":
        body = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=theme.Space.M,
            controls=[
                ReportPageSwitch(report_page, set_report_page),
                toolbar,
                PerformanceDashboard(state.entries, selected_day),
            ],
        )
    else:
        selected = [
            entry
            for entry in state.entries
            if shift_start_date(entry_datetime(entry)) == selected_day
        ]
        body = ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            spacing=theme.Space.M,
            controls=[
                ReportPageSwitch(report_page, set_report_page),
                toolbar,
                LogTotals(selected),
                HourlySummary(selected),
                *_shift_groups(state.entries, selected_day),
            ],
        )
    return Screen(
        "Reports",
        body,
        tab="/reports",
        primary=PrimaryAction("Add Parts", ft.Icons.ADD, add_entry),
    )
