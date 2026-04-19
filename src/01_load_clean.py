<<<<<<< HEAD
# src/01_load_clean.py

from pathlib import Path
import pandas as pd
import numpy as np

RAW_DIR = Path("/home/ubuntu/project/raw_data")
OUT_DIR = Path("/home/ubuntu/project/data_processed")
OUT_DIR.mkdir(parents=True, exist_ok=True)


# =========================
# 1. FOLLOWING（唯一ID源）
# =========================
def clean_following():
    print("Loading following...")

    df = pd.read_csv(
        RAW_DIR / "followingAugSept.csv",
        sep="\t",
        encoding="utf-8",
        header=None,
        names=["followed_id", "follower_id"],
        on_bad_lines="skip"
    )

    df = df.dropna(subset=["followed_id", "follower_id"])

    df["followed_id"] = df["followed_id"].astype(str)
    df["follower_id"] = df["follower_id"].astype(str)

    df = df.drop_duplicates(subset=["follower_id", "followed_id"])

    print(f"Following edges: {len(df)}")

    # =========================
    # GLOBAL USER ID MAPPING
    # =========================
    print("Building global user mapping...")

    all_users = pd.concat(
        [df["follower_id"], df["followed_id"]],
        ignore_index=True
    ).astype("category")

    # string -> int idx
    df["src_idx"] = all_users.cat.codes[:len(df)].astype(np.int32)
    df["dst_idx"] = all_users.cat.codes[len(df):].astype(np.int32)

    user_map = pd.DataFrame({
        "user_id": all_users.cat.categories,
        "user_idx": np.arange(len(all_users.cat.categories), dtype=np.int32)
    })

    # 保存 edge（统一图ID）
    df[["src_idx", "dst_idx"]].to_parquet(
        OUT_DIR / "following_clean.parquet",
        index=False
    )

    # 保存 mapping（唯一真相源）
    user_map.to_parquet(
        OUT_DIR / "user_mapping.parquet",
        index=False
    )

    print("Following cleaned + user mapping saved.")


# =========================
# 2. ENTRIES
# =========================
def clean_entries():
    print("Loading entries...")

    df = pd.read_csv(
        RAW_DIR / "entries.csv",
        sep="\t",
        encoding="utf-8",
        header=None,
        names=[
            'PostID', 'PostedBy', 'SourceName', 'SourceURL',
            'GeoX', 'GeoY', 'Timestamp', 'Text',
            'NumImg', 'ImgURL', 'NumVid', 'VidURL'
        ]
    )

    df = df.rename(columns={
        "PostID": "post_id",
        "PostedBy": "user_id",
        "Timestamp": "timestamp",
        "Text": "text"
    })

    df = df.dropna(subset=["post_id", "user_id", "timestamp"])

    df["post_id"] = df["post_id"].astype(str)
    df["user_id"] = df["user_id"].astype(str)

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp"])

    df = df.drop_duplicates(subset=["post_id"])

    df["text"] = df.get("text", "").fillna("")

    # ===== JOIN GLOBAL USER IDX =====
    user_map = pd.read_parquet(OUT_DIR / "user_mapping.parquet")
    df = df.merge(user_map, on="user_id", how="left")

    df.to_parquet(OUT_DIR / "entries_clean.parquet", index=False)

    print(f"Entries: {len(df)}")


# =========================
# 3. LIKES
# =========================
def clean_likes():
    print("Loading likes...")

    df = pd.read_csv(
        RAW_DIR / "likes.csv",
        sep="\t",
        encoding="utf-8",
        header=None,
        names=['userID', 'PostID', 'timestamp'],
        on_bad_lines='skip'
    )

    df = df.rename(columns={
        "userID": "user_id",
        "PostID": "post_id"
    })

    df = df.dropna(subset=["user_id", "post_id", "timestamp"])

    df["user_id"] = df["user_id"].astype(str)
    df["post_id"] = df["post_id"].astype(str)

    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp"])

    df = df.drop_duplicates(subset=["user_id", "post_id", "timestamp"])

    # ===== JOIN GLOBAL USER IDX =====
    user_map = pd.read_parquet(OUT_DIR / "user_mapping.parquet")
    df = df.merge(user_map, on="user_id", how="left")

    df.to_parquet(OUT_DIR / "likes_clean.parquet", index=False)

    print(f"Likes: {len(df)}")


# =========================
# RUN
# =========================
if __name__ == "__main__":
    clean_following()
    clean_entries()
    clean_users()
    clean_likes()

    print("All cleaning done.")
=======
import pandas as pd
from pathlib import Path

RAW_DIR = Path("../raw_data")
OUT_DIR = Path("../data_processed")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def normalize_id(s):
    return s.astype(str).str.strip()


def clean_users():
    print("Loading users...")
    users = pd.read_csv(
        RAW_DIR / "users.csv",
        sep="|", header=None,
        names=["ID", "Type", "Name", "ReservedField", "Description"],
        on_bad_lines="skip", dtype=str
    )
    users = users.rename(columns={"ID": "user_id", "Type": "user_type",
                                   "Name": "name", "Description": "description"})
    users = users.drop_duplicates(subset=["user_id"]).dropna(subset=["user_id"])
    users["user_id"] = normalize_id(users["user_id"])
    print(f"  users: {len(users)}")
    return users


def clean_entries():
    """
    entries1/2/3.csv: tab分隔，12列
    [0] PostID  [1] PostedBy  [2] SourceName  [3] SourceURL
    [4] GeoX    [5] GeoY      [6] Timestamp   [7] Text
    [8] NumImg  [9] ImgURL    [10] NumVideo   [11] VideoURL
    """
    print("Loading entries...")
    col_names = [
        "post_id", "user_id", "source_name", "source_url",
        "geo_x", "geo_y", "timestamp", "text",
        "num_img", "img_url", "num_video", "video_url"
    ]
    frames = []
    for i in [1, 2, 3]:
        p = RAW_DIR / f"entries{i}.csv"
        if p.exists():
            print(f"  reading {p.name}...")
            df = pd.read_csv(p, sep="\t", header=None, names=col_names,
                             on_bad_lines="skip", dtype=str)
            frames.append(df)
    if not frames:
        p = RAW_DIR / "entries.csv"
        df = pd.read_csv(p, sep="\t", header=None, names=col_names,
                         on_bad_lines="skip", dtype=str)
        frames.append(df)

    entries = pd.concat(frames, ignore_index=True)
    entries = entries.drop_duplicates(subset=["post_id"]).dropna(subset=["post_id", "user_id"])
    entries["user_id"]       = normalize_id(entries["user_id"])
    entries["post_id"]       = normalize_id(entries["post_id"])
    entries["timestamp"]     = pd.to_datetime(entries["timestamp"].str.strip(), errors="coerce")
    entries["has_img"]       = (pd.to_numeric(entries["num_img"], errors="coerce").fillna(0) > 0).astype(int)
    entries["text_len"]      = entries["text"].fillna("").str.len()
    entries["from_twitter"]  = entries["source_name"].fillna("").str.lower().str.contains("twitter").astype(int)
    entries["from_facebook"] = entries["source_name"].fillna("").str.lower().str.contains("facebook").astype(int)

    print(f"  entries after dedup: {len(entries)}")
    print(f"  post_id sample: {entries['post_id'].head(3).tolist()}")
    return entries


def clean_likes():
    """
    likes.csv: tab分隔，3列
    [0] userID   [1] PostID   [2] Timestamp ('2010-04-28 07:17:43')
    """
    print("Loading likes...")
    p = RAW_DIR / "likes.csv"
    likes = pd.read_csv(
        p, sep="\t", header=None,
        names=["user_id", "post_id", "timestamp"],
        on_bad_lines="skip", dtype=str
    )
    print(f"  raw shape: {likes.shape}")
    print(f"  sample:\n{likes.head(3).to_string()}")

    likes = likes.drop_duplicates().dropna(subset=["user_id", "post_id"])
    likes["user_id"]   = normalize_id(likes["user_id"])
    likes["post_id"]   = normalize_id(likes["post_id"])
    likes["timestamp"] = pd.to_datetime(likes["timestamp"].str.strip(), errors="coerce")
    likes = likes.dropna(subset=["timestamp"])

    print(f"  likes after clean: {len(likes)}")
    print(f"  post_id sample: {likes['post_id'].head(3).tolist()}")
    return likes


def clean_following():
    """
    followingAugSept.csv: tab分隔，3列
    [0] FollowerID   [1] FollowedID   [2] Timestamp
    语义：FollowerID 关注了 FollowedID
    → src_user = FollowerID（关注者）
    → dst_user = FollowedID（被关注者/作者）
    """
    print("Loading following...")
    for name in ["followingAugSept.csv", "following.csv"]:
        p = RAW_DIR / name
        if p.exists():
            break

    # 先探测列数
    sample = pd.read_csv(p, sep="\t", header=None, nrows=3,
                         on_bad_lines="skip", dtype=str)
    ncols = len(sample.columns)
    print(f"  detected {ncols} columns")
    print(sample.to_string())

    if ncols >= 3:
        # [0]=FollowerID  [1]=FollowedID  [2]=Timestamp
        following = pd.read_csv(p, sep="\t", header=None,
                                names=["dst_user", "src_user", "follow_ts"],
                                on_bad_lines="skip", dtype=str,
                                usecols=[0, 1])
    else:
        # 旧版2列格式（Version 1）
        following = pd.read_csv(p, sep="\t", header=None,
                                names=["dst_user", "src_user"],
                                on_bad_lines="skip", dtype=str)

    following = following.drop_duplicates().dropna(subset=["src_user", "dst_user"])
    following["src_user"] = normalize_id(following["src_user"])
    following["dst_user"] = normalize_id(following["dst_user"])

    print(f"  following edges: {len(following)}")
    print(f"  sample src->dst: {following[['src_user','dst_user']].head(3).to_string()}")
    return following


def main():
    users     = clean_users()
    entries   = clean_entries()
    likes     = clean_likes()
    following = clean_following()

    # post_id 交集校验
    e_ids   = set(entries["post_id"])
    l_ids   = set(likes["post_id"])
    overlap = len(e_ids & l_ids)
    print(f"\npost_id overlap: {overlap} / likes unique posts: {len(l_ids)}")
    if overlap == 0:
        raise RuntimeError("post_id 无交集！")

    # 统一 user space
    print("\nBuilding unified user space...")
    all_user_ids = pd.concat([
        users["user_id"], entries["user_id"], likes["user_id"],
        following["src_user"], following["dst_user"]
    ]).dropna().unique()

    user_map = pd.DataFrame({
        "user_id": all_user_ids,
        "user_idx": range(len(all_user_ids))
    })
    user_map["user_idx"] = user_map["user_idx"].astype(int)
    print(f"Total unique users: {len(user_map)}")

    entries   = entries.merge(user_map, on="user_id", how="left")
    likes     = likes.merge(user_map, on="user_id", how="left")
    following = following.merge(
        user_map.rename(columns={"user_id": "src_user", "user_idx": "src_idx"}),
        on="src_user", how="left"
    ).merge(
        user_map.rename(columns={"user_id": "dst_user", "user_idx": "dst_idx"}),
        on="dst_user", how="left"
    )

    print("entries match rate:", entries["user_idx"].notna().mean())
    print("likes   match rate:", likes["user_idx"].notna().mean())
    print("following src match:", following["src_idx"].notna().mean())
    print("following dst match:", following["dst_idx"].notna().mean())

    entries   = entries.dropna(subset=["user_idx"])
    likes     = likes.dropna(subset=["user_idx"])
    following = following.dropna(subset=["src_idx", "dst_idx"])

    entries["user_idx"]  = entries["user_idx"].astype(int)
    likes["user_idx"]    = likes["user_idx"].astype(int)
    following["src_idx"] = following["src_idx"].astype(int)
    following["dst_idx"] = following["dst_idx"].astype(int)

    # following 方向验证：随机取一个 liker，看它是否出现在 src
    sample_liker_idx = int(likes["user_idx"].iloc[0])
    n_follows = len(following[following["src_idx"] == sample_liker_idx])
    print(f"\n[验证] sample liker(idx={sample_liker_idx}) 关注了 {n_follows} 人")

    print(f"\nFinal: entries={len(entries)}, likes={len(likes)}, following={len(following)}")

    users.to_parquet(OUT_DIR / "users_clean.parquet", index=False)
    entries.to_parquet(OUT_DIR / "entries_clean.parquet", index=False)
    likes.to_parquet(OUT_DIR / "likes_clean.parquet", index=False)
    following.to_parquet(OUT_DIR / "following_clean.parquet", index=False)
    print("Done.")


if __name__ == "__main__":
    main()
    
>>>>>>> 14f99b0 (good result)
