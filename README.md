# 🎓 School Management — Odoo 19

![Odoo](https://img.shields.io/badge/Odoo-19.0-714B67?style=for-the-badge&logo=odoo&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-LGPL--3-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-In%20Development-orange?style=for-the-badge)

A standalone **Odoo 19** module to manage students, teachers, academic years,
classes (grades), sections and enrollments. This repository contains **only**
the `school_management` module.

---

## 📌 Overview

The module adds a **School Management** application to Odoo with six
registries:

- **Students** — registration, personal data, computed age, section assignment
  and archiving, plus an extended profile with national ID, address, emergency
  contact and admission details.
- **Teachers** — employment data, specialization, computed years of service,
  contact summary, email validation and section assignments.
- **Academic Years** — dated school years, computed duration, open/close
  lifecycle and a single current year.
- **Classes (Grades)** — ordered registry with a unique code and its sections.
- **Sections** — class + academic year + optional class teacher, capacity,
  enrolled students, available seats, full/not-full state and an enrollments
  smart button that opens the section's enrollment list.
- **Enrollments** — a student's placement in a grade and section for an
  academic year, with an auto-generated number, a draft → confirmed →
  cancelled lifecycle, a chatter, activities and tracked field changes.

| Feature | Description |
| --- | --- |
| Student registration | Create, edit and archive student records, assigned to a section |
| Student profile | Student form adds **Personal Details**, **Address**, **Emergency Contact** and **Administrative Notes** tabs |
| National ID | `national_id` is whitespace-normalized on create/write and enforced `unique` at database level |
| Profile validations | Admission date and date of birth cannot be in the future, and admission cannot precede birth |
| Teacher registration | Create, edit and archive teacher records |
| Academic year management | Create school years, track duration and lifecycle state |
| Class (grade) management | Create grades with a unique code, ordering and section list |
| Section management | Create sections linked to a grade, academic year and class teacher |
| Section enrollment shortcut | Section form shows an **Enrollments** smart button with a count that opens the enrollments filtered to that section |
| Enrollment management | Create, confirm, cancel and reset school enrollments |
| Bulk enrollment wizard | From the students list, select several students and create their enrollments in one wizard (academic year, grade and section chosen once) |
| Enrollment numbering | Auto-generated unique number from the `school.enrollment` sequence (`/ENR/YYYY/0001`) |
| Enrollment validation | Section must match the selected grade and academic year |
| Duplicate prevention | A student cannot have two active (draft or confirmed) enrollments in the same academic year |
| Enrollment capacity check | An enrollment can only be confirmed when its section still has available seats |
| Chatter & activities | Enrollments include a chatter, activity scheduling and tracked field changes (via the `mail` module) |
| Unique identifiers | `unique(admission_number)`, `unique(national_id)`, `unique(employee_number)`, `unique(enrollment_number)` and `unique(code)` on years, classes and sections at DB level |
| Auto-computed age | Derived from the student's date of birth, always up to date |
| Auto-computed years of service | Derived from the teacher's hire date |
| Auto-computed duration | Academic year length in days, derived from its start/end dates |
| Auto-computed counts and seats | Section enrollment count, student count from confirmed enrollments, available seats and class section count |
| Stored full state | `is_full` is stored so search filters can use it in domains |
| Contact summary | Teacher email/phone summarized in one stored field |
| Validations | Future dates, invalid emails, invalid periods, overlapping active years, mismatched enrollment placement and duplicate enrollments are rejected |
| Current year rule | Only one active academic year can be marked as current |
| Search & filters | Name / number / email / code search, active/full filters, enrollment status filters and grouping by class, year, teacher or enrollment state |
| Multi-user access | Access rights defined for internal users |
| Student JSON API | CRUD endpoints under `/v1/api/students`: `GET` list/detail (with `search`, `gender`, `limit` and `offset`), `POST` create, `PUT` update and `DELETE` delete, with the section flattened to id + name, CORS support for local frontend development and a unified `{success, data, error, message}` envelope |

---

## 🧩 Module Architecture

```mermaid
flowchart TD
    A["School Management<br/>(Odoo 19 addon)"] --> B["Models"]
    A --> C["Views"]
    A --> D["Security"]
    A --> E["Menus"]
    A --> F["Dependencies<br/>base · mail"]
    A --> G["Controllers"]

    G --> G1["Student JSON API<br/>/v1/api/students<br/>GET · POST · PUT · DELETE<br/>search · gender · CORS"]

    B --> B1["school.student"]
    B1 --> B1a["Fields<br/>name, admission_number, gender,<br/>date_of_birth, email, phone,<br/>section_id «required», active,<br/>middle_name, nationality, national_id,<br/>blood_group, address, city, postal_code,<br/>emergency_contact_name,<br/>emergency_contact_phone,<br/>admission_date, previous_school, notes"]
    B1 --> B1b["Computed<br/>age (_compute_age)"]
    B1 --> B1c["Constraints<br/>unique(admission_number)<br/>unique(national_id)<br/>no future dates"]
    B1 --> B1d["Profile tabs<br/>Personal · Address<br/>Emergency contact · Notes"]

    B --> B2["school.teacher"]
    B2 --> B2a["Fields<br/>name, employee_number, email, phone,<br/>hire_date, specialization, employment_type"]
    B2 --> B2b["Computed<br/>years_of_service, contact_summary «stored»"]
    B2 --> B2c["Constraints<br/>unique(employee_number)<br/>hire_date not in future<br/>valid email format"]

    B --> B3["school.academic_year"]
    B3 --> B3a["Fields<br/>name, code, date_start, date_end,<br/>state, is_current, active"]
    B3 --> B3b["Computed<br/>duration_days (not stored)"]
    B3 --> B3c["Constraints<br/>unique(code)<br/>date_start <= date_end<br/>no overlapping active years<br/>one current year"]
    B3 --> B3d["Actions<br/>action_open · action_close<br/>action_set_current"]

    B --> B4["school.class"]
    B4 --> B4a["Fields<br/>name, code, description,<br/>sequence, active"]
    B4 --> B4b["Computed<br/>section_count<br/>(_compute_section_count)"]
    B4 --> B4c["Constraints<br/>unique(code)"]

    B --> B5["school.section"]
    B5 --> B5a["Fields<br/>name, code, capacity, class_id,<br/>academic_year_id, class_teacher_id,<br/>student_ids, enrollment_ids, active"]
    B5 --> B5b["Computed<br/>enrollment_count, student_count,<br/>available_seats, is_full «stored»,<br/>capacity_status"]
    B5 --> B5c["Constraints<br/>unique(code)<br/>unique(name, class, year)<br/>confirmed enrollments <= capacity"]
    B5 --> B5d["Actions<br/>action_open_enrollments"]

    B --> B6["school.enrollment"]
    B6 --> B6a["Fields<br/>enrollment_number, student_id,<br/>academic_year_id, grade_id, section_id,<br/>state"]
    B6 --> B6b["Constraints<br/>unique(enrollment_number)<br/>section matches grade and year<br/>no duplicate active enrollment"]
    B6 --> B6c["Actions<br/>action_confirm · action_cancel<br/>action_reset_to_draft"]
    B6 --> B6d["Mail integration<br/>mail.thread · mail.activity.mixin<br/>chatter · activities · tracking"]

    B --> B7["bulk.enrollment.wizard"]
    B7 --> B7a["Fields<br/>students_ids, academic_year_id,<br/>grade_id, section_id"]
    B7 --> B7b["Action<br/>action_create_enrollments"]
    B7 --> B7c["Opened from the students list<br/>Actions ▸ Bulk Enrollment<br/>(selected students pre-filled)"]

    C --> C1["Student Views<br/>list · form · search"]
    C --> C2["Teacher Views<br/>list · form · search"]
    C --> C3["Academic Year Views<br/>list · form · search"]
    C --> C4["Class Views<br/>list · form · search"]
    C --> C5["Section Views<br/>list · form · search"]
    C --> C7["Enrollment Views<br/>list · form · search"]
    C --> C8["Bulk Enrollment View<br/>wizard form (target: new)"]
    C --> C6["Window Actions<br/>action_school_student<br/>action_school_teacher<br/>action_academic_year<br/>action_school_class<br/>action_school_section<br/>action_school_enrollment<br/>action_bulk_enrollment_wizard"]

    D --> D1["ir.model.access.csv<br/>base.group_user: R/W/C/D"]

    E --> E1["School Management"]
    E1 --> E2["Students"]
    E1 --> E3["Teachers"]
    E1 --> E4["Academic Years"]
    E1 --> E5["Grades"]
    E1 --> E6["Sections"]
    E1 --> E7["Enrollments"]

    C1 --> E2
    C2 --> E3
    C3 --> E4
    C4 --> E5
    C5 --> E6
    C7 --> E7
```

---

## 🗃️ Data Model

```mermaid
classDiagram
    class school_student {
        +Char name
        +Char admission_number «unique»
        +Selection gender
        +Date date_of_birth
        +Char email
        +Char phone
        +Many2one section_id «required»
        +Boolean active
        +Integer age «computed»
        +_compute_age()
        +_check_date_of_birth()
    }

    class school_teacher {
        +Char name
        +Char employee_number «unique»
        +Char email
        +Char phone
        +Date hire_date
        +Selection specialization
        +Selection employment_type
        +Boolean active
        +Integer years_of_service «computed»
        +Char contact_summary «computed, stored»
        +_check_hire_date()
        +_compute_years_of_service()
        +_compute_contact_summary()
        +_check_email()
    }

    class school_academic_year {
        +Char name
        +Char code «unique»
        +Date date_start
        +Date date_end
        +Selection state «draft · open · closed»
        +Boolean is_current
        +Boolean active
        +Integer duration_days «computed»
        +_compute_duration_days()
        +_check_dates()
        +_check_overlapping_academic_years()
        +_check_current_academic_year()
        +action_open()
        +action_close()
        +action_set_current()
    }

    class school_class {
        +Char name
        +Char code «unique»
        +Text description
        +Integer sequence
        +Boolean active
        +One2many section_ids
        +Integer section_count «computed»
        +_compute_section_count()
    }

    class school_section {
        +Char name
        +Char code «unique»
        +Integer capacity
        +Many2one class_id «required»
        +Many2one academic_year_id «required»
        +Many2one class_teacher_id
        +One2many student_ids
        +One2many enrollment_ids
        +Integer enrollment_count «computed»
        +Integer student_count «computed»
        +Integer available_seats «computed»
        +Boolean is_full «computed, stored»
        +Selection capacity_status «computed»
        +Boolean active
        +_compute_enrollment_count()
        +_compute_student_count()
        +_compute_available_seats()
        +_compute_is_full()
        +_compute_capacity_status()
        +action_open_enrollments()
        +_check_capacity()
    }

    class school_enrollment {
        +MailThread mail.thread
        +MailActivities mail.activity.mixin
        +Char enrollment_number «unique»
        +Many2one student_id «required»
        +Many2one academic_year_id «required»
        +Many2one grade_id «required»
        +Many2one section_id «required»
        +Selection state «draft · confirmed · cancelled»
        +create()
        +_check_section_grade_consistency()
        +_check_student_enrollment()
        +_check_enrollment_eligibility()
        +action_confirm()
        +action_cancel()
        +action_reset_to_draft()
    }

    class bulk_enrollment_wizard {
        +Many2many students_ids «required»
        +Many2one academic_year_id «required»
        +Many2one grade_id «required»
        +Many2one section_id «required»
        +default_get()
        +action_create_enrollments()
    }

    school_class "1" --> "*" school_section : class_id / section_ids
    school_academic_year "1" --> "*" school_section : academic_year_id
    school_teacher "1" --> "*" school_section : class_teacher_id
    school_section "1" --> "*" school_student : section_id / student_ids
    school_section "1" --> "*" school_enrollment : section_id / enrollment_ids
    school_student "1" --> "*" school_enrollment : student_id
    school_academic_year "1" --> "*" school_enrollment : academic_year_id
    school_class "1" --> "*" school_enrollment : grade_id
    bulk_enrollment_wizard "*" --> "*" school_student : students_ids
    bulk_enrollment_wizard ..> school_enrollment : creates
```


### Models at a glance

| Model | Purpose | Highlights |
| --- | --- | --- |
| `school.student` | Student registry | Unique admission number, computed age from date of birth, required section, archiving; profile extension adds national ID (unique, whitespace-normalized), blood group, address, emergency contact and admission/notes with date validation |
| `school.teacher` | Teacher registry | Unique employee number, computed years of service, stored contact summary, email validation |
| `school.academic_year` | School years | Draft → open → closed lifecycle, computed duration, no overlapping active years, single current year |
| `school.class` | Grades | Unique code, ordering sequence, computed section count |
| `school.section` | Sections of a grade in a year | Capacity with computed student count / available seats / stored `is_full`, optional class teacher, enrollment count smart button |
| `school.enrollment` | Student placement in a grade & section | Auto-generated number from `school.enrollment` sequence, draft → confirmed → cancelled, duplicate & capacity checks |
| `bulk.enrollment.wizard` | Transient wizard to enroll many students at once | Opened from the students list with the selection pre-filled, creates one draft enrollment per student with the chosen year, grade and section |

### Enrollment lifecycle

```mermaid
flowchart TD
    New([Create enrollment]) --> Draft[draft<br/>number generated]
    Draft -- action_confirm --> V{Section matches grade and year,<br/>year open, no duplicate,<br/>seats available?}
    V -- No --> Err[ValidationError]
    V -- Yes --> Confirmed[confirmed]
    Confirmed -- action_cancel --> Cancelled[cancelled]
    Cancelled -- action_reset_to_draft --> V
```

**Rules**

- `enrollment_number` is unique and generated by the sequence
  `/ENR/%(year)s/0001`; creation fails with a `UserError` if the sequence is
  missing.
- The selected section must belong to the selected grade and academic year
  (`ValidationError`).
- A student cannot have two draft or confirmed enrollments in the same academic
  year (`ValidationError`).
- Only enrollments in `draft` can be confirmed, only `confirmed` enrollments can
  be cancelled, and only `cancelled` enrollments can be reset to draft.
- Confirmation requires an **open, active** academic year and a section that is
  not full (`available_seats > 0`).
- The enrollment number, student, academic year, section and status are tracked,
  and state changes are logged in the enrollment chatter.
- The **Bulk Enrollment** wizard creates draft enrollments for many students in
  one transaction: the same grade/section/year and duplicate constraints apply,
  so one invalid student rolls back the whole batch. Capacity and year-state
  checks still run when each enrollment is confirmed.

### Academic year lifecycle

```mermaid
flowchart TD
    New([Create academic year]) --> V{Start <= end and<br/>no overlap with an<br/>active year?}
    V -- No --> Err1[ValidationError]
    V -- Yes --> Draft[draft]
    Draft -- action_open --> Open[open]
    Open -- action_set_current --> Current[current year]
    Open -- action_close --> Closed[closed]
    Current -- action_close --> Closed
```

**Constraints**

- Academic year `code` must be unique (DB constraint).
- `date_end` must be greater than or equal to `date_start` (`ValidationError`).
- Active academic years may not overlap (`ValidationError`).
- The current academic year must be active and in the `open` state, and only one
  year can be current at a time (`ValidationError`).
- A closed academic year cannot be reopened; closing it clears `is_current`.
- `duration_days` is recomputed on access from the dates (not stored).

### Class and section rules

```mermaid
flowchart TD
    Save([Create / edit section or enrollment]) --> C1[Compute student_count<br/>from confirmed enrollments]
    C1 --> C2[Compute available_seats]
    C2 --> C3[Compute and store is_full<br/>for search filters]
    C3 --> C4[Compute capacity_status<br/>available · nearly_full · full]
    C4 --> OK([Record saved])
```

**Constraints**

- `school.class.code` and `school.section.code` must be unique (DB constraint).
- A section name must be unique within its class and academic year (DB
  constraint).
- A section requires a class and an academic year; a student requires a section.
  Deleting a referenced record is restricted.
- Enrollment confirmation is rejected when the section is already full, so a
  section cannot be overfilled through the enrollment workflow.
- `section_count`, `student_count` and `available_seats` are computed on the fly;
  `is_full` is stored so the **Full Sections** / **Sections With Seats** search
  filters can use it in their domains.
- `capacity_status` is `available` below 90% capacity, `nearly_full` from 90% and
  `full` at 100%.
- `enrollment_count` counts all enrollments recorded for the section and powers
  the **Enrollments** smart button, which opens the section-filtered enrollment
  list.

### Business rules

```mermaid
flowchart TD
    Save([Create / edit teacher]) --> D{Hire date<br/>in the future?}
    D -- Yes --> Err1[ValidationError]
    D -- No --> C1[Compute years_of_service<br/>relativedelta today - hire_date]
    C1 --> C2[Compute contact_summary<br/>email + phone, stored]
    C2 --> E{Email matches<br/>regex format?}
    E -- No --> Err2[ValidationError]
    E -- Yes --> OK([Record saved])
```

**Constraints**

- `school.student.admission_number`, `school.teacher.employee_number`,
  `school.enrollment.enrollment_number`, `school.academic_year.code`,
  `school.class.code` and `school.section.code` must be unique (DB constraint).
- `date_of_birth` and `hire_date` cannot be future dates (`ValidationError`).
- Teacher `email`, when filled, must match a valid email pattern.
- Academic years require a valid period and cannot overlap when active
  (`ValidationError`).
- Only one active, open academic year can be current (`ValidationError`).
- Enrollments must match the selected grade and academic year, and a student
  cannot hold two active enrollments in the same year (`ValidationError`).
- `age`, `years_of_service`, `duration_days`, `section_count`, `student_count`,
  `available_seats` and `capacity_status` are computed on the fly;
  `contact_summary` and `is_full` are computed and stored.

---

## 📂 Project Structure

```text
school_management/
├── __init__.py
├── __manifest__.py
├── LICENSE
├── models/
│   ├── __init__.py
│   ├── student.py
│   ├── teacher.py
│   ├── academic_year.py
│   ├── school_class.py
│   ├── section.py
│   ├── enrollment.py
│   └── student_profile.py
├── security/
│   └── ir.model.access.csv
├── data/
│   └── sequence.xml
├── wizard/
│   ├── __init__.py
│   └── bulk_enrollment_wizard.py
├── controllers/
│   ├── __init__.py
│   └── student.py
├── views/
│   ├── student_views.xml
│   ├── teacher_views.xml
│   ├── academic_year_views.xml
│   ├── school_class_views.xml
│   ├── school_section_views.xml
│   ├── enrollment_views.xml
│   ├── student_profile_views.xml
│   └── bulk_enrollment_wizard_views.xml
├── .gitignore
└── README.md
```

---

## Screenshots

### Student Form
![Student Form](docs/student-form.jpg)
Student profile with admission number, computed age, and contact information.

### Enrollment Form
![Enrollment Form](docs/enrollment-form.jpg)
Student enrollment with academic year, grade, section, and confirmed state.

### Sections List
![Sections List](docs/sections-list.jpg)
Sections list with capacity, student count, and available seats.

---

## ⚙️ Installation

1. Clone the module into your Odoo **addons** path:

   ```bash
   git clone https://github.com/Ahmed-Samy-Omran/school_management.git
   ```

2. Restart the Odoo server.
3. In Odoo: **Apps → Update Apps List**.
4. Search for **School Management System** and click **Install**.
5. If the module is already installed, click **Upgrade** instead to load new
   models, views and menus. Version `19.0.1.5.0` adds the section enrollment
   smart button, so an upgrade is required on existing databases.

> Requires Odoo **19.0** and the `mail` module (installed by default).

---

## 🚀 Usage

1. Open the **School Management** app from the main menu.
2. **Students → New**: fill the name, admission number and (required) section;
   the age is computed automatically.
3. **Teachers → New**: fill the name, employee number, hire date,
   specialization and employment type — years of service and contact summary
   are computed for you.
4. **Academic Years → New**: fill the name, a unique code and the start/end
   dates; the duration in days is computed automatically. Use **Open** to move
   the year from draft to open, **Set as Current** to make it the active year
   and **Close** to finish it.
5. **Grades → New**: fill the name and unique code; optionally set the sequence
   and description. The **Sections** tab lists the grade's sections.
6. **Sections → New**: fill the name, unique code, grade and academic year;
   optionally choose a class teacher and set the capacity. Student count,
   available seats, full state and capacity status are computed automatically.
   Use the **Enrollments** smart button to see the section's enrollments and
   open a new one with the section pre-filled.
7. **Enrollments → New**: choose a student, academic year, grade and section.
   The enrollment number is generated automatically. Use **Confirm Enrollment**
   to activate it (validates the year, duplicate enrollment and section
   capacity), **Cancel Enrollment** to cancel it, or **Reset to Draft** to try
   again. Use the chatter below the form to log notes, schedule activities and
   follow tracked field changes.
8. **Bulk enrollment**: in the **Students** list, tick several students, then
   **Actions → Bulk Enrollment**. The wizard is pre-filled with the selection;
   choose the academic year, grade and section once and click
   **Create Enrollments** to create one draft enrollment per student.
9. Use the search bar to filter **Active / Archived** and **Full Sections /
   Sections With Seats**, filter academic years by state or current year,
   filter enrollments by status, filter teachers by employment type or
   specialization, and group by grade, academic year, class teacher, gender,
   specialization or enrollment status.

---

## 🌐 Student JSON API

A JSON CRUD API for students is exposed by `controllers/student.py`. All
endpoints use `auth="user"`, so the caller must be logged in (session cookie) or
use an API key, and responses respect the access rights of that user. Write
endpoints currently use `csrf=False` for easy local testing — review this
before exposing the module in production.

The routes allow requests from `http://localhost:5500` (for local frontend
development). `models/ir_http.py` extends `ir.http._pre_dispatch` to add
`Access-Control-Allow-Credentials: true` when the request `Origin` matches the
route's `cors` value, so browsers can send the Odoo session cookie. Change or
remove the `cors` option on the routes before deploying to production.

| Method | Endpoint | Description | Success |
| --- | --- | --- | --- |
| `GET` | `/v1/api/students` | List students with `search` / `gender` filters and `limit` / `offset` pagination | `200` |
| `GET` | `/v1/api/students/<id>` | One student (`404` when missing) | `200` |
| `POST` | `/v1/api/students` | Create a student | `201` |
| `PUT` | `/v1/api/students/<id>` | Update a student (full payload) | `200` |
| `DELETE` | `/v1/api/students/<id>` | Delete a student | `200` |

Each student is returned with `name`, `admission_number`, `gender`,
`date_of_birth`, `email`, `phone`, `age`, `active`, and the section flattened to
`section_id` (the id) and `section_name`. `read()` also returns each record's
`id`, even though it is not listed in the requested fields.

### Response envelope

Every response uses the same JSON envelope, produced by `_success_response()`
and `_error_response()`:

```json
{
  "success": true,
  "data": {},
  "error": null,
  "message": "Students retrieved successfully.",
  "pagination": null
}
```

- `success` — `true` for `2xx`, `false` for the error responses below.
- `data` — the student object, list of students, or `null` for errors and delete.
- `error` — `null` on success, otherwise `{"message": "...", "details": ...}`;
  `details` carries extra context such as `{"fields": [...]}` for unknown fields.
- `message` — human-readable outcome message (`null` on errors).
- `pagination` — pagination metadata on `GET /v1/api/students`, `null` on all
  other responses and on errors.

### List filtering and pagination

`GET /v1/api/students` accepts four optional query parameters:

| Parameter | Default | Rules |
| --- | --- | --- |
| `limit` | `10` | Must be `> 0` and `<= 100` (`MAX_PAGE_SIZE`) |
| `offset` | `0` | Must be `>= 0` |
| `search` | empty | Case-insensitive match on `name`, `admission_number` or `email` |
| `gender` | empty | Exact match, `male` or `female` (case-insensitive) |

`search` and `gender` are combined with AND; `search` matches any of the three
fields (OR). Both the count and the returned page use the same domain.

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

`total` is the number of students matching the filters, `count` is the number of
records in this page, and `has_more` reports whether another page exists.
Non-integer or out-of-range `limit`/`offset` values and invalid `gender` values
return `400`.

### Request fields

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `name` | string | Yes | Non-empty after trimming |
| `admission_number` | string | Yes | Non-empty, unique (duplicate returns `409`) |
| `section_id` | integer | Yes | Must reference an existing `school.section` |
| `gender` | string | No | `male` or `female` |
| `email` | string | No | Must be a string when provided |
| `phone` | string | No | Must be a string when provided |

- Unknown fields are rejected with `400`; the rejected names are in
  `error.details.fields`.
- Both `POST` and `PUT` expect the full payload: `name`, `admission_number`
  and `section_id` are required on update as well.
- `date_of_birth`, `age` and `active` are read-only through this API.

### Error responses

| Status | When |
| --- | --- |
| `400` | Invalid JSON body, unknown fields, missing/invalid field values, non-existent `section_id`, invalid `limit`/`offset` or `gender`, or a model validation error |
| `403` | The user lacks access rights for the operation |
| `404` | Student `<id>` does not exist |
| `409` | Duplicate `admission_number`, or the student is still linked to other records on delete |

### Examples

```bash
# List students
curl -c cookies.txt -b cookies.txt \
    "http://localhost:8070/v1/api/students"

# Filter students by search term and gender, with pagination
curl -c cookies.txt -b cookies.txt \
    "http://localhost:8070/v1/api/students?search=omar&gender=male&limit=5&offset=0"

# Show one student
curl -c cookies.txt -b cookies.txt \
    "http://localhost:8070/v1/api/students/1"

# Create a student
curl -c cookies.txt -b cookies.txt -X POST \
    -H "Content-Type: application/json" \
    -d '{"name": "Omar Hassan", "admission_number": "ADM-001",
         "gender": "male", "email": "omar@example.com",
         "phone": "+20 100 000 0000", "section_id": 1}' \
    "http://localhost:8070/v1/api/students"

# Update a student
curl -c cookies.txt -b cookies.txt -X PUT \
    -H "Content-Type: application/json" \
    -d '{"name": "Omar Hassan", "admission_number": "ADM-001",
         "gender": "male", "email": "omar@example.com",
         "phone": "+20 100 000 0001", "section_id": 1}' \
    "http://localhost:8070/v1/api/students/1"

# Delete a student
curl -c cookies.txt -b cookies.txt -X DELETE \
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

---

## 🗺️ Roadmap

```mermaid
graph LR
    A["✅ Module skeleton"] --> B["✅ Student model"]
    B --> C["✅ Student views & menus"]
    C --> D["✅ Access rights"]
    D --> E["✅ Search & filters"]
    E --> F["✅ Teacher model, views & rules"]
    F --> F2["✅ Academic year model, views & rules"]
    F2 --> G["✅ Classes & sections"]
    G --> G2["✅ Enrollment workflow"]
    G2 --> G4["✅ Bulk enrollment wizard"]
    G4 --> G3["✅ Student profile extension"]
    G3 --> G5["✅ Student JSON API"]
    G5 --> H["⬜ Attendance"]
    H --> I["⬜ Grades & reports"]
```

- [x] Module skeleton & manifest
- [x] Student model with computed age and constraints
- [x] Student list / form / search views and menus
- [x] Security access rights
- [x] Search filters and grouping
- [x] Teacher model: unique employee number, computed service years, contact summary, email validation
- [x] Teacher list / form / search views, action and menu
- [x] Academic year model: unique code, computed duration, period/overlap/current-year validation and lifecycle actions
- [x] Academic year list / form / search views, action and menu
- [x] Class (grade) model: unique code, ordering and computed section count
- [x] Section model: class/year/teacher links, capacity rules, computed seats and stored full state
- [x] Class and section list / form / search views, actions and menus
- [x] Section enrollment count and smart button to open filtered enrollments
- [x] Enrollment model: auto-numbering, grade/year matching, duplicate prevention and confirm/cancel/reset workflow
- [x] Enrollment list / form / search views, action and menu
- [x] Enrollment chatter, activities and field tracking (mail integration)
- [x] Bulk enrollment wizard from the students list (selection pre-filled, one draft enrollment per student)
- [x] Student profile extension: personal details, address, emergency contact and notes tabs with unique national ID
- [x] Student JSON API: CRUD endpoints (`GET`, `POST`, `PUT`, `DELETE` under `/v1/api/students`), search/gender filters, pagination and local CORS support
- [ ] Attendance
- [ ] Grades & reports

---

## 🤝 Contributing

Pull requests are welcome. For major changes, please open an issue first to
discuss what you would like to change.

```bash
git checkout -b feature/my-feature
git commit -m "Add my feature"
git push origin feature/my-feature
```

---

## 📄 License

This project is licensed under **LGPL-3** — see the [LICENSE](LICENSE) file.

## 👤 Author

**Ahmed Omran** — [@Ahmed-Samy-Omran](https://github.com/Ahmed-Samy-Omran)
