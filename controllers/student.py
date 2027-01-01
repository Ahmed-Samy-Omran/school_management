from psycopg2 import IntegrityError

from odoo import http
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.http import request


class SchoolStudentAPI(http.Controller):
    """
    REST-style API endpoints for school.student.

    Routes:
        GET    /v1/api/students
        GET    /v1/api/students/<student_id>
        POST   /v1/api/students
        PUT    /v1/api/students/<student_id>
        DELETE /v1/api/students/<student_id>
    """

    MAX_PAGE_SIZE = 100
    STUDENT_READ_FIELDS = [
        "name",
        "admission_number",
        "gender",
        "date_of_birth",
        "email",
        "phone",
        "age",
        "section_id",
        "active",
    ]
    ALLOWED_WRITE_FIELDS = {
        "name",
        "admission_number",
        "gender",
        "email",
        "phone",
        "section_id",
    }
    ALLOWED_GENDERS = {"male", "female"}

    # ==========================================================
    # 1. GET ALL STUDENTS
    # ==========================================================

    @http.route(
        "/v1/api/students",
        type="http",
        auth="user",
        methods=["GET"],
        cors="http://localhost:5500",
    )
    def get_students(self):
        """Return a paginated and optionally filtered list of students."""

        # 1. Read and convert query parameters.
        try:
            limit = int(request.httprequest.args.get("limit", 10))
            offset = int(request.httprequest.args.get("offset", 0))

            section_id_param = request.httprequest.args.get("section_id")
            section_id = (
                int(section_id_param) if section_id_param is not None else None
            )
        except (TypeError, ValueError):
            return self._error_response(
                error="Invalid limit, offset, or section_id. They must be integers.",
                status=400,
            )

        search_term = request.httprequest.args.get("search", "").strip()
        gender = request.httprequest.args.get("gender", "").strip().lower()

        # 2. Validate pagination parameters.
        if limit <= 0 or offset < 0:
            return self._error_response(
                error=(
                    "limit must be greater than zero and "
                    "offset must be non-negative."
                ),
                status=400,
            )

        if limit > self.MAX_PAGE_SIZE:
            return self._error_response(
                error=f"Limit cannot exceed {self.MAX_PAGE_SIZE}.",
                status=400,
            )

        # 3. Validate gender filter.
        if gender and gender not in self.ALLOWED_GENDERS:
            return self._error_response(
                error="Invalid gender value. Allowed values are: male, female.",
                status=400,
            )

        # 4. Validate section filter.
        if section_id is not None:
            if section_id <= 0:
                return self._error_response(
                    error="section_id must be a positive integer.",
                    status=400,
                )

            section = request.env["school.section"].browse(section_id)
            if not section.exists():
                return self._error_response(
                    error="The specified section_id does not exist.",
                    status=400,
                )

        # 5. Build the Odoo search domain.
        domain = []

        # Search in name OR admission number OR email.
        if search_term:
            domain += [
                "|",
                "|",
                ("name", "ilike", search_term),
                ("admission_number", "ilike", search_term),
                ("email", "ilike", search_term),
            ]

        # Additional filters are combined with AND.
        if gender:
            domain.append(("gender", "=", gender))

        if section_id is not None:
            domain.append(("section_id", "=", section_id))

        # 6. Count matching records.
        students_model = request.env["school.student"]
        total_students = students_model.search_count(domain)

        # 7. Fetch the requested page.
        students = students_model.search(
            domain,
            limit=limit,
            offset=offset,
            order="id asc",
        )

        has_more = offset + limit < total_students

        # 8. Read and serialize student records.
        students_data = students.read(self.STUDENT_READ_FIELDS)
        students_data = self._serialize_students(students_data)

        # 9. Return the response.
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

    # ==========================================================
    # 2. GET STUDENT BY ID
    # ==========================================================

    def get_student(self, student_id):
        """Return one student by database ID."""

        student = request.env["school.student"].browse(student_id)

        if not student.exists():
            return self._error_response(
                error="Student not found.",
                status=404,
            )

        student_data = student.read(self.STUDENT_READ_FIELDS)[0]
        student_data = self._serialize_student(student_data)

        return self._success_response(
            data=student_data,
            message="Student retrieved successfully.",
            status=200,
        )

    # ==========================================================
    # 3. POST - CREATE NEW STUDENT
    # ==========================================================

    @http.route(
        "/v1/api/students",
        type="http",
        auth="user",
        methods=["POST"],
        cors="http://localhost:5500",
        csrf=False,  # Temporary for local testing; review before production.
    )
    def create_student(self):
        """Validate the JSON payload and create a student."""

        # 1. Read and validate request body.
        data = request.get_json_data()

        if not isinstance(data, dict):
            return self._error_response(
                error="Invalid request body. Expected a JSON object.",
                status=400,
            )

        # 2. Reject fields that the API does not allow clients to write.
        unknown_fields = set(data) - self.ALLOWED_WRITE_FIELDS
        if unknown_fields:
            return self._error_response(
                error="Unknown fields in request body.",
                status=400,
                details={"fields": sorted(unknown_fields)},
            )

        # 3. Extract values.
        name = data.get("name")
        admission_number = data.get("admission_number")
        gender = data.get("gender")
        email = data.get("email")
        phone = data.get("phone")
        section_id = data.get("section_id")

        # 4. Validate required values.
        if not isinstance(name, str) or not name.strip():
            return self._error_response(
                error="The 'name' field is required and must be a non-empty string.",
                status=400,
            )

        if (
            not isinstance(admission_number, str)
            or not admission_number.strip()
        ):
            return self._error_response(
                error=(
                    "The 'admission_number' field is required and "
                    "must be a non-empty string."
                ),
                status=400,
            )

        # 5. Validate optional gender.
        gender, error_response = self._validate_gender(gender)
        if error_response:
            return error_response

        # 6. Validate optional text fields.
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

        # 7. Validate section ID and existence.
        section, error_response = self._get_valid_section(section_id)
        if error_response:
            return error_response

        # 8. Prepare values for ORM create().
        vals = {
            "name": name.strip(),
            "admission_number": admission_number.strip(),
            "gender": gender or False,
            "email": email.strip() if email else False,
            "phone": phone.strip() if phone else False,
            "section_id": section.id,
        }

        # 9. Create the student safely.
        try:
            with request.env.cr.savepoint():
                student = request.env["school.student"].create(vals)

        except ValidationError as error:
            return self._error_response(error=str(error), status=400)

        except AccessError:
            return self._error_response(
                error="You do not have permission to create students.",
                status=403,
            )

        except UserError as error:
            return self._error_response(error=str(error), status=400)

        except IntegrityError:
            return self._error_response(
                error="The admission number already exists.",
                status=409,
            )

        # 10. Return the created student.
        student_data = student.read(self.STUDENT_READ_FIELDS)[0]
        student_data = self._serialize_student(student_data)

        return self._success_response(
            data=student_data,
            message="Student created successfully.",
            status=201,
        )

    # ==========================================================
    # 4. SHARED ROUTE - GET / PUT / DELETE BY ID
    # ==========================================================

    @http.route(
        "/v1/api/students/<int:student_id>",
        type="http",
        auth="user",
        methods=["GET", "PUT", "DELETE"],
        csrf=False,  # Review CSRF strategy before production.
        cors="http://localhost:5500",
    )
    def student_dispatcher(self, student_id):
        """Dispatch the request to the matching method."""

        method = request.httprequest.method

        if method == "GET":
            return self.get_student(student_id)

        if method == "PUT":
            return self.update_student(student_id)

        if method == "DELETE":
            return self.delete_student(student_id)

        return self._error_response(
            error="Method not allowed.",
            status=405,
        )

    # ==========================================================
    # 5. PUT - UPDATE STUDENT BY ID
    # ==========================================================

    def update_student(self, student_id):
        """Validate the JSON payload and update an existing student."""

        # 1. Find the student.
        student = request.env["school.student"].browse(student_id)

        if not student.exists():
            return self._error_response(
                error="Student not found.",
                status=404,
            )

        # 2. Read and validate request body.
        data = request.get_json_data()

        if not isinstance(data, dict):
            return self._error_response(
                error="Invalid request body. Expected a JSON object.",
                status=400,
            )

        # 3. Reject unknown fields.
        unknown_fields = set(data) - self.ALLOWED_WRITE_FIELDS
        if unknown_fields:
            return self._error_response(
                error="Unknown fields in request body.",
                status=400,
                details={"fields": sorted(unknown_fields)},
            )

        # 4. Extract values.
        name = data.get("name")
        admission_number = data.get("admission_number")
        gender = data.get("gender")
        email = data.get("email")
        phone = data.get("phone")
        section_id = data.get("section_id")

        # 5. Validate required values.
        if not isinstance(name, str) or not name.strip():
            return self._error_response(
                error="The 'name' field is required and must be a non-empty string.",
                status=400,
            )

        if (
            not isinstance(admission_number, str)
            or not admission_number.strip()
        ):
            return self._error_response(
                error=(
                    "The 'admission_number' field is required and "
                    "must be a non-empty string."
                ),
                status=400,
            )

        # 6. Validate gender.
        gender, error_response = self._validate_gender(gender)
        if error_response:
            return error_response

        # 7. Validate optional text fields.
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

        # 8. Validate section.
        section, error_response = self._get_valid_section(section_id)
        if error_response:
            return error_response

        # 9. Prepare values for ORM write().
        vals = {
            "name": name.strip(),
            "admission_number": admission_number.strip(),
            "gender": gender or False,
            "email": email.strip() if email else False,
            "phone": phone.strip() if phone else False,
            "section_id": section.id,
        }

        # 10. Update the student safely.
        try:
            with request.env.cr.savepoint():
                student.write(vals)

        except IntegrityError:
            return self._error_response(
                error="The admission number already exists.",
                status=409,
            )

        except ValidationError as error:
            return self._error_response(error=str(error), status=400)

        except AccessError:
            return self._error_response(
                error="You do not have permission to update students.",
                status=403,
            )

        except UserError as error:
            return self._error_response(error=str(error), status=400)

        # 11. Return the updated student.
        student_data = student.read(self.STUDENT_READ_FIELDS)[0]
        student_data = self._serialize_student(student_data)

        return self._success_response(
            data=student_data,
            message="Student updated successfully.",
            status=200,
        )

    # ==========================================================
    # 6. DELETE - DELETE STUDENT BY ID
    # ==========================================================

    def delete_student(self, student_id):
        """Delete a student by database ID."""

        student = request.env["school.student"].browse(student_id)

        if not student.exists():
            return self._error_response(
                error="Student not found.",
                status=404,
            )

        try:
            with request.env.cr.savepoint():
                student.unlink()

        except AccessError:
            return self._error_response(
                error="You do not have permission to delete this student.",
                status=403,
            )

        except UserError as error:
            return self._error_response(error=str(error), status=400)

        except IntegrityError:
            return self._error_response(
                error=(
                    "Cannot delete this student because it is linked "
                    "to other records."
                ),
                status=409,
            )

        return self._success_response(
            data=None,
            message="Student deleted successfully.",
            status=200,
        )

    # ==========================================================
    # 7. SHARED VALIDATION HELPERS
    # ==========================================================

    def _validate_gender(self, gender):
        """
        Validate gender.

        Returns:
            (normalized_gender, None) when valid.
            (None, error_response) when invalid.
        """

        if gender is None:
            return None, None

        if not isinstance(gender, str):
            return None, self._error_response(
                error="Gender must be a string.",
                status=400,
            )

        gender = gender.strip().lower()

        if gender and gender not in self.ALLOWED_GENDERS:
            return None, self._error_response(
                error=(
                    "Invalid gender value. Allowed values are: "
                    "male, female."
                ),
                status=400,
            )

        return gender, None

    def _get_valid_section(self, section_id):
        """
        Validate section_id and return the matching section recordset.

        Returns:
            (section, None) when valid.
            (None, error_response) when invalid.
        """

        if type(section_id) is not int:
            return None, self._error_response(
                error="The 'section_id' field must be an integer.",
                status=400,
            )

        if section_id <= 0:
            return None, self._error_response(
                error="The 'section_id' field must be a positive integer.",
                status=400,
            )

        section = request.env["school.section"].browse(section_id)

        if not section.exists():
            return None, self._error_response(
                error="The specified section_id does not exist.",
                status=400,
            )

        return section, None

    # ==========================================================
    # 8. STUDENT SERIALIZATION HELPERS
    # ==========================================================

    def _serialize_students(self, students_data):
        """Convert section_id for a list of students."""

        return [
            self._serialize_student(student_data)
            for student_data in students_data
        ]

    def _serialize_student(self, student_data):
        """Convert the section Many2one value into API-friendly fields."""

        section = student_data.get("section_id")

        if section:
            student_data["section_id"] = section[0]
            student_data["section_name"] = section[1]
        else:
            student_data["section_id"] = False
            student_data["section_name"] = False

        return student_data

    # ==========================================================
    # 9. SUCCESS RESPONSE
    # ==========================================================

    def _success_response(
        self,
        data=None,
        message=None,
        status=200,
        pagination=None,
    ):
        """Build a consistent successful JSON response."""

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

    # ==========================================================
    # 10. ERROR RESPONSE
    # ==========================================================

    def _error_response(
        self,
        error,
        status=400,
        message=None,
        details=None,
    ):
        """Build a consistent error JSON response."""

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
