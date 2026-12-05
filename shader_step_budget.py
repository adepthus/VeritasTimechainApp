# -*- coding: utf-8 -*-
"""Budżet kroków raymarchingu doklejany przy kompilacji.

Źródła presetów zostają. Pętla `for (int i = 0; i < N; i++)` dostaje stałą
górną granicę N (jak w pliku) i `break`, gdy uniform zejdzie poniżej N.
Na tierze innym niż eco uniform równa się największemu N, więc obraz się nie zmienia.
"""
from __future__ import annotations

import re

_FOR_LOOP = re.compile(
    r"for\s*\(\s*int\s+([A-Za-z_]\w*)\s*=\s*0\s*;\s*\1\s*<\s*(\d+)\s*;\s*\1\s*\+\+\s*\)\s*\{",
)


def apply_step_budget(source: str) -> tuple:
    """Zwraca (kod, cap). cap = 0, gdy nie ma takiej pętli albo break już jest."""
    text = source or ""
    literals = [int(match.group(2)) for match in _FOR_LOOP.finditer(text)]
    cap = max(literals) if literals else 0
    if cap <= 0 or "u_raymarch_steps" in text:
        return text, cap

    def _insert(match: re.Match) -> str:
        ident = match.group(1)
        limit = match.group(2)
        return (
            f"for (int {ident} = 0; {ident} < {limit}; {ident}++) {{\n"
            f"        if (float({ident}) >= u_raymarch_steps) break;"
        )

    return _FOR_LOOP.sub(_insert, text), cap


def steps_for_tier(cap: int, requested: int, tier: str, manual: bool = False) -> int:
    """Eco i ręczna skala mogą zejść poniżej cap. Wyższy tier zostaje przy cap."""
    requested = int(requested)
    if cap <= 0:
        return requested
    name = str(tier or "").lower()
    reduce = bool(manual) or name in ("eco", "low", "powersave", "battery")
    if reduce:
        return max(1, min(requested, cap))
    return cap
