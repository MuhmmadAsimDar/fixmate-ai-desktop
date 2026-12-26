from .knowledge_base import PROBLEMS

VALID_ANSWERS = {True, False, None}

def apply_rules(problem, answers):
    matched = []
    for rule in problem.get("rules", []):
        conditions = rule["when"]
        if all(answers.get(key) is value for key, value in conditions.items()):
            matched.append(rule["message"])
    return matched

def calculate_probabilities(problem, answers):
    """Simple Naive Bayes ranking; unknown answers are skipped."""
    scores = {}
    for cause, details in problem["causes"].items():
        score = float(details["prior"])
        for symptom, answer in answers.items():
            if answer is None:
                continue
            p_yes, p_no = details["likelihoods"][symptom]
            score *= p_yes if answer is True else p_no
        scores[cause] = score

    total = sum(scores.values())
    if total <= 0:
        return sorted(
            [(name, details["prior"]) for name, details in problem["causes"].items()],
            key=lambda item: item[1], reverse=True
        )
    ranked = [(name, score / total) for name, score in scores.items()]
    return sorted(ranked, key=lambda item: item[1], reverse=True)

def diagnose(problem_key, answers):
    if problem_key not in PROBLEMS:
        raise ValueError(f"Unknown problem category: {problem_key}")
    problem = PROBLEMS[problem_key]
    expected = set(problem["questions"])
    if set(answers) != expected:
        missing = expected - set(answers)
        extra = set(answers) - expected
        raise ValueError(f"Answers mismatch. Missing: {missing}; extra: {extra}")
    if any(answer not in VALID_ANSWERS for answer in answers.values()):
        raise ValueError("Answers must be True, False or None.")

    ranked = calculate_probabilities(problem, answers)
    top_cause = ranked[0][0]
    safety_alert = any("SAFETY ALERT" in message for message in apply_rules(problem, answers))
    default_safety = ("Stop using and charging the device and seek professional service. "
                      "Do not press, puncture or attempt to remove a swollen battery.")
    recommendation = problem.get("safety_action", default_safety) if safety_alert else problem["actions"][top_cause]
    return {
        "problem_title": problem["title"],
        "rules": apply_rules(problem, answers),
        "ranked_causes": ranked,
        "top_cause": top_cause,
        "recommendation": recommendation,
        "answers": answers,
        "safety_alert": safety_alert,
    }
