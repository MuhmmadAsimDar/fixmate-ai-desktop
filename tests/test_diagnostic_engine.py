import pytest
from fixmate.core.diagnostic_engine import diagnose, calculate_probabilities
from fixmate.core.knowledge_base import PROBLEMS

def test_slow_computer_returns_ranked_causes():
    answers = {"high_cpu": True, "high_ram": True, "low_disk": False, "many_startup": True}
    result = diagnose("slow", answers)
    assert result["ranked_causes"]
    assert 0 <= result["ranked_causes"][0][1] <= 1

def test_swollen_battery_triggers_safety_override():
    answers = {"not_charging": True, "rapid_drain": False, "adapter_issue": False, "swollen": True}
    result = diagnose("battery", answers)
    assert result["safety_alert"] is True
    assert "Stop using and charging" in result["recommendation"]

def test_missing_answer_is_rejected():
    with pytest.raises(ValueError):
        diagnose("slow", {"high_cpu": True})

def test_unknown_problem_is_rejected():
    with pytest.raises(ValueError):
        diagnose("unknown", {})

def test_probabilities_sum_to_one():
    problem = PROBLEMS["slow"]
    answers = {key: None for key in problem["questions"]}
    ranked = calculate_probabilities(problem, answers)
    assert sum(prob for _, prob in ranked) == pytest.approx(1.0)

def test_dead_pc_with_no_lights_points_to_power():
    answers = {"lights_on": False, "fans_spin": False, "other_outlet": False, "recent_event": False, "burning_smell": False}
    assert diagnose("no_power", answers)["top_cause"] == "Wall socket, cable or charger"

def test_burning_smell_triggers_its_own_safety_advice():
    answers = {k: None for k in PROBLEMS["no_power"]["questions"]} | {"burning_smell": True}
    result = diagnose("no_power", answers)
    assert result["safety_alert"] and "Unplug the computer" in result["recommendation"]

def test_logo_and_repair_loop_points_to_windows():
    answers = {"beeps": False, "logo": True, "faint_picture": False, "recent_change": False, "repair_loop": True}
    assert diagnose("no_display", answers)["top_cause"] == "Windows won't start (software)"

def test_every_problem_is_consistent():
    for key, p in PROBLEMS.items():
        for cause, d in p["causes"].items():
            assert set(d["likelihoods"]) == set(p["questions"]), (key, cause)
            assert cause in p["actions"], (key, cause)
