# src/02_build_network.py

from pathlib import Path
import pandas as pd
import numpy as np
from scipy.sparse import coo_matrix

DATA_DIR = Path("/home/ubuntu/project/data_processed")


def load_edges():
    print("Loading edge list (only needed columns)...")
    df = pd.read_parquet(
        DATA_DIR / "following_clean.parquet",
        columns=["src_idx", "dst_idx"]
    )

    src = df["src_idx"].to_numpy(dtype=np.int32, copy=False)
    dst = df["dst_idx"].to_numpy(dtype=np.int32, copy=False)

    n_nodes = int(max(src.max(), dst.max()) + 1)

    print(f"Nodes (estimated): {n_nodes}")
    print(f"Edges: {len(src)}")

    return src, dst, n_nodes


def compute_degrees(src, dst, n_nodes):
    print("Computing degrees...")

    out_deg = np.bincount(src, minlength=n_nodes)
    in_deg = np.bincount(dst, minlength=n_nodes)
    degree = in_deg + out_deg

    return in_deg, out_deg, degree


def compute_pagerank(src, dst, n_nodes, max_iter=20, d=0.85):
    print("Computing PageRank (sparse)...")

    # 构建稀疏矩阵
    data = np.ones(len(src), dtype=np.float32)
    A = coo_matrix((data, (src, dst)), shape=(n_nodes, n_nodes))

    # 出度归一化
    out_deg = np.bincount(src, minlength=n_nodes).astype(np.float32)
    out_deg[out_deg == 0] = 1.0

    pr = np.ones(n_nodes, dtype=np.float32) / n_nodes

    for i in range(max_iter):
        pr = (1 - d) / n_nodes + d * (A.T @ (pr / out_deg))
        if i % 5 == 0:
            print(f"  iteration {i}")

    return pr


def main():
    src, dst, n_nodes = load_edges()

    in_deg, out_deg, degree = compute_degrees(src, dst, n_nodes)

    pr = compute_pagerank(src, dst, n_nodes)

    print("Building feature dataframe...")

    df = pd.DataFrame({
        "user_idx": np.arange(n_nodes, dtype=np.int32),
        "in_degree": in_deg,
        "out_degree": out_deg,
        "degree": degree,
        "pagerank": pr
    })

    output_path = DATA_DIR / "users_network_features.parquet"
    df.to_parquet(output_path, index=False)

    print("Done.")


if __name__ == "__main__":
    main()
