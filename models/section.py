from odoo import api, fields, models
from odoo.exceptions import ValidationError


class SchoolSection(models.Model):
    _name = "school.section"
    _description = "School Section"
    _order = "code desc, name"

    _code_unique = models.Constraint("unique(code)", "The code must be unique!")
    _section_name_unique = models.Constraint(
        "unique(name, class_id, academic_year_id)", "The section name must be unique!"
    )
    name = fields.Char(string="Section Name", required=True, index=True)
    code = fields.Char(required=True, index=True, copy=False, string="Section Code")
    capacity = fields.Integer(
        string="Capacity", required=True, default=30
    )  # Maximum number of students
    student_count = fields.Integer(
        string="Student Count", compute="_compute_student_count"
    )
    available_seats = fields.Integer(
        string="Available Seats", compute="_compute_available_seats"
    )
    # Stored so search filters can use it in domains (computed fields need store=True).
    is_full = fields.Boolean(string="Is Full", compute="_compute_is_full", store=True)
    enrollment_count = fields.Integer(
        string="Enrollments", compute="_compute_enrollment_count"
    )
    active = fields.Boolean(string="Active", default=True)

    class_id = fields.Many2one(
        "school.class", string="Class", required=True, ondelete="restrict", index=True
    )

    display_name = fields.Char(string="Display Name", compute="_compute_display_name")
    capacity_status = fields.Selection(
        [
            ("available", "Available"),
            ("nearly_full", "Nearly Full"),
            ("full", "Full"),
        ],
        default="available",
        string="Capacity Status",
        compute="_compute_capacity_status",
    )

    academic_year_id = fields.Many2one(
        "school.academic_year",
        string="Academic Year",
        required=True,
        ondelete="restrict",
        index=True,
    )
    # many section to one teacher
    class_teacher_id = fields.Many2one(
        "school.teacher",
        string="Class Teacher",
        ondelete="restrict",
        index=True,
    )

    student_ids = fields.One2many("school.student", "section_id", string="Students")
    enrollment_ids = fields.One2many(
        "school.enrollment", "section_id", string="Enrollments"
    )

    # Open the enrollments that belong to this section.
    def action_open_enrollments(self):
        self.ensure_one()
        return {
            "name": "Enrollments",
            "type": "ir.actions.act_window",
            "res_model": "school.enrollment",
            "view_mode": "list,form",
            "domain": [("section_id", "=", self.id)],
            "context": {"default_section_id": self.id},
        }

    @api.constrains("capacity", "student_ids", "enrollment_ids")
    def _check_capacity(self):
        for section in self:
            if section.capacity <= 0:
                raise ValidationError("Capacity must be greater than zero.")
            if section.student_count > section.capacity:
                raise ValidationError(
                    "The section cannot contain more students than its capacity."
                )

    # compute the number of available seats based on capacity and student count
    @api.depends("capacity", "enrollment_ids.state")
    def _compute_available_seats(self):
        for section in self:
            section.available_seats = max(section.capacity - section.student_count, 0)

    # compute whether the section is full based on capacity and student count
    @api.depends("capacity", "enrollment_ids.state")
    def _compute_is_full(self):
        for section in self:
            section.is_full = section.student_count >= section.capacity

    # compute the total number of enrollments recorded for the section
    @api.depends("enrollment_ids")
    def _compute_enrollment_count(self):
        for section in self:
            section.enrollment_count = len(section.enrollment_ids)

    # compute the number of students in the section based on confirmed enrollments
    @api.depends("enrollment_ids.state")
    def _compute_student_count(self):
        for section in self:
            confirmed_enrollments = section.enrollment_ids.filtered(
                lambda enrollment: enrollment.state == "confirmed"
            )
            section.student_count = len(confirmed_enrollments)

    @api.depends("name", "class_id.name", "academic_year_id.name")
    def _compute_display_name(self):
        for section in self:
            section.display_name = f"{section.name} / {section.class_id.name} / {section.academic_year_id.name}"

    @api.depends("capacity", "student_count")
    def _compute_capacity_status(self):
        for section in self:
            if section.capacity == 0:
                section.capacity_status = "available"
                continue

            percentage = (section.student_count / section.capacity) * 100

            if percentage >= 100:
                section.capacity_status = "full"
            elif percentage >= 90:
                section.capacity_status = "nearly_full"
            else:
                section.capacity_status = "available"
