"""Application settings, read from environment variables.

Keeping settings in one place means no other file needs to read os.environ,
and secrets never have to be written into the code.
"""

import os

from dotenv import load_dotenv

# Copies values from a local .env file into the environment, if the file exists.
load_dotenv()

PORT = int(os.getenv("PORT", "5000"))
DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
