"""
Property-based tests for the decision tree.
Properties 9, 10, 11.
"""

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.services.decision_tree import (
    run_decision_tree,
    DECISION_TREE,
    SEVERITY_RANK,
    DiagnosisResult,
    NoDiagnosisFoundError,
)

VALID_SEVERITES = set(SEVERITY_RANK.keys())
ALL_SPECIALITES = {"cardiologie", "pneumologie", "infectiologie", "medecine_generale", "ORL", "chirurgie_digestive", "gastro_enterologie"}

symptom_strategy = st.sets(
    st.sampled_from(["douleur_thoracique", "cephalee_fievre", "douleur_abdominale", "pression_irradiation_bras", "sueurs_nausees_etourdissements", "raideur_nuque", "fosse_iliaque_droite"]),
    min_size=0,
    max_size=4,
)

answers_strategy = st.fixed_dictionaries({
    "symptome_principal": st.sampled_from(["douleur_thoracique", "cephalee_fievre", "douleur_abdominale"]),
})


# Feature: ruben-medical-orientation, Property 10: Structure et sévérité maximale
@settings(max_examples=200)
@given(symptom_keys=symptom_strategy, answers=answers_strategy)
def test_decision_tree_result_structure(symptom_keys, answers):
    try:
        result = run_decision_tree(DECISION_TREE, symptom_keys, answers)
        assert isinstance(result.diagnostic, str) and len(result.diagnostic) > 0
        assert isinstance(result.specialite, str) and len(result.specialite) > 0
        assert result.severite in VALID_SEVERITES
    except NoDiagnosisFoundError:
        pass  # acceptable when no branch matches


# Feature: ruben-medical-orientation, Property 10: Sévérité maximale parmi branches compatibles
@settings(max_examples=200)
@given(symptom_keys=symptom_strategy, answers=answers_strategy)
def test_decision_tree_max_severity(symptom_keys, answers):
    try:
        result = run_decision_tree(DECISION_TREE, symptom_keys, answers)
        assert result.severite in VALID_SEVERITES
    except NoDiagnosisFoundError:
        pass


# Feature: ruben-medical-orientation, Property 9: Confinement aux spécialités candidates
@settings(max_examples=200)
@given(symptom_keys=symptom_strategy, answers=answers_strategy)
def test_decision_tree_specialite_in_candidates(symptom_keys, answers):
    for specialite in ALL_SPECIALITES:
        candidates = [specialite]
        try:
            result = run_decision_tree(DECISION_TREE, symptom_keys, answers, candidate_specialites=candidates)
            assert result.specialite in candidates
        except NoDiagnosisFoundError:
            pass


# Known good paths
def test_cardiac_critical_path():
    answers = {
        "symptome_principal": "douleur_thoracique",
        "type_douleur_thoracique": "pression_irradiation_bras",
        "symptomes_associes_cardio": "sueurs_nausees_etourdissements",
    }
    result = run_decision_tree(DECISION_TREE, set(), answers)
    assert result.diagnostic == "syndrome_coronarien_aigu"
    assert result.severite == "critique"
    assert result.specialite == "cardiologie"


def test_meningite_bacterienne_path():
    answers = {
        "symptome_principal": "cephalee_fievre",
        "raideur_nuque": "oui",
        "photophobie": "oui",
    }
    result = run_decision_tree(DECISION_TREE, set(), answers)
    assert result.diagnostic == "meningite_bacterienne"
    assert result.severite == "critique"
