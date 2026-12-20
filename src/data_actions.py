"""Actions for editing saved production records and synchronized part catalogs."""

from dataclasses import asdict, replace
import logging

import api
from models import Customer, Job, Machine, Operation, Part

log = logging.getLogger(f"app.{__name__}")


class DataActions:
    async def set_part_default_quantity(self, part_name: str, quantity: int):
        if quantity < 1:
            raise ValueError("Quantity must be greater than zero")
        part = next((item for item in self.parts if item.name.casefold() == part_name.casefold()), None)
        if part is None or part.default_quantity == quantity:
            return
        self.parts = [replace(item, default_quantity=quantity) if item.name.casefold() == part_name.casefold() else item for item in self.parts]
        await self._save_catalogs()

    async def delete_entry(self, entry_id: str) -> bool:
        if not any(item.id == entry_id for item in self.entries):
            raise ValueError("This production entry is no longer available")
        self.entries = [item for item in self.entries if item.id != entry_id]
        await self._storage.save_entries(self.entries)
        if self.sheets_token:
            try:
                await api.delete_entry(self.sheets_url, self.sheets_token, entry_id)
                self.sync_message = "Production entry deleted locally and from Google Sheets"
                return True
            except api.SheetsError as exc:
                log.exception("Google Sheets entry deletion failed; local deletion was retained")
                self.sync_message = f"Deleted locally; Sheets sync failed: {exc}"
                return False
        self.sync_message = "Production entry deleted on this device"
        return True

    async def update_entry(self, entry_id: str, quantity: str, quality: str, extra_info: str) -> bool:
        entry = next((item for item in self.entries if item.id == entry_id), None)
        if entry is None:
            raise ValueError("This production entry is no longer available")
        if not str(quantity).strip().isdigit() or int(quantity) < 1:
            raise ValueError("Quantity must be a whole number greater than zero")
        if quality not in ("Good", "Bad", "Scrap", "Porosity"):
            raise ValueError("Choose a valid quality result")

        updated = replace(entry, quantity=int(quantity), quality=quality, extra_info=extra_info.strip())
        self.entries = [updated if item.id == entry_id else item for item in self.entries]
        await self._storage.save_entries(self.entries)
        return await self.push_entry_update(entry_id)

    async def push_entry_update(self, entry_id: str) -> bool:
        entry = next((item for item in self.entries if item.id == entry_id), None)
        if entry is None:
            self.sync_message = "This production entry is no longer available"
            return False
        if not self.sheets_token:
            self.sync_message = "Saved on this device; add the shared token in Settings → Sync to send it to Google Sheets"
            return False
        try:
            await api.update_entry(self.sheets_url, self.sheets_token, asdict(entry))
            self.sync_message = "Production entry saved locally and updated in Google Sheets"
            return True
        except api.SheetsError as exc:
            log.exception("Google Sheets entry update failed; local edit was retained")
            self.sync_message = f"Saved locally; Sheets sync failed: {exc}"
            return False

    async def update_customer(self, original_name: str, name: str) -> None:
        name = name.strip()
        if not name:
            raise ValueError("Customer name is required")
        if any(x.name.casefold() == name.casefold() and x.name.casefold() != original_name.casefold() for x in self.customers):
            raise ValueError("That customer already exists")
        customer = next((x for x in self.customers if x.name == original_name), None)
        if customer is None:
            raise ValueError("This customer is no longer available")
        self.customers = sorted([Customer(name, customer.customer_id) if x.name == original_name else x for x in self.customers], key=lambda x: x.name.casefold())
        self.jobs = [Job(x.job_number, name) if x.customer_name == original_name else x for x in self.jobs]
        await self._save_catalogs()
        await self._sync_catalog_data()

    async def delete_customer(self, name: str) -> None:
        if not any(x.name == name for x in self.customers):
            raise ValueError("This customer is no longer available")
        removed_jobs = {x.job_number for x in self.jobs if x.customer_name == name}
        self.customers = [x for x in self.customers if x.name != name]
        self.jobs = [x for x in self.jobs if x.customer_name != name]
        self.operations = [x for x in self.operations if x.job_number not in removed_jobs]
        await self._save_catalogs()
        await self._sync_catalog_data()

    async def update_machine(self, original_id: int, machine_id: int, name: str) -> None:
        if not any(x.machine_id == original_id for x in self.machines):
            raise ValueError("This machine is no longer available")
        if machine_id != original_id and any(x.machine_id == machine_id for x in self.machines):
            raise ValueError("That machine ID is already in the list")
        self.machines = sorted([Machine(machine_id, name.strip()) if x.machine_id == original_id else x for x in self.machines], key=lambda x: x.machine_id)
        if machine_id != original_id:
            self.operations = [Operation(x.job_number, x.operation_number, tuple(sorted(machine_id if y == original_id else y for y in x.machine_ids))) for x in self.operations]
        await self._save_catalogs()

    async def delete_machine(self, machine_id: int) -> None:
        self.machines = [x for x in self.machines if x.machine_id != machine_id]
        self.operations = [Operation(x.job_number, x.operation_number, tuple(y for y in x.machine_ids if y != machine_id)) for x in self.operations if any(y != machine_id for y in x.machine_ids)]
        await self._save_catalogs()

    async def update_job(self, original_number: int, job_number: int, customer_name: str) -> None:
        if not any(x.name == customer_name for x in self.customers):
            raise ValueError("Choose a customer from the saved customer list")
        if not any(x.job_number == original_number for x in self.jobs):
            raise ValueError("This job is no longer available")
        if job_number != original_number and any(x.job_number == job_number for x in self.jobs):
            raise ValueError("That job number is already in the list")
        self.jobs = sorted([Job(job_number, customer_name) if x.job_number == original_number else x for x in self.jobs], key=lambda x: x.job_number)
        if job_number != original_number:
            self.operations = [Operation(job_number, x.operation_number, x.machine_ids) if x.job_number == original_number else x for x in self.operations]
        await self._save_catalogs()

    async def delete_job(self, job_number: int) -> None:
        self.jobs = [x for x in self.jobs if x.job_number != job_number]
        self.operations = [x for x in self.operations if x.job_number != job_number]
        await self._save_catalogs()

    async def update_operation(self, original_job: int, original_number: int, job_number: int, operation_number: int, machine_ids: tuple[int, ...]) -> None:
        if not machine_ids:
            raise ValueError("Choose at least one machine for this operation")
        if not any(x.job_number == job_number for x in self.jobs):
            raise ValueError("Choose a saved job")
        if any(x.job_number == job_number and x.operation_number == operation_number and (x.job_number, x.operation_number) != (original_job, original_number) for x in self.operations):
            raise ValueError("That operation number already exists for this job")
        found = any(x.job_number == original_job and x.operation_number == original_number for x in self.operations)
        if not found:
            raise ValueError("This operation is no longer available")
        self.operations = sorted([Operation(job_number, operation_number, tuple(sorted(set(machine_ids)))) if (x.job_number, x.operation_number) == (original_job, original_number) else x for x in self.operations], key=lambda x: (x.job_number, x.operation_number))
        await self._save_catalogs()

    async def delete_operation(self, job_number: int, operation_number: int) -> None:
        self.operations = [x for x in self.operations if (x.job_number, x.operation_number) != (job_number, operation_number)]
        await self._save_catalogs()

    async def delete_part(self, name: str) -> None:
        if not any(x.name == name for x in self.parts):
            raise ValueError("This part is no longer available")
        self.parts = [x for x in self.parts if x.name != name]
        await self._save_catalogs()
        await self._sync_catalog_data()

    async def _sync_catalog_data(self) -> None:
        if not self.sheets_token:
            self.sync_message = "Saved on this device; add the shared token in Settings → Sync to send it to Google Sheets"
            return
        try:
            await api.sync_catalogs(self.sheets_url, self.sheets_token, self.catalog_payload())
            self.sync_message = "Catalog changes synced with Google Sheets"
        except api.SheetsError as exc:
            log.exception("Google Sheets catalog sync failed; local change was retained")
            self.sync_message = f"Saved locally; Sheets sync failed: {exc}"

    async def update_part(self, original_name: str, updated_part: Part) -> bool:
        current_part = next((item for item in self.parts if item.name == original_name), None)
        updated_part = Part(
            name=updated_part.name.strip(),
            customer_part_number=updated_part.customer_part_number.strip() or None,
            revision=updated_part.revision.strip(),
            modern_part_number=updated_part.modern_part_number,
            default_quantity=current_part.default_quantity if current_part else updated_part.default_quantity,
        )
        if not updated_part.name:
            raise ValueError("Part name is required")
        if updated_part.modern_part_number is not None and updated_part.modern_part_number < 0:
            raise ValueError("Modern part number must be zero or greater")
        if any(
            item.name.casefold() == updated_part.name.casefold() and item.name.casefold() != original_name.casefold()
            for item in self.parts
        ):
            raise ValueError("A part with that name already exists")
        if not any(item.name == original_name for item in self.parts):
            raise ValueError("This part is no longer available")

        self.parts = sorted(
            [updated_part if item.name == original_name else item for item in self.parts],
            key=lambda item: item.name.casefold(),
        )
        await self._save_catalogs()
        if not self.sheets_token:
            self.sync_message = "Part saved on this device; add the shared token in Settings → Sync to send it to Google Sheets"
            return False
        try:
            remote = await api.pull_catalogs(self.sheets_url, self.sheets_token)
            remote_customers = [
                Customer(name=str(item["name"]), customer_id=str(item["customer_id"]))
                for item in remote.get("customers", [])
                if item.get("name") and item.get("customer_id")
            ]
            customers_by_id = {item.customer_id: item for item in remote_customers}
            for item in self.customers:
                customers_by_id.setdefault(item.customer_id, item)
            self.customers = sorted(customers_by_id.values(), key=lambda item: item.name.casefold())

            remote_parts = [
                Part(
                    name=str(item["name"]),
                    customer_part_number=str(item["customer_part_number"]) if item.get("customer_part_number") not in (None, "") else None,
                    revision=str(item.get("revision") or ""),
                    modern_part_number=int(item["modern_part_number"]) if item.get("modern_part_number") not in (None, "") else None,
                    default_quantity=int(item.get("default_quantity") or next((local.default_quantity for local in self.parts if local.name.casefold() == str(item.get("name", "")).casefold()), 1)),
                )
                for item in remote.get("parts", [])
                if item.get("name")
            ]
            parts_by_name = {item.name.casefold(): item for item in remote_parts}
            if original_name.casefold() != updated_part.name.casefold():
                parts_by_name.pop(original_name.casefold(), None)
            for item in self.parts:
                parts_by_name.setdefault(item.name.casefold(), item)
            parts_by_name[updated_part.name.casefold()] = updated_part
            self.parts = sorted(parts_by_name.values(), key=lambda item: item.name.casefold())

            await self._save_catalogs()
            await api.sync_catalogs(self.sheets_url, self.sheets_token, self.catalog_payload())
            self.sync_message = "Part catalog changes synced with Google Sheets"
            return True
        except (api.SheetsError, ValueError, KeyError, TypeError) as exc:
            log.exception("Google Sheets part update failed; local edit was retained")
            self.sync_message = f"Saved locally; Sheets sync failed: {exc}"
            return False
