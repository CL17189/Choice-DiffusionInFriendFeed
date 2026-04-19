# Modeling Social Diffusion on Friendfeed: A Discrete Choice Approach

This project investigates the mechanisms of information diffusion on the **Friendfeed** social network. By defining "Likes" as adoption events, we employ a **Discrete Choice Model (Logit)** to estimate how individual attributes, content features, and social exposure drive the spread of information.

## Project Overview

The core of this project is to model the probability of a user "adopting" a post within a specific time window. 

### Core Behavioral Definition
We define the dependent variable $y_{i,e,t}$ as:
- $y_{i,e,t} = 1$: User $i$ likes entry $e$ for the **first time** in time window $t$.
- $y_{i,e,t} = 0$: Otherwise.

This formulation allows us to treat social diffusion as a sequence of individual binary choices, making it compatible with both econometric analysis and Monte Carlo simulations.

---

## Methodology & Pipeline

The data processing and modeling are split into three layers:

1.  **Static Layer**: Extracts the directed social graph (`following`) and calculates network metrics (Degree, PageRank).
2.  **Dynamic Layer**: Processes time-stamped events (`likes`, `entries`) into a panel format.
3.  **Exposure Layer**: Constructs the core independent variable — **Social Exposure** ($S_{i,e,t-1}$), defined as the ratio of a user's followees who have already liked the post.

### Modeling Formula
$$P(y_{i,e,t}=1) = \text{logit}^{-1}(\beta_0 + \beta_1 X_{i,t-1} + \beta_2 S_{i,e,t-1} + \beta_3 A_{e,t-1} + \dots)$$

---

## Empirical Results: Baseline vs. Interaction Model

We compared two models: a **Baseline Logit** and an **Interaction Model** that introduces a social sensitivity term (`exposure_degree`).

### 1. Model Performance
| Metric | Baseline Model | Interaction Model (Heterogeneity) |
| :--- | :--- | :--- |
| **Observations** | 411,470 | 411,470 |
| **Pseudo R-squared** | 0.04773 | **0.04870** (Higher is better) |
| **Log-Likelihood** | -1.7497e+05 | **-1.7479e+05** |
| **AUC** | 0.6385 | **0.6391** |
| **Brier Score** | 0.1308 | **0.1306** |

### 2. Key Coefficients (Interaction Model)
| Variable | Coefficient | z-stat | P-value | Interpretation |
| :--- | :--- | :--- | :--- | :--- |
| **Exposure Ratio** | **0.2152** | 22.36 | 0.000 | Strong positive social influence. |
| **Exposure × Degree** | **0.0869** | 18.37 | 0.000 | **High-degree users are more sensitive to social pressure.** |
| **Degree** | 0.2339 | 49.80 | 0.000 | Influential users are more active in liking. |
| **Post Age** | 1.2568 | 39.19 | 0.000 | Recent popularity strongly predicts adoption. |
| **From Twitter** | 0.1121 | 21.18 | 0.000 | Cross-platform content (Twitter) is more likely to be liked. |

---

## Simulation & Validation

Using the coefficients from the **Interaction Model**, we ran a Monte Carlo simulation to recreate the diffusion process.

### Key Observations:
* **Temporal Dynamics**: The simulation successfully captures the "Peak" of adoption, showing the model understands the timing of viral growth.
* **Structural Heterogeneity**: The `Adoption Rate by Degree` plot confirms that the model correctly predicts higher adoption rates for high-degree users, though the simulated intensity is slightly lower than the real data.
* **Cascade Distribution**: The model successfully replicates the **Long-Tail (Power Law)** distribution of cascade sizes—most posts fail to spread, while a few reach massive scale.

---

## Conclusion

1.  **Social Proof Matters**: The `exposure_ratio` is the most consistent predictor of a "Like" event.
2.  **Heterogeneity is Key**: Adding the interaction term `exposure_degree` significantly improved the model. It reveals that **"Influencers" are not just broadcasters; they are also the most responsive to the behaviors of their peers.**
3.  **Predictive Power**: With an AUC of **0.64**, the model provides a solid structural understanding of diffusion, though latent content quality (virality) remains an important unobserved factor for future research.

---

## Repository Structure
- `01_load_clean.py`: Data cleaning.
- `02_build_network.py`: Network construction.
- `03_build_behavior_panel.py`: Panel data generation.
- `04_build_exposure_features.py`: Feature engineering.
- `05_crossitem_model.py`: Heterogeneity logit estimation.
- `06_simulate_diffusion.py`: Monte Carlo simulation engine.
- `07_evaluate_and_plot.py`: Visualization.