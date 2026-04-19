<<<<<<< HEAD
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score, brier_score_loss
from pathlib import Path
import matplotlib.pyplot as plt

DATA_DIR = Path("../data_processed")
=======
"""
05_fit_choice_model.py

稳定版 Logit：
- 去除 ID 类变量干扰
- 标准化所有连续变量
- log1p 处理 heavy-tail
- 避免 overflow
"""

import pandas as pd
import numpy as np
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score, brier_score_loss, roc_curve
import matplotlib.pyplot as plt
from pathlib import Path

DATA_DIR = Path("../data_processed")
OUT_DIR  = Path("../outputs")
OUT_DIR.mkdir(exist_ok=True)


FEATURE_COLS = [
    "exposure_ratio",
    "n_neighbors_liked",
    "degree",
    "pagerank",
    "neighbor_pagerank",
    "post_age",
    "has_img",
    "text_len",
    "from_twitter",
    "from_facebook",
]


def safe_log1p(x):
    return np.log1p(np.clip(x, 0, None))
>>>>>>> 14f99b0 (good result)


def main():
    print("Loading panel...")
    df = pd.read_parquet(DATA_DIR / "choice_panel_with_exposure.parquet")

<<<<<<< HEAD
    df = df.dropna(subset=[
        "y",
        "exposure_ratio",
        "degree",
        "pagerank"
    ])

    # === 特征 ===
    X = df[[
        "exposure_ratio",
        "degree",
        "pagerank",
        "neighbor_pagerank"
    ]]

    X = sm.add_constant(X)
    y = df["y"]

    print("Fitting logit...")
    model = sm.Logit(y, X).fit(disp=0)

    print(model.summary())

    # === 预测 ===
    df["pred"] = model.predict(X)

    auc = roc_auc_score(y, df["pred"])
    brier = brier_score_loss(y, df["pred"])

    print(f"AUC: {auc:.4f}")
    print(f"Brier: {brier:.4f}")

    # === 校准曲线 ===
    print("Plotting calibration curve...")
    df["bin"] = pd.qcut(df["pred"], 10, duplicates="drop")

    calib = df.groupby("bin").agg(
        pred_mean=("pred", "mean"),
        y_mean=("y", "mean")
    ).reset_index()

    plt.figure()
    plt.plot(calib["pred_mean"], calib["y_mean"], marker="o")
    plt.plot([0, 1], [0, 1], linestyle="--")
    plt.xlabel("Predicted")
    plt.ylabel("Observed")
    plt.title("Calibration Curve")
    plt.savefig("../outputs/calibration.png")

=======
    print("Panel shape:", df.shape)
    print("y distribution:\n", df["y"].value_counts())

    # ===== feature selection =====
    available = [c for c in FEATURE_COLS if c in df.columns]
    df_model = df[available + ["y"]].dropna()

    print(f"Model sample size: {len(df_model)}")

    X = df_model[available].copy()
    y = df_model["y"].astype(int)

    # ===== preprocessing =====

    # 1. heavy-tail log transform
    for col in ["degree", "pagerank", "neighbor_pagerank", "text_len", "n_neighbors_liked"]:
        if col in X.columns:
            X[col] = safe_log1p(X[col])

    # 2. standardization (全部变量统一尺度)
    X = (X - X.mean()) / (X.std() + 1e-8)

    # 3. ensure binary vars are clean
    for col in ["has_img", "from_twitter", "from_facebook"]:
        if col in X.columns:
            X[col] = X[col].fillna(0)

    # ===== add intercept =====
    X = sm.add_constant(X)

    # ===== fit model =====
    print("Fitting logit model...")

    model = sm.Logit(y, X)

    result = model.fit(
        method="lbfgs",
        maxiter=300,
        disp=1
    )

    print("\n=== Model Summary ===")
    print(result.summary())

    # ===== prediction =====
    pred_prob = result.predict(X)

    # ===== metrics =====
    auc = roc_auc_score(y, pred_prob)
    brier = brier_score_loss(y, pred_prob)

    print(f"\nAUC: {auc:.4f}")
    print(f"Brier: {brier:.4f}")

    # ===== ROC =====
    fpr, tpr, _ = roc_curve(y, pred_prob)

    plt.figure()
    plt.plot(fpr, tpr, label=f"AUC={auc:.3f}")
    plt.plot([0, 1], [0, 1], "--")
    plt.legend()
    plt.xlabel("FPR")
    plt.ylabel("TPR")
    plt.title("ROC Curve")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "roc_curve.png", dpi=150)
    plt.close()

    # ===== save results =====
    df_out = df_model.copy()
    df_out["pred_prob"] = pred_prob

    df_out.to_parquet(DATA_DIR / "model_results.parquet", index=False)

    coef_df = pd.DataFrame({
        "feature": result.params.index,
        "coef": result.params.values,
        "pvalue": result.pvalues.values
    })

    coef_df.to_csv(OUT_DIR / "model_coefs.csv", index=False)

    print("\nSaved results.")
>>>>>>> 14f99b0 (good result)
    print("Done.")


if __name__ == "__main__":
    main()
