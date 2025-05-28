# app/utils_web.py

from flask import flash
from datetime import datetime

def format_datetime_pretty(dt_string_utc):
    """
    Formats a UTC datetime string into a more readable format.
    Example: '2023-05-28T10:30:00Z' -> 'May 28, 2023, 10:30 AM UTC'
    """
    if not dt_string_utc:
        return "N/A"
    try:
        dt_obj = datetime.strptime(dt_string_utc, '%Y-%m-%dT%H:%M:%SZ')
        return dt_obj.strftime('%b %d, %Y, %I:%M %p UTC')
    except ValueError:
        return dt_string_utc # Return original if parsing fails

def flash_errors(form):
    """Flashes form errors to the user."""
    for field, errors in form.errors.items():
        for error in errors:
            flash(f"Error in the {getattr(form, field).label.text} field - {error}", 'danger')

# Example: You could add functions to help with pagination,
# user session management, or complex form handling logic here.

if __name__ == '__main__':
    print(format_datetime_pretty('2024-07-15T23:45:00Z'))
    print(format_datetime_pretty(None))
    print(format_datetime_pretty('Invalid DateTime'))