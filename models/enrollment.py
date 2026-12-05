from odoo import models, fields, api, _
from odoo.exceptions import ValidationError, UserError


class SchoolEnrollment(models.Model):
    _name = "school.enrollment"
    _description = "School Enrollment"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "student_id"

    # --------------------------------------------------
    # constraints
    # --------------------------------------------------

    _enrollment_number_unique = models.Constraint(
        "unique(enrollment_number)",
        "The enrollment number must be unique!",
    )

    # --------------------------------------------------
    # Fields
    # --------------------------------------------------

    student_id = fields.Many2one(
        "school.student",
        string="Student",
        required=True,
        ondelete="restrict",
        index=True,
        tracking=True,
    )

    academic_year_id = fields.Many2one(
        "school.academic_year",
        string="Academic Year",
        required=True,
        ondelete="restrict",
        index=True,
        tracking=True,
    )

    grade_id = fields.Many2one(
        "school.class",
        string="Grade",
        required=True,
        ondelete="restrict",
        index=True,
    )

    section_id = fields.Many2one(
        "school.section",
        string="Section",
        required=True,
        ondelete="restrict",
        index=True,
        tracking=True,
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("confirmed", "Confirmed"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        tracking=True,
        required=True,
    )

    enrollment_number = fields.Char(
        string="Enrollment Number",
        required=True,
        copy=False,
        readonly=True,
        index=True,
        default="New",
        tracking=True,
        help="The unique number for the enrollment.",
    )

    # --------------------------------------------------
    # Sequence
    # --------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("enrollment_number", _("New")) == _("New"):
                number = self.env["ir.sequence"].next_by_code("school.enrollment")

                if not number:
                    raise UserError(
                        _(
                            "The enrollment sequence is not configured. "
                            "Please contact the administrator."
                        )
                    )

                vals["enrollment_number"] = number

        return super().create(vals_list)

    # --------------------------------------------------
    # Rule: Section must belong to selected grade/year
    # --------------------------------------------------

    @api.constrains("section_id", "grade_id", "academic_year_id")
    def _check_section_grade_consistency(self):
        for enrollment in self:
            if enrollment.section_id.class_id != enrollment.grade_id:
                raise ValidationError(
                    _("The selected section does not belong to the selected grade.")
                )

            if enrollment.academic_year_id != enrollment.section_id.academic_year_id:
                raise ValidationError(
                    _(
                        "The selected section does not belong to the selected academic year."
                    )
                )

    # --------------------------------------------------
    # Rule: Find duplicate enrollment
    # --------------------------------------------------

    def _find_duplicate_enrollment(self):
        self.ensure_one()

        return self.search(
            [
                ("student_id", "=", self.student_id.id),
                ("academic_year_id", "=", self.academic_year_id.id),
                ("state", "in", ["confirmed", "draft"]),
                ("id", "!=", self.id),
            ],
            limit=1,
        )

    # --------------------------------------------------
    # Rule: Prevent duplicate active enrollments
    # --------------------------------------------------

    @api.constrains("student_id", "academic_year_id", "state")
    def _check_student_enrollment(self):
        for enrollment in self:
            if enrollment.state not in ["draft", "confirmed"]:
                continue

            duplicate = enrollment._find_duplicate_enrollment()

            if duplicate:
                raise ValidationError(
                    _("The student is already enrolled in the selected academic year.")
                )

    # --------------------------------------------------
    # Shared eligibility validation
    # --------------------------------------------------

    def _check_enrollment_eligibility(self):
        for enrollment in self:
            # Rule 5: Section capacity
            if enrollment.section_id.is_full:
                raise ValidationError(_("The selected section is full."))

            # Rule 6: Academic year eligibility
            if (
                enrollment.academic_year_id.state != "open"
                or not enrollment.academic_year_id.active
            ):
                raise ValidationError(_("The academic year is closed or inactive."))

            # Rule 4: Duplicate enrollment
            duplicate = enrollment._find_duplicate_enrollment()

            if duplicate:
                raise ValidationError(
                    _("This student already has an enrollment for this academic year.")
                )

    # --------------------------------------------------
    # Confirm: Draft -> Confirmed
    # --------------------------------------------------

    def action_confirm(self):
        for enrollment in self:
            if enrollment.state != "draft":
                raise ValidationError(
                    _("Only enrollments in draft state can be confirmed.")
                )

            enrollment._check_enrollment_eligibility()

            enrollment.state = "confirmed"

    # --------------------------------------------------
    # Cancel: Confirmed -> Cancelled
    # --------------------------------------------------

    def action_cancel(self):
        for enrollment in self:
            if enrollment.state != "confirmed":
                raise ValidationError(
                    _("Only enrollments in confirmed state can be cancelled.")
                )

            enrollment.state = "cancelled"

    # --------------------------------------------------
    # Reset: Cancelled -> Draft
    # --------------------------------------------------

    def action_reset_to_draft(self):
        for enrollment in self:
            if enrollment.state != "cancelled":
                raise ValidationError(
                    _("Only enrollments in cancelled state can be reset to draft.")
                )

            enrollment._check_enrollment_eligibility()

            enrollment.state = "draft"
