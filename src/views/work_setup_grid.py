"""Compact grid for switching between this shift's work setups."""

import math

import flet as ft
import theme


def shift_work_grid(shift_work, active_work_id, load_handler, window_width):
    tile_max_extent = 220 if window_width < 600 else 280
    grid_spacing = theme.Space.S
    content_width = min(window_width, theme.MAX_CONTENT_WIDTH) - 2 * theme.Space.L
    column_count = max(1, math.ceil(content_width / tile_max_extent))
    row_count = (len(shift_work) + column_count - 1) // column_count
    cell_width = (content_width - grid_spacing * (column_count - 1)) / column_count
    tile_height = cell_width / (tile_max_extent / 140)
    return ft.GridView(
        max_extent=tile_max_extent,
        spacing=grid_spacing,
        run_spacing=grid_spacing,
        child_aspect_ratio=tile_max_extent / 140,
        height=row_count * tile_height + max(0, row_count - 1) * grid_spacing,
        scroll=ft.ScrollMode.HIDDEN,
        controls=[
            ft.Container(
                ink=True,
                on_click=load_handler(item.setup_id),
                padding=theme.Space.S,
                border_radius=theme.Radius.M,
                bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.PRIMARY)
                if item.setup_id == active_work_id
                else None,
                content=ft.Column(
                    spacing=theme.Space.XS,
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.START,
                    controls=[
                        ft.Text(
                            item.customer_name,
                            theme_style=theme.Text.BODY,
                            weight=ft.FontWeight.W_600,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                            color=ft.Colors.PRIMARY
                            if item.setup_id == active_work_id
                            else None,
                        ),
                        ft.Text(
                            item.part_name or "Part not specified",
                            theme_style=theme.Text.LABEL,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(
                            f"Job {item.job_number}",
                            theme_style=theme.Text.LABEL,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                        ft.Text(
                            f"Op {item.operation_number} · Machine {item.machine}",
                            theme_style=theme.Text.LABEL,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                            max_lines=1,
                            overflow=ft.TextOverflow.ELLIPSIS,
                        ),
                    ],
                ),
            )
            for item in shift_work
        ],
    )
