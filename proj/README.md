# Library Membership Management System

A responsive Django web app for managing library members and membership subscriptions. It intentionally does **not** include book inventory, issue, or return features.

## Included
- Admin login and shared member database
- Member profile, contact information and optional photo
- Auto-generated membership IDs
- Membership plans, start/end dates, active/expired status
- Search by name, member ID, or mobile
- Membership renewal
- Record payment and payment history
- Dashboard counts and memberships expiring within 7 days
- Responsive layout for phones and desktops
- SQLite for local development; PostgreSQL supported through `DATABASE_URL`

## Run on Windows
1. Install Python 3.10 or newer.
2. Extract the ZIP and open the project folder in Command Prompt.
3. Run:

```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
py manage.py makemigrations members
py manage.py migrate
py manage.py createsuperuser
py manage.py runserver
```

4. Open `http://127.0.0.1:8000/` and sign in with the superuser account.

## Create additional administrators
- Sign in to `/django-admin/`.
- Open Users and add each administrator separately.
- Enable **Active** and **Staff status** for each admin.
- Give them access to the app. For full app access, this starter project allows any authenticated active account to use the membership screens.
- Keep superuser access only for the owner. Do not share the owner password.

## Use on 5–6 phones
The app must be deployed to a public HTTPS hosting service, with one shared PostgreSQL database. Do not use separate SQLite copies on each phone. Set environment variables:
- `SECRET_KEY`: a long random secret
- `DEBUG=False`
- `ALLOWED_HOSTS=your-domain.example`
- `DATABASE_URL`: PostgreSQL connection URL

Then create admin users on the deployed instance and share the HTTPS website address. Each admin can open it in a phone browser and use **Add to Home Screen**. This is a web app/PWA-style mobile layout, not a native Play Store APK.

## Important production checklist
- Configure HTTPS and secure cookies at the host.
- Set a strong unique `SECRET_KEY`.
- Back up PostgreSQL regularly.
- Restrict staff permissions and use individual accounts.
- Add audit logs before using it for sensitive real-world membership records.
- Test payment totals and renewal rules with sample records before launch.

## Notes
- Membership duration is calculated by calendar months on renewal.
- This is a starter project, not a payment gateway integration.
- `python-dateutil` is required for renewal date calculations; install it with `pip install python-dateutil` or add it to requirements. 
