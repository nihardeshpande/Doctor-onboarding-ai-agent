---
name: "source-command-seed-user"
description: "Seed the database with one realistic Indian test user"
---

# source-command-seed-user

Use this skill when the user asks to run the migrated source command `seed-user`.

## Command Template

# Seed User Command

Generate and insert one realistic Indian test user into the project's existing database.

## Strict Execution Rules

1. Execute all shell commands exclusively through Bash.
2. Use Python 3 for all database inspection, data generation, and insertion.
3. Never use Node.js, JavaScript, PHP, Ruby, or other runtimes.
4. Do not use ORM migrations or modify the database schema.
5. Never delete, truncate, or overwrite existing records.
6. Inspect the existing project before writing any database code.
7. Use the project's existing database configuration and dependencies.

## Step 1: Understand the Database

Use Bash commands to inspect the project:

- Identify the database technology.
- Locate database configuration and connection settings.
- Find the existing users table definition or model.
- Identify all required columns, their types, defaults, constraints, and nullable fields.
- Identify the primary key and email uniqueness constraints.
- Determine the existing database connection method.

Use Python 3 to inspect the actual database schema when necessary.

Do not assume column names or database technology.

## Step 2: Generate the User

Generate one realistic Indian test user.

Requirements:

- Indian first and last name.
- Unique, realistic email address.
- Password: `password123`.
- Hash the password using Werkzeug's `generate_password_hash`.
- Set `created_at` to the current timestamp.
- Populate other required columns using appropriate values based on the schema.

Use Python 3's `secrets` or `uuid` module to ensure email uniqueness.

Example generated user:

- Name: Aarav Kulkarni
- Email: aarav.kulkarni@example.com
- Password: password123
- Created At: Current timestamp

The example is illustrative. Generate fresh values on every execution.

## Step 3: Insert into Database

Write and execute a Python 3 script through Bash.

Example command structure:

```bash
python3 - <<'PY'
import secrets
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash

# Import the existing project database connection.
# Inspect the existing users schema.
# Generate a unique Indian user's details.
# Hash password123 using generate_password_hash().
# Insert using parameterized SQL.
# Commit the transaction.
# Fetch the inserted record for confirmation.
PY
```

Important:

- Adapt the script to the actual database and project configuration.
- Use parameterized SQL exclusively.
- Never construct SQL by concatenating user values.
- Check email uniqueness before insertion.
- Handle database errors and roll back failed transactions.
- Do not print success unless the transaction commits successfully.
- Close database connections properly.
- Do not expose database credentials.

## Step 4: Confirmation

After successful insertion, print a confirmation containing the actual inserted values:

```text
========================================
       USER CREATED SUCCESSFULLY
========================================

ID:          <inserted ID>
Name:        <inserted name>
Email:       <inserted email>
Password:    password123
Hash:        <stored password hash>
Created At:  <actual database timestamp>

========================================
```

Never print the plaintext password. Display the hash and indicate that the password is `password123` if needed.

## Step 5: Validation

After insertion:

1. Fetch the inserted user from the database.
2. Verify that the email matches.
3. Verify that the password hash is valid using Werkzeug's `check_password_hash`.
4. Verify that `created_at` is populated.
5. Print the confirmation only after successful validation.

If anything fails, print a meaningful error and do not claim that the user was created.
