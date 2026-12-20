"""Actions for saving, selecting, and removing reusable work setups."""

from dataclasses import replace
from datetime import datetime
import uuid

from entries import shift_key, validate_draft
from models import Customer, EntryDraft, Job, Machine, Operation, Part, WorkSetup


class WorkSetupActions:
    async def add_work_setup(self, draft: EntryDraft, setup_id: str | None = None):
        # Work setups are reusable job configurations, not production entries;
        # they can be created before an employee profile is configured.
        draft = replace(draft, operator_id=str(self.active_operator_id or 0))
        errors = validate_draft(draft)
        if errors:
            raise ValueError(next(iter(errors.values())))

        job_number = int(draft.job_number)
        operation_number = int(draft.operation_number)
        machine_id = int(draft.machine)
        customer = next((item for item in self.customers if item.name.casefold() == draft.customer_name.strip().casefold()), None)
        changed_catalogs = False
        if customer is None:
            customer = Customer(
                draft.customer_name.strip(),
                uuid.uuid5(uuid.NAMESPACE_URL, "parts-shift-log/customer/" + draft.customer_name.strip().casefold()).hex,
            )
            self.customers = sorted([*self.customers, customer], key=lambda item: item.name.casefold())
            changed_catalogs = True
        draft = replace(draft, customer_name=customer.name)

        job = next((item for item in self.jobs if item.job_number == job_number), None)
        if job and job.customer_name.casefold() != customer.name.casefold():
            raise ValueError("That job number is already linked to a different customer")
        if job is None:
            self.jobs = sorted([*self.jobs, Job(job_number, customer.name)], key=lambda item: item.job_number)
            changed_catalogs = True
        if not any(item.machine_id == machine_id for item in self.machines):
            self.machines = sorted([*self.machines, Machine(machine_id)], key=lambda item: item.machine_id)
            changed_catalogs = True
        operation = next((item for item in self.operations if item.job_number == job_number and item.operation_number == operation_number), None)
        if operation is None:
            self.operations = sorted([*self.operations, Operation(job_number, operation_number, (machine_id,))], key=lambda item: (item.job_number, item.operation_number))
            changed_catalogs = True
        elif machine_id not in operation.machine_ids:
            self.operations = [
                replace(item, machine_ids=tuple(sorted((*item.machine_ids, machine_id))))
                if item.job_number == job_number and item.operation_number == operation_number
                else item
                for item in self.operations
            ]
            changed_catalogs = True
        part_name = draft.part_name.strip()
        if part_name and not any(item.name.casefold() == part_name.casefold() for item in self.parts):
            self.parts = sorted(
                [*self.parts, Part(part_name, draft.customer_part_number.strip() or None, draft.part_revision_number.strip(), int(draft.modern_part_number) if draft.modern_part_number.strip() else None, int(draft.quantity))],
                key=lambda item: item.name.casefold(),
            )
            changed_catalogs = True

        existing = next((item for item in self.work_setups if item.setup_id == setup_id), None) if setup_id else None
        if setup_id and existing is None:
            raise ValueError("This saved work setup is no longer available")
        setup = WorkSetup(
            setup_id=existing.setup_id if existing else uuid.uuid4().hex,
            customer_name=draft.customer_name,
            job_number=job_number,
            operation_number=operation_number,
            machine=machine_id,
            part_name=draft.part_name.strip(),
            customer_part_number=draft.customer_part_number.strip() or None,
            part_revision_number=draft.part_revision_number.strip(),
            modern_part_number=int(draft.modern_part_number) if draft.modern_part_number.strip() else None,
            shift_key=existing.shift_key if existing else shift_key(datetime.now()),
        )
        if changed_catalogs:
            await self._save_catalogs()
            if self.sheets_token:
                await self.sync_catalogs()
        if existing:
            self.work_setups = [setup if item.setup_id == setup_id else item for item in self.work_setups]
        else:
            self.work_setups = [setup, *self.work_setups]
        self.active_work_id = setup.setup_id
        await self._storage.save_work_setups(self.work_setups, self.active_work_id)
        return setup

    async def select_work_setup(self, setup_id: str):
        setup = next((item for item in self.work_setups if item.setup_id == setup_id), None)
        if setup is None:
            return
        current_shift = shift_key(datetime.now())
        if setup.shift_key != current_shift:
            setup = replace(setup, shift_key=current_shift)
            self.work_setups = [setup if item.setup_id == setup_id else item for item in self.work_setups]
        self.active_work_id = setup_id
        await self._storage.save_work_setups(self.work_setups, self.active_work_id)

    async def remove_work_from_shift(self, setup_id: str):
        setup = next((item for item in self.work_setups if item.setup_id == setup_id), None)
        if setup is None:
            return
        self.work_setups = [
            replace(item, shift_key="") if item.setup_id == setup_id else item
            for item in self.work_setups
        ]
        if self.active_work_id == setup_id:
            today_shift = shift_key(datetime.now())
            current_setups = [item for item in self.work_setups if item.shift_key == today_shift]
            self.active_work_id = current_setups[0].setup_id if current_setups else ""
        await self._storage.save_work_setups(self.work_setups, self.active_work_id)

    async def delete_saved_work_setup(self, setup_id: str):
        self.work_setups = [item for item in self.work_setups if item.setup_id != setup_id]
        if self.active_work_id == setup_id:
            today_shift = shift_key(datetime.now())
            current_setups = [item for item in self.work_setups if item.shift_key == today_shift]
            self.active_work_id = current_setups[0].setup_id if current_setups else ""
        await self._storage.save_work_setups(self.work_setups, self.active_work_id)
