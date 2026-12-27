
from psycopg2 import IntegrityError

from odoo import http
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.http import request


class SchoolStudentAPI(http.Controller):
    MAX_PAGE_SIZE = 100
    # ==================================================
    # GET ALL STUDENTS
    # ==================================================

    @http.route(
        "/v1/api/students",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_students(self):

        # 1. Read Query Parameters
        try:
            limit = int(request.httprequest.args.get("limit", 10))
            offset = int(request.httprequest.args.get("offset", 0))
        except ValueError:
            return self._error_response(
                error="Invalid limit or offset value. They must be integers.",
                status=400,
            )

        # 2. Validate Parameters
        if limit <= 0 or offset < 0:
            return self._error_response(
                error="limit must be greater than zero and offset must be non-negative.",
                status=400,
            )
        if limit > self.MAX_PAGE_SIZE:
            return self._error_response(
                error=f"Limit cannot exceed {self.MAX_PAGE_SIZE}.",
                status=400,
            )
        # 3. Count Total Students
        total_students = request.env["school.student"].search_count([])

        # 4. Search for all students
        students = request.env["school.student"].search(
            [], limit=limit, offset=offset, order="id asc",
        )

        has_more = offset + limit < total_students

        # Read the required fields
        students_data = students.read(
            [
                "name",
                "admission_number",
                "gender",
                "date_of_birth",
                "email",
                "phone",
                "age",
                "section_id",
                "active",
            ],
        )

        # Convert Many2one section_id into JSON-friendly values
        for student in students_data:
            section = student.get("section_id")

            if section:
                student["section_id"] = section[0]
                student["section_name"] = section[1]
            else:
                student["section_id"] = False
                student["section_name"] = False

        # Return all students as JSON
        return self._success_response(
            data=students_data,
            pagination={
                "limit": limit,
                "offset": offset,
                "total": total_students,
                "count": len(students_data),
                "has_more": has_more,
            },
            message="Students retrieved successfully.",
            status=200,
        )

    # ==================================================
    # GET STUDENT BY ID
    # ==================================================

    @http.route(
        "/v1/api/students/<int:student_id>",
        type="http",
        auth="user",
        methods=["GET"],
    )
    def get_student(self, student_id):

        # Search for the student using the provided ID
        student = request.env["school.student"].browse(student_id)

        # Check whether the student exists
        if not student.exists():
            return self._error_response(
                error="Student not found",
                status=404,
            )

        # Read student data
        student_data = student.read(
            [
                "name",
                "admission_number",
                "gender",
                "date_of_birth",
                "email",
                "phone",
                "age",
                "section_id",
                "active",
            ],
        )[0]

        # Convert Many2one section_id into JSON-friendly values
        section = student_data.get("section_id")

        if section:
            student_data["section_id"] = section[0]
            student_data["section_name"] = section[1]
        else:
            student_data["section_id"] = False
            student_data["section_name"] = False

        # Return the student as JSON
        return self._success_response(
            data=student_data,
            message="Student retrieved successfully.",
            status=200,
            pagination=None,
        )

    # ==================================================
    # POST - CREATE NEW STUDENT
    # ==================================================

    @http.route(
        "/v1/api/students",
        type="http",
        auth="user",
        methods=["POST"],
        csrf=False,  # Temporary for local Postman testing; review before production
    )
    def create_student(self):

        # --------------------------------------------------
        # 1. Read Request Body
        # --------------------------------------------------

        data = request.get_json_data()

        # --------------------------------------------------
        # 2. Validate Request Body
        # --------------------------------------------------

        # Ensure the request body is a JSON object (Python Dictionary)
        if not isinstance(data, dict):
            return self._error_response(
                error="Invalid request body. Expected a JSON object.",
                status=400,
            )

        # --------------------------------------------------
        # 3. Validate Allowed Fields
        # --------------------------------------------------

        # Define the fields accepted by this API
        allowed_fields = {
            "name",
            "admission_number",
            "gender",
            "email",
            "phone",
            "section_id",
        }

        # Find fields that are not allowed
        unknown_fields = set(data.keys()) - allowed_fields

        if unknown_fields:
            return self._error_response(
                error="Unknown fields in request body.",
                status=400,
                details={"fields": sorted(unknown_fields)},
            )

        # --------------------------------------------------
        # 4. Extract Request Values
        # --------------------------------------------------

        name = data.get("name")
        admission_number = data.get("admission_number")
        gender = data.get("gender")
        email = data.get("email")
        phone = data.get("phone")
        section_id = data.get("section_id")

        # --------------------------------------------------
        # 5. Validate Required Fields
        # --------------------------------------------------

        # Validate student name
        if not isinstance(name, str) or not name.strip():
            return self._error_response(
                error="The 'name' field is required and must be a non-empty string.",
                status=400,
            )

        # Validate admission number
        if not isinstance(admission_number, str) or not admission_number.strip():
            return self._error_response(
                error="The 'admission_number' field is required and must be a non-empty string.",
                status=400,
            )

        # --------------------------------------------------
        # 6. Validate Gender
        # --------------------------------------------------

        allowed_genders = ["male", "female"]

        if gender is not None:
            # Ensure gender is a string
            if not isinstance(gender, str):
                return self._error_response(
                    error="Gender must be a string.",
                    status=400,
                )

            gender = gender.strip()

            # Ensure gender has an allowed value
            if gender and gender not in allowed_genders:
                return self._error_response(
                    error=f"Invalid gender value. Allowed values are: {', '.join(allowed_genders)}",
                    status=400,
                )

        # --------------------------------------------------
        # 7. Validate Optional Fields
        # --------------------------------------------------

        # Email must be a string if provided
        if email is not None and not isinstance(email, str):
            return self._error_response(
                error="Email must be a string.",
                status=400,
            )

        # Phone must be a string if provided
        if phone is not None and not isinstance(phone, str):
            return self._error_response(
                error="Phone must be a string.",
                status=400,
            )

        # --------------------------------------------------
        # 8. Validate Section ID Type
        # --------------------------------------------------

        # Ensure section_id is an integer (not a boolean or string)
        if type(section_id) is not int:
            return self._error_response(
                error="The 'section_id' field must be an integer.",
                status=400,
            )

        # --------------------------------------------------
        # 9. Validate Section Existence
        # --------------------------------------------------

        section = request.env["school.section"].browse(section_id)

        if not section.exists():
            return self._error_response(
                error="The specified section_id does not exist.",
                status=400,
            )

        # --------------------------------------------------
        # 10. Prepare Validated Values
        # --------------------------------------------------

        # Build a dictionary containing clean, validated values
        vals = {
            "name": name.strip(),
            "admission_number": admission_number.strip(),
            "gender": gender or False,
            "email": email.strip() if email else False,
            "phone": phone.strip() if phone else False,
            "section_id": section.id,
        }

        # --------------------------------------------------
        # 11. Create Student with Error Handling
        # --------------------------------------------------
        try:
            with (
                request.env.cr.savepoint()
            ):  # Use a savepoint to handle potential database constraint violations
                student = request.env["school.student"].create(vals)
        except ValidationError as e:
            return self._error_response(
                error=str(e),
                status=400,
            )

        except AccessError:
            return self._error_response(
                error="You do not have permission to create students.",
                status=403,
            )

        except UserError as e:
            return self._error_response(
                error=str(e),
                status=400,
            )
        except IntegrityError:
            return self._error_response(
                error="The admission number already exists.",
                status=409,
            )

        # --------------------------------------------------
        # 12. Read Created Student
        # --------------------------------------------------

        student_data = student.read(
            [
                "name",
                "admission_number",
                "gender",
                "date_of_birth",
                "email",
                "phone",
                "age",
                "section_id",
                "active",
            ],
        )[0]

        # --------------------------------------------------
        # 13. Convert Many2one Field
        # --------------------------------------------------

        section = student_data.get("section_id")

        if section:
            student_data["section_id"] = section[0]
            student_data["section_name"] = section[1]
        else:
            student_data["section_id"] = False
            student_data["section_name"] = False

        # --------------------------------------------------
        # 14. Return Created Student
        # --------------------------------------------------

        return self._success_response(
            data=student_data,
            message="Student created successfully.",
            status=201,
            pagination=None,
        )

    # ==================================================
    # PUT - UPDATE STUDENT BY ID
    # ==================================================

    @http.route(
        "/v1/api/students/<int:student_id>",
        type="http",
        auth="user",
        methods=["PUT"],
        csrf=False,  # Temporary for local testing
    )
    def update_student(self, student_id):

        # --------------------------------------------------
        # 1. Find Student
        # --------------------------------------------------

        student = request.env["school.student"].browse(student_id)

        # --------------------------------------------------
        # 2. Validate Student Existence
        # --------------------------------------------------

        if not student.exists():
            return self._error_response(
                error="Student not found",
                status=404,
            )

        # --------------------------------------------------
        # 3. Read Request Body
        # --------------------------------------------------

        data = request.get_json_data()

        # --------------------------------------------------
        # 4. Validate Request Body
        # --------------------------------------------------

        if not isinstance(data, dict):
            return self._error_response(
                error="Invalid request body. Expected a JSON object.",
                status=400,
            )

        # --------------------------------------------------
        # 5. Validate Allowed Fields
        # --------------------------------------------------

        allowed_fields = {
            "name",
            "admission_number",
            "gender",
            "email",
            "phone",
            "section_id",
        }

        unknown_fields = set(data.keys()) - allowed_fields

        if unknown_fields:
            return self._error_response(
                error="Unknown fields in request body.",
                status=400,
                details={"fields": sorted(unknown_fields)},
            )

        # --------------------------------------------------
        # 6. Extract Request Values
        # --------------------------------------------------

        name = data.get("name")
        admission_number = data.get("admission_number")
        gender = data.get("gender")
        email = data.get("email")
        phone = data.get("phone")
        section_id = data.get("section_id")

        # --------------------------------------------------
        # 7. Validate Required Fields
        # --------------------------------------------------

        if not isinstance(name, str) or not name.strip():
            return self._error_response(
                error="The 'name' field is required and must be a non-empty string.",
                status=400,
            )

        if not isinstance(admission_number, str) or not admission_number.strip():
            return self._error_response(
                error="The 'admission_number' field is required and must be a non-empty string.",
                status=400,
            )

        # --------------------------------------------------
        # 8. Validate Section ID Type
        # --------------------------------------------------

        if type(section_id) is not int:
            return self._error_response(
                error="The 'section_id' field must be an integer.",
                status=400,
            )

        # --------------------------------------------------
        # 9. Validate Section Existence
        # --------------------------------------------------

        section = request.env["school.section"].browse(section_id)

        if not section.exists():
            return self._error_response(
                error="The specified section_id does not exist.",
                status=400,
            )

        # --------------------------------------------------
        # 10. Validate Gender
        # --------------------------------------------------

        allowed_genders = ["male", "female"]

        if gender is not None:
            if not isinstance(gender, str):
                return self._error_response(
                    error="Gender must be a string.",
                    status=400,
                )

            gender = gender.strip()

            if gender and gender not in allowed_genders:
                return self._error_response(
                    error=f"Invalid gender value. Allowed values are: {', '.join(allowed_genders)}",
                    status=400,
                )

        # --------------------------------------------------
        # 11. Validate Optional Fields
        # --------------------------------------------------

        if email is not None and not isinstance(email, str):
            return self._error_response(
                error="Email must be a string.",
                status=400,
            )

        if phone is not None and not isinstance(phone, str):
            return self._error_response(
                error="Phone must be a string.",
                status=400,
            )

        # --------------------------------------------------
        # 12. Prepare Validated Values
        # --------------------------------------------------

        vals = {
            "name": name.strip(),
            "admission_number": admission_number.strip(),
            "gender": gender or False,
            "email": email.strip() if email else False,
            "phone": phone.strip() if phone else False,
            "section_id": section.id,
        }

        # --------------------------------------------------
        # 13. Update Student with Error Handling
        # --------------------------------------------------

        try:
            with request.env.cr.savepoint():
                student.write(vals)

        except IntegrityError:
            return self._error_response(
                error="The admission number already exists.",
                status=409,
            )

        except ValidationError as e:
            return self._error_response(
                error=str(e),
                status=400,
            )

        except AccessError:
            return self._error_response(
                error="You do not have permission to update students.",
                status=403,
            )

        except UserError as e:
            return self._error_response(
                error=str(e),
                status=400,
            )

        # --------------------------------------------------
        # 14. Read Updated Student
        # --------------------------------------------------

        student_data = student.read(
            [
                "name",
                "admission_number",
                "gender",
                "date_of_birth",
                "email",
                "phone",
                "age",
                "section_id",
                "active",
            ],
        )[0]

        # --------------------------------------------------
        # 15. Convert Many2one Field
        # --------------------------------------------------

        section_data = student_data.get("section_id")

        if section_data:
            student_data["section_id"] = section_data[0]
            student_data["section_name"] = section_data[1]
        else:
            student_data["section_id"] = False
            student_data["section_name"] = False

        # --------------------------------------------------
        # 16. Return Updated Student
        # --------------------------------------------------

        return self._success_response(
            data=student_data,
            message="Student updated successfully.",
            status=200,
            pagination=None,
        )

    @http.route(
        "/v1/api/students/<int:student_id>",
        type="http",
        auth="user",
        methods=["DELETE"],
        csrf=False,
    )
    def delete_student(self, student_id):

        # 1. Find Student
        student = request.env["school.student"].browse(student_id)

        # 2. Validate Student Existence
        if not student.exists():
            return self._error_response(
                error="Student not found",
                status=404,
            )

        # 3. Delete Student with Error Handling
        try:
            with request.env.cr.savepoint():
                student.unlink()

        except AccessError:
            return self._error_response(
                error="You do not have permission to delete this student.",
                status=403,
            )

        except UserError as e:
            return self._error_response(
                error=str(e),
                status=400,
            )

        except IntegrityError:
            return self._error_response(
                error="Cannot delete this student because it is linked to other records.",
                status=409,
            )

        # 4. Return Success Response
        return self._success_response(
            data=None,
            message="Student deleted successfully.",
            status=200,
            pagination=None,
        )

    def _success_response(self, data=None, message=None, status=200, pagination=None):
        return request.make_json_response(
            {
                "success": True,
                "data": data,
                "error": None,
                "message": message,
                "pagination": pagination,
            },
            status=status,
        )

    def _error_response(self, error, status=400, message=None, details=None):
        return request.make_json_response(
            {
                "success": False,
                "data": None,
                "error": {
                    "message": error,
                    "details": details,
                },
                "message": message,
            },
            status=status,
        )
