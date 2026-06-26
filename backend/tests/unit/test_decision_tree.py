"""Unit tests for the medical decision tree."""

import pytest
from app.services.decision_tree import run_decision_tree, DECISION_TREE, NoDiagnosisFoundError


def test_cardiac_sca():
    answers = {
        "symptome_principal": "douleur_thoracique",
        "type_douleur_thoracique": "pression_irradiation_bras",
        "symptomes_associes_cardio": "sueurs_nausees_etourdissements",
    }
    result = run_decision_tree(DECISION_TREE, set(), answers)
    assert result.diagnostic == "syndrome_coronarien_aigu"
    assert result.severite == "critique"


def test_angine():
    answers = {
        "symptome_principal": "douleur_thoracique",
        "type_douleur_thoracique": "pression_irradiation_bras",
        "symptomes_associes_cardio": "aucun",
    }
    result = run_decision_tree(DECISION_TREE, set(), answers)
    assert result.diagnostic == "angine_de_poitrine"
    assert result.severite == "eleve"


def test_meningite_bacterienne():
    answers = {
        "symptome_principal": "cephalee_fievre",
        "raideur_nuque": "oui",
        "photophobie": "oui",
    }
    result = run_decision_tree(DECISION_TREE, set(), answers)
    assert result.diagnostic == "meningite_bacterienne"
    assert result.severite == "critique"


def test_syndrome_grippal():
    answers = {
        "symptome_principal": "cephalee_fievre",
        "raideur_nuque": "non",
        "duree_symptomes": "moins_48h",
    }
    result = run_decision_tree(DECISION_TREE, set(), answers)
    assert result.diagnostic == "syndrome_grippal"
    assert result.severite == "modere"


def test_appendicite():
    answers = {
        "symptome_principal": "douleur_abdominale",
        "localisation_douleur_abdominale": "fosse_iliaque_droite",
        "fievre_associee": "oui",
    }
    result = run_decision_tree(DECISION_TREE, set(), answers)
    assert result.diagnostic == "appendicite_aigue"
    assert result.severite == "critique"


def test_gastrite():
    answers = {
        "symptome_principal": "douleur_abdominale",
        "localisation_douleur_abdominale": "epigastrique",
    }
    result = run_decision_tree(DECISION_TREE, set(), answers)
    assert result.diagnostic == "gastrite_ou_ulcere"
    assert result.severite == "modere"


def test_specialite_filter_excludes_non_candidates():
    answers = {
        "symptome_principal": "douleur_thoracique",
        "type_douleur_thoracique": "pression_irradiation_bras",
        "symptomes_associes_cardio": "sueurs_nausees_etourdissements",
    }
    with pytest.raises(NoDiagnosisFoundError):
        run_decision_tree(DECISION_TREE, set(), answers, candidate_specialites=["gastro_enterologie"])
