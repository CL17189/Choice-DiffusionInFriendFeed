import pandas as pd
from pathlib import Path

DATA_DIR = Path("../data_processed")
OUT_FILE = DATA_DIR / "choice_panel_with_exposure.parquet"


def main():
    print("Loading data...")
    panel = pd.read_parquet(DATA_DIR / "choice_panel.parquet")
    likes = pd.read_parquet(DATA_DIR / "likes_clean.parquet")
    following = pd.read_parquet(DATA_DIR / "following_clean.parquet")
    users = pd.read_parquet(DATA_DIR / "users_network_features.parquet")

    likes["date"] = likes["timestamp"].dt.floor("D")

    # === 1. followees 网络（谁被 i 关注） ===
    followees = following.rename(columns={
        "src_idx": "user_idx",
        "dst_idx": "followee"
    })[["user_idx", "followee"]]

    # === 2. 邻居点赞记录 ===
    print("Preparing neighbor likes...")
    neighbor_likes = followees.merge(
        likes[["user_idx", "post_id", "date"]],
        left_on="followee",
        right_on="user_idx",
        how="inner"
    ).rename(columns={"date": "like_date"})

    neighbor_likes = neighbor_likes[[
        "user_idx_x", "post_id", "like_date"
    ]].rename(columns={"user_idx_x": "user_idx"})

    # === 3. 计算累计点赞人数（t之前） ===
    print("Building cumulative exposure...")

    neighbor_likes = neighbor_likes.sort_values("like_date")

    neighbor_likes["cum_like"] = 1
    neighbor_likes["cum_like"] = neighbor_likes.groupby(
        ["user_idx", "post_id"]
    )["cum_like"].cumsum()

    # === 4. merge 回 panel ===
    panel = panel.merge(
        neighbor_likes,
        on=["user_idx", "post_id"],
        how="left"
    )

    panel = panel[panel["like_date_y"].isna() | (panel["like_date_y"] < panel["date"])]

    exposure = (
        panel.groupby(["user_idx", "post_id", "date"])["cum_like"]
        .max()
        .reset_index()
        .rename(columns={"cum_like": "n_neighbors_liked"})
    )

    panel = panel.merge(
        exposure,
        on=["user_idx", "post_id", "date"],
        how="left"
    )

    panel["n_neighbors_liked"] = panel["n_neighbors_liked"].fillna(0)

    # === 5. 标准化 ===
    deg = users[["user_idx", "out_degree"]].rename(
        columns={"out_degree": "n_followees"}
    )

    panel = panel.merge(deg, on="user_idx", how="left")

    panel["exposure_ratio"] = panel["n_neighbors_liked"] / (
        panel["n_followees"] + 1e-6
    )

    # === 6. 邻居平均中心性 ===
    neighbor_feat = followees.merge(
        users[["user_idx", "pagerank"]],
        left_on="followee",
        right_on="user_idx",
        how="left"
    )

    neighbor_avg = (
        neighbor_feat.groupby("user_idx_x")["pagerank"]
        .mean()
        .reset_index()
        .rename(columns={"user_idx_x": "user_idx", "pagerank": "neighbor_pagerank"})
    )

    panel = panel.merge(neighbor_avg, on="user_idx", how="left")

    panel.to_parquet(OUT_FILE, index=False)
    print("Saved:", OUT_FILE)


if __name__ == "__main__":
    main()
