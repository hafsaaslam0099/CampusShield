# CampusShield - Evaluation Report

Test set: `data/test_set.csv` - 800 URLs (400 phishing, 400 legitimate), never used in training.

### A) ML model only (logistic regression, threshold 0.5)

| Metric | Value |
|---|---|
| Accuracy  | 0.963 |
| Precision | 0.965 |
| Recall    | 0.960 |
| F1-score  | 0.962 |

Confusion matrix:

| | Predicted legitimate | Predicted phishing |
|---|---|---|
| **Actually legitimate** | 386 (TN) | 14 (FP) |
| **Actually phishing**   | 16 (FN) | 384 (TP) |

### B) Full pipeline - flagged = 'Higher risk' or 'Needs review'

| Metric | Value |
|---|---|
| Accuracy  | 0.970 |
| Precision | 0.970 |
| Recall    | 0.970 |
| F1-score  | 0.970 |

Confusion matrix:

| | Predicted legitimate | Predicted phishing |
|---|---|---|
| **Actually legitimate** | 388 (TN) | 12 (FP) |
| **Actually phishing**   | 12 (FN) | 388 (TP) |

### C) Full pipeline - strict, flagged = 'Higher risk' only

| Metric | Value |
|---|---|
| Accuracy  | 0.976 |
| Precision | 0.995 |
| Recall    | 0.958 |
| F1-score  | 0.976 |

Confusion matrix:

| | Predicted legitimate | Predicted phishing |
|---|---|---|
| **Actually legitimate** | 398 (TN) | 2 (FP) |
| **Actually phishing**   | 17 (FN) | 383 (TP) |

### Misclassified URLs (full pipeline B)

| URL | True label | Predicted | Score |
|---|---|---|---|
| `https://cguedu.com/scholarship/apply?id=88231` | phishing | Lower observed risk | 5 |
| `https://au-student.net/results/check.php` | phishing | Lower observed risk | 31 |
| `http://microsoft.com/account/security/update-password` | legitimate | Needs review | 52 |
| `https://khanacademy.org/account/security/update-password` | legitimate | Higher risk | 64 |
| `https://hblupdate.org/admission/form?ref=2025&step=1` | phishing | Lower observed risk | 34 |
| `http://tribune.com.pk/login` | legitimate | Needs review | 46 |
| `https://pre-commit.com/login?next=/home` | legitimate | Needs review | 38 |
| `http://coca-cola.com/questions/11227809` | legitimate | Needs review | 36 |
| `http://stackoverflow.com/settings/profile` | legitimate | Needs review | 48 |
| `https://pre-commit.com/account/security/update-password` | legitimate | Higher risk | 72 |
| `https://ugo-pk.io/student/login.html` | phishing | Lower observed risk | 34 |
| `https://mercedes-benz.com/signin` | legitimate | Needs review | 45 |
| `http://rust-lang.org/questions/11227809` | legitimate | Needs review | 36 |
| `https://microsoftresult.com/lms/signin.php?session=expired` | phishing | Lower observed risk | 30 |
| `https://aqu.org/lms/signin.php?session=expired` | phishing | Lower observed risk | 10 |
| `http://kaggle.com/login` | legitimate | Needs review | 36 |
| `https://medium.com/account/security/update-password` | legitimate | Needs review | 53 |
| `http://fwju.io/` | phishing | Lower observed risk | 17 |
| `http://oub.co/hec/laptop-scheme/register` | phishing | Lower observed risk | 27 |
| `http://aqu.net/lms/signin.php?session=expired` | phishing | Lower observed risk | 34 |
| `https://hecsupport.org/lms/signin.php?session=expired` | phishing | Lower observed risk | 18 |
| `http://uuoledu.com/results/check.php` | phishing | Lower observed risk | 33 |
| `https://mute.io/hec/laptop-scheme/register` | phishing | Lower observed risk | 5 |
| `http://docs.python.org/login` | legitimate | Needs review | 36 |
