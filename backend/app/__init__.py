"""Application package.

Loads .env into the process environment before anything else imports.

pydantic-settings reads .env into the Settings object only — it does not
export. Every platform integration reads its key with `os.getenv(...)`
(APOLLO_API_KEY, GOOGLE_API_KEY, PROXYCURL_API_KEY, ...), so none of them ever
saw a key written to .env; they only worked if the variable had been exported
in the shell first.

This lives in the package __init__ rather than in core.config so it cannot be
bypassed: importing `app.integrations.platform_integrations` directly, without
touching `app.core.config`, still gets the keys.

Declaring each key on Settings instead is not an option — several are
documented in .env.example but are not Settings fields (`extra = "ignore"`
drops them), so there would be nothing to read them from.

override=False, so a real environment variable still beats the file.
"""
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
