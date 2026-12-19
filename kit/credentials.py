"""Putting a provider's key on a request, from wherever this machine keeps it.

A church's settings are the church's, the same on every machine; a key is the
machine's. So a key this machine holds (in its environment, or in .env) is used first.
`credential` in a provider's settings names the key in one agent's secure store, where
the store puts it on each request itself; it is used only where there is no key here,
and a machine without that store is told to keep the key itself, never to change the
church's settings. The key is never printed, and never written anywhere by this code.
"""

from __future__ import annotations

import sys
import urllib.request

# Where one agent's secure store keeps the code that puts a stored key on a request.
STORE_HELPER = "/opt/muse/skills/custom-connector-setup/bin"


def _store():
    """The secure store's way of putting a key on a request, or None on a machine
    without one."""
    if STORE_HELPER not in sys.path:
        sys.path.insert(0, STORE_HELPER)
    try:
        from dynamic_credentials import add_surrogate_to_request
    except ImportError:
        return None
    return add_surrogate_to_request


def store_here() -> bool:
    return _store() is not None


def available(settings: dict, key_name: str) -> bool:
    """Whether this machine can put the key on a request: the key itself is here, or the
    store that holds the one named in `credential` is."""
    from .settings import secret

    return bool(secret(key_name)) or (bool(settings.get("credential")) and store_here())


def authorise(request: urllib.request.Request, settings: dict, *, provider: str, key_name: str, hosts: list[str],
              header: str = "Authorization", missing: str = "") -> None:
    """Put the key on a request. `header` "Authorization" carries it as a bearer token;
    any other header carries it as it is. `missing` is what to say when there is none."""
    from .settings import secret

    key = secret(key_name)
    if key:
        request.add_header(header, f"Bearer {key}" if header == "Authorization" else key)
        return
    credential = str(settings.get("credential") or "")
    if credential:
        put = _store()
        if put is None:
            raise SystemExit(
                f"This machine has no {key_name}, and the 'credential' in config/{provider}.toml ({credential!r}) is a key in "
                f"the secure store of an agent that has one, which this machine does not have. On this machine, put the key in "
                f".env as {key_name} (or in the environment). Leave config/{provider}.toml as it is: it is right for that agent.")
        put(request, credential, allowed_hosts=hosts)
        return
    raise SystemExit(missing or f"{key_name} is not set. Put it in .env or in this machine's environment.")
