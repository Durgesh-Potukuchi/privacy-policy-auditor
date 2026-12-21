# Models

This folder holds the trained models. They are not stored in Git.

    models/
        practice_model/          PrivBERT fine-tuned on OPP-115, Hugging Face format with settings.json
        dark_pattern_model/      PrivBERT fine-tuned on the EC dark-pattern set, same format
        baseline_opp115.joblib   TF-IDF + Logistic Regression baseline

If the models are kept somewhere else, either run scripts/link_models.sh with the path to that
data folder, or set AUDITOR_MODELS_DIR to the folder that holds the three items above.
