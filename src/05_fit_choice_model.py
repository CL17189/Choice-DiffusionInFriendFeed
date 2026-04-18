import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score, brier_score_loss
from pathlib import Path
import matplotlib.pyplot as plt

DATA_DIR = Path("../data_processed")


def main():
    print("Loading panel...")
    df = pd.read_parquet(DATA_DIR / "choice_panel_with_exposure.parquet")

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

    print("Done.")


if __name__ == "__main__":
    main()
