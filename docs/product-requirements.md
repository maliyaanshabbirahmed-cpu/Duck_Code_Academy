# Product requirements

These requirements are transcribed from the project brief supplied for Duck_Code Academy. They describe the intended product; they do not authorize copying unrelated files from the computer.

## Brand

- Name: Duck_Code Academy
- Tagline: Learn. Build. Innovate.
- Golden Duck logo in a premium black and gold visual style
- Prepare three logo variations and get the owner's choice before finalizing branding
- Use smooth, subtle, performance-conscious animation

## Technology and quality

- Python, Streamlit, PostgreSQL, SQLAlchemy, and Alembic
- Modular application architecture
- Secure password hashing and a secure first-time administrator initialization process
- Persistent database-backed data
- Authentication, role/access control, input validation, audit logging, error handling, and secure file storage
- GitHub version control

## Administrators

Create two independent teacher administrator accounts with equal operational permissions:

1. M.Aliyaan Shabbir
2. M.Hassaan Shabbir

Both administrators can create, edit, publish, and unpublish courses; manage schedules, teacher information, and site content; review registrations; manage billing; record payments; and view financial summaries.

Each administrator must have a separate securely hashed password and individual session. Do not hardcode passwords. Ordinary dashboard permissions cannot manage administrator credentials or system-level security settings. Record each administrative action in `audit_logs` with administrator ID, action, affected record, and timestamp.

## Student registration

1. A student submits an admission request.
2. The system stores the request and generates a unique reference.
3. An administrator reviews the request and contacts the student.

Do not confirm admission or payment automatically.

## Billing

- Only authenticated administrators can manage billing.
- Currency: PKR.
- Payment methods: cash, bank transfer, JazzCash, and Easypaisa.
- Support monthly billing records, payment history, payment confirmation, outstanding balance calculation, and receipts.
- Do not include an online payment gateway in the initial release.
- Do not mark payments as received automatically.

## Courses

Initial course catalog:

- Python Programming
- Artificial Intelligence
- Data Science & Agentic AI (one combined course)
- Machine Learning
- Web Development

Course statuses are `draft`, `published`, `unpublished`, and `archived`. New courses start as drafts. An administrator must explicitly publish a course. The public site reads only published courses from PostgreSQL.

## Scope and privacy

- The initial release supports physical classes at the academy's home-based location.
- Do not build online classes, video classrooms, lecture streaming, or student learning dashboards.
- Show the public location only as **Kashmir Colony, Karachi, Pakistan**.
- Never publish the complete residential address. It may be shared privately with confirmed students.

## Deliverables

- Complete source code
- Database schema and migrations
- Functional public website and two-administrator dashboard
- Course management and publishing
- Teacher management
- Registration management
- Monthly billing and payment management
- Logo concepts and visual assets
- Automated tests
- README documentation
- Environment configuration template
- Deployment instructions

## Completion criteria

- A static mockup does not count as a completed application.
- Applicable displayed information must be database-backed.
- Important actions must work.
- Test the full application before declaring it complete.
- Identify any feature that could not be implemented or tested.
