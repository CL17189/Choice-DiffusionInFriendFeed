<<<<<<< HEAD
import pandas as pd
from pathlib import Path

DATA_DIR = Path("../data_processed")
OUT_FILE = DATA_DIR / "choice_panel_with_exposure.parquet"
=======
"""
04_build_exposure_features.py

优化版：
1. likes 查询改为 dict + sorted list + bisect
2. 去掉 DataFrame filter
3. iterrows → itertuples
4. followee list → set
"""

import pandas as pd
import numpy as np
from pathlib import Path
from collections import defaultdict
from bisect import bisect_left

DATA_DIR = Path("../data_processed")
OUT_FILE = DATA_DIR / "choice_panel_with_exposure.parquet"
CHUNK_SIZE = 200_000
>>>>>>> 14f99b0 (good result)


def main():
    print("Loading data...")
<<<<<<< HEAD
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
=======

    panel = pd.read_parquet(DATA_DIR / "choice_panel.parquet")

    likes = pd.read_parquet(
        DATA_DIR / "likes_clean.parquet",
        columns=["user_idx", "post_id", "timestamp"]
    )

    following = pd.read_parquet(
        DATA_DIR / "following_clean.parquet",
        columns=["src_idx", "dst_idx"]
    )

    users = pd.read_parquet(DATA_DIR / "users_network_features.parquet")

    entries = pd.read_parquet(
        DATA_DIR / "entries_clean.parquet",
        columns=["post_id", "timestamp",
                 "has_img", "text_len",
                 "from_twitter", "from_facebook"]
    )

    # ===== 类型统一 =====
    panel["user_idx"] = panel["user_idx"].astype(int)
    likes["user_idx"] = likes["user_idx"].astype(int)
    following["src_idx"] = following["src_idx"].astype(int)
    following["dst_idx"] = following["dst_idx"].astype(int)
    users["user_idx"] = users["user_idx"].astype(int)

    panel["post_id"] = panel["post_id"].astype(str).str.strip()
    likes["post_id"] = likes["post_id"].astype(str).str.strip()
    entries["post_id"] = entries["post_id"].astype(str).str.strip()

    panel["date"] = pd.to_datetime(panel["date"])

    likes["like_date"] = pd.to_datetime(
        likes["timestamp"], errors="coerce"
    ).dt.floor("D")

    likes = likes.dropna(subset=["like_date"]).drop(columns=["timestamp"])

    # ===== 过滤 panel post =====
    print("Preparing lookup structures...")

    panel_posts = set(panel["post_id"].unique())
    likes_panel = likes[likes["post_id"].isin(panel_posts)].copy()

    print(f"  likes filtered: {len(likes_panel)}")

    # ===== 构建 likes index（核心优化）=====
    print("  Building optimized likes index...")

    likes_panel = likes_panel.sort_values(["user_idx", "post_id", "like_date"])

    likes_index = defaultdict(lambda: defaultdict(list))

    for uid, pid, dt in likes_panel[
        ["user_idx", "post_id", "like_date"]
    ].itertuples(index=False):

        likes_index[uid][pid].append(dt)

    # ===== followee map（set版）=====
    print("  Building followee map...")

    followee_map = (
        following.groupby("src_idx")["dst_idx"]
        .apply(set)
        .to_dict()
    )

    # ===== post features =====
    entries["post_date"] = pd.to_datetime(
        entries["timestamp"], errors="coerce"
    ).dt.floor("D")

    post_feats = (
        entries.drop_duplicates(subset=["post_id"])
        .set_index("post_id")[
            ["post_date", "has_img", "text_len",
             "from_twitter", "from_facebook"]
        ]
    )

    # ===== pagerank =====
    print("  Computing neighbor pagerank...")

    followee_pr = (
        following.merge(
            users[["user_idx", "pagerank"]].rename(
                columns={"user_idx": "dst_idx"}
            ),
            on="dst_idx",
            how="left"
        )
        .groupby("src_idx")["pagerank"]
        .mean()
        .reset_index()
        .rename(columns={
            "src_idx": "user_idx",
            "pagerank": "neighbor_pagerank"
        })
    )

    n_followees_map = (
        following.groupby("src_idx")["dst_idx"]
        .count()
        .to_dict()
    )

    # ===== chunk processing =====
    print(f"Processing chunks...")

    panel = panel.reset_index(drop=True)
    n_chunks = (len(panel) + CHUNK_SIZE - 1) // CHUNK_SIZE

    result_chunks = []

    for i in range(n_chunks):

        if i % 10 == 0:
            print(f"  chunk {i+1}/{n_chunks}")

        chunk = panel.iloc[
            i * CHUNK_SIZE:(i + 1) * CHUNK_SIZE
        ].copy()

        n_liked_list = []

        for row in chunk.itertuples(index=False):

            uid = row.user_idx
            pid = row.post_id
            date = row.date

            followees = followee_map.get(uid)

            if not followees:
                n_liked_list.append(0)
                continue

            count = 0

            for fid in followees:

                post_map = likes_index.get(fid)
                if not post_map:
                    continue

                dates = post_map.get(pid)
                if not dates:
                    continue

                # O(log n)
                if bisect_left(dates, date) > 0:
                    count += 1

            n_liked_list.append(count)

        chunk["n_neighbors_liked"] = n_liked_list
        result_chunks.append(chunk)

    # ===== merge =====
    print("Concatenating...")

    panel = pd.concat(result_chunks, ignore_index=True)

    # ===== exposure ratio =====
    panel["n_followees"] = panel["user_idx"].map(n_followees_map).fillna(0)

    panel["exposure_ratio"] = (
        panel["n_neighbors_liked"]
        / (panel["n_followees"] + 1e-6)
    )

    # ===== pagerank =====
    panel = panel.merge(followee_pr, on="user_idx", how="left")
    panel["neighbor_pagerank"] = panel["neighbor_pagerank"].fillna(0)

    # ===== post features =====
    panel = panel.join(post_feats, on="post_id", how="left")

    panel["post_age"] = (
        panel["date"] - panel["post_date"]
    ).dt.days.fillna(-1).astype(int)

    # ===== summary =====
    print("Shape:", panel.shape)
    print(panel["exposure_ratio"].describe())
    print(panel["y"].value_counts())

    # ===== save =====
    panel.to_parquet(OUT_FILE, index=False)

>>>>>>> 14f99b0 (good result)
    print("Saved:", OUT_FILE)


if __name__ == "__main__":
    main()
