"""Apeluri Composio: proxy REST (cont normal) + playground-execute (dev project).

Toate comenzile rulează cu TERM=dumb/NO_COLOR/CI ca să primească JSON, nu TUI.
"""
import json
import os
import subprocess

COMPOSIO = os.path.expanduser("~/.composio/composio")
ENV = {**os.environ, "TERM": "dumb", "NO_COLOR": "1", "CI": "1"}


def _run(args, cwd=None, timeout=300):
    p = subprocess.run([COMPOSIO, *args], capture_output=True, text=True,
                       timeout=timeout, cwd=cwd, env=ENV)
    return p.stdout.strip(), p.stderr.strip()


def _json(out, err=""):
    try:
        return json.loads(out)
    except Exception:
        return {"__error__": (out or err)[:600]}


def proxy(url, toolkit, account=None, method=None, data=None, headers=(), timeout=300):
    """Apel REST prin contul conectat (Composio injectează auth)."""
    args = ["proxy", url, "--toolkit", toolkit]
    if account:
        args += ["--account", account]
    if method:
        args += ["-X", method]
    for h in headers:
        args += ["-H", h]
    if data is not None:
        args += ["-d", data if isinstance(data, str) else json.dumps(data)]
    return _json(*_run(args, timeout=timeout))


def dev_exec(slug, payload, user_id, dev_cwd, timeout=300):
    """Execută un tool în dev project (singura cale care vede scope-uri custom)."""
    args = ["dev", "playground-execute", slug, "-d", json.dumps(payload),
            "--user-id", user_id, "--dangerously-allow"]
    d = _json(*_run(args, cwd=dev_cwd, timeout=timeout))
    if isinstance(d, dict) and "successful" in d:
        return d.get("data") if d.get("successful") else {"__error__": d.get("error")}
    return d


def dev_connections(dev_cwd, toolkits="google_classroom"):
    d = _json(*_run(["dev", "connected-accounts", "list", "--toolkits", toolkits], cwd=dev_cwd))
    return d if isinstance(d, list) else []
