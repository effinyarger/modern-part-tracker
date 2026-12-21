"""Hourly production totals for a selected shift day."""

import flet as ft
import theme
from entries import QUALITY_OPTIONS, entry_datetime


def _hour_label(hour: int) -> str:
    next_hour = (hour + 1) % 24
    return f"{hour:02d}:00–{next_hour:02d}:00"


@ft.component
def HourlySummary(entries: list):
    by_hour: dict[int, dict] = {}
    for entry in entries:
        hour = entry_datetime(entry).hour
        totals = by_hour.setdefault(
            hour,
            {"parts": 0, "quality": {quality: 0 for quality in QUALITY_OPTIONS}},
        )
        totals["parts"] += entry.quantity
        if entry.quality in totals["quality"]:
            totals["quality"][entry.quality] += entry.quantity

    hours = [hour for hour in (*range(7, 24), *range(0, 7)) if hour in by_hour]
    peak = max((by_hour[hour]["parts"] for hour in hours), default=0)
    rows = []
    for hour in hours:
        totals = by_hour[hour]
        quality_summary = " · ".join(
            f"{quality} {totals['quality'][quality]}"
            for quality in QUALITY_OPTIONS
            if totals["quality"][quality]
        )
        rows.append(
            ft.Column(
                spacing=theme.Space.XS,
                controls=[
                    ft.Row(
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            ft.Text(_hour_label(hour), weight=ft.FontWeight.W_600),
                            ft.Text(
                                f"{totals['parts']} parts",
                                color=ft.Colors.ON_SURFACE_VARIANT,
                                weight=ft.FontWeight.W_600,
                            ),
                        ],
                    ),
                    ft.ProgressBar(
                        value=totals["parts"] / peak if peak else 0,
                        color=ft.Colors.PRIMARY,
                        bgcolor=ft.Colors.with_opacity(0.14, ft.Colors.PRIMARY),
                        bar_height=theme.Space.S,
                        border_radius=theme.Radius.S,
                    ),
                    ft.Text(quality_summary, color=ft.Colors.ON_SURFACE_VARIANT, theme_style=theme.Text.LABEL),
                ],
            )
        )

    content = ft.Column(
        spacing=theme.Space.M,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text("Hourly production", theme_style=theme.Text.TITLE),
                    ft.Text(f"{len(hours)} active hours", color=ft.Colors.ON_SURFACE_VARIANT, theme_style=theme.Text.LABEL),
                ],
            ),
            ft.Text(
                "Parts logged by hour, with quality totals",
                color=ft.Colors.ON_SURFACE_VARIANT,
                theme_style=theme.Text.LABEL,
            ),
            *(rows or [ft.Text("No parts logged during this shift day.", color=ft.Colors.ON_SURFACE_VARIANT)]),
        ],
    )
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=ft.Colors.with_opacity(0.045, ft.Colors.PRIMARY),
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=content,
    )
