"""
Property-based tests for the Kaggle pipeline.
Properties 17, 18, 19.
"""

import sys
import os

import pandas as pd
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../pipeline_kaggle"))
from main import clean_dataset, row_to_document  # type: ignore

REQUIRED_SECTIONS = ["SYMPTÔMES :", "DIAGNOSTIC :", "SPÉCIALITÉ :", "SÉVÉRITÉ :", "MÉDICAMENTS :"]


# Feature: ruben-medical-orientation, Property 18: Nettoyage du dataset CSV
def test_clean_dataset_no_duplicates(tmp_path):
    csv = tmp_path / "test.csv"
    csv.write_text(
        "symptom_1,disease,specialty,severity,drug_1\n"
        "fever,flu,medecine_generale,modere,paracetamol\n"
        "FEVER,FLU,MEDECINE_GENERALE,MODERE,PARACETAMOL\n"
        "fever,flu,medecine_generale,modere,paracetamol\n"
    )
    df = clean_dataset(str(csv))
    assert df.duplicated().sum() == 0


def test_clean_dataset_lowercase(tmp_path):
    csv = tmp_path / "test.csv"
    csv.write_text(
        "symptom_1,disease,specialty,severity,drug_1\n"
        "FEVER,FLU,MEDICINE,HIGH,ASPIRIN\n"
    )
    df = clean_dataset(str(csv))
    for col in df.select_dtypes(include="object").columns:
        for val in df[col]:
            assert val == val.lower(), f"Column {col} value '{val}' is not lowercase"


def test_clean_dataset_no_empty_rows(tmp_path):
    csv = tmp_path / "test.csv"
    csv.write_text(
        "symptom_1,disease,specialty,severity,drug_1\n"
        "fever,flu,medicine,modere,aspirin\n"
        ",,,\n"
    )
    df = clean_dataset(str(csv))
    assert len(df[df["disease"].str.len() == 0]) == 0


# Feature: ruben-medical-orientation, Property 19: Structure des documents RAG Kaggle
def make_row(symptoms, disease, specialty, severity, drugs):
    data = {f"symptom_{i+1}": s for i, s in enumerate(symptoms)}
    data["disease"] = disease
    data["specialty"] = specialty
    data["severity"] = severity
    for i, d in enumerate(drugs):
        data[f"drug_{i+1}"] = d
    return pd.Series(data)


def test_row_to_document_required_sections():
    row = make_row(
        ["cough", "fever"],
        "influenza",
        "medecine_generale",
        "modere",
        ["paracetamol"],
    )
    content, metadata = row_to_document(row)
    for section in REQUIRED_SECTIONS:
        assert section in content, f"Missing section: {section}"


@settings(max_examples=100)
@given(
    symptoms=st.lists(st.text(min_size=1, max_size=20, alphabet=st.characters(whitelist_categories=("Ll",))), min_size=1, max_size=5),
    disease=st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=("Ll",))),
    specialty=st.text(min_size=1, max_size=30, alphabet=st.characters(whitelist_categories=("Ll",))),
    severity=st.sampled_from(["critique", "eleve", "modere", "faible"]),
)
def test_row_to_document_always_has_required_sections(symptoms, disease, specialty, severity):
    row = make_row(symptoms, disease, specialty, severity, [])
    content, metadata = row_to_document(row)
    for section in REQUIRED_SECTIONS:
        assert section in content

    assert metadata["diagnostic"] == disease
    assert metadata["specialite"] == specialty
    assert metadata["severite"] == severity
    assert isinstance(metadata["symptomes"], list)
