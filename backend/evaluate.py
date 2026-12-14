"""
evaluate.py - PHASE 4 (Haymawn Sohail): Evaluate on the UNTOUCHED test set.

Measures two things on data/test_set.csv (never seen during training):
  A) the ML model alone           (phishing if probability >= 0.5)
  B) the complete pipeline        (ML + rules + verified list -> final label)
     - "flagged" means the label is Higher risk OR Needs review

Reports precision, recall, F1-score and the confusion matrix, and saves
everything to docs/evaluation_report.md.

Run:  python backend/evaluate.py
"""
import csv

from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

from config import DOCS_DIR, TEST_SET_PATH
from detector import analyze_url, get_model
from features import extract_features
from url_utils import validate_and_parse


def metrics_block(title, y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return "\n".join([
        f"### {title}",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Accuracy  | {accuracy_score(y_true, y_pred):.3f} |",
        f"| Precision | {precision_score(y_true, y_pred, zero_division=0):.3f} |",
        f"| Recall    | {recall_score(y_true, y_pred, zero_division=0):.3f} |",
        f"| F1-score  | {f1_score(y_true, y_pred, zero_division=0):.3f} |",
        "",
        "Confusion matrix:",
        "",
        "| | Predicted legitimate | Predicted phishing |",
        "|---|---|---|",
        f"| **Actually legitimate** | {tn} (TN) | {fp} (FP) |",
        f"| **Actually phishing**   | {fn} (FN) | {tp} (TP) |",
        "",
    ])


def main():
    with open(TEST_SET_PATH, newline="", encoding="utf-8") as f:
        rows = [(r["url"], int(r["label"])) for r in csv.DictReader(f)]
    print(f"Evaluating on {len(rows)} untouched test URLs...")

    model = get_model()
    y_true, y_model, y_pipeline, y_strict = [], [], [], []
    mistakes = []

    for url, label in rows:
        parts = validate_and_parse(url)
        y_true.append(label)
        y_model.append(int(model.predict_proba([extract_features(parts)])[0][1] >= 0.5))

        # follow_shorteners=False -> evaluation is offline and repeatable
        result = analyze_url(url, follow_shorteners=False)
        y_pipeline.append(int(result["risk_label"] != "Lower observed risk"))
        y_strict.append(int(result["risk_label"] == "Higher risk"))
        if y_pipeline[-1] != label:
            mistakes.append((url, label, result["risk_label"], result["risk_score"]))

    report = ["# CampusShield - Evaluation Report", "",
              f"Test set: `data/test_set.csv` - {len(rows)} URLs "
              f"({sum(y_true)} phishing, {len(y_true) - sum(y_true)} legitimate), never used in training.", "",
              metrics_block("A) ML model only (logistic regression, threshold 0.5)", y_true, y_model),
              metrics_block("B) Full pipeline - flagged = 'Higher risk' or 'Needs review'", y_true, y_pipeline),
              metrics_block("C) Full pipeline - strict, flagged = 'Higher risk' only", y_true, y_strict),
              "### Misclassified URLs (full pipeline B)", ""]
    if mistakes:
        report += ["| URL | True label | Predicted | Score |", "|---|---|---|---|"]
        for url, label, predicted, score in mistakes[:30]:
            report.append(f"| `{url}` | {'phishing' if label else 'legitimate'} | {predicted} | {score} |")
    else:
        report.append("None.")

    text = "\n".join(report) + "\n"
    DOCS_DIR.mkdir(exist_ok=True)
    (DOCS_DIR / "evaluation_report.md").write_text(text, encoding="utf-8")
    print(text)
    print(f"Saved to {DOCS_DIR / 'evaluation_report.md'}")


if __name__ == "__main__":
    main()
