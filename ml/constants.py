MBTI_CLASSES = [
    "INTJ",
    "INTP",
    "ENTJ",
    "ENTP",
    "INFJ",
    "INFP",
    "ENFJ",
    "ENFP",
    "ISTJ",
    "ISFJ",
    "ESTJ",
    "ESFJ",
    "ISTP",
    "ISFP",
    "ESTP",
    "ESFP",
]

FEATURE_COLUMNS = [
    "Age",
    "EI_score",
    "SN_score",
    "TF_score",
    "JP_score",
    "Q1_social_energy",
    "Q2_detail_focus",
    "Q3_decision_logic",
    "Q4_planning",
    "Q5_crowd_comfort",
    "Q6_abstract_thinking",
    "Q7_empathy_priority",
    "Q8_spontaneous",
    "Q9_leadership",
    "Q10_tradition",
    "Q11_debate_enjoy",
    "Q12_schedule_prefer",
    "Q13_new_people",
    "Q14_practical",
    "Q15_fairness",
    "Q16_deadline",
    "Q17_party_enjoy",
    "Q18_imagination",
    "Q19_harmony",
    "Q20_flexibility",
    "Gender_Female",
    "Gender_Male",
    "Gender_Other",
]

DEFAULT_AGE = 24
DEFAULT_GENDER = "Other"

QUESTION_GROUPS = {
    "EI": {
        "direct": tuple(range(1, 9)),
        "reverse": tuple(range(9, 19)),
    },
    "SN": {
        "direct": tuple(range(19, 27)),
        "reverse": tuple(range(27, 37)),
    },
    "TF": {
        "direct": tuple(range(37, 45)),
        "reverse": tuple(range(45, 55)),
    },
    "JP": {
        "direct": tuple(range(55, 63)),
        "reverse": tuple(range(63, 71)),
    },
}
