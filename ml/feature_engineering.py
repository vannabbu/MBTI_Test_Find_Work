from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pandas as pd

from .constants import DEFAULT_AGE, DEFAULT_GENDER, FEATURE_COLUMNS, QUESTION_GROUPS


class FeatureEngineeringError(ValueError):
    pass


def _coerce_answers(answers: Mapping[Any, Any]) -> dict[int, int]:
    normalized: dict[int, int] = {}
    for raw_key, raw_value in answers.items():
        try:
            question_id = int(raw_key)
            score = int(raw_value)
        except (TypeError, ValueError) as exc:
            raise FeatureEngineeringError("All answers must be numeric question ids and scores.") from exc

        if question_id < 1 or question_id > 70:
            raise FeatureEngineeringError(f"Question id {question_id} is out of range.")
        if score < 1 or score > 5:
            raise FeatureEngineeringError(f"Score for question {question_id} must be between 1 and 5.")

        normalized[question_id] = score

    if len(normalized) < 70:
        missing = sorted(set(range(1, 71)) - set(normalized))
        preview = missing[:5]
        suffix = "..." if len(missing) > 5 else ""
        raise FeatureEngineeringError(f"Missing answers for questions: {preview}{suffix}")

    return normalized


def _dimension_score(answers: dict[int, int], direct_ids: tuple[int, ...], reverse_ids: tuple[int, ...]) -> float:
    adjusted_scores = [answers[q_id] for q_id in direct_ids]
    adjusted_scores.extend(6 - answers[q_id] for q_id in reverse_ids)
    average = sum(adjusted_scores) / len(adjusted_scores)
    return round(((average - 1) / 4) * 100, 2)


def normalize_gender(gender: Any) -> str:
    if gender is None:
        return DEFAULT_GENDER

    normalized = str(gender).strip().capitalize()
    if normalized in {"Female", "Male", "Other"}:
        return normalized
    return DEFAULT_GENDER


def build_engineered_features(
    answers: Mapping[Any, Any],
    *,
    age: int | None = None,
    gender: Any = None,
) -> dict[str, float | int]:
    normalized_answers = _coerce_answers(answers)

    dimension_scores = {
        "EI_score": _dimension_score(normalized_answers, QUESTION_GROUPS["EI"]["direct"], QUESTION_GROUPS["EI"]["reverse"]),
        "SN_score": _dimension_score(normalized_answers, QUESTION_GROUPS["SN"]["direct"], QUESTION_GROUPS["SN"]["reverse"]),
        "TF_score": _dimension_score(normalized_answers, QUESTION_GROUPS["TF"]["direct"], QUESTION_GROUPS["TF"]["reverse"]),
        "JP_score": _dimension_score(normalized_answers, QUESTION_GROUPS["JP"]["direct"], QUESTION_GROUPS["JP"]["reverse"]),
    }

    age_value = int(age) if age is not None else DEFAULT_AGE
    gender_value = normalize_gender(gender)

    q1 = dimension_scores["EI_score"]
    q2 = dimension_scores["SN_score"]
    q3 = dimension_scores["TF_score"]
    q4 = dimension_scores["JP_score"]

    engineered = {
        "Age": age_value,
        **dimension_scores,
        "Q1_social_energy": q1,
        "Q2_detail_focus": q2,
        "Q3_decision_logic": q3,
        "Q4_planning": q4,
        "Q5_crowd_comfort": q1,
        "Q6_abstract_thinking": q2,
        "Q7_empathy_priority": round(100 - q3, 2),
        "Q8_spontaneous": round(100 - q4, 2),
        "Q9_leadership": round((q1 + q3) / 2, 2),
        "Q10_tradition": round((q2 + q4) / 2, 2),
        "Q11_debate_enjoy": q3,
        "Q12_schedule_prefer": q4,
        "Q13_new_people": q1,
        "Q14_practical": q2,
        "Q15_fairness": q3,
        "Q16_deadline": q4,
        "Q17_party_enjoy": q1,
        "Q18_imagination": q2,
        "Q19_harmony": round(100 - q3, 2),
        "Q20_flexibility": round(100 - q4, 2),
        "Gender_Female": 1 if gender_value == "Female" else 0,
        "Gender_Male": 1 if gender_value == "Male" else 0,
        "Gender_Other": 1 if gender_value == "Other" else 0,
    }

    return engineered


def build_feature_frame(
    answers: Mapping[Any, Any],
    *,
    age: int | None = None,
    gender: Any = None,
) -> pd.DataFrame:
    engineered = build_engineered_features(answers, age=age, gender=gender)
    return pd.DataFrame([[engineered[column] for column in FEATURE_COLUMNS]], columns=FEATURE_COLUMNS)
