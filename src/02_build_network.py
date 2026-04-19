<<<<<<< HEAD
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
=======
import pandas as pd
import networkx as nx
from pathlib import Path

DATA_DIR = Path("../data_processed")


def main():
    print("Loading following...")
    following = pd.read_parquet(DATA_DIR / "following_clean.parquet")

    edges = following.dropna(subset=["src_idx", "dst_idx"])
    # 保证 int
    edges = edges.copy()
    edges["src_idx"] = edges["src_idx"].astype(int)
    edges["dst_idx"] = edges["dst_idx"].astype(int)

    print("Building graph...")
    G = nx.DiGraph()
    G.add_edges_from(zip(edges["src_idx"], edges["dst_idx"]))

    print("nodes:", G.number_of_nodes())
    print("edges:", G.number_of_edges())

    print("Computing degree metrics...")
    in_deg = dict(G.in_degree())
    out_deg = dict(G.out_degree())
    degree = dict(G.degree())

    print("Computing PageRank (may take a moment)...")
    pagerank = nx.pagerank(G, alpha=0.85, max_iter=100, tol=1e-6)

    print("Building feature table...")
    net_features = pd.DataFrame({"user_idx": list(G.nodes())})
    net_features["user_idx"] = net_features["user_idx"].astype(int)
    net_features["in_degree"] = net_features["user_idx"].map(in_deg).fillna(0).astype(int)
    net_features["out_degree"] = net_features["user_idx"].map(out_deg).fillna(0).astype(int)
    net_features["degree"] = net_features["user_idx"].map(degree).fillna(0).astype(int)
    net_features["pagerank"] = net_features["user_idx"].map(pagerank).fillna(0)

    print("Saving...")
    net_features.to_parquet(DATA_DIR / "users_network_features.parquet", index=False)
    print("Done. Shape:", net_features.shape)


if __name__ == "__main__":
    main()
>>>>>>> 14f99b0 (good result)
