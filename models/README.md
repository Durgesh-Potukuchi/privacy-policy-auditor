# Models

This folder can hold a local copy of the trained models. It is not stored in Git. When it is empty,
the models are downloaded from Hugging Face instead (potukuchidurgesh/privacy-policy-auditor-practice
and potukuchidurgesh/privacy-policy-auditor-dark-patterns) and cached.

    models/
        practice_model/          PrivBERT fine-tuned on OPP-115, Hugging Face format with settings.json
        dark_pattern_model/      PrivBERT fine-tuned on the EC dark-pattern set, same format
        baseline_opp115.joblib   TF-IDF + Logistic Regression baseline

If the models are kept somewhere else, set AUDITOR_MODELS_DIR to the folder that holds the three
items above.
