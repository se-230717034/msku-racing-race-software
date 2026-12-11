"""Independent, small-displacement 1D/2D FEM reference calculations.

Not a chassis solver and not an ANSYS substitute. SI units throughout.
No imports from the Dynamics Studio engineering or bridge packages.
"""

from __future__ import annotations

import numpy as np
from scipy.linalg import solve


def constrained_solve(
    stiffness: np.ndarray, loads: np.ndarray, fixed_dofs: tuple[int, ...]
) -> tuple[np.ndarray, np.ndarray]:
    """Solve K u = f with prescribed zero displacement; return u and K u - f."""
    k = np.asarray(stiffness, dtype=float)
    f = np.asarray(loads, dtype=float)
    if k.ndim != 2 or k.shape[0] != k.shape[1] or f.shape != (k.shape[0],):
        raise ValueError("Stiffness and load dimensions disagree")
    if not np.all(np.isfinite(k)) or not np.all(np.isfinite(f)):
        raise ValueError("Non-finite stiffness or load")
    if not np.allclose(k, k.T, rtol=1e-12, atol=1e-12):
        raise ValueError("Stiffness must be symmetric")
    fixed = set(fixed_dofs)
    if any(dof < 0 or dof >= len(f) for dof in fixed):
        raise ValueError("Fixed DOF outside system")
    free = np.array([dof for dof in range(len(f)) if dof not in fixed], dtype=int)
    if free.size == 0:
        raise ValueError("No free DOFs")
    reduced = k[np.ix_(free, free)]
    if np.linalg.matrix_rank(reduced) < free.size:
        raise ValueError("Singular or underconstrained structure")
    u = np.zeros(len(f))
    u[free] = solve(reduced, f[free], assume_a="sym")
    return u, k @ u - f


def axial_bar(length_m: float, area_m2: float, young_pa: float, force_n: float) -> float:
    if min(length_m, area_m2, young_pa) <= 0:
        raise ValueError("Length, area and modulus must be positive")
    stiffness = young_pa * area_m2 / length_m * np.array([[1, -1], [-1, 1]])
    displacement, _ = constrained_solve(stiffness, np.array([0, force_n]), (0,))
    return float(displacement[1])


def torsion_shaft(length_m: float, polar_m4: float, shear_pa: float, torque_nm: float) -> float:
    if min(length_m, polar_m4, shear_pa) <= 0:
        raise ValueError("Length, polar moment and shear modulus must be positive")
    stiffness = shear_pa * polar_m4 / length_m * np.array([[1, -1], [-1, 1]])
    angle, _ = constrained_solve(stiffness, np.array([0, torque_nm]), (0,))
    return float(angle[1])


def beam_stiffness(length_m: float, young_pa: float, inertia_m4: float) -> np.ndarray:
    if min(length_m, young_pa, inertia_m4) <= 0:
        raise ValueError("Length, modulus and inertia must be positive")
    span = length_m
    return young_pa * inertia_m4 / span**3 * np.array(
        [
            [12, 6 * span, -12, 6 * span],
            [6 * span, 4 * span**2, -6 * span, 2 * span**2],
            [-12, -6 * span, 12, -6 * span],
            [6 * span, 2 * span**2, -6 * span, 4 * span**2],
        ]
    )


def cantilever_tip(
    length_m: float, young_pa: float, inertia_m4: float, force_n: float
) -> tuple[float, np.ndarray]:
    loads = np.array([0, 0, force_n, 0], dtype=float)
    displacement, reactions = constrained_solve(
        beam_stiffness(length_m, young_pa, inertia_m4), loads, (0, 1)
    )
    return float(displacement[2]), reactions


def simply_supported_center(
    length_m: float, young_pa: float, inertia_m4: float, force_n: float
) -> tuple[float, np.ndarray]:
    if length_m <= 0:
        raise ValueError("Length must be positive")
    k = np.zeros((6, 6))
    local = beam_stiffness(length_m / 2, young_pa, inertia_m4)
    for start in (0, 2):
        k[start : start + 4, start : start + 4] += local
    loads = np.zeros(6)
    loads[2] = force_n
    displacement, reactions = constrained_solve(k, loads, (0, 4))
    return float(displacement[2]), reactions


def triangle_truss_apex(
    span_m: float, height_m: float, area_m2: float, young_pa: float, downward_n: float
) -> tuple[float, np.ndarray]:
    """Pin at left, vertical roller at right, downward apex point load."""
    if min(span_m, height_m, area_m2, young_pa) <= 0 or downward_n < 0:
        raise ValueError("Positive geometry/material and nonnegative load required")
    points = np.array([[0, 0], [span_m, 0], [span_m / 2, height_m]])
    k = np.zeros((6, 6))
    for i, j in ((0, 1), (0, 2), (1, 2)):
        direction = points[j] - points[i]
        length = float(np.linalg.norm(direction))
        c, s = direction / length
        g = np.array([-c, -s, c, s])
        dofs = np.array([2 * i, 2 * i + 1, 2 * j, 2 * j + 1])
        k[np.ix_(dofs, dofs)] += young_pa * area_m2 / length * np.outer(g, g)
    loads = np.zeros(6)
    loads[5] = -downward_n
    displacement, reactions = constrained_solve(k, loads, (0, 1, 3))
    return float(displacement[5]), reactions
