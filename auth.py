"""
Signup and login for Smart Campus Commute.

Passwords are never stored: only a salted PBKDF2 hash is saved.
Uses only the Python standard library.
"""

import hashlib
import hmac
import os
import re
from datetime import datetime

import db


# =========================================================
# SETTINGS
# =========================================================

# Only these email domains may register. Subdomains are accepted too,
# so both name@sies.edu.in and name@gst.sies.edu.in work.
ALLOWED_EMAIL_DOMAIN = "sies.edu.in"

MIN_PASSWORD_LENGTH = 8

# After this many wrong passwords the account is locked for a while.
MAX_FAILED_ATTEMPTS = 5
LOCK_MINUTES = 5

PBKDF2_ITERATIONS = 600_000

_EMAIL_PATTERN = re.compile(r"^[a-z0-9._%+\-]+@[a-z0-9.\-]+\.[a-z]{2,}$")

GENERIC_LOGIN_ERROR = "Invalid email or password."


# =========================================================
# PASSWORD HASHING
# =========================================================

def hash_password(password):
    """Return 'pbkdf2_sha256$iterations$salt$hash' for a password."""

    salt = os.urandom(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS
    )

    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password, stored_hash):
    """Check a password against a stored hash."""

    try:
        algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$")

        if algorithm != "pbkdf2_sha256":
            return False

        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations)
        )

    except (ValueError, AttributeError):
        return False

    return hmac.compare_digest(digest.hex(), digest_hex)


# =========================================================
# VALIDATION
# =========================================================

def normalize_email(email):
    return (email or "").strip().lower()


def validate_email(email):
    """Return an error message, or None if the email is acceptable."""

    email = normalize_email(email)

    if not email:
        return "Please enter your institutional email ID."

    if not _EMAIL_PATTERN.match(email):
        return "Please enter a valid email address."

    domain = email.split("@")[1]

    if not (
        domain == ALLOWED_EMAIL_DOMAIN
        or domain.endswith("." + ALLOWED_EMAIL_DOMAIN)
    ):
        return (
            "Please use your SIES institutional email "
            f"(ending in @{ALLOWED_EMAIL_DOMAIN} or "
            f"@gst.{ALLOWED_EMAIL_DOMAIN})."
        )

    return None


def validate_password(password, email=""):
    """Return an error message, or None if the password is acceptable."""

    if len(password or "") < MIN_PASSWORD_LENGTH:
        return (
            f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
        )

    if not (
        any(c.isalpha() for c in password)
        and any(c.isdigit() for c in password)
    ):
        return "Password must contain both letters and numbers."

    if password.lower() == normalize_email(email):
        return "Password cannot be the same as your email."

    return None


# =========================================================
# SESSION USER
# =========================================================

def public_user(row):
    """
    The user fields that are safe to keep in the Streamlit session
    (no password hash, no lock data).
    """

    return {
        "user_id": row["user_id"],
        "name": row["name"],
        "email": row["email"],
        "home_name": row["home_name"],
        "home_lat": row["home_lat"],
        "home_lng": row["home_lng"],
    }


# =========================================================
# SIGNUP / LOGIN
# =========================================================

def signup(name, email, password, confirm_password, home=None):
    """
    Create an account.

    `home` is optional: (name, lat, lng) of the user's home location.

    Returns:
        (user_dict, None) on success
        (None, error_message) on failure
    """

    name = (name or "").strip()
    email = normalize_email(email)

    if not name:
        return None, "Please enter your name."

    if len(name) > 60:
        return None, "Name is too long (60 characters max)."

    error = validate_email(email)
    if error:
        return None, error

    error = validate_password(password, email)
    if error:
        return None, error

    if password != confirm_password:
        return None, "Passwords do not match."

    password_hash = hash_password(password)
    existing = db.get_user_by_email(email)

    if existing is not None:

        if existing["password_hash"]:
            return None, (
                "An account with this email already exists. "
                "Please log in."
            )

        # Account created before logins existed (no password yet):
        # let the owner set a password for it.
        db.set_password(existing["user_id"], password_hash, name)
        user_id = existing["user_id"]

    else:

        user_id = db.add_user(name, email, password_hash)

        if user_id is None:
            return None, (
                "An account with this email already exists. "
                "Please log in."
            )

    if home is not None:
        home_name, home_lat, home_lng = home
        db.update_home(user_id, home_name, home_lat, home_lng)

    return public_user(db.get_user_by_id(user_id)), None


def login(email, password):
    """
    Check an email and password.

    Returns:
        (user_dict, None) on success
        (None, error_message) on failure
    """

    email = normalize_email(email)

    if not email or not password:
        return None, "Please enter your email and password."

    user = db.get_user_by_email(email)

    if user is None:
        return None, GENERIC_LOGIN_ERROR

    # Temporarily locked after too many wrong passwords?
    if user["locked_until"]:

        locked_until = datetime.fromisoformat(user["locked_until"])
        remaining = locked_until - datetime.now()

        if remaining.total_seconds() > 0:
            minutes = int(remaining.total_seconds() // 60) + 1
            return None, (
                "Too many failed attempts. "
                f"Try again in {minutes} minute(s)."
            )

    if not user["password_hash"]:
        return None, (
            "This account has no password yet. "
            "Use the Sign up tab with the same email to set one."
        )

    if not verify_password(password, user["password_hash"]):
        db.register_failed_login(
            user["user_id"],
            MAX_FAILED_ATTEMPTS,
            LOCK_MINUTES
        )
        return None, GENERIC_LOGIN_ERROR

    db.clear_failed_logins(user["user_id"])

    return public_user(user), None
