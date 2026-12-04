"""Mock tools for Exercise 2. Provided complete.

They read data/company.json, standing in for internal APIs (service catalog, incident tracker).
Tools that take `services` accept a list or a single name, so one call can cover many services:
that keeps plans static (no loops), which is what makes them checkable as a DAG.
"""
from __future__ import annotations

import inspect
import json

from common import llm
from common.data import load_company

COMPANY = load_company()
SERVICES = COMPANY["services"]
OWNER = {s: team for team, info in COMPANY["teams"].items() for s in info["owns"]}


def _as_list(services) -> list[str]:
    return [services] if isinstance(services, str) else list(services)


def find_service(name: str) -> str:
    """Resolve a loose service name ("the ledger", "auth svc") to its service id."""
    key = name.lower().removeprefix("the ").strip().replace(" ", "-").replace("svc", "service")
    for sid in SERVICES:
        if key in (sid, sid.removesuffix("-service")):
            return sid
    raise ValueError(f"Unknown service {name!r}. Known: {', '.join(SERVICES)}")


def get_dependents(service: str, transitive: bool = False) -> list[str]:
    """Services that depend on `service`. With transitive=True, also services that depend on those, and so on."""
    found, frontier = [], [service]
    while frontier:
        current = frontier.pop(0)
        for sid, info in SERVICES.items():
            if current in info["depends_on"] and sid not in found:
                found.append(sid)
                if transitive:
                    frontier.append(sid)
    return found


def get_owner(services) -> dict:
    """Owning team and team lead for each service: {service: {"team": ..., "lead": ...}}."""
    out = {}
    for s in _as_list(services):
        team = OWNER[s]
        out[s] = {"team": team, "lead": COMPANY["teams"][team]["lead"]}
    return out


def search_incidents(services, limit: int = 1) -> dict:
    """Most recent incidents per service, newest first: {service: [{"id", "date", "cause"}]}."""
    out = {}
    for s in _as_list(services):
        hits = sorted((i for i in COMPANY["incidents"] if i["service"] == s), key=lambda i: i["date"], reverse=True)
        out[s] = [{"id": i["id"], "date": i["date"], "cause": i["cause"]} for i in hits[:limit]]
    return out


def summarize(text) -> str:
    """Summarize any text or tool output in 2-4 sentences (calls the LLM)."""
    body = text if isinstance(text, str) else json.dumps(text, indent=1)
    return llm.chat(f"Summarize in 2-4 sentences for an engineering manager:\n\n{body}", max_tokens=250)


def draft_message(owners: dict, note: str, incidents: dict | None = None) -> dict:
    """One message per team. `owners` is get_owner's output; `incidents` is search_incidents' output (optional)."""
    by_team: dict[str, dict] = {}
    for service, info in owners.items():
        entry = by_team.setdefault(info["team"], {"lead": info["lead"], "services": []})
        entry["services"].append(service)
    messages = {}
    for team, entry in by_team.items():
        lines = [f"Hi {entry['lead']}, heads-up for {team}: {note}", "Your affected services:"]
        for s in entry["services"]:
            last = (incidents or {}).get(s) or []
            extra = f" (last incident {last[0]['id']} on {last[0]['date']}: {last[0]['cause']})" if last else ""
            lines.append(f"- {s}{extra}")
        messages[team] = "\n".join(lines)
    return messages


TOOLS = {f.__name__: f for f in (find_service, get_dependents, get_owner, search_incidents, summarize, draft_message)}


def describe_tools(names=None) -> str:
    """Signature + docstring for each tool, ready to paste into a prompt."""
    return "\n".join(
        f"- {name}{inspect.signature(fn)}: {inspect.getdoc(fn)}"
        for name, fn in TOOLS.items()
        if names is None or name in names
    )
