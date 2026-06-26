from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class DiagnosisResult:
    diagnostic: str
    specialite: str
    severite: str
    medicaments_cles: list[str] = field(default_factory=list)


class NoDiagnosisFoundError(Exception):
    pass


SEVERITY_RANK = {"critique": 4, "eleve": 3, "modere": 2, "faible": 1}

DECISION_TREE = {
    "root": {
        "question_key": "symptome_principal",
        "branches": {
            "douleur_thoracique": {
                "question_key": "type_douleur_thoracique",
                "branches": {
                    "pression_irradiation_bras": {
                        "question_key": "symptomes_associes_cardio",
                        "branches": {
                            "sueurs_nausees_etourdissements": {
                                "diagnostic": "syndrome_coronarien_aigu",
                                "specialite": "cardiologie",
                                "severite": "critique",
                                "medicaments_cles": ["aspirine", "clopidogrel", "morphine"],
                            },
                            "aucun": {
                                "diagnostic": "angine_de_poitrine",
                                "specialite": "cardiologie",
                                "severite": "eleve",
                                "medicaments_cles": ["trinitrine", "bétabloquants"],
                            },
                        },
                    },
                    "douleur_pleurale_inspiration": {
                        "diagnostic": "pleurite_ou_embolie_pulmonaire",
                        "specialite": "pneumologie",
                        "severite": "eleve",
                        "medicaments_cles": ["anticoagulants", "AINS"],
                    },
                },
            },
            "cephalee_fievre": {
                "question_key": "raideur_nuque",
                "branches": {
                    "oui": {
                        "question_key": "photophobie",
                        "branches": {
                            "oui": {
                                "diagnostic": "meningite_bacterienne",
                                "specialite": "infectiologie",
                                "severite": "critique",
                                "medicaments_cles": ["ceftriaxone", "dexamethasone"],
                            },
                            "non": {
                                "diagnostic": "meningite_virale",
                                "specialite": "infectiologie",
                                "severite": "eleve",
                                "medicaments_cles": ["antidouleurs", "antiviraux"],
                            },
                        },
                    },
                    "non": {
                        "question_key": "duree_symptomes",
                        "branches": {
                            "moins_48h": {
                                "diagnostic": "syndrome_grippal",
                                "specialite": "medecine_generale",
                                "severite": "modere",
                                "medicaments_cles": ["paracetamol", "ibuprofene"],
                            },
                            "plus_48h": {
                                "diagnostic": "sinusite_ou_infection_ORL",
                                "specialite": "ORL",
                                "severite": "modere",
                                "medicaments_cles": ["amoxicilline", "decongestionnants"],
                            },
                        },
                    },
                },
            },
            "douleur_abdominale": {
                "question_key": "localisation_douleur_abdominale",
                "branches": {
                    "fosse_iliaque_droite": {
                        "question_key": "fievre_associee",
                        "branches": {
                            "oui": {
                                "diagnostic": "appendicite_aigue",
                                "specialite": "chirurgie_digestive",
                                "severite": "critique",
                                "medicaments_cles": ["antalgiques", "antibiotiques"],
                            },
                            "non": {
                                "diagnostic": "douleur_appendiculaire_ou_ovarienne",
                                "specialite": "medecine_generale",
                                "severite": "modere",
                                "medicaments_cles": ["AINS", "antispasmodiques"],
                            },
                        },
                    },
                    "epigastrique": {
                        "diagnostic": "gastrite_ou_ulcere",
                        "specialite": "gastro_enterologie",
                        "severite": "modere",
                        "medicaments_cles": ["IPP", "antiacides"],
                    },
                },
            },
        },
    }
}


def run_decision_tree(
    tree: dict,
    symptom_keys: set[str],
    answers: dict[str, str],
    candidate_specialites: list[str] | None = None,
) -> DiagnosisResult:
    candidates: list[DiagnosisResult] = []

    def _traverse(node: dict) -> None:
        if "diagnostic" in node:
            result = DiagnosisResult(
                diagnostic=node["diagnostic"],
                specialite=node["specialite"],
                severite=node["severite"],
                medicaments_cles=node.get("medicaments_cles", []),
            )
            if candidate_specialites is None or result.specialite in candidate_specialites:
                candidates.append(result)
            return

        question_key = node["question_key"]
        answer = answers.get(question_key)
        if answer and answer in node["branches"]:
            _traverse(node["branches"][answer])
        else:
            for branch_key, branch_node in node["branches"].items():
                if branch_key in symptom_keys or answer is None:
                    _traverse(branch_node)

    _traverse(tree["root"])

    if not candidates:
        raise NoDiagnosisFoundError("Aucune branche compatible trouvée.")

    return max(candidates, key=lambda r: SEVERITY_RANK.get(r.severite, 0))
