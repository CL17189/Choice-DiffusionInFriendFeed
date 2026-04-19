<<<<<<< HEAD
import pandas as pd
from pathlib import Path

DATA_DIR = Path("/home/ubuntu/project/data_processed")
OUT_FILE = DATA_DIR / "choice_panel.parquet"

MAX_DAYS = 7  # 每个帖子只跟踪前7天
=======
"""
03_build_behavior_panel.py
"""
import pandas as pd
import numpy as np
from pathlib import Path

DATA_DIR = Path("../data_processed")
OUT_FILE = DATA_DIR / "choice_panel.parquet"
MAX_DAYS = 7
MAX_NEG_PER_POS = 6


def ensure_int(df, cols):
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    return df
>>>>>>> 14f99b0 (good result)


def main():
    print("Loading data...")
<<<<<<< HEAD
    users = pd.read_parquet(DATA_DIR / "users_network_features.parquet")
    entries = pd.read_parquet(DATA_DIR / "entries_clean.parquet")
    likes = pd.read_parquet(DATA_DIR / "likes_clean.parquet")
    following = pd.read_parquet(DATA_DIR / "following_clean.parquet")

    # === 1. 处理时间 ===
    entries["date"] = entries["timestamp"].dt.floor("D")
    likes["date"] = likes["timestamp"].dt.floor("D")

    # === 2. 每个 (user, post) 的首次点赞时间 ===
    print("Building first-like table...")
    first_like = (
        likes.sort_values("timestamp")
        .drop_duplicates(subset=["user_idx", "post_id"])
        [["user_idx", "post_id", "date"]]
        .rename(columns={"date": "like_date"})
    )

    # === 3. 构造候选 exposure：作者的 followers ===
    print("Building exposure candidates...")

    # follower -> followed (src -> dst)
    # 我们需要：谁关注作者
    followers = following.rename(columns={
        "src_idx": "follower",
        "dst_idx": "author"
    })[["follower", "author"]]

    # 把帖子作者 join 进来
    post_author = entries[["post_id", "user_idx", "date"]].rename(
        columns={"user_idx": "author", "date": "post_date"}
    )

    exposure = post_author.merge(followers, on="author", how="inner")

    # exposure: (post, follower, post_date)

    # === 4. 构造时间窗 ===
    print("Expanding time windows...")
    rows = []

    for d in range(MAX_DAYS):
        tmp = exposure.copy()
        tmp["date"] = tmp["post_date"] + pd.to_timedelta(d, unit="D")
        rows.append(tmp)

    panel = pd.concat(rows, ignore_index=True)

    panel = panel.rename(columns={
        "follower": "user_idx"
    })

    # === 5. merge y ===
    print("Merging outcome y...")
    panel = panel.merge(
        first_like,
        on=["user_idx", "post_id"],
        how="left"
    )

    panel["y"] = (panel["date"] == panel["like_date"]).astype(int)

    # === 6. 删除“已经点过赞之后”的时间点 ===
    panel = panel[
        (panel["like_date"].isna()) |
        (panel["date"] <= panel["like_date"])
    ]

    # === 7. 加入基础特征 ===
    panel = panel.merge(
        users[["user_idx", "degree", "pagerank", "clustering"]],
        on="user_idx",
        how="left"
    )
=======

    entries = pd.read_parquet(
        DATA_DIR / "entries_clean.parquet",
        columns=["post_id", "user_idx", "timestamp"]
    )
    likes = pd.read_parquet(
        DATA_DIR / "likes_clean.parquet",
        columns=["post_id", "user_idx", "timestamp"]
    )
    following = pd.read_parquet(DATA_DIR / "following_clean.parquet")
    users     = pd.read_parquet(DATA_DIR / "users_network_features.parquet")

    entries   = ensure_int(entries,   ["user_idx"])
    likes     = ensure_int(likes,     ["user_idx"])
    following = ensure_int(following, ["src_idx", "dst_idx"])
    users     = ensure_int(users,     ["user_idx"])

    entries["post_id"] = entries["post_id"].astype(str).str.strip()
    likes["post_id"]   = likes["post_id"].astype(str).str.strip()

    print("=== sanity check ===")
    print("likes size:", len(likes))
    print("entries size:", len(entries))
    print("following size:", len(following))

    e_posts = set(entries["post_id"])
    l_posts = set(likes["post_id"])
    print(f"post_id overlap: {len(e_posts & l_posts)} / likes unique posts: {len(l_posts)}")

    entries["post_date"] = pd.to_datetime(entries["timestamp"], errors="coerce").dt.floor("D")
    likes["like_date"]   = pd.to_datetime(likes["timestamp"],   errors="coerce").dt.floor("D")

    # 过滤掉 timestamp 解析失败的行
    entries = entries.dropna(subset=["post_date"])
    likes   = likes.dropna(subset=["like_date"])
    print(f"after timestamp filter: entries={len(entries)}, likes={len(likes)}")

    # ===== lookup =====
    print("Building lookup tables...")
    post_to_author = dict(zip(entries["post_id"], entries["user_idx"].astype(object)))

    # src 关注 dst → dst 的粉丝集合 = 所有 src
    followers_of = (
        following.groupby("dst_idx")["src_idx"]
        .apply(set)
        .to_dict()
    )

    # ===== follower filter =====
    print("Filtering to follower-likes only...")
    likes_work = likes.copy()
    likes_work["author_idx"] = likes_work["post_id"].map(post_to_author)

    missing = likes_work["author_idx"].isna().mean()
    print(f"author missing ratio: {missing:.4f}")

    likes_work = likes_work.dropna(subset=["author_idx"])
    likes_work["author_idx"] = likes_work["author_idx"].astype(int)

    likes_work["is_follower"] = [
        int(u) in followers_of.get(int(a), set())
        for u, a in zip(likes_work["user_idx"], likes_work["author_idx"])
    ]
    active_likes = likes_work[likes_work["is_follower"]].copy()
    print(f"after follower filter: {len(active_likes)} likes")

    if len(active_likes) == 0:
        raise RuntimeError("过滤后没有有效点赞，请检查 following 方向。")

    # ===== 正样本 =====
    print("Building positive samples...")
    pos_samples = active_likes[["user_idx", "post_id", "like_date"]].copy()
    pos_samples["y"] = 1
    pos_samples = pos_samples.rename(columns={"like_date": "date"})

    # ===== 负样本 =====
    print("Building negative samples...")
    post_pub_date = dict(zip(entries["post_id"], entries["post_date"]))

    neg_rows = []
    skipped_nat = 0

    for _, row in pos_samples.iterrows():
        pub_d = post_pub_date.get(row["post_id"])

        # 跳过 pub_d 是 NaT 或 None 的情况
        if pub_d is None or pd.isna(pub_d):
            skipped_nat += 1
            continue

        like_d = row["date"]
        if pd.isna(like_d):
            skipped_nat += 1
            continue

        window = (like_d - pub_d).days
        if window <= 0 or window > MAX_DAYS:
            continue

        dates = pd.date_range(
            start=pub_d,
            end=like_d - pd.Timedelta(days=1)
        )[:MAX_NEG_PER_POS]

        for d in dates:
            neg_rows.append({
                "user_idx": row["user_idx"],
                "post_id":  row["post_id"],
                "date":     d,
                "y":        0
            })

    print(f"skipped NaT rows: {skipped_nat}")
    neg_samples = pd.DataFrame(neg_rows)
    print(f"positive: {len(pos_samples)}, negative: {len(neg_samples)}")

    # ===== 合并 =====
    print("Finalizing panel...")
    panel = pd.concat([pos_samples, neg_samples], ignore_index=True)
    panel["user_idx"] = panel["user_idx"].astype(int)
    panel = panel.merge(users, on="user_idx", how="left")

    print(f"Final panel size: {len(panel)} rows")
    print("y distribution:\n", panel["y"].value_counts())
>>>>>>> 14f99b0 (good result)

    panel.to_parquet(OUT_FILE, index=False)
    print("Saved:", OUT_FILE)


if __name__ == "__main__":
<<<<<<< HEAD
    main()
=======
    main()
>>>>>>> 14f99b0 (good result)
