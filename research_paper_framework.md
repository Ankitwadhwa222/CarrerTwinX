# CareerTwinX: Proposed Research Framework for Personalized Career Simulation

> **Status:** Research proposal, not a report of validated results. The current prototype uses synthetic training labels, one-input-at-a-time sensitivity comparisons, heuristic roadmap scheduling, and deterministic profile scenarios. The methods and equations below describe candidate future work unless explicitly stated otherwise.

**Target Venues**: IEEE Access, ACM Transactions on Interactive Intelligent Systems (TiiS), RecSys, or Springer Education and Information Technologies.

---

## Abstract
This document outlines a research direction for **CareerTwinX**, a career-planning application that combines skill prerequisites, profile modeling, and study-roadmap scenarios. Future work could investigate model explanations, constrained roadmap optimization, and evidence-based progress updates. The current prototype does not implement TreeSHAP, a knapsack optimizer, or Bayesian updating, and this document reports no real-candidate dataset or experimental results. Its model is trained on generated synthetic labels, its explanations compare one input at a time, and its roadmap is heuristic. The formulations below are proposals to evaluate, not descriptions of verified product behavior.

---

## 1. Problem Formulation & System Architecture

### 1.1 Digital Twin State Representation
Let a student's digital twin state at time $t$ be defined as a tuple:
$$S_t = \langle \mathbf{x}_{\text{academic}}, \mathbf{x}_{\text{dsa}}, \mathbf{x}_{\text{portfolio}}, \mathcal{K}_t \rangle$$

where:
- $\mathbf{x}_{\text{academic}} = (\text{CGPA}, \text{CollegeTier})$ represents institutional and academic attributes.
- $\mathbf{x}_{\text{dsa}} \in \mathbb{N}$ represents algorithmic problem count solved across LeetCode/GFG.
- $\mathbf{x}_{\text{portfolio}} = (\text{Repos}, \text{Commits}, \text{Internships}, \text{ComplexityScore})$ models practical engineering depth.
- $\mathcal{K}_t \subseteq \mathcal{V}$ is the set of technical skills mastered by the student at time $t$.

### 1.2 Career Knowledge Graph (CKG) DAG
Let $\mathcal{G} = (\mathcal{V}, \mathcal{E}, \mathcal{W})$ be a Directed Acyclic Graph where:
- $\mathcal{V} = \{v_1, v_2, \dots, v_n\}$ represents technical skill nodes.
- $\mathcal{E} \subseteq \mathcal{V} \times \mathcal{V}$ represents prerequisite dependency edges $(u, v)$ indicating that skill $u$ is a prerequisite for skill $v$.
- $\mathcal{W}(v) = (h_v, d_v, w_v)$ associates each node with its estimated learning hours $h_v$, market demand $d_v \in [0, 1]$, and Tier-1 product role weight $w_v \in [0, 1]$.

A skill $v$ is considered **eligible for acquisition** at state $S_t$ if and only if:
$$\text{Pred}(v) \subseteq \mathcal{K}_t \quad \text{and} \quad v \notin \mathcal{K}_t$$

---

## 2. Predictive & Explainable AI (XAI) Formulation

### 2.1 Placement Probability Classifier
We model Tier-1 placement probability using an ensemble Gradient Boosted Tree:
$$\hat{P}(\text{Tier-1 Placement} \mid S_t) = \sigma\left(\sum_{m=1}^{M} f_m(S_t)\right)$$
where $f_m$ are decision tree estimators and $\sigma(z) = \frac{1}{1 + e^{-z}}$.

### 2.2 Proposed explanation method: TreeSHAP (not implemented)
To explain the prediction transparently, we compute Shapley values:
$$\phi_i = \sum_{S \subseteq F \setminus \{i\}} \frac{|S|!(|F| - |S| - 1)!}{|F|!} \left[ f(S \cup \{i\}) - f(S) \right]$$
where $F$ is the set of all input features. This guarantees additive efficiency:
$$\hat{P}(S_t) = \phi_0 + \sum_{i=1}^{|F|} \phi_i$$
allowing the system to report exact percentage attributions (e.g., $\phi_{\text{DSA}} = +22.0\%$, $\phi_{\text{Spring}} = +18.5\%$, $\phi_{\text{Tier}} = -8.8\%$).

---

## 3. Proposed Prerequisite-Aware Constrained Roadmap Optimization

The current application uses prerequisite ordering and an approximate hour budget; it does not solve the optimization objective below.

### 3.1 Optimization Objective
Given a target role skill set $\mathcal{T} \subseteq \mathcal{V}$, a timeline budget $T$ months, and daily study hours $H$, the total available study budget is $B = 30 \times T \times H$ hours.

The optimal learning sequence $\pi^* = (a_1, a_2, \dots, a_k)$ solves:
$$\max_{\pi} \hat{P}(S_t \oplus \pi) \quad \text{subject to} \quad \sum_{a \in \pi} h_a \le B \quad \text{and} \quad \forall a \in \pi, \, \text{Ancestors}(a) \subseteq \mathcal{K}_t \cup \pi_{<a}$$

where $\pi_{<a}$ represents the skills acquired prior to action $a$ in the sequence.

---

## 4. Proposed Bayesian Progress Updating (not implemented)

When a student verifies completion of milestone $m$, the twin updates its posterior placement confidence:
$$P(Y = 1 \mid S_t, m) = \frac{P(m \mid Y = 1, S_t) \cdot P(Y = 1 \mid S_t)}{P(m \mid S_t)}$$

This is a candidate method to evaluate after collecting suitable evidence and validating its assumptions. The current prototype instead applies preset profile changes and recomputes its model output.

---

## 5. Potential Contributions to Evaluate

1. Evaluate whether a profile-and-skill-graph representation is useful for interactive career planning.
2. Compare validated model explanation methods against simple input-sensitivity comparisons.
3. Compare prerequisite-aware optimization methods against heuristic roadmap baselines.
4. Assess whether verified progress events and calibrated updates improve user trust and planning outcomes.
