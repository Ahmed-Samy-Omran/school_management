# Student JSON API — Full Reference

A JSON CRUD API for students is exposed by `controllers/student.py`. All endpoints use `auth="user"`, so the caller must be logged in (session cookie) or use an API key, and responses respect the access rights of that user. Write endpoints currently use `csrf=False` for easy local testing — review this before exposing the module in production.

The routes allow requests from `http://localhost:5500` (for local frontend development). `models/ir_http.py` extends `ir.http._pre_dispatch` to add `Access-Control-Allow-Credentials: true` when the request `Origin` matches the route's `cors` value, so browsers can send the Odoo session cookie. Change or remove the `cors` option on the routes before deploying to production.

## Endpoints

| Method | Endpoint | Description | Success |
| --- | --- | --- | --- |
| `GET` | `/v1/api/students` | List students with `search` / `gender` filters and `limit` / `offset` pagination | `200` |
| `GET` | `/v1/api/students/<id>` | One student (`404` when missing) | `200` |
| `POST` | `/v1/api/students` | Create a student | `201` |
| `PUT` | `/v1/api/students/<id>` | Update a student (full payload) | `200` |
| `DELETE` | `/v1/api/students/<id>` | Delete a student | `200` |

Each student is returned with `name`, `admission_number`, `gender`, `date_of_birth`, `email`, `phone`, `age`, `active`, and the section flattened to `section_id` (the id) and `section_name`. `read()` also returns each record's `id`, even though it is not listed in the requested fields.

## Response envelope

Every response uses the same JSON envelope, produced by `_success_response()` and `_error_response()`:

```json
{
  "success": true,
  "data": [...],
  "error": null,
  "message": "Students retrieved successfully.",
  "pagination": null
}
```

- `success` — `true` for `2xx`, `false` for the error responses below.
- `data` — the student object, list of students, or `null` for errors and delete.
- `error` — `null` on success, otherwise `{"message": "...", "details": ...}`; `details` carries extra context such as `{"fields": [...]}` for unknown fields.
- `message` — human-readable outcome message (`null` on errors).
- `pagination` — pagination metadata on `GET /v1/api/students`, `null` on all other responses and on errors.

## List filtering and pagination

`GET /v1/api/students` accepts four optional query parameters:

| Parameter | Default | Rules |
| --- | --- | --- |
| `limit` | `10` | Must be `> 0` and `<= 100` (`MAX_PAGE_SIZE`) |
| `offset` | `0` | Must be `>= 0` |
| `search` | empty | Case-insensitive match on `name`, `admission_number` or `email` |
| `gender` | empty | Exact match, `male` or `female` (case-insensitive) |

`search` and `gender` are combined with AND; `search` matches any of the three fields (OR). Both the count and the returned page use the same domain.

Results are ordered by `id asc`. The `pagination` object contains:

```json
{
  "limit": 10,
  "offset": 0,
  "total": 27,
  "count": 10,
  "has_more": true
}
```

`total` is the number of students matching the filters, `count` is the number of records in this page, and `has_more` reports whether another page exists. Non-integer or out-of-range `limit`/`offset` values and invalid `gender` values return `400`.

## Request fields

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `name` | string | Yes | Non-empty after trimming |
| `admission_number` | string | Yes | Non-empty, unique (duplicate returns `409`) |
| `section_id` | integer | Yes | Must reference an existing `school.section` |
| `gender` | string | No | `male` or `female` |
| `email` | string | No | Must be a string when provided |
| `phone` | string | No | Must be a string when provided |

- Unknown fields are rejected with `400`; the rejected names are in `error.details.fields`.
- Both `POST` and `PUT` expect the full payload: `name`, `admission_number` and `section_id` are required on update as well.
- `date_of_birth`, `age` and `active` are read-only through this API.

## Error responses

| Status | When |
| --- | --- |
| `400` | Invalid JSON body, unknown fields, missing/invalid field values, non-existent `section_id`, invalid `limit`/`offset` or `gender`, or a model validation error |
| `403` | The user lacks access rights for the operation |
| `404` | Student `<id>` does not exist |
| `409` | Duplicate `admission_number`, or the student is still linked to other records on delete |

## Examples

Authenticate first to get a session cookie:

```bash
curl -c cookies.txt -X POST \
    -H "Content-Type: application/json" \
    -d '{"jsonrpc": "2.0", "method": "call", "params": {"db": "<database>", "login": "<login>", "password": "<password>"}, "id": 1}' \
    "http://localhost:8070/web/session/authenticate"
```

```bash
# List students
curl -b cookies.txt "http://localhost:8070/v1/api/students"

# Filter students by search term and gender, with pagination
curl -b cookies.txt "http://localhost:8070/v1/api/students?search=omar&gender=male&limit=5&offset=0"

# Show one student
curl -b cookies.txt "http://localhost:8070/v1/api/students/1"

# Create a student
curl -b cookies.txt -X POST \
    -H "Content-Type: application/json" \
    -d '{"name": "Omar Hassan", "admission_number": "ADM-001",
         "gender": "male", "email": "omar@example.com",
         "phone": "+20 100 000 0000", "section_id": 1}' \
    "http://localhost:8070/v1/api/students"

# Update a student
curl -b cookies.txt -X PUT \
    -H "Content-Type: application/json" \
    -d '{"name": "Omar Hassan", "admission_number": "ADM-001",
         "gender": "male", "email": "omar@example.com",
         "phone": "+20 100 000 0001", "section_id": 1}' \
    "http://localhost:8070/v1/api/students/1"

# Delete a student
curl -b cookies.txt -X DELETE \
    "http://localhost:8070/v1/api/students/1"
```

Example response (list, shortened):

```json
{
  "success": true,
  "data": [
    {
      "id": 1,
      "name": "Omar Hassan",
      "admission_number": "ADM-001",
      "gender": "male",
      "date_of_birth": "2010-05-14",
      "email": "omar@example.com",
      "phone": "+20 100 000 0000",
      "age": 15,
      "section_id": 1,
      "section_name": "Grade 8 - A",
      "active": true
    }
  ],
  "error": null,
  "message": "Students retrieved successfully.",
  "pagination": {
    "limit": 10,
    "offset": 0,
    "total": 1,
    "count": 1,
    "has_more": false
  }
}
```

Delete success response:

```json
{
  "success": true,
  "data": null,
  "error": null,
  "message": "Student deleted successfully.",
  "pagination": null
}
```

Error response example (`404`):

```json
{
  "success": false,
  "data": null,
  "error": {
    "message": "Student not found",
    "details": null
  },
  "message": null,
  "pagination": null
}
```
