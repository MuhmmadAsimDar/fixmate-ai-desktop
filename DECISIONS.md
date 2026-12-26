# Architecture Decisions

## 1. Desktop application
PySide6 is used because the target application needs local Windows system access and a native desktop interface.

## 2. Offline-first design
The diagnostic engine, scanner, recommendations and history run locally. Online AI is a future optional enhancement, not a dependency for core diagnosis.

## 3. Explainable diagnostic engine
The MVP combines explicit rules with a simple Naive Bayes calculation so the team can inspect and explain the reasoning.

## 4. SQLite
SQLite stores local diagnosis history without requiring a database server.

## 5. Safety-first behavior
The MVP only displays recommendations. It does not execute repair commands or modify the operating system.

## 6. Probability assumptions
The included priors and likelihoods are synthetic examples for demonstrating probabilistic reasoning. They must not be represented as clinical-grade or empirically validated repair probabilities.
