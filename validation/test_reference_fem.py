"""Closed-form benchmarks independent of the production ANSYS bridge."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
from reference_fem import (
    axial_bar,
    cantilever_tip,
    constrained_solve,
    simply_supported_center,
    torsion_shaft,
    triangle_truss_apex,
)

E = 210e9  # Pa, illustrative steel, not measured MSKU material
A = 2e-4  # m²
INERTIA = 8e-9  # m⁴
L = 1.2  # m
P = 100.0  # N


def test_axial_closed_form() -> None:
    actual = axial_bar(L, A, E, P)
    assert actual == pytest.approx(P * L / (E * A), rel=1e-12)
    assert axial_bar(L, A, 2 * E, P) == pytest.approx(actual / 2, rel=1e-12)
    assert axial_bar(L, A, E, 0) == 0


def test_cantilever_closed_form_and_equilibrium() -> None:
    actual, reactions = cantilever_tip(L, E, INERTIA, -P)
    assert actual == pytest.approx(-P * L**3 / (3 * E * INERTIA), rel=1e-12)
    assert reactions[0] == pytest.approx(P, rel=1e-12)
    assert reactions[1] == pytest.approx(P * L, rel=1e-12)


def test_simply_supported_closed_form_and_symmetry() -> None:
    actual, reactions = simply_supported_center(L, E, INERTIA, -P)
    assert actual == pytest.approx(-P * L**3 / (48 * E * INERTIA), rel=1e-12)
    assert reactions[0] == pytest.approx(P / 2, rel=1e-12)
    assert reactions[4] == pytest.approx(P / 2, rel=1e-12)


def test_circular_shaft_torsion_closed_form() -> None:
    radius = 0.012
    shear = E / (2 * (1 + 0.3))
    polar = math.pi * radius**4 / 2
    torque = 25.0
    assert torsion_shaft(L, polar, shear, torque) == pytest.approx(
        torque * L / (shear * polar), rel=1e-12
    )


def test_three_bar_truss_virtual_work_and_equilibrium() -> None:
    span, height = 2.0, 0.75
    diagonal = math.hypot(span / 2, height)
    sine = height / diagonal
    tangent = height / (span / 2)
    expected = -P / (E * A) * (
        diagonal / (2 * sine**2) + span / (4 * tangent**2)
    )
    actual, reactions = triangle_truss_apex(span, height, A, E, P)
    assert actual == pytest.approx(expected, rel=1e-12)
    assert reactions[1] == pytest.approx(P / 2, rel=1e-12)
    assert reactions[3] == pytest.approx(P / 2, rel=1e-12)
    assert reactions[0] == pytest.approx(0, abs=1e-10)


def test_invalid_and_singular_system_rejected() -> None:
    with pytest.raises(ValueError, match="positive"):
        axial_bar(L, 0, E, P)
    with pytest.raises(ValueError, match="Singular"):
        constrained_solve(np.zeros((2, 2)), np.array([0, P]), (0,))
    with pytest.raises(ValueError, match="Non-finite"):
        constrained_solve(np.eye(2), np.array([0, float("nan")]), (0,))


def test_versioned_benchmark_dataset_matches_independent_solutions() -> None:
    dataset = json.loads((Path(__file__).parent / "benchmarks.json").read_text())
    assert dataset["schemaVersion"] == 1
    assert dataset["classification"] == "SYNTHETIC_ANALYTICAL_BENCHMARK_NOT_VEHICLE_DATA"
    values = {
        "axial_bar": axial_bar(L, A, E, P),
        "cantilever_tip": cantilever_tip(L, E, INERTIA, -P)[0],
        "simply_supported_center": simply_supported_center(L, E, INERTIA, -P)[0],
        "circular_shaft_torsion": torsion_shaft(L, math.pi * 0.012**4 / 2, E / 2.6, 25),
        "three_bar_truss": triangle_truss_apex(2, 0.75, A, E, P)[0],
    }
    assert {case["id"] for case in dataset["cases"]} == set(values)
    for case in dataset["cases"]:
        assert values[case["id"]] == pytest.approx(case["expected"], rel=1e-12)
