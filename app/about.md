The policy audit splits a policy into segments and labels each one with the ten OPP-115 practice categories,
using PrivBERT fine-tuned on all 3,729 labelled OPP-115 segments. For every label it shows the sentence the
model scores highest, and checks that this sentence really appears in the segment.

Results from the study (5 policy-grouped folds, 3 seeds):

| Model | Micro F1 | Macro F1 |
| --- | --- | --- |
| TF-IDF + Logistic Regression | 0.775 | 0.765 |
| TF-IDF + Linear SVM | 0.778 | 0.756 |
| RoBERTa-base | 0.831 | 0.806 |
| PrivBERT | 0.847 | 0.824 |

The dark pattern check uses PrivBERT fine-tuned on the EC dark-pattern set (2,356 shopping-site strings),
which reached about 0.97 accuracy under four different train/test split protocols.

Limits: English only, text only (no screenshots), and Data Retention is the weakest category (F1 0.63).
