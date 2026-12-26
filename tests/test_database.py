from fixmate.data.database import initialize_database, save_diagnosis, get_history

def test_save_and_read_history(tmp_path):
    db = tmp_path / "test.db"
    initialize_database(db)
    report = {
        "problem_title": "Test issue",
        "top_cause": "Test cause",
        "ranked_causes": [("Test cause", 1.0)],
        "rules": [],
        "recommendation": "Test only",
        "answers": {},
        "safety_alert": False,
    }
    save_diagnosis(report, db)
    history = get_history(db)
    assert len(history) == 1
    assert history[0]["top_cause"] == "Test cause"
