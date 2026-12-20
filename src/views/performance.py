"""Visual performance summaries for the Reports page."""

from datetime import date, timedelta

import flet as ft
import theme
from entries import QUALITY_OPTIONS, entry_datetime, shift_start_date

QUALITY_COLORS = {
    "Good": ft.Colors.PRIMARY,
    "Bad": ft.Colors.SECONDARY,
    "Scrap": ft.Colors.ERROR,
    "Porosity": ft.Colors.ON_SURFACE_VARIANT,
}


def _quality_totals(entries: list) -> dict[str, int]:
    return {
        quality: sum(entry.quantity for entry in entries if entry.quality == quality)
        for quality in QUALITY_OPTIONS
    }


def _panel(content):
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=ft.Colors.with_opacity(0.045, ft.Colors.PRIMARY),
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=content,
    )


def _metric_card(label: str, value: str, icon, color, subtitle: str, progress: float | None = None):
    contents = [
        ft.Row(
            spacing=theme.Space.S,
            controls=[
                ft.Container(
                    width=theme.Space.XXL + theme.Space.S,
                    height=theme.Space.XXL + theme.Space.S,
                    alignment=ft.Alignment.CENTER,
                    bgcolor=ft.Colors.with_opacity(0.14, color),
                    border_radius=theme.Radius.S,
                    content=ft.Icon(icon, color=color, size=20),
                ),
                ft.Text(label, color=ft.Colors.ON_SURFACE_VARIANT, theme_style=theme.Text.LABEL),
            ],
        ),
        ft.Text(value, theme_style=theme.Text.DISPLAY, weight=ft.FontWeight.W_700),
        ft.Text(subtitle, color=ft.Colors.ON_SURFACE_VARIANT, theme_style=theme.Text.LABEL),
    ]
    if progress is not None:
        contents.append(
            ft.ProgressBar(
                value=progress,
                color=color,
                bgcolor=ft.Colors.with_opacity(0.16, color),
                bar_height=theme.Space.S,
                border_radius=theme.Radius.S,
            )
        )
    return ft.Container(
        expand=True,
        padding=theme.Space.M,
        bgcolor=ft.Colors.with_opacity(0.055, color),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.28, color)),
        border_radius=theme.Radius.M,
        content=ft.Column(spacing=theme.Space.XS, controls=contents),
    )


def _progress_row(label: str, fraction: float, color, trailing: str):
    return ft.Column(
        spacing=theme.Space.XS,
        controls=[
            ft.Row(
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                controls=[
                    ft.Text(label, color=ft.Colors.ON_SURFACE),
                    ft.Text(trailing, weight=ft.FontWeight.W_600, color=ft.Colors.ON_SURFACE_VARIANT),
                ],
            ),
            ft.ProgressBar(
                value=fraction,
                color=color,
                bgcolor=ft.Colors.with_opacity(0.16, color),
                bar_height=theme.Space.S,
                border_radius=theme.Radius.S,
            ),
        ],
    )


def _section_heading(icon, title: str, subtitle: str):
    return ft.Row(
        spacing=theme.Space.S,
        controls=[
            ft.Container(
                width=theme.Space.XXL,
                height=theme.Space.XXL,
                alignment=ft.Alignment.CENTER,
                bgcolor=ft.Colors.with_opacity(0.14, ft.Colors.PRIMARY),
                border_radius=theme.Radius.S,
                content=ft.Icon(icon, color=ft.Colors.PRIMARY, size=18),
            ),
            ft.Column(
                tight=True,
                spacing=theme.Space.XS,
                controls=[
                    ft.Text(title, theme_style=theme.Text.TITLE),
                    ft.Text(subtitle, color=ft.Colors.ON_SURFACE_VARIANT, theme_style=theme.Text.LABEL),
                ],
            ),
        ],
    )


def _quality_card(totals: dict[str, int], total_parts: int):
    rows = [
        _progress_row(
            quality,
            totals[quality] / total_parts if total_parts else 0,
            QUALITY_COLORS.get(quality, ft.Colors.PRIMARY),
            f"{totals[quality]} · {totals[quality] / total_parts:.0%}" if total_parts else "0 · 0%",
        )
        for quality in QUALITY_OPTIONS
    ]
    return _panel(
        ft.Column(
            spacing=theme.Space.M,
            controls=[
                _section_heading(ft.Icons.TASK_ALT, "Quality results", "Share of logged parts"),
                *rows,
            ],
        )
    )


def _production_card(days: list[date], daily_totals: list[int]):
    highest = max(daily_totals, default=0)
    rows = [
        _progress_row(
            day.strftime("%a, %b %d"),
            quantity / highest if highest else 0,
            ft.Colors.PRIMARY,
            f"{quantity} parts",
        )
        for day, quantity in zip(days, daily_totals)
    ]
    return _panel(
        ft.Column(
            spacing=theme.Space.M,
            controls=[
                _section_heading(ft.Icons.SHOW_CHART, "Production", "Parts logged each shift day"),
                *rows,
            ],
        )
    )


@ft.component
def PerformanceDashboard(entries: list, end_day: date):
    days = [end_day - timedelta(days=offset) for offset in range(6, -1, -1)]
    start_day = days[0]
    period_entries = [
        entry for entry in entries
        if start_day <= shift_start_date(entry_datetime(entry)) <= end_day
    ]
    daily_totals = [
        sum(
            entry.quantity
            for entry in period_entries
            if shift_start_date(entry_datetime(entry)) == day
        )
        for day in days
    ]
    totals = _quality_totals(period_entries)
    all_parts = sum(totals.values())
    good_rate = totals.get("Good", 0) / all_parts if all_parts else 0
    date_range = f"{start_day.strftime('%b %d')} – {end_day.strftime('%b %d')}"
    return ft.Column(
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            _section_heading(ft.Icons.INSIGHTS, "Weekly performance", date_range),
            ft.Row(
                spacing=theme.Space.S,
                controls=[
                    _metric_card(
                        "Parts logged", str(all_parts), ft.Icons.INVENTORY_2,
                        ft.Colors.SECONDARY, "Across all quality results",
                    ),
                    _metric_card(
                        "Good rate", f"{good_rate:.1%}", ft.Icons.TRENDING_UP,
                        ft.Colors.PRIMARY, "Good parts / total parts", good_rate,
                    ),
                ],
            ),
            _production_card(days, daily_totals),
            _quality_card(totals, all_parts),
            ft.Container(height=theme.Space.XXL * 3),
        ],
    )
