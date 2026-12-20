"""Observable app state and actions that persist shop-floor data."""

from dataclasses import asdict, replace
import logging
import uuid
from datetime import datetime

import flet as ft

import api
from data_actions import DataActions
from entries import make_entry, shift_key
from models import Customer, EntryDraft, Job, Machine, Operation, Operator, Part
from work_setup_actions import WorkSetupActions
from storage import Storage

log = logging.getLogger(f"app.{__name__}")


@ft.observable
class AppState(DataActions, WorkSetupActions):
    def __init__(self, storage: Storage):
        self._storage = storage
        self._wakelock = ft.Wakelock()
        self.status = "loading"
        self.entries = []
        self.machines = []
        self.operators = []
        self.active_operator_id = None
        self.customers = []
        self.parts = []
        self.jobs = []
        self.operations = []
        self.work_setups = []
        self.active_work_id = ""
        self.data_tab_index = 0
        self.return_to_add_parts_after_work = False
        self.sheets_url = api.SCRIPT_URL
        self.sheets_token = ""
        self.sync_message = "Sheets sync is not configured"
        self.keep_screen_on = False
        self.screen_awake_error = ""

    async def load(self) -> None:
        self.status = "loading"
        try:
            saved = await self._storage.load_state()
            self.entries = saved["entries"]
            self.machines = saved["machines"]
            saved_operators = saved["operators"]
            selected_operator = saved["active_operator_id"]
            selected_operator = int(selected_operator) if str(selected_operator or "").isdigit() else None
            profile = next((x for x in saved_operators if x.operator_id == selected_operator), None)
            if profile is None and saved_operators:
                profile = saved_operators[0]
            self.operators = [profile] if profile else []
            self.active_operator_id = profile.operator_id if profile else None
            self.customers = saved["customers"]
            self.parts = saved["parts"]
            self.jobs = saved["jobs"]
            self.operations = saved["operations"]
            self.work_setups = saved["work_setups"]
            saved_active_id = saved["active_work_id"]
            today_shift = shift_key(datetime.now())
            shift_setups = [item for item in self.work_setups if item.shift_key == today_shift]
            self.active_work_id = saved_active_id if any(x.setup_id == saved_active_id for x in self.work_setups) else (shift_setups[0].setup_id if shift_setups else "")
            self.sheets_url = api.SCRIPT_URL
            self.sheets_token = saved["sheets_token"]
            self.keep_screen_on = saved["keep_screen_on"]
            if self.keep_screen_on:
                try:
                    await self._wakelock.enable()
                except Exception:
                    log.exception("couldn't keep the screen awake")
                    self.screen_awake_error = "Couldn't keep the screen awake. Toggle the setting to retry."
            self.sync_message = "Sheets sync ready" if self.sheets_token else "Add the shared token to enable Sheets sync"
            self.status = "ready"
            if self.sheets_token:
                await self.sync_catalogs()
        except Exception:
            log.exception("loading saved shop data failed")
            self.status = "error"

    def operator_draft(self, draft: EntryDraft) -> EntryDraft:
        if not any(x.operator_id == self.active_operator_id for x in self.operators):
            raise ValueError("Set your employee profile in Settings before logging parts")
        return replace(draft, operator_id=str(self.active_operator_id))

    async def save_operator_profile(self, employee_id: int, name: str):
        name = name.strip()
        if not name:
            raise ValueError("Enter your name")
        self.operators = [Operator(employee_id, name)]
        self.active_operator_id = employee_id
        await self._storage.save_catalogs(self.machines, self.operators, self.customers, self.parts, self.jobs, self.operations)
        await self._storage.save_active_operator(employee_id)
        if self.sheets_token:
            await self.sync_catalogs()

    async def add_entry(self, draft: EntryDraft):
        entry = make_entry(self.operator_draft(draft))
        changed_catalogs = False

        customer = next((item for item in self.customers if item.name.casefold() == entry.customer_name.casefold()), None)
        if customer is None:
            customer = Customer(
                entry.customer_name,
                uuid.uuid5(uuid.NAMESPACE_URL, "parts-shift-log/customer/" + entry.customer_name.casefold()).hex,
            )
            self.customers = sorted([*self.customers, customer], key=lambda item: item.name.casefold())
            changed_catalogs = True
        entry = replace(entry, customer_name=customer.name, customer_id=customer.customer_id)

        job = next((item for item in self.jobs if item.job_number == entry.job_number), None)
        if job and job.customer_name.casefold() != customer.name.casefold():
            raise ValueError("That job number is already linked to a different customer")
        if job is None:
            self.jobs = sorted([*self.jobs, Job(entry.job_number, customer.name)], key=lambda item: item.job_number)
            changed_catalogs = True

        if not any(item.machine_id == entry.machine for item in self.machines):
            self.machines = sorted([*self.machines, Machine(entry.machine)], key=lambda item: item.machine_id)
            changed_catalogs = True

        operation = next((item for item in self.operations if item.job_number == entry.job_number and item.operation_number == entry.operation_number), None)
        if operation is None:
            self.operations = sorted(
                [*self.operations, Operation(entry.job_number, entry.operation_number, (entry.machine,))],
                key=lambda item: (item.job_number, item.operation_number),
            )
            changed_catalogs = True
        elif entry.machine not in operation.machine_ids:
            self.operations = [
                replace(item, machine_ids=tuple(sorted((*item.machine_ids, entry.machine))))
                if item.job_number == entry.job_number and item.operation_number == entry.operation_number
                else item
                for item in self.operations
            ]
            changed_catalogs = True

        saved_part = next((item for item in self.parts if item.name.casefold() == entry.part_name.casefold()), None)
        if saved_part is None:
            self.parts = sorted(
                [*self.parts, Part(entry.part_name, entry.customer_part_number, entry.part_revision_number, entry.modern_part_number, entry.quantity)],
                key=lambda item: item.name.casefold(),
            )
            changed_catalogs = True
        elif saved_part.default_quantity != entry.quantity:
            self.parts = [replace(item, default_quantity=entry.quantity) if item.name.casefold() == entry.part_name.casefold() else item for item in self.parts]
            changed_catalogs = True

        if changed_catalogs:
            await self._save_catalogs()
            if self.sheets_token:
                await self.sync_catalogs()
        self.entries = [entry, *self.entries]
        await self._storage.save_entries(self.entries)
        if self.sheets_url:
            try:
                await api.append_entry(self.sheets_url, self.sheets_token, asdict(entry), self.catalog_payload())
                self.sync_message = "Saved locally and sent to Google Sheets"
            except api.SheetsError:
                log.exception("Google Sheets sync failed; entry remains saved locally")
                self.sync_message = "Saved locally; Sheets sync failed"
        return entry

    async def add_machine(self, machine_id: int, name: str):
        if any(item.machine_id == machine_id for item in self.machines):
            raise ValueError("That machine ID is already in the list")
        self.machines = sorted([*self.machines, Machine(machine_id, name.strip())], key=lambda x: x.machine_id)
        await self._save_catalogs()

    async def add_customer(self, name: str):
        name = name.strip()
        if any(item.name.casefold() == name.casefold() for item in self.customers):
            raise ValueError("That customer is already in the list")
        self.customers = sorted([*self.customers, Customer(name, uuid.uuid5(uuid.NAMESPACE_URL, "parts-shift-log/customer/" + name.casefold()).hex)], key=lambda x: x.name.casefold())
        await self._save_catalogs()
        if self.sheets_token:
            await self.sync_catalogs()

    async def add_part(self, part: Part):
        if any(item.name.casefold() == part.name.casefold() for item in self.parts):
            raise ValueError("That part name is already in the list")
        self.parts = sorted([*self.parts, part], key=lambda x: x.name.casefold())
        await self._save_catalogs()
        if self.sheets_token:
            await self.sync_catalogs()

    async def add_job(self, job_number: int, customer_name: str):
        if not any(x.name == customer_name for x in self.customers):
            raise ValueError("Choose a customer from the saved customer list")
        if any(x.job_number == job_number for x in self.jobs):
            raise ValueError("That job number is already in the list")
        self.jobs = sorted([*self.jobs, Job(job_number, customer_name)], key=lambda x: x.job_number)
        await self._save_catalogs()

    async def add_operation(self, job_number: int, operation_number: int, machine_ids: tuple[int, ...]):
        if not any(x.job_number == job_number for x in self.jobs):
            raise ValueError("Choose a saved job first")
        if not machine_ids:
            raise ValueError("Choose at least one machine for this operation")
        known_ids = {x.machine_id for x in self.machines}
        unknown = [machine_id for machine_id in machine_ids if machine_id not in known_ids]
        if unknown:
            raise ValueError(f"Add machine {unknown[0]} to the machine list first")
        if any(x.job_number == job_number and x.operation_number == operation_number for x in self.operations):
            raise ValueError("That operation number already exists for this job")
        operation = Operation(job_number, operation_number, tuple(sorted(set(machine_ids))))
        self.operations = sorted([*self.operations, operation], key=lambda x: (x.job_number, x.operation_number))
        await self._save_catalogs()

    async def _save_catalogs(self):
        await self._storage.save_catalogs(self.machines, self.operators, self.customers, self.parts, self.jobs, self.operations)

    def catalog_payload(self) -> dict:
        return {
            "customers": [asdict(x) for x in self.customers],
            "operators": [asdict(x) for x in self.operators],
            "parts": [asdict(x) for x in self.parts],
        }

    async def sync_catalogs(self):
        if not self.sheets_token:
            self.sync_message = "Add the shared token to enable Sheets sync"
            return False
        try:
            remote = await api.pull_catalogs(self.sheets_url, self.sheets_token)
            remote_customers = [Customer(name=str(x["name"]), customer_id=str(x["customer_id"])) for x in remote.get("customers", []) if x.get("name") and x.get("customer_id")]
            remote_parts = [
                Part(
                    name=str(x["name"]),
                    customer_part_number=str(x["customer_part_number"]) if x.get("customer_part_number") not in (None, "") else None,
                    revision=str(x.get("revision") or ""),
                    modern_part_number=int(x["modern_part_number"]) if x.get("modern_part_number") not in (None, "") else None,
                    default_quantity=int(x.get("default_quantity") or next((local.default_quantity for local in self.parts if local.name.casefold() == str(x.get("name", "")).casefold()), 1)),
                )
                for x in remote.get("parts", [])
                if x.get("name")
            ]
            customers_by_id = {x.customer_id: x for x in remote_customers}
            for item in self.customers:
                customers_by_id.setdefault(item.customer_id, item)
            self.customers = sorted(customers_by_id.values(), key=lambda x: x.name.casefold())
            parts_by_name = {x.name.casefold(): x for x in remote_parts}
            for item in self.parts:
                parts_by_name.setdefault(item.name.casefold(), item)
            self.parts = sorted(parts_by_name.values(), key=lambda x: x.name.casefold())
            await self._save_catalogs()
            await api.sync_catalogs(self.sheets_url, self.sheets_token, self.catalog_payload())
            self.sync_message = "Shop lists and employee profile synced with Google Sheets"
            return True
        except (api.SheetsError, ValueError, KeyError, TypeError) as exc:
            log.exception("catalog sync failed")
            self.sync_message = f"Sheets sync failed: {exc}"
            return False

    async def save_sheets_settings(self, token: str):
        self.sheets_url = api.SCRIPT_URL
        self.sheets_token = token.strip()
        await self._storage.save_sheets_settings(self.sheets_token)
        self.sync_message = "Sheets sync ready" if self.sheets_token else "Add the shared token to enable Sheets sync"

    async def set_keep_screen_on(self, enabled: bool):
        if enabled:
            await self._wakelock.enable()
        else:
            await self._wakelock.disable()
        try:
            await self._storage.save_keep_screen_on(enabled)
        except Exception:
            log.exception("couldn't save screen awake setting")
            try:
                if enabled:
                    await self._wakelock.disable()
                else:
                    await self._wakelock.enable()
            except Exception:
                log.exception("couldn't restore screen awake state")
            raise
        self.keep_screen_on = enabled
        self.screen_awake_error = ""

    async def check_sheets(self):
        try:
            await api.test_connection(self.sheets_url, self.sheets_token)
            self.sync_message = "Google Sheets connection is working"
            return True
        except api.SheetsError as exc:
            log.exception("Google Sheets connection test failed")
            self.sync_message = f"Connection failed: {exc}"
            return False


StateContext = ft.create_context(None)
