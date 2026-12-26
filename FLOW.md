# FixMate Workflow

1. User opens the desktop application.
2. The local scanner reads basic system metrics available through Windows/Python.
3. User selects an issue category.
4. FixMate asks the category's diagnostic questions.
5. The rule engine checks explicit symptom patterns.
6. The probability engine ranks possible causes using the answers.
7. The decision layer selects a cautious recommendation.
8. The report is shown and saved to the local SQLite database.
9. User may inspect previous reports in History.

## Future online workflow
With explicit consent, a future online module may send a minimized diagnosis summary to an AI service for explanation. Raw logs, files, credentials and unnecessary device identifiers must not be sent.
