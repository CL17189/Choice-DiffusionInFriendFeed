import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

DATA_DIR = Path("../data_processed")
OUT_DIR = Path("../outputs")
OUT_DIR.mkdir(exist_ok=True)


def main():
    print("Loading data...")
    panel = pd.read_parquet(DATA_DIR / "choice_panel_with_exposure.parquet")
    sim = pd.read_parquet(DATA_DIR / "simulation_results.parquet")
    users = pd.read_parquet(DATA_DIR / "users_network_features.parquet")

    # === 真实 adoption time ===
    real = panel[panel["y"] == 1][["post_id", "user_idx", "date"]].rename(
        columns={"date": "adoption_time_real"}
    )

    df = sim.merge(real, on=["post_id", "user_idx"], how="left")

    # === 1. adoption rate over time ===
    print("Plot adoption rate...")

    real_rate = (
        real.groupby("adoption_time_real").size()
        .rename("real")
    )

    sim_rate = (
        sim.dropna(subset=["adoption_time_sim"])
        .groupby("adoption_time_sim").size()
        .rename("sim")
    )

    rate = pd.concat([real_rate, sim_rate], axis=1).fillna(0)

    plt.figure()
    rate.plot()
    plt.title("Adoption Rate Over Time")
    plt.savefig(OUT_DIR / "adoption_rate.png")

    # === 2. cascade size ===
    print("Plot cascade size...")

    real_cascade = real.groupby("post_id").size()
    sim_cascade = sim.dropna(subset=["adoption_time_sim"]).groupby("post_id").size()

    plt.figure()
    plt.hist(real_cascade, bins=30, alpha=0.5)
    plt.hist(sim_cascade, bins=30, alpha=0.5)
    plt.title("Cascade Size Distribution")
    plt.savefig(OUT_DIR / "cascade_size.png")

    # === 3. cumulative curve ===
    print("Plot cumulative curve...")

    real_cum = real_rate.cumsum()
    sim_cum = sim_rate.cumsum()

    plt.figure()
    plt.plot(real_cum, label="real")
    plt.plot(sim_cum, label="sim")
    plt.legend()
    plt.title("Cumulative Adoption")
    plt.savefig(OUT_DIR / "cumulative.png")

    # === 4. degree 分组 ===
    print("Plot degree effect...")

    df = df.merge(users[["user_idx", "degree"]], on="user_idx", how="left")

    df["degree_bin"] = pd.qcut(df["degree"], 5, duplicates="drop")

    real_deg = (
        df[~df["adoption_time_real"].isna()]
        .groupby("degree_bin").size()
    )

    sim_deg = (
        df[~df["adoption_time_sim"].isna()]
        .groupby("degree_bin").size()
    )

    deg_df = pd.concat([real_deg, sim_deg], axis=1)
    deg_df.columns = ["real", "sim"]

    plt.figure()
    deg_df.plot(kind="bar")
    plt.title("Adoption by Degree")
    plt.savefig(OUT_DIR / "degree_effect.png")

    print("Done.")


if __name__ == "__main__":
    main()
