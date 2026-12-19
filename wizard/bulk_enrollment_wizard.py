from odoo import models, fields, api
from odoo.exceptions import ValidationError


class BulkEnrollmentWizard(models.TransientModel):
    _name = "bulk.enrollment.wizard"
    _description = "Bulk Enrollment Wizard"

    # --------------------------------------------------
    # Fields
    # --------------------------------------------------
    students_ids = fields.Many2many(
        "school.student",
        string="Students",
        required=True,
    )

    academic_year_id = fields.Many2one(
        "school.academic_year",
        string="Academic Year",
        required=True,
    )

    grade_id = fields.Many2one(
        "school.class",
        string="Grade",
        required=True,
    )

    section_id = fields.Many2one(
        "school.section",
        string="Section",
        required=True,
    )

    # --------------------------------------------------
    # Default Values
    # --------------------------------------------------
    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        if "students_ids" in fields_list:
            active_ids = self.env.context.get("active_ids", [])
            res["students_ids"] = [(6, 0, active_ids)]
        return res

    # --------------------------------------------------
    # create button action
    # --------------------------------------------------
    def action_create_enrollments(self):
        self.ensure_one()
        if not self.students_ids:
            raise ValidationError("Please select at least one student.")

        vals_list = []
        for student in self.students_ids:
            vals_list.append(
                {
                    "student_id": student.id,
                    "academic_year_id": self.academic_year_id.id,
                    "grade_id": self.grade_id.id,
                    "section_id": self.section_id.id,
                }
            )

        enrollments = self.env["school.enrollment"].create(vals_list)
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": ("Success"),
                "message": ("%s enrollments have been created successfully.") % len(enrollments),
                "type": "success",
                "sticky": False,
                "next": {
                    "type": "ir.actions.act_window_close",
                },
            },
        }
