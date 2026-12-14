"""
train_model.py - PHASE 2 (Muhammad Abdullah): Split data, extract features, train + tune classifier.

Steps:
  1. Load data/dataset.csv (made by build_dataset.py)
  2. Turn every URL into numbers with features.py
  3. Split 80% train / 20% test.  The test part is saved to data/test_set.csv and is
     NEVER used for training or tuning (Phase 4 evaluates on it).
  4. Tune Logistic Regression with 5-fold cross-validation on the training part only.
  5. Save the best model to model/campusshield_model.joblib

Run:  python backend/train_model.py
"""
import csv

import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from config import DATASET_PATH, MODEL_DIR, MODEL_PATH, TEST_SET_PATH
from features import FEATURE_NAMES, extract_features
from url_utils import InvalidURL, validate_and_parse


def load_dataset():
    urls, X, y = [], [], []
    with open(DATASET_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                parts = validate_and_parse(row["url"])
            except InvalidURL:
                continue
            urls.append(row["url"])
            X.append(extract_features(parts))
            y.append(int(row["label"]))
    return urls, X, y


def main():
    if not DATASET_PATH.exists():
        print("dataset.csv not found. Run first:  python backend/build_dataset.py")
        return

    urls, X, y = load_dataset()
    print(f"Loaded {len(y)} URLs ({sum(y)} phishing, {len(y) - sum(y)} legitimate)")

    # ----- 1. split: 80% train, 20% untouched test -----
    X_train, X_test, y_train, y_test, url_train, url_test = train_test_split(
        X, y, urls, test_size=0.2, stratify=y, random_state=42)

    with open(TEST_SET_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url", "label"])
        writer.writerows(zip(url_test, y_test))
    print(f"Train: {len(y_train)}  |  Test (saved, untouched): {len(y_test)} -> {TEST_SET_PATH.name}")

    # ----- 2. model = scale features, then logistic regression -----
    pipeline = Pipeline([
        ("scale", StandardScaler()),
        ("clf", LogisticRegression(max_iter=2000)),
    ])

    # ----- 3. tune the regularisation strength C with 5-fold cross validation -----
    search = GridSearchCV(pipeline, {"clf__C": [0.01, 0.1, 1, 10]}, cv=5, scoring="f1")
    search.fit(X_train, y_train)
    print(f"Best C = {search.best_params_['clf__C']}   (cross-validation F1 = {search.best_score_:.3f})")

    # ----- 4. save -----
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump({"model": search.best_estimator_, "feature_names": FEATURE_NAMES}, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")

    # ----- 5. show which features the model relies on most -----
    weights = search.best_estimator_.named_steps["clf"].coef_[0]
    print("\nFeature weights (positive = pushes towards PHISHING):")
    for name, w in sorted(zip(FEATURE_NAMES, weights), key=lambda p: -abs(p[1])):
        print(f"  {name:22s} {w:+.3f}")


if __name__ == "__main__":
    main()
