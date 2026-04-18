import pandas as pd
import numpy as np
import statsmodels.api as sm
from pathlib import Path

DATA_DIR = Path("../data_processed")
OUT_FILE = DATA_DIR / "simulation_results.parquet"

MAX_DAYS = 7
RANDOM_SEED = 42


def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def load_model_params():
    print("Loading model parameters...")
    df = pd.read_parquet(DATA_DIR / "choice_panel_with_exposure.parquet")

    X = df[[
        "exposure_ratio",
        "degree",
        "pagerank",
        "neighbor_pagerank"
    ]]
    X = sm.add_constant(X)
    y = df["y"]

    model = sm.Logit(y, X).fit(disp=0)
    return model.params


def main():
    np.random.seed(RANDOM_SEED)

    print("Loading data...")
    params = load_model_params()

    panel = pd.read_parquet(DATA_DIR / "choice_panel_with_exposure.parquet")
    following = pd.read_parquet(DATA_DIR / "following_clean.parquet")
    users = pd.read_parquet(DATA_DIR / "users_network_features.parquet")

    # followees network
    followees = following.rename(columns={
        "src_idx": "user_idx",
        "dst_idx": "followee"
    })[["user_idx", "followee"]]

    user_features = users.set_index("user_idx")[[
        "degree", "pagerank"
    ]]

    results = []

    print("Simulating diffusion...")

    for post_id, df_post in panel.groupby("post_id"):
        df_post = df_post.sort_values("date")

        users_in_post = df_post["user_idx"].unique()

        # 初始状态：t=0真实已点赞用户
        first_day = df_post["date"].min()
        adopted = set(
            df_post[(df_post["date"] == first_day) & (df_post["y"] == 1)]["user_idx"]
        )

        adoption_time = {u: None for u in users_in_post}

        for u in adopted:
            adoption_time[u] = first_day

        for t in sorted(df_post["date"].unique()):
            current_users = df_post[df_post["date"] == t]["user_idx"].unique()

            for u in current_users:
                if u in adopted:
                    continue

                neigh = followees[followees["user_idx"] == u]["followee"].values

                if len(neigh) == 0:
                    exposure = 0
                else:
                    exposure = sum([1 for v in neigh if v in adopted]) / len(neigh)

                deg = user_features.loc[u, "degree"] if u in user_features.index else 0
                pr = user_features.loc[u, "pagerank"] if u in user_features.index else 0

                # 简化：邻居pagerank用全局均值
                neigh_pr = user_features["pagerank"].mean()

                x = np.array([
                    1,
                    exposure,
                    deg,
                    pr,
                    neigh_pr
                ])

                beta = params.values
                p = sigmoid(np.dot(x, beta))

                if np.random.rand() < p:
                    adopted.add(u)
                    adoption_time[u] = t

        for u in users_in_post:
            results.append({
                "post_id": post_id,
                "user_idx": u,
                "adoption_time_sim": adoption_time[u]
            })

    sim_df = pd.DataFrame(results)
    sim_df.to_parquet(OUT_FILE, index=False)

    print("Saved:", OUT_FILE)


if __name__ == "__main__":
    main()
