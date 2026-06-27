# Customer Handoff Checklist

## Before Handoff

- Confirm server meets requirements.
- Confirm Docker is installed.
- Confirm app starts with Docker Compose.
- Confirm first admin account exists.
- Confirm document upload works.
- Confirm document status becomes `ready`.
- Confirm chat returns answer with sources.
- Confirm audit logs are visible to admin.
- Confirm backup command works.
- Confirm customer has deployment URL.

## Provide To Customer

- Repository access or release archive
- Deployment instructions
- First admin setup command
- Backup/restore instructions
- Update instructions
- License agreement
- Support contact

## Recommended First Demo

1. Login as admin.
2. Upload an employee handbook or policy document.
3. Wait until status is `ready`.
4. Ask a question from the document.
5. Open source preview.
6. Show audit logs.
7. Show settings health page.

## Acceptance Criteria

The installation is accepted when:

- Customer can login.
- Customer can upload documents.
- System indexes uploaded documents.
- Customer can ask questions.
- Answers include source citations.
- Admin can view audit logs.
- Backup instructions are delivered.
