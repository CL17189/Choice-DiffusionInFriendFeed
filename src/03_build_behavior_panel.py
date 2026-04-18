import pandas as pd
from pathlib import Path

DATA_DIR = Path("/home/ubuntu/project/data_processed")
OUT_FILE = DATA_DIR / "choice_panel.parquet"

MAX_DAYS = 7  # 每个帖子只跟踪前7天


def main():
    print("Loading data...")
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

    panel.to_parquet(OUT_FILE, index=False)
    print("Saved:", OUT_FILE)


if __name__ == "__main__":
    main()
