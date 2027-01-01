"""Interactive one-time administrator initialization and catalog setup."""

from __future__ import annotations

import getpass
import sys

from sqlalchemy import select

from duck_code_academy.db import make_session_factory
from duck_code_academy.models import AdminUser
from duck_code_academy.security import hash_password
from duck_code_academy.services.courses import seed_initial_courses

ADMIN_IDENTITIES = (
    ("m.aliyaan.shabbir", "M.Aliyaan Shabbir"),
    ("m.hassaan.shabbir", "M.Hassaan Shabbir"),
)


def initialize_admins() -> None:
    factory = make_session_factory()
    with factory() as session:
        existing = set(session.scalars(select(AdminUser.username)))
    expected = {username for username, _ in ADMIN_IDENTITIES}
    if expected <= existing:
        print("Both administrator accounts are already initialized; leaving them unchanged.")
        return
    if existing:
        raise RuntimeError(
            "Only one administrator account exists. Have the system owner resolve this partial setup before continuing."
        )

    while True:
        passwords: list[str] = []
        password_hashes: list[str] = []
        retry = False
        for _, full_name in ADMIN_IDENTITIES:
            print(f"Create the separate first-time password for {full_name}.")
            first = getpass.getpass("Password (at least 14 characters): ")
            second = getpass.getpass("Repeat password: ")
            if first != second:
                print("Passwords did not match. Start again.")
                retry = True
                break
            try:
                password_hash = hash_password(first)
            except ValueError as error:
                print(error)
                retry = True
                break
            passwords.append(first)
            password_hashes.append(password_hash)
        if retry:
            continue
        if passwords[0] == passwords[1]:
            print("Use a different password for each administrator. Start again.")
            continue
        break

    with factory.begin() as session:
        session.add_all(
            AdminUser(username=username, full_name=full_name, password_hash=password_hash)
            for (username, full_name), password_hash in zip(
                ADMIN_IDENTITIES, password_hashes, strict=True
            )
        )
    del passwords, password_hashes, first, second
    print("Initialized both independent administrator accounts.")


def seed_courses() -> None:
    factory = make_session_factory()
    with factory.begin() as session:
        count = seed_initial_courses(session)
    print(f"Added {count} missing draft course(s). Existing courses were left unchanged.")


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if args == ["init-admins"]:
        initialize_admins()
        return 0
    if args == ["seed-courses"]:
        seed_courses()
        return 0
    print("Usage: python -m duck_code_academy.cli {init-admins|seed-courses}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
