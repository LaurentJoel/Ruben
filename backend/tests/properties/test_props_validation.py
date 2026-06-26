"""
Property-based tests for input validation.
Properties 1, 2.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from pydantic import ValidationError

from app.schemas.diagnostic import DiagnosticStartRequest

VALID_TRANCHES = ["0-17", "18-24", "25-34", "35-44", "45-54", "55+"]
VALID_SEXES = ["masculin", "feminin"]


# Feature: ruben-medical-orientation, Property 1: Validation des énumérations démographiques
@settings(max_examples=200)
@given(
    tranche=st.sampled_from(VALID_TRANCHES),
    sexe=st.sampled_from(VALID_SEXES),
    prompt=st.text(min_size=10, max_size=2000),
)
def test_valid_demographics_accepted(tranche, sexe, prompt):
    req = DiagnosticStartRequest(
        prompt=prompt,
        tranche_age=tranche,
        sexe=sexe,
        latitude=0.0,
        longitude=0.0,
    )
    assert req.tranche_age == tranche
    assert req.sexe == sexe


@settings(max_examples=200)
@given(
    tranche=st.text(min_size=1, max_size=10).filter(lambda x: x not in VALID_TRANCHES),
    sexe=st.sampled_from(VALID_SEXES),
    prompt=st.text(min_size=10, max_size=100),
)
def test_invalid_tranche_rejected(tranche, sexe, prompt):
    with pytest.raises(ValidationError):
        DiagnosticStartRequest(
            prompt=prompt,
            tranche_age=tranche,
            sexe=sexe,
            latitude=0.0,
            longitude=0.0,
        )


@settings(max_examples=200)
@given(
    tranche=st.sampled_from(VALID_TRANCHES),
    sexe=st.text(min_size=1, max_size=10).filter(lambda x: x not in VALID_SEXES),
    prompt=st.text(min_size=10, max_size=100),
)
def test_invalid_sexe_rejected(tranche, sexe, prompt):
    with pytest.raises(ValidationError):
        DiagnosticStartRequest(
            prompt=prompt,
            tranche_age=tranche,
            sexe=sexe,
            latitude=0.0,
            longitude=0.0,
        )


# Feature: ruben-medical-orientation, Property 2: Contrainte de longueur du prompt
@settings(max_examples=200)
@given(prompt=st.text(min_size=10, max_size=2000))
def test_valid_prompt_length_accepted(prompt):
    req = DiagnosticStartRequest(
        prompt=prompt,
        tranche_age="18-24",
        sexe="masculin",
        latitude=0.0,
        longitude=0.0,
    )
    assert 10 <= len(req.prompt) <= 2000


@settings(max_examples=200)
@given(prompt=st.text(max_size=9))
def test_short_prompt_rejected(prompt):
    with pytest.raises(ValidationError):
        DiagnosticStartRequest(
            prompt=prompt,
            tranche_age="18-24",
            sexe="masculin",
            latitude=0.0,
            longitude=0.0,
        )


@settings(max_examples=50)
@given(prompt=st.text(min_size=2001, max_size=3000))
def test_long_prompt_rejected(prompt):
    with pytest.raises(ValidationError):
        DiagnosticStartRequest(
            prompt=prompt,
            tranche_age="18-24",
            sexe="masculin",
            latitude=0.0,
            longitude=0.0,
        )
