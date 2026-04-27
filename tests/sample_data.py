"""
Sample input data for testing the /analyze endpoint.
Two students with different classes and subjects from PTB Pakistan curriculum.
"""

# ─── Student 1 ────────────────────────────────────────────────────────────────
# Class 9, Mathematics — PTB Punjab
# Mix of severe, moderate, mild, and passing gaps

STUDENT_1 = {
    "ptb_class": 9,
    "subject": "mathematics",
    "test_results": [
        # Severe gaps (score < 40)
        {"topic": "Logarithms",              "score": 22, "max_score": 100},
        {"topic": "Algebraic Expressions",   "score": 35, "max_score": 100},

        # Moderate gaps (40–69)
        {"topic": "Linear Equations",        "score": 48, "max_score": 100},
        {"topic": "Matrices",                "score": 61, "max_score": 100},

        # Mild gap (70–79) — included in plan
        {"topic": "Ratio and Proportion",    "score": 74, "max_score": 100},

        # Passing (≥ 80) — excluded from plan
        {"topic": "Sets",                    "score": 82, "max_score": 100},
        {"topic": "Real Numbers",            "score": 91, "max_score": 100},
    ],
}

# Expected diagnostic output for Student 1:
# Gaps diagnosed: Logarithms (severe), Algebraic Expressions (severe),
#                 Linear Equations (moderate), Matrices (moderate),
#                 Ratio and Proportion (mild)
# Excluded: Sets, Real Numbers (≥ 80%)
# Sequencing logic: Algebraic Expressions → Logarithms → Linear Equations
#                   → Matrices → Ratio and Proportion
# PTB chapters: PTB.MATH.9.CH3 (Logarithms), PTB.MATH.9.CH1 (Alg. Expressions), etc.


# ─── Student 2 ────────────────────────────────────────────────────────────────
# Class 7, General Science — PTB Punjab
# Younger student, foundational science topics

STUDENT_2 = {
    "ptb_class": 7,
    "subject": "general_science",
    "test_results": [
        # Severe gaps (score < 40)
        {"topic": "Electricity and Magnetism", "score": 30, "max_score": 100},

        # Moderate gaps (40–69)
        {"topic": "Atoms and Molecules",       "score": 44, "max_score": 100},
        {"topic": "Acids, Bases and Salts",    "score": 58, "max_score": 100},

        # Mild gap (70–79)
        {"topic": "Human Digestive System",    "score": 71, "max_score": 100},

        # Passing (≥ 80) — excluded from plan
        {"topic": "Plant Kingdom",             "score": 80, "max_score": 100},
        {"topic": "The Atmosphere",            "score": 88, "max_score": 100},
    ],
}

# Expected diagnostic output for Student 2:
# Gaps diagnosed: Electricity and Magnetism (severe),
#                 Atoms and Molecules (moderate),
#                 Acids, Bases and Salts (moderate),
#                 Human Digestive System (mild)
# Excluded: Plant Kingdom, The Atmosphere (≥ 80%)
# Sequencing logic: Atoms and Molecules → Acids, Bases and Salts
#                   → Electricity and Magnetism → Human Digestive System
# PTB chapters: PTB.GSCI.7.CH* references


# ─── Convenience list ─────────────────────────────────────────────────────────

ALL_STUDENTS = [STUDENT_1, STUDENT_2]
