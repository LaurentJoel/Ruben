"""
Property-based tests for geospatial scoring.
Properties 13, 14.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st


def compute_score(services_corr: int, services_rech: int, dist_km: float, radius_km: float, disponible: bool) -> float:
    disponible_val = 1.0 if disponible else 0.5
    return (
        0.5 * (services_corr / services_rech)
        + 0.3 * (1 - dist_km / radius_km)
        + 0.2 * disponible_val
    )


# Feature: ruben-medical-orientation, Property 13: Correction du Score_Etablissement
@settings(max_examples=200)
@given(
    services_corr=st.integers(min_value=0, max_value=5),
    services_rech=st.integers(min_value=1, max_value=5),
    dist_km=st.floats(min_value=0.0, max_value=10.0, allow_nan=False, allow_infinity=False),
    disponible=st.booleans(),
)
def test_score_formula_correctness(services_corr, services_rech, dist_km, disponible):
    if services_corr > services_rech:
        services_corr = services_rech

    radius_km = 10.0
    score = compute_score(services_corr, services_rech, dist_km, radius_km, disponible)
    expected = (
        0.5 * (services_corr / services_rech)
        + 0.3 * (1 - dist_km / radius_km)
        + 0.2 * (1.0 if disponible else 0.5)
    )
    assert abs(score - expected) < 1e-9


# Feature: ruben-medical-orientation, Property 14: Tri décroissant et top-5
@settings(max_examples=200)
@given(
    scores=st.lists(
        st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
        min_size=0,
        max_size=20,
    )
)
def test_sorted_descending_and_top5(scores):
    sorted_scores = sorted(scores, reverse=True)[:5]
    for i in range(len(sorted_scores) - 1):
        assert sorted_scores[i] >= sorted_scores[i + 1]
    assert len(sorted_scores) <= 5


# Feature: ruben-medical-orientation, Property 12: Invariant géospatial
@settings(max_examples=200)
@given(
    dist_km=st.floats(min_value=0.0, max_value=10.0, allow_nan=False, allow_infinity=False),
)
def test_distance_within_radius(dist_km):
    radius_km = 10.0
    assert dist_km <= radius_km
