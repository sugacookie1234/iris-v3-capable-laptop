"""python -m iris.school setup | check | off

setup  Turn on the school sites and open the IRIS school browser so you can sign in once
       (Outlook, Moodle, Student Centre). Approve the Authenticator request on your phone yourself.
check  Read each site and report what IRIS found (no content beyond counts is printed).
off    Turn the school sites off. Your sign-in stays in the IRIS school browser profile.
"""
from __future__ import annotations

import argparse


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="IRIS school sites (Outlook web, Moodle, Student Centre).")
    parser.add_argument("action", choices=("setup", "check", "off"))
    options = parser.parse_args(argv)
    from iris.local_config import effective_environment, save_updates
    from iris.school import _read
    from iris.school.browser import SchoolBrowser, SchoolError
    if options.action == "off":
        save_updates({"IRIS_SCHOOL_BROWSER": "false"})
        print("School sites are off.")
        return 0
    if options.action == "setup":
        save_updates({"IRIS_SCHOOL_BROWSER": "true"})
        settings = dict(effective_environment())
        for site, label in (("outlook", "Outlook"), ("moodle", "Moodle"), ("schedule", "Student Centre")):
            try:
                SchoolBrowser(settings).open_for_sign_in(site)
            except SchoolError as error:
                print(error)
                return 1
            input(f"Sign in to {label} in the IRIS school browser (approve on your phone, tick 'Stay signed in'), "
                  "then press Enter here... ")
        print("Done. Run: python -m iris.school check")
        return 0
    settings = dict(effective_environment())
    for site in ("outlook", "moodle", "schedule", "grades"):
        result = _read(site, settings)
        if result["status"] != "ok":
            print(f"{site}: {result['message']}")
            continue
        counts = {k: len(v) for k, v in result.items() if isinstance(v, list)}
        print(f"{site}: works ({', '.join(f'{n} {k}' for k, n in counts.items())}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
