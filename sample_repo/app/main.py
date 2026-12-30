"""Command-line entry point for the sample project."""

import os

from auth import hash_password, login


def main():
    salt = os.urandom(16)
    password = input("Choose a password: ")
    users = {"demo": (salt, hash_password(password, salt))}
    attempt = input("Type it again to log in: ")
    print("Welcome!" if login(users, "demo", attempt) else "Wrong password.")


if __name__ == "__main__":
    main()
