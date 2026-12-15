import unittest

from entries import make_entry, validate_draft
from models import EntryDraft


class CustomerPartNumberTests(unittest.TestCase):
    def test_customer_part_number_accepts_text_and_preserves_leading_zeroes(self):
        draft = EntryDraft(
            machine="1",
            operator_id="2",
            operation_number="3",
            customer_name="Acme",
            customer_part_number="00A-12",
            part_name="Widget",
            job_number="4",
        )

        self.assertNotIn("customer_part_number", validate_draft(draft))
        self.assertEqual(make_entry(draft).customer_part_number, "00A-12")


if __name__ == "__main__":
    unittest.main()
