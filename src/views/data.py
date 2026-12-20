"""Browse production records and maintain saved part data."""

import theme
from components.screen import Screen
from components.states import EmptyState, LoadingState
from entries import entry_datetime
from state import StateContext
from views.catalogs import CatalogAdder
from views.operations import OperationAdder
from views.settings_jobs import JobAdder
from views.data_work_setups import WorkSetupManager

import flet as ft


@ft.component
def DataEntryCard(entry, on_edit):
    return ft.Container(
        padding=theme.Space.M,
        bgcolor=theme.Surface.CARD,
        border=ft.Border.all(1, ft.Colors.OUTLINE),
        border_radius=theme.Radius.M,
        content=ft.Row(
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Column(
                    expand=True,
                    spacing=theme.Space.XS,
                    controls=[
                        ft.Text(f"{entry.customer_name} · Job {entry.job_number} · {entry.part_name}", weight=ft.FontWeight.W_600),
                        ft.Text(f"{entry_datetime(entry).strftime('%b %d, %Y · %H:%M')} · {entry.quantity} parts · {entry.quality}", color=ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(f"Machine {entry.machine} · Op {entry.operation_number} · Operator {entry.operator_id}" + (f" · {entry.extra_info}" if entry.extra_info else ""), color=ft.Colors.ON_SURFACE_VARIANT, max_lines=2),
                    ],
                ),
                ft.IconButton(ft.Icons.EDIT_OUTLINED, tooltip="Edit production entry", on_click=on_edit),
            ],
        ),
    )


@ft.component
def DataScreen():
    state = ft.use_context(StateContext)
    page = ft.context.page
    sections = ft.Tabs(
        length=7,
        selected_index=state.data_tab_index,
        on_change=lambda e: setattr(state, "data_tab_index", e.control.selected_index),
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
                        ft.Tab(label="Work", icon=ft.Icons.FOLDER),
                        ft.Tab(label="Entries", icon=ft.Icons.DATASET),
                        ft.Tab(label="Parts", icon=ft.Icons.INVENTORY_2),
                        ft.Tab(label="Customers", icon=ft.Icons.PEOPLE),
                        ft.Tab(label="Machines", icon=ft.Icons.PRECISION_MANUFACTURING),
                        ft.Tab(label="Jobs", icon=ft.Icons.WORK),
                        ft.Tab(label="Operations", icon=ft.Icons.INTEGRATION_INSTRUCTIONS),
                    ],
                ),
                ft.TabBarView(
                    expand=True,
                    controls=[
                        ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=[WorkSetupManager()]),
                        ft.Column(
                            expand=True,
                            scroll=ft.ScrollMode.AUTO,
                            spacing=theme.Space.S,
                            controls=[
                                ft.Text(f"Saved production records · {len(state.entries)}", theme_style=theme.Text.TITLE),
                                ft.Text("Tap an entry to edit it; delete is available in its editor.", color=ft.Colors.ON_SURFACE_VARIANT),
                                ft.Text("Review and edit quantity, quality, and notes. Updates are saved locally and sent to Google Sheets.", color=ft.Colors.ON_SURFACE_VARIANT),
                                *(
                                    [
                                        DataEntryCard(entry, lambda e, entry_id=entry.id: page.navigate(f"/data/entries/{entry_id}"), key=entry.id)
                                        for entry in sorted(state.entries, key=entry_datetime, reverse=True)
                                    ]
                                    if state.entries
                                    else [EmptyState(ft.Icons.INBOX, "No saved production records", "Log a part from Add Parts to see it here.")]
                                ),
                            ],
                        ),
                        ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=[
                            ft.Text("Edit, delete, and add parts in the catalog.", color=ft.Colors.ON_SURFACE_VARIANT),
                            CatalogAdder("part", state.parts),
                        ]),
                        ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=[CatalogAdder("customer", state.customers)]),
                        ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=[CatalogAdder("machine", state.machines)]),
                        ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=[JobAdder()]),
                        ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=theme.Space.M, controls=[OperationAdder()]),
                    ],
                ),
            ],
        ),
    )
    body = LoadingState() if state.status == "loading" else ft.Column(
        expand=True,
        spacing=theme.Space.S,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        controls=[
            ft.Text("Manage entries, catalogs, jobs, and operations.", color=ft.Colors.ON_SURFACE_VARIANT),
            sections,
        ],
    )
    return Screen("Data", body, tab="/data")
