"""Build the messages the sample project would email. Nothing is really sent."""

from email.message import EmailMessage


def welcome_message(address, username):
    """Greet a person who has just signed up."""
    message = EmailMessage()
    message["To"] = address
    message["Subject"] = "Welcome"
    message.set_content(f"Hello {username}, your account is ready.")
    return message
