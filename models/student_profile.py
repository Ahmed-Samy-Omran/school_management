import re

from odoo import models, fields, api
from odoo.exceptions import ValidationError, UserError


class SchoolStudentProfile(models.Model):
    _inherit = "school.student"
    _description = "School Student Profile"

    # --------------------------------------------------
    # constraints
    # --------------------------------------------------

    @api.constrains("admission_date", "date_of_birth")
    def _check_date(self):
        for student in self:
            today = fields.Date.today()
            if student.admission_date and student.admission_date > today:
                raise ValidationError("Admission date cannot be in the future.")

            if student.date_of_birth and student.date_of_birth > today:
                raise ValidationError("Date of birth cannot be in the future.")
            if (
                student.admission_date
                and student.date_of_birth
                and student.admission_date < student.date_of_birth
            ):
                raise ValidationError("Admission date cannot be before date of birth.")

    _national_id_unique = models.Constraint(
        "unique(national_id)", "The national ID must be unique!"
    )

    # --------------------------------------------------
    # FIELDS
    # --------------Login details sa------------------------------------

    middle_name = fields.Char(string="Middle Name")
    nationality = fields.Char(string="Nationality")
    national_id = fields.Char(string="National ID")
    blood_group = fields.Selection(
        [
            ("A+", "A+"),
            ("A-", "A-"),
            ("B+", "B+"),
            ("B-", "B-"),
            ("AB+", "AB+"),
            ("AB-", "AB-"),
            ("O+", "O+"),
            ("O-", "O-"),
        ],
        string="Blood Group",
    )
    address = fields.Text(string="Address")
    city = fields.Char(string="City")
    postal_code = fields.Char(string="Postal Code")
    emergency_contact_name = fields.Char(string="Emergency Contact Name")
    emergency_contact_phone = fields.Char(string="Emergency Contact Phone")
    admission_date = fields.Date(string="Admission Date")
    previous_school = fields.Char(string="Previous School")
    notes = fields.Text(string="Notes")

  # Step 1: Normalize the national ID
    @api.model
    def _normalize_national_id(self, vals):
        vals = vals.copy()

        if "national_id" in vals:
            national_id = vals["national_id"]

            if national_id:
                vals["national_id"] = national_id.strip() or False
            else:
                vals["national_id"] = False

        return vals

    # Step 2: Normalize before creating records
    @api.model_create_multi
    def create(self, vals_list):
        normalized_vals_list = [
            self._normalize_national_id(vals)
            for vals in vals_list
        ]

        return super().create(normalized_vals_list)

    # Step 3: Normalize before updating records
    def write(self, vals):
        normalized_vals = self._normalize_national_id(vals)

        return super().write(normalized_vals)