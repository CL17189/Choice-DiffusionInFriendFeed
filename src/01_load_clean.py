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
