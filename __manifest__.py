{
    'name': 'School Management System',
    'version': '19.0.1.5.0',
    'summary': 'Manage students and school operations',
    'description': """
        School Management System
        ========================
        Features:
        - Student registration and management
        - Teacher registration and management
        - Computed age and years of service
        - Classes (grades), sections and student enrollment
        - Section capacity, available seats and full state
        - Section enrollment smart button
        - Enrollment chatter, activities and field tracking
        - Email, date and uniqueness validations
        - Search, filters and grouping
    """,
    'category': 'Education',
    'author': 'Ahmed Omran',
    'license': 'LGPL-3',
    'depends': ['base', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'views/student_views.xml',
        'views/teacher_views.xml',
        'views/academic_year_views.xml',
        'views/school_class_views.xml',
        'views/school_section_views.xml',
        'views/enrollment_views.xml',
        'views/student_profile_views.xml',
        'views/bulk_enrollment_wizard_views.xml',
        'data/sequence.xml',
    ],
    'application': True,
    'installable': True,
}