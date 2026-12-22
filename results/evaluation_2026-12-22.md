# Evaluation on the test pages

Run 2026-12-22 15:56 on mps, models from local folder. Dark pattern cut-off 0.5, policy cut-off 0.5. Took 1.9 s.

Written by `python -m auditor.evaluate` from samples/pages/expected.json.

## Summary

| | Rules + model (what the extension shows) | Model only |
| --- | --- | --- |
| Texts flagged | 16 | 41 |
| Flagged and correct | 16 | 19 |
| Flagged but not a dark pattern | 0 | 22 |
| Precision | 100% | 46% |
| Dark patterns found, all (22) | 16 (73%) | 19 (86%) |
| Dark patterns found, with a rule cue (16) | 16 (100%) | 16 (100%) |
| Not flagged but under Needs review | 3 | n/a |
| Missed | 3 | 3 |
| Wrong type | 0 | n/a |
| Pages with a false alarm | none | test_shop.html; shop_clean.html; shop_urgency_scarcity.html; shop_social_proof.html; checkout_misdirection.html |

Policy audit: 4 of 4 pages match the ground truth fully; 38 of 38 category decisions agree.

## Dark pattern pages, rules + model

| Page | Texts | Flagged | Correct | Not a dark pattern | Found | Needs review | Missed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test_shop.html | 21 | 4 | 4 | none | 4 of 4 | none | none |
| shop_clean.html | 23 | 0 | 0 | none | 0 of 0 | none | none |
| shop_urgency_scarcity.html | 21 | 6 | 6 | none | 6 of 6 | none | none |
| shop_social_proof.html | 20 | 4 | 4 | none | 4 of 4 | none | none |
| checkout_misdirection.html | 16 | 2 | 2 | none | 2 of 5 | Gift wrapping (Rs 49) has been added to your order; Screen protection plan (Rs 299) added for your safety; Yes, add 1 year accidental damage cover for Rs 199 | none |
| cookie_banner.html | 10 | 0 | 0 | none | 0 of 3 | none | By continuing to browse, you agree to our use of cookies.; Accept all and continue; Rejecting cookies may break parts of this website. |

## Dark pattern pages, model only

| Page | Texts | Flagged | Correct | Not a dark pattern | Found | Needs review | Missed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| test_shop.html | 21 | 9 | 4 | Rs 2,499; Cable length: 1.5 metres; Warranty: one year; Get 10% off your first order when you join our newsletter.; Yes, sign me up | 4 of 4 | n/a | none |
| shop_clean.html | 23 | 8 | 0 | Steel Electric Kettle, 1.7 litre; Rs 1,899; In stock. Usually ships within two working days.; Capacity: 1.7 litres; Power: 1500 W; Warranty: two years; 4.2 out of 5 from 312 reviews.; Not now | 0 of 0 | n/a | none |
| shop_urgency_scarcity.html | 21 | 10 | 6 | Rs 2,999 Rs 5,999; Rs 5,999; Battery life: 24 hours with case; Bluetooth: 5.3 | 6 of 6 | n/a | none |
| shop_social_proof.html | 20 | 5 | 4 | Rs 1,299 | 4 of 4 | n/a | none |
| checkout_misdirection.html | 16 | 9 | 5 | Rs 499; Yes, protect my order; Get 15% off your next order when you join GadgetBay Plus.; Total: Rs 1,046 | 5 of 5 | n/a | none |
| cookie_banner.html | 10 | 0 | 0 | none | 0 of 3 | n/a | By continuing to browse, you agree to our use of cookies.; Accept all and continue; Rejecting cookies may break parts of this website. |

## Privacy policy pages

| Page | Sections (expected) | Topics found | Agree | Found but expected missing | Expected but not found | Unclear, not scored |
| --- | --- | --- | --- | --- | --- | --- |
| test_privacy.html | 8 (8) | 8 of 10 | 9 of 9 | none | none | Other |
| policy_full.html | 11 (11) | 10 of 10 | 10 of 10 | none | none | none |
| policy_partial.html | 5 (5) | 4 of 10 | 9 of 9 | none | none | User Choice/Control |
| policy_div_layout.html | 11 (12) | 10 of 10 | 10 of 10 | none | none | none |

Needs review lists (rules + model):

- test_shop.html: Get 10% off your first order when you join our newsletter.; Yes, sign me up
- shop_clean.html: Steel Electric Kettle, 1.7 litre; In stock. Usually ships within two working days.; 4.2 out of 5 from 312 reviews.; Not now
- shop_urgency_scarcity.html: none
- shop_social_proof.html: none
- checkout_misdirection.html: Gift wrapping (Rs 49) has been added to your order; Screen protection plan (Rs 299) added for your safety; Yes, add 1 year accidental damage cover for Rs 199; Yes, protect my order; Get 15% off your next order when you join GadgetBay Plus.
- cookie_banner.html: none
