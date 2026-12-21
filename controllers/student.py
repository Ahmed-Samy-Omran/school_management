
from odoo import http
from odoo.http import request


class SchoolStudentAPI(http.Controller):

    # GET All Students
    @http.route(
        "/v1/api/students",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_students(self):
        students = request.env["school.student"].search([])

        students_data = students.read([
            "name",
            "admission_number",
            "gender",
            "date_of_birth",
            "email",
            "phone",
            "age",
            "section_id",
            "active",
        ])

        for student in students_data:
            section = student.get("section_id")
            if section:
                student["section_id"] = section[0]
                student["section_name"] = section[1]
            else:
                student["section_id"] = False
                student["section_name"] = False

        return request.make_json_response(students_data)

    # GET Student By ID
    @http.route(
        "/v1/api/students/<int:student_id>",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_student(self, student_id):
        student = request.env["school.student"].browse(student_id)

        if not student.exists():
            return request.make_json_response(
                {"error": "Student not found"},
                status=404,
            )

        student_data = student.read([
            "name",
            "admission_number",
            "gender",
            "date_of_birth",
            "email",
            "phone",
            "age",
            "section_id",
            "active",
        ])[0]

        section = student_data.get("section_id")

        if section:
            student_data["section_id"] = section[0]
            student_data["section_name"] = section[1]
        else:
            student_data["section_id"] = False
            student_data["section_name"] = False

        return request.make_json_response(student_data)
