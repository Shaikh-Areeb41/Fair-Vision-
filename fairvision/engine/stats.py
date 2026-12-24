"""Wilson and Newcombe intervals."""
from __future__ import annotations

from math import sqrt

from scipy.stats import norm

Z95 = float(norm.ppf(0.975))


def wilson(k: float, n: float, z: float = Z95) -> tuple[float, float]:
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centre - half), min(1.0, centre + half)


def newcombe(k_a: float, n_a: float, k_b: float, n_b: float, z: float = Z95) -> tuple[float, float]:
    """Interval for rate a minus rate b (Newcombe's hybrid score method)."""
    if n_a <= 0 or n_b <= 0:
        return -1.0, 1.0
    p_a, p_b = k_a / n_a, k_b / n_b
    low_a, high_a = wilson(k_a, n_a, z)
    low_b, high_b = wilson(k_b, n_b, z)
    gap = p_a - p_b
    return (
        gap - sqrt((p_a - low_a) ** 2 + (high_b - p_b) ** 2),
        gap + sqrt((high_a - p_a) ** 2 + (p_b - low_b) ** 2),
    )


def p_beyond(interval_at, margin: float, two_sided: bool = True) -> float:
    """The smallest alpha at which the interval still lies wholly beyond the margin."""
    def beyond(z: float) -> bool:
        low, high = interval_at(z)
        return low > margin or (two_sided and high < -margin)

    if not beyond(1e-9):
        return 1.0
    low_z, high_z = 1e-9, 40.0
    for _ in range(60):
        middle = (low_z + high_z) / 2
        low_z, high_z = (middle, high_z) if beyond(middle) else (low_z, middle)
    return float(2 * norm.sf(low_z))
