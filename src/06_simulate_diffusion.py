<<<<<<< HEAD
import pandas as pd
import numpy as np
import statsmodels.api as sm
=======
"""
06_simulate_diffusion.py

用 05 估计出的 logit 系数做 Monte Carlo 扩散模拟。
按帖子、按天滚动，每个未采用的 follower 基于当前社会暴露计算采用概率。

修复：
  - 避免 per-user loc 查询（改用 dict 预加载特征）
  - 统一 int 类型
  - 对 post 数量做采样控制，避免运行时间过长
"""

import pandas as pd
import numpy as np
>>>>>>> 14f99b0 (good result)
from pathlib import Path

DATA_DIR = Path("../data_processed")
OUT_FILE = DATA_DIR / "simulation_results.parquet"

<<<<<<< HEAD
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
=======
RANDOM_SEED  = 42
MAX_POSTS    = 500    # 最多模拟多少条帖子（太多会很慢）
N_SIMS       = 1      # 每条帖子重复模拟次数（PhD 版可以设 5-10）


def sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30, 30)))


def load_coefs():
    """从 model_results 重新拟合，或直接读 coef csv"""
    coef_path = Path("../outputs/model_coefs.csv")
    if coef_path.exists():
        coef_df = pd.read_csv(coef_path)
        return dict(zip(coef_df["feature"], coef_df["coef"]))

    print("model_coefs.csv not found, re-fitting...")
    import statsmodels.api as sm
    df = pd.read_parquet(DATA_DIR / "model_results.parquet")
    feat_cols = [c for c in df.columns if c not in ["y", "pred_prob",
                                                     "post_id", "date", "post_date"]]
    X = sm.add_constant(df[feat_cols].astype(float))
    model = sm.Logit(df["y"].astype(int), X).fit(disp=0, method="lbfgs", maxiter=200)
    return model.params.to_dict()
>>>>>>> 14f99b0 (good result)


def main():
    np.random.seed(RANDOM_SEED)

    print("Loading data...")
<<<<<<< HEAD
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
=======
    coefs = load_coefs()
    print("Coefs:", coefs)

    panel    = pd.read_parquet(DATA_DIR / "choice_panel_with_exposure.parquet")
    following = pd.read_parquet(DATA_DIR / "following_clean.parquet")
    users    = pd.read_parquet(DATA_DIR / "users_network_features.parquet")

    # 统一 int
    panel["user_idx"] = panel["user_idx"].astype(int)
    following["src_idx"] = following["src_idx"].astype(int)
    following["dst_idx"] = following["dst_idx"].astype(int)
    users["user_idx"] = users["user_idx"].astype(int)

    panel["post_id"] = panel["post_id"].astype(str).str.strip()
    panel["date"] = pd.to_datetime(panel["date"])

    # 用户特征字典（O(1) 查询）
    user_feat = users.set_index("user_idx")[["degree", "pagerank"]].to_dict("index")
    global_pr_mean = users["pagerank"].mean()

    # followees: user -> set of followees
    followees_map = (
        following.groupby("src_idx")["dst_idx"]
        .apply(set)
        .to_dict()
    )

    # 选取帖子（按点赞数降序，优先模拟传播广的帖子）
    post_sizes = panel[panel["y"] == 1].groupby("post_id").size()
    post_sizes = post_sizes[post_sizes >= 3]  # 至少有 3 个真实采用者
    top_posts = post_sizes.nlargest(MAX_POSTS).index.tolist()
    print(f"Simulating {len(top_posts)} posts...")

    results = []

    for post_id in top_posts:
        df_post = panel[panel["post_id"] == post_id].sort_values("date")
        days = sorted(df_post["date"].unique())
        if not days:
            continue

        # 该帖子涉及的所有 follower
        all_users = set(df_post["user_idx"].unique())

        # 帖子静态特征（取第一行非空）
        post_feats = df_post.iloc[0]
        post_age_base  = 0
        has_img        = float(post_feats.get("has_img", 0) or 0)
        text_len_norm  = 0.0  # 已标准化过，这里用 0 占位

        for sim_i in range(N_SIMS):
            # 初始采用者：第一天真实点赞的人
            adopted = set(
                df_post[(df_post["date"] == days[0]) & (df_post["y"] == 1)]["user_idx"]
            )
            adoption_day = {u: days[0] for u in adopted}

            for t in days[1:]:
                post_age = (t - days[0]).days

                # 当天候选：还没采用的人
                candidates = all_users - adopted

                for u in candidates:
                    neigh = followees_map.get(u, set())
                    n_neigh = len(neigh)
                    n_liked = len(neigh & adopted)

                    exposure_ratio = n_liked / (n_neigh + 1e-6) if n_neigh > 0 else 0.0

                    feat = user_feat.get(u, {"degree": 0, "pagerank": 0})
                    deg = float(feat["degree"])
                    pr  = float(feat["pagerank"])

                    # 线性组合（按模型系数，缺失的特征用 0）
                    xb = coefs.get("const", 0)
                    xb += coefs.get("exposure_ratio", 0)     * exposure_ratio
                    xb += coefs.get("n_neighbors_liked", 0)  * n_liked
                    xb += coefs.get("degree", 0)             * deg
                    xb += coefs.get("pagerank", 0)           * pr
                    xb += coefs.get("neighbor_pagerank", 0)  * global_pr_mean
                    xb += coefs.get("post_age", 0)           * post_age
                    xb += coefs.get("has_img", 0)            * has_img

                    p = sigmoid(xb)

                    if np.random.rand() < p:
                        adopted.add(u)
                        adoption_day[u] = t

            # 记录结果
            for u in all_users:
                results.append({
                    "post_id": post_id,
                    "user_idx": u,
                    "sim_i": sim_i,
                    "adoption_time_sim": adoption_day.get(u, pd.NaT)
                })

    sim_df = pd.DataFrame(results)
    sim_df.to_parquet(OUT_FILE, index=False)
    print(f"Saved {len(sim_df)} rows to {OUT_FILE}")


if __name__ == "__main__":
    main()
>>>>>>> 14f99b0 (good result)
