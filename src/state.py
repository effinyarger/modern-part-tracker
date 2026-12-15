"""Observable app state and actions that persist shop-floor data."""

from dataclasses import asdict, replace
import logging
import uuid
from datetime import datetime

import flet as ft

import api
from entries import make_entry, shift_key, validate_draft
from models import Customer, EntryDraft, Job, Machine, Operation, Operator, Part, WorkSetup
from storage import Storage

log = logging.getLogger(f"app.{__name__}")


@ft.observable
class AppState:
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
            self.operators = saved["operators"]
            selected_operator = saved["active_operator_id"]
            self.active_operator_id = selected_operator if any(x.operator_id == selected_operator for x in self.operators) else None
            self.customers = saved["customers"]
            self.parts = saved["parts"]
            self.jobs = saved["jobs"]
            self.operations = saved["operations"]
            self.work_setups = saved["work_setups"]
            saved_active_id = saved["active_work_id"]
            today_shift = shift_key(datetime.now())
            shift_setups = [item for item in self.work_setups if item.shift_key == today_shift]
            self.active_work_id = saved_active_id if any(x.setup_id == saved_active_id for x in shift_setups) else (shift_setups[0].setup_id if shift_setups else "")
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
            raise ValueError("Choose your current operator before logging parts")
        return replace(draft, operator_id=str(self.active_operator_id))

    async def select_operator(self, operator_id: int):
        if not any(x.operator_id == operator_id for x in self.operators):
            raise ValueError("Choose a saved operator")
        await self._storage.save_active_operator(operator_id)
        self.active_operator_id = operator_id

    async def add_entry(self, draft: EntryDraft):
        entry = make_entry(self.operator_draft(draft))
        customer = next((x for x in self.customers if x.name == entry.customer_name), None)
        if not customer:
            raise ValueError("Choose a saved customer")
        entry = replace(entry, customer_id=customer.customer_id)
        job = next((item for item in self.jobs if item.job_number == entry.job_number), None)
        if not job or job.customer_name != entry.customer_name:
            raise ValueError("Choose a job that belongs to the selected customer")
        operation = next((item for item in self.operations if item.job_number == entry.job_number and item.operation_number == entry.operation_number), None)
        if not operation or entry.machine not in operation.machine_ids:
            raise ValueError("Choose an operation and one of its assigned machines")
        if not any(item.name.casefold() == entry.part_name.casefold() for item in self.parts):
            self.parts = sorted(
                [*self.parts, Part(entry.part_name, entry.customer_part_number, entry.part_revision_number, entry.modern_part_number)],
                key=lambda item: item.name.casefold(),
            )
            await self._save_catalogs()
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

    async def add_operator(self, operator_id: int, name: str):
        if any(item.operator_id == operator_id for item in self.operators):
            raise ValueError("That operator ID is already in the list")
        self.operators = sorted([*self.operators, Operator(operator_id, name.strip())], key=lambda x: x.operator_id)
        await self._save_catalogs()
        if self.sheets_token:
            await self.sync_catalogs()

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

    async def add_work_setup(self, draft: EntryDraft):
        draft = self.operator_draft(draft)
        errors = validate_draft(draft)
        if errors:
            raise ValueError(next(iter(errors.values())))
        job_number = int(draft.job_number)
        operation_number = int(draft.operation_number)
        machine_id = int(draft.machine)
        job = next((item for item in self.jobs if item.job_number == job_number), None)
        operation = next((item for item in self.operations if item.job_number == job_number and item.operation_number == operation_number), None)
        if not job or job.customer_name != draft.customer_name:
            raise ValueError("Choose a job that belongs to the selected customer")
        if not operation or machine_id not in operation.machine_ids:
            raise ValueError("Choose a machine assigned to this operation")
        setup = WorkSetup(
            setup_id=uuid.uuid4().hex,
            customer_name=draft.customer_name,
            job_number=job_number,
            operation_number=operation_number,
            machine=machine_id,
            part_name=draft.part_name.strip(),
            customer_part_number=draft.customer_part_number.strip() or None,
            part_revision_number=draft.part_revision_number.strip(),
            modern_part_number=int(draft.modern_part_number) if draft.modern_part_number.strip() else None,
            shift_key=shift_key(datetime.now()),
        )
        self.work_setups = [setup, *self.work_setups]
        self.active_work_id = setup.setup_id
        await self._storage.save_work_setups(self.work_setups, self.active_work_id)
        return setup

    async def select_work_setup(self, setup_id: str):
        if any(item.setup_id == setup_id for item in self.work_setups):
            self.active_work_id = setup_id
            await self._storage.save_work_setups(self.work_setups, self.active_work_id)

    async def remove_work_setup(self, setup_id: str):
        self.work_setups = [item for item in self.work_setups if item.setup_id != setup_id]
        if self.active_work_id == setup_id:
            today_shift = shift_key(datetime.now())
            current_setups = [item for item in self.work_setups if item.shift_key == today_shift]
            self.active_work_id = current_setups[0].setup_id if current_setups else ""
        await self._storage.save_work_setups(self.work_setups, self.active_work_id)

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
            remote_operators = [Operator(operator_id=int(x["operator_id"]), name=str(x.get("name") or "")) for x in remote.get("operators", []) if str(x.get("operator_id", "")).isdigit()]
            remote_parts = [
                Part(
                    name=str(x["name"]),
                    customer_part_number=str(x["customer_part_number"]) if x.get("customer_part_number") not in (None, "") else None,
                    revision=str(x.get("revision") or ""),
                    modern_part_number=int(x["modern_part_number"]) if x.get("modern_part_number") not in (None, "") else None,
                )
                for x in remote.get("parts", [])
                if x.get("name")
            ]
            customers_by_id = {x.customer_id: x for x in remote_customers}
            for item in self.customers:
                customers_by_id.setdefault(item.customer_id, item)
            operators_by_id = {x.operator_id: x for x in remote_operators}
            for item in self.operators:
                operators_by_id.setdefault(item.operator_id, item)
            self.customers = sorted(customers_by_id.values(), key=lambda x: x.name.casefold())
            self.operators = sorted(operators_by_id.values(), key=lambda x: x.operator_id)
            parts_by_name = {x.name.casefold(): x for x in remote_parts}
            for item in self.parts:
                parts_by_name.setdefault(item.name.casefold(), item)
            self.parts = sorted(parts_by_name.values(), key=lambda x: x.name.casefold())
            await self._save_catalogs()
            await api.sync_catalogs(self.sheets_url, self.sheets_token, self.catalog_payload())
            self.sync_message = "Customers and Operators synced with Google Sheets"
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
