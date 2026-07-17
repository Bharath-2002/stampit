"""Guardrails: enforce the layered-architecture import rule and app boot.

Layer order (low -> high): entities -> services -> features -> api.
A module may only import from its own layer or a lower one.
"""

import re
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src" / "stampit"

# For each layer, the set of higher layers it must never import from.
FORBIDDEN = {
    "entities": {"services", "features", "api"},
    "services": {"features", "api"},
    "features": {"api"},
    "api": set(),
}

_IMPORT_RE = re.compile(r"^\s*(?:from|import)\s+stampit\.(\w+)", re.MULTILINE)


def test_layers_only_import_downward():
    violations = []
    for layer, banned in FORBIDDEN.items():
        for path in (SRC / layer).rglob("*.py"):
            for imported in _IMPORT_RE.findall(path.read_text()):
                if imported in banned:
                    rel = path.relative_to(SRC)
                    violations.append(f"{rel} imports stampit.{imported}")
    assert not violations, "Layering violations:\n" + "\n".join(violations)


async def test_health(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
