"""Where the school browser may go, and how IRIS recognises a sign-in it must leave to the owner.

IRIS reads Outlook web, Moodle and the Concordia Student Centre through a dedicated Edge profile the
owner signs into themselves. IRIS never types, clicks or submits: it only opens allowlisted pages
and reads their text. A sign-in or Authenticator page pauses IRIS until the owner has finished; any
other unexpected page ends the session (lockdown).
"""
from __future__ import annotations

from urllib.parse import urlsplit

# The pages IRIS opens itself. The owner can extend these with IRIS_SCHOOL_DOMAINS (comma-separated).
SITES = {
    "outlook": "https://outlook.office.com/mail/inbox",
    "moodle": "https://moodle.concordia.ca/moodle/calendar/view.php?view=upcoming",
    "schedule": "https://campus.concordia.ca/psp/pscsprd/EMPLOYEE/SA/c/SA_LEARNER_SERVICES.SSR_SSENRL_LIST.GBL",
    "grades": "https://campus.concordia.ca/psp/pscsprd/EMPLOYEE/SA/c/SA_LEARNER_SERVICES.SSR_SSENRL_GRADE.GBL",
}
APP_HOSTS = ("outlook.office.com", "outlook.office365.com", "moodle.concordia.ca", "campus.concordia.ca",
             "my.concordia.ca")
# Where a sign-in (password, Authenticator approval) happens. The owner acts here, never IRIS.
SIGN_IN_HOSTS = ("login.microsoftonline.com", "login.microsoft.com", "login.live.com", "account.live.com",
                 "mysignins.microsoft.com", "fas.concordia.ca", "sso.concordia.ca")
SIGN_IN_PATHS = ("/login", "/signin", "/sso", "/adfs/", "/cas/", "/saml")
SIGN_IN_WORDS = ("approve sign in request", "approve sign-in request", "enter code", "authenticator",
                 "verify your identity", "stay signed in?", "pick an account", "enter password",
                 "sign in to your account", "netname", "session has expired")


def _host(url: str) -> str:
    try:
        parts = urlsplit(url)
    except ValueError:
        return ""
    return (parts.hostname or "").lower() if parts.scheme == "https" else ""


def _matches(host: str, allowed) -> bool:
    return any(host == item or host.endswith("." + item) for item in allowed)


def app_hosts(settings=None) -> tuple[str, ...]:
    extra = str((settings or {}).get("IRIS_SCHOOL_DOMAINS", "") or "")
    added = tuple(h.strip().lower() for h in extra.split(",") if h.strip() and "/" not in h and " " not in h.strip())
    return APP_HOSTS + added


def classify(url: str, text: str = "", settings=None) -> str:
    """'app' (allowed school page), 'sign_in' (owner must act), or 'blocked' (end the session)."""
    host = _host(url)
    if not host:
        return "blocked"  # not https, about:blank, a file, a data: page...
    if _matches(host, SIGN_IN_HOSTS):
        return "sign_in"
    if _matches(host, app_hosts(settings)):
        path = urlsplit(url).path.lower()
        lowered = (text or "")[:4000].lower()
        if any(marker in path for marker in SIGN_IN_PATHS) or any(word in lowered for word in SIGN_IN_WORDS):
            return "sign_in"
        return "app"
    return "blocked"


def site_url(name: str) -> str:
    if name not in SITES:
        raise ValueError(f"Unknown school page: {name}.")
    return SITES[name]
