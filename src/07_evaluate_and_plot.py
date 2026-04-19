<<<<<<< HEAD
import pandas as pd
=======
"""
07_evaluate_and_plot.py

对比真实扩散 vs 模拟扩散，生成四张图：
  1. adoption_rate.png        - 每日新增采用人数（真实 vs 模拟）
  2. cascade_size.png         - cascade 大小分布
  3. cumulative_adoption.png  - 累计采用曲线
  4. degree_effect.png        - 不同 degree 分位数的采用比例
"""

import pandas as pd
import numpy as np
>>>>>>> 14f99b0 (good result)
import matplotlib.pyplot as plt
from pathlib import Path

DATA_DIR = Path("../data_processed")
<<<<<<< HEAD
OUT_DIR = Path("../outputs")
OUT_DIR.mkdir(exist_ok=True)

=======
OUT_DIR  = Path("../outputs")
OUT_DIR.mkdir(exist_ok=True)

plt.rcParams["figure.dpi"] = 150
plt.rcParams["font.size"]  = 10

>>>>>>> 14f99b0 (good result)

def main():
    print("Loading data...")
    panel = pd.read_parquet(DATA_DIR / "choice_panel_with_exposure.parquet")
<<<<<<< HEAD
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
=======
    sim   = pd.read_parquet(DATA_DIR / "simulation_results.parquet")
    users = pd.read_parquet(DATA_DIR / "users_network_features.parquet")

    panel["user_idx"] = panel["user_idx"].astype(int)
    sim["user_idx"]   = sim["user_idx"].astype(int)
    users["user_idx"] = users["user_idx"].astype(int)
    panel["date"]     = pd.to_datetime(panel["date"])
    sim["adoption_time_sim"] = pd.to_datetime(sim["adoption_time_sim"])

    # 真实采用时间
    real = (
        panel[panel["y"] == 1][["post_id", "user_idx", "date"]]
        .rename(columns={"date": "adoption_time_real"})
        .drop_duplicates()
    )

    # 模拟结果（如果有多个 sim_i，取平均值的 Mode 或直接 sim_i=0）
    sim0 = sim[sim["sim_i"] == 0].copy() if "sim_i" in sim.columns else sim.copy()

    # ===== 1. Adoption rate over time =====
    print("Plot 1: adoption rate over time...")

    real_rate = real.groupby("adoption_time_real").size()
    sim_rate  = sim0.dropna(subset=["adoption_time_sim"]).groupby("adoption_time_sim").size()

    all_dates = sorted(set(real_rate.index) | set(sim_rate.index))
    rate_df = pd.DataFrame({"date": all_dates})
    rate_df["real"] = rate_df["date"].map(real_rate).fillna(0)
    rate_df["sim"]  = rate_df["date"].map(sim_rate).fillna(0)
    rate_df = rate_df.set_index("date")

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(rate_df.index, rate_df["real"], label="Real", alpha=0.8)
    ax.plot(rate_df.index, rate_df["sim"],  label="Simulated", alpha=0.8, linestyle="--")
    ax.set_title("Daily New Adoptions: Real vs Simulated")
    ax.set_xlabel("Date")
    ax.set_ylabel("# Likes")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "adoption_rate.png")
    plt.close()

    # ===== 2. Cascade size distribution =====
    print("Plot 2: cascade size distribution...")

    real_cascade = real.groupby("post_id").size()
    sim_cascade  = sim0.dropna(subset=["adoption_time_sim"]).groupby("post_id").size()

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(real_cascade, bins=40, alpha=0.55, label="Real", color="steelblue")
    ax.hist(sim_cascade,  bins=40, alpha=0.55, label="Simulated", color="tomato")
    ax.set_title("Cascade Size Distribution")
    ax.set_xlabel("# Adopters per Post")
    ax.set_ylabel("Count")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "cascade_size.png")
    plt.close()

    # ===== 3. Cumulative adoption =====
    print("Plot 3: cumulative adoption...")

    real_cum = real_rate.sort_index().cumsum()
    sim_cum  = sim_rate.sort_index().cumsum()

    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(real_cum.index, real_cum.values, label="Real")
    ax.plot(sim_cum.index,  sim_cum.values,  label="Simulated", linestyle="--")
    ax.set_title("Cumulative Adoption Over Time")
    ax.set_xlabel("Date")
    ax.set_ylabel("Cumulative Likes")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "cumulative_adoption.png")
    plt.close()

    # ===== 4. Degree effect =====
    print("Plot 4: degree effect...")

    merged = (
        real[["user_idx"]].drop_duplicates()
        .merge(users[["user_idx", "degree"]], on="user_idx", how="left")
    )
    merged["adopted_real"] = 1

    sim_adopted = (
        sim0.dropna(subset=["adoption_time_sim"])[["user_idx"]]
        .drop_duplicates()
    )
    sim_adopted["adopted_sim"] = 1

    all_users_in_panel = (
        panel[["user_idx"]].drop_duplicates()
        .merge(users[["user_idx", "degree"]], on="user_idx", how="left")
    )
    all_users_in_panel = all_users_in_panel.merge(
        merged[["user_idx", "adopted_real"]], on="user_idx", how="left"
    )
    all_users_in_panel = all_users_in_panel.merge(
        sim_adopted, on="user_idx", how="left"
    )
    all_users_in_panel["adopted_real"] = all_users_in_panel["adopted_real"].fillna(0)
    all_users_in_panel["adopted_sim"]  = all_users_in_panel["adopted_sim"].fillna(0)

    try:
        all_users_in_panel["degree_bin"] = pd.qcut(
            all_users_in_panel["degree"].fillna(0), 5, duplicates="drop"
        )
        deg_agg = all_users_in_panel.groupby("degree_bin")[
            ["adopted_real", "adopted_sim"]
        ].mean()

        fig, ax = plt.subplots(figsize=(7, 4))
        x = np.arange(len(deg_agg))
        w = 0.35
        ax.bar(x - w/2, deg_agg["adopted_real"], w, label="Real", alpha=0.8, color="steelblue")
        ax.bar(x + w/2, deg_agg["adopted_sim"],  w, label="Simulated", alpha=0.8, color="tomato")
        ax.set_xticks(x)
        ax.set_xticklabels([str(b) for b in deg_agg.index], rotation=30, ha="right", fontsize=8)
        ax.set_title("Adoption Rate by Degree Quintile")
        ax.set_ylabel("Adoption Rate")
        ax.legend()
        fig.tight_layout()
        fig.savefig(OUT_DIR / "degree_effect.png")
        plt.close()
    except Exception as e:
        print(f"degree plot failed: {e}")

    print("All plots saved to outputs/")


if __name__ == "__main__":
    main()
>>>>>>> 14f99b0 (good result)
