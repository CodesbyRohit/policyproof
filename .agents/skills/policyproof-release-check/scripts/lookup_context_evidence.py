#!/usr/bin/env python3
"""Capture a minimal evidence record for one existing Knowledge Catalog entry."""

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request

HOST = "https://dataplex.googleapis.com"
MAX_RESPONSE = 65_536
PROJECT = re.compile(r"(?:[a-z][a-z0-9-]{4,28}[a-z0-9]|[0-9]{1,20})")
LOCATION = re.compile(r"[a-z][a-z0-9-]{0,39}")
ENTRY = re.compile(r"[@A-Za-z0-9_.-]+(?:/[@A-Za-z0-9_.-]+)*")


class LookupError(RuntimeError):
    """Bounded error with no cloud headers, identifiers, or response body."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def gcloud_token():
    try:
        result = subprocess.run(
            ["gcloud", "auth", "print-access-token", "--quiet"],
            check=True, capture_output=True, text=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise LookupError("Existing gcloud authentication unavailable.") from exc
    token = result.stdout.strip()
    if not token or not token.isascii() or any(c.isspace() or ord(c) < 33 for c in token):
        raise LookupError("Existing gcloud authentication returned no usable token.")
    return token


def make_request(project, location, entry):
    if not PROJECT.fullmatch(project) or not LOCATION.fullmatch(location):
        raise LookupError("Provide a valid project ID or number and lowercase location.")
    prefix = f"projects/{project}/locations/{location}/entryGroups/"
    if not entry.startswith(prefix):
        raise LookupError("Provide a full entry name in the same project and location.")
    group, sep, entry_id = entry[len(prefix):].partition("/entries/")
    if (
        not sep or not re.fullmatch(r"[@A-Za-z0-9_-]+", group)
        or not ENTRY.fullmatch(entry_id)
        or {"..", "."}.intersection(entry_id.split("/"))
    ):
        raise LookupError("Invalid full Knowledge Catalog entry name.")
    url = f"{HOST}/v1/projects/{project}/locations/{location}:lookupContext"
    body = {"resources": [entry], "options": {"format": "yaml", "context_budget": "1200"}}
    return url, body


def capture(project, location, entry, *, token_provider=gcloud_token, opener=None):
    url, body = make_request(project, location, entry)
    token = token_provider()
    request = urllib.request.Request(
        url, json.dumps(body).encode("utf-8"),
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    opener = opener or urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(request, timeout=20) as response:
            raw = response.read(MAX_RESPONSE + 1)
    except urllib.error.HTTPError as exc:
        raise LookupError(f"LookupContext failed (HTTP {exc.code}); no evidence captured.") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise LookupError("LookupContext transport failed; no evidence captured.") from exc
    if len(raw) > MAX_RESPONSE:
        raise LookupError("LookupContext response exceeded the local evidence size limit.")
    try:
        payload = json.loads(raw)
    except (UnicodeError, ValueError) as exc:
        raise LookupError("LookupContext returned an invalid response.") from exc
    context = payload.get("context") if isinstance(payload, dict) else None
    if not isinstance(context, str) or not context.strip():
        raise LookupError("LookupContext did not return nonempty context; no evidence captured.")
    return {
        "source": "google-cloud-knowledge-catalog-lookupContext",
        "observed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "context_characters": len(context),
        "status": "nonempty-context",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=os.getenv("GOOGLE_CLOUD_PROJECT", ""))
    parser.add_argument("--location", default=os.getenv("POLICYPROOF_LOCATION", ""))
    parser.add_argument("--entry", default=os.getenv("POLICYPROOF_ENTRY", ""))
    args = parser.parse_args()
    try:
        print(json.dumps(capture(args.project, args.location, args.entry)))
    except LookupError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
