"""KSR-48 program DSL + sandbox tests. Small, deterministic, no long campaigns."""
from __future__ import annotations

import pytest

from cain.ksr48.dsl import Program, ProgramError, Step, validate
from cain.ksr48.program_improver import SEED_G0, ProgramArchive, mutate, random_program
from cain.ksr48.sandbox import UnsafeProgram, compile_source


def test_seed_is_valid_and_hashable():
    validate(SEED_G0)
    assert len(SEED_G0.root()) == 64
    assert "mine(" in SEED_G0.describe()


def test_unknown_op_rejected():
    with pytest.raises(ProgramError):
        validate(Program((Step("explode", (1,)),)))


def test_out_of_range_rejected():
    with pytest.raises(ProgramError):
        validate(Program((Step("mine", (999,)),)))
    with pytest.raises(ProgramError):
        validate(Program((Step("trim", (1,)),)))


def test_ir_budget_total_is_capped():
    with pytest.raises(ProgramError):
        validate(Program((Step("ir", (160,)), Step("ir", (160,)))))


def test_too_many_steps_rejected():
    with pytest.raises(ProgramError):
        validate(Program(tuple(Step("pairs", (2,)) for _ in range(7))))


def test_source_compiler_roundtrip():
    p = compile_source('program(mine(16, verify=True), pairs(8), ir(120), trim(128))')
    validate(p)
    assert [s.op for s in p.steps] == ["mine", "pairs", "ir", "trim"]
    assert dict(p.steps[0].flags)["verify"] is True


@pytest.mark.parametrize("src", [
    "import os",
    "program(__import__('os'))",
    "program(mine(eval('1')))",
    "program(mine(9000))",
    "program(mine(4), program(pairs(2)))",
    "program(mine(4, shell=True))",
    "open('/etc/passwd')",
])
def test_source_rejects_unsafe_or_out_of_range(src):
    with pytest.raises((UnsafeProgram, ProgramError)):
        compile_source(src)


def test_archive_is_hash_chained_and_append_only():
    a = ProgramArchive()
    r0 = a.root
    a.admit(SEED_G0, 0.1, 1, "x", "test")
    assert a.root != r0
    assert a.incumbent() == SEED_G0
    assert len(a.records) == 2


def test_mutation_and_random_programs_stay_valid():
    for i in range(20):
        p = random_program(__import__("random").Random(i))
        validate(p)
        validate(mutate(p, __import__("random").Random(100 + i)))
