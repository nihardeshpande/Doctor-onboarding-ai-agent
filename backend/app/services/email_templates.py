"""Invitation email templates."""
from __future__ import annotations


def render_invitation_email(
    doctor_name: str,
    doctor_email: str,
    registration_link: str,
) -> tuple[str, str]:
    """Render the invitation email content.

    Returns (plain_text, html_body).
    """
    plain_text = (
        f"Dr. {doctor_name}\n\n"
        f"We are building a healthcare platform that makes it easy for doctors to join "
        f"and provide care to patients.\n\n"
        f"We would love for you to join our platform. Please register here:\n"
        f"{registration_link}\n\n"
        f"If you have any questions, please reply to this email.\n\n"
        f"Doctor Outreach Team"
    )

    html_body = f"""\
<html>
<body>
    <p>Dr. {doctor_name}</p>

    <p>We are building a healthcare platform that makes it easy for doctors to join
    and provide care to patients.</p>

    <p>We would love for you to join our platform. Please register here:</p>
    <p><a href="{registration_link}">{registration_link}</a></p>

    <p>If you have any questions, please reply to this email.</p>

    <p>Doctor Outreach Team</p>
</body>
</html>
"""

    return plain_text, html_body
