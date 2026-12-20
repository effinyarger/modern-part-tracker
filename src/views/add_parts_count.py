"""Quantity, quality, notes, and feedback for part logging."""

import asyncio

import theme
import flet as ft
from entries import QUALITY_OPTIONS


@ft.component
def PartCountForm(
    quantity: str,
    quality: str,
    extra_info: str,
    on_quantity_change,
    on_quality_change,
    on_extra_info_change,
):
    return ft.Column(
        spacing=theme.Space.M,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Part count", theme_style=theme.Text.TITLE),
            ft.Text(
                "Quantity is remembered separately for each part.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.TextField(
                label="Quantity",
                value=quantity,
                keyboard_type=ft.KeyboardType.NUMBER,
                on_change=on_quantity_change,
            ),
            ft.Dropdown(
                label="Quality",
                value=quality,
                expand=True,
                options=[ft.DropdownOption(key=value, text=value) for value in QUALITY_OPTIONS],
                on_select=on_quality_change,
            ),
            ft.TextField(
                label="Extra info (optional)",
                value=extra_info,
                multiline=True,
                min_lines=1,
                max_lines=3,
                on_change=on_extra_info_change,
            ),
        ],
    )


@ft.component
def AddPartButton(added_count: int, on_click, disabled: bool):
    label, set_label = ft.use_state("Add Part")
    opacity, set_opacity = ft.use_state(1.0)
    generation_ref = ft.use_ref(0)

    def show_added():
        if added_count == 0:
            return
        generation_ref.current += 1
        generation = generation_ref.current

        async def animate_label():
            set_label("Part added")
            set_opacity(1.0)
            await asyncio.sleep(1.2)
            if generation_ref.current != generation:
                return
            set_opacity(0.0)
            await asyncio.sleep(0.35)
            if generation_ref.current == generation:
                set_label("Add Part")
                set_opacity(1.0)

        asyncio.create_task(animate_label())

    ft.use_effect(show_added, [added_count])
    return ft.FilledButton(
        content=ft.Text(
            label,
            opacity=opacity,
            animate_opacity=ft.Animation(duration=350, curve=ft.AnimationCurve.EASE_OUT),
        ),
        icon=ft.Icons.ADD,
        on_click=on_click,
        disabled=disabled,
        height=theme.Space.ACTION_HEIGHT,
        style=ft.ButtonStyle(
            text_style=theme.Text.ACTION,
            padding=ft.Padding.symmetric(vertical=theme.Space.L),
        ),
    )


@ft.component
def AddPartFeedback(message: str, status: str, opacity: float):
    if not message:
        return ft.Container(height=0)
    is_error = status == "error"
    color = ft.Colors.ERROR if is_error else ft.Colors.PRIMARY
    icon = (
        ft.Icons.SYNC
        if status == "saving"
        else ft.Icons.CHECK_CIRCLE
        if status == "success"
        else ft.Icons.ERROR_OUTLINE
    )
    return ft.Container(
        opacity=opacity,
        animate_opacity=ft.Animation(duration=400, curve=ft.AnimationCurve.EASE_OUT),
        padding=theme.Space.M,
        border_radius=theme.Radius.M,
        bgcolor=ft.Colors.with_opacity(0.12, color),
        content=ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=theme.Space.S,
            controls=[
                ft.Icon(icon, color=color),
                ft.Text(message, color=color, expand=True),
            ],
        ),
    )
