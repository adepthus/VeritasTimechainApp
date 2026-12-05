# -*- coding: utf-8 -*-
"""Pętla iteracji przedniej: pieczęć porządku, rodzic, mutacja, samocertyfikacja."""
from __future__ import annotations

from dataclasses import replace

import pytest

from veritas_iteration_loop import (
    GENESIS_PARENT_HASH,
    KDF_NOTE,
    VERIFIABILITY_CHALLENGED,
    VERIFIABILITY_UNVERIFIED,
    AnteriorIterationLoop,
    IterationLoopError,
    advance,
    sha256_hex,
    transition_verifiability,
    verify_chain,
)


def _fields(tag: str) -> dict:
    return {
        "hypothesis": f"Hipoteza kroku {tag}",
        "falsifier": f"Obserwacja, która obala krok {tag}",
        "input_sha256": sha256_hex(f"input-{tag}"),
        "procedure_sha256": sha256_hex(f"procedure-{tag}"),
        "output_sha256": sha256_hex(f"output-{tag}"),
    }


def test_genesis_step_starts_unverified_on_zero_parent():
    loop = AnteriorIterationLoop()
    step = loop.advance(**_fields("0"))

    assert step.index == 0
    assert step.parent_rolling_hash == GENESIS_PARENT_HASH
    assert step.parent_rolling_hash == "0" * 64
    assert step.verifiability == VERIFIABILITY_UNVERIFIED
    assert step.kdf_note == KDF_NOTE == "not-a-stream-key"
    assert step.challenge_ref is None
    assert len(step.rolling_hash) == 64
    assert loop.verify_chain() is True
    assert verify_chain([step]) is True
    assert verify_chain([]) is True


def test_two_step_chain_verifies():
    first = advance([], **_fields("0"))
    second = advance([first], **_fields("1"))

    assert second.index == 1
    assert second.parent_rolling_hash == first.rolling_hash
    assert second.verifiability == VERIFIABILITY_UNVERIFIED
    assert verify_chain([first, second]) is True


def test_broken_parent_is_rejected():
    first = advance([], **_fields("0"))
    fields = _fields("1")

    with pytest.raises(IterationLoopError):
        advance([first], parent_rolling_hash="ab" * 32, **fields)

    with pytest.raises(IterationLoopError):
        advance([first], parent_rolling_hash=GENESIS_PARENT_HASH, **fields)

    assert verify_chain([first]) is True


def test_mutated_output_sha256_fails_verify():
    first = advance([], **_fields("0"))
    second = advance([first], **_fields("1"))
    tampered = replace(second, output_sha256=sha256_hex("tampered-output"))

    assert tampered.output_sha256 != second.output_sha256
    assert tampered.rolling_hash == second.rolling_hash
    assert verify_chain([first, tampered]) is False
    assert verify_chain([first, second]) is True


def test_author_cannot_self_settle():
    step = advance([], **_fields("0"))

    with pytest.raises(IterationLoopError):
        transition_verifiability(step, "SETTLED_BY_ORACLE")

    with pytest.raises(IterationLoopError):
        transition_verifiability(step, "SETTLED_BY_CONSENSUS")

    assert step.verifiability == VERIFIABILITY_UNVERIFIED
    assert verify_chain([step]) is True


def test_external_challenge_ref_accepted_only_when_distinct_from_step_hash():
    first = advance([], **_fields("0"))
    second = advance([first], **_fields("1"))
    external = "lab-note:obserwacja-spoza-kroku"

    challenged = transition_verifiability(
        first,
        "CHALLENGED",
        challenge_ref=external,
    )

    assert challenged.verifiability == VERIFIABILITY_CHALLENGED
    assert challenged.challenge_ref == external
    assert challenged.rolling_hash == first.rolling_hash
    assert verify_chain([challenged, second]) is True

    with pytest.raises(IterationLoopError):
        transition_verifiability(first, "CHALLENGED", challenge_ref="")

    with pytest.raises(IterationLoopError):
        transition_verifiability(first, "CHALLENGED", challenge_ref="   ")

    with pytest.raises(IterationLoopError):
        transition_verifiability(first, "CHALLENGED", challenge_ref=None)

    with pytest.raises(IterationLoopError):
        transition_verifiability(
            first,
            "CHALLENGED",
            challenge_ref=first.rolling_hash,
        )

    with pytest.raises(IterationLoopError):
        transition_verifiability(
            first,
            "CHALLENGED",
            challenge_ref=first.rolling_hash.upper(),
        )
