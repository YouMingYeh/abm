---
title: "Fear-Based Epidemic Policies Harm Well-being Through Psychological Rather Than Epidemiological Pathways: Evidence from an LLM-Driven Agent-Based Model"
date: "December 2025"
geometry: margin=1in
fontsize: 11pt
---

# Introduction

Policy communication tone during epidemics may independently affect population well-being beyond its influence on disease transmission. We developed an LLM-driven agent-based model to test whether fear-based messaging harms quality of life through psychological mechanisms (behavioral volatility) rather than epidemiological mechanisms (infection rates).

# Methods

## Model Architecture

We simulated 100 autonomous agents over 30 days using a SEIRD compartmental model. Each agent maintains a 10-day episodic memory storing news, observations, and reflections. Agents make behavioral decisions (go out, wear mask) every 5 days via LLM, with reflections generated the day before each decision point.

![System Architecture](figures/fig1_system_architecture.png)

**Figure 1.** LLM-ABM system architecture. Government broadcasts daily policy messages in one of three styles. Agents process messages through episodic memory, make LLM-driven decisions, and interact within a SEIRD transmission environment. Quality of life is assessed via two-stage LLM evaluation at simulation end.

## Policy Conditions

- **Authoritative**: Clear directives with institutional backing
- **Advisory**: Informational guidance allowing individual judgment  
- **Fear-based**: Emotionally charged warnings emphasizing danger

## Outcome Measures

- **Attack Rate**: Proportion infected (epidemiological)
- **Quality of Life**: Mean score across economic, psychological, social, and health dimensions
- **Behavioral Volatility**: Decision change frequency (process measure)

## Statistical Analysis

Multilevel models accounted for nested structure (ICC = 0.170). Mediation analysis used Baron-Kenny framework with 10,000 bootstrap iterations. Pareto efficiency identified optimal policy trade-offs.

# Results

## Similar Infection Rates, Different Well-being

Attack rates did not differ significantly across policies (F(2,27) = 2.41, p = .109):

| Policy | Attack Rate | 95% CI |
|--------|-------------|--------|
| Authoritative | 74.4% | [66.2, 82.6] |
| Advisory | 69.1% | [59.6, 78.6] |
| Fear-based | 64.5% | [56.7, 72.3] |

However, fear-based messaging significantly reduced QoL (β = −1.62, p = .002).

## Psychological Pathway Dominates

Behavioral volatility mediated 68.5% of the policy effect on QoL:

![Causal Chain](figures/fig2_causal_chain.png)

**Figure 2.** Causal pathways from policy to well-being. The psychological pathway (Policy → Volatility → QoL) shows significant effects (β = 2.94, p < .001; β = −0.27, p = .012). The epidemiological pathway (via infection) is non-significant (β = −0.002, p = .891). Indirect effect: β = −0.81, 95% CI [−1.57, −0.15].

The psychological pathway was **145 times stronger** than the epidemiological pathway.

## Fear-Based Policies Are Pareto-Dominated

![Pareto Frontier](figures/fig3_pareto_frontier.png)

**Figure 3.** Pareto efficiency in Attack Rate × QoL space. Each point represents one simulation run. Fear-based policies (red triangles) cluster in the dominated region—achieving marginally lower attack rates at disproportionate QoL costs. Authoritative policies more frequently reach the Pareto frontier.

## Behavioral Volatility as Hidden Cost

![Hidden Cost](figures/fig4_volatility_hidden_cost.png)

**Figure 4.** (a) Attack rates are similar across policies (n.s.), but behavioral volatility differs significantly (p < .001). (b) QoL reduction decomposed by pathway shows 145:1 ratio of psychological to epidemiological contributions. Traditional epidemic metrics miss this "hidden cost."

## Robustness

All conclusions remained stable across sensitivity analyses:

![Robustness](figures/fig5_robustness_summary.png)

**Figure 5.** Stability scores across five robustness checks. All metrics exceed the 0.80 threshold: bootstrap resampling (n=10,000), leave-one-out validation, multilevel model specification, alternative QoL weights, and Pareto frontier stability.

## External Validation

Model predictions aligned with real-world COVID-19 data from Our World in Data (US, March 2020 – August 2021):

![Validation](figures/fig6_real_world_validation.png)

**Figure 6.** External validation against OWID data. (a) US stringency index and case rates over time. (b) Model predictions for policy-behavior relationship. (c) Stringency-cases correlation (r = 0.27, p < .001, 14-day lag). (d) Model-data alignment summary showing consistent direction and magnitude across validation criteria.

# Discussion

Fear-based epidemic policies are Pareto-dominated: they achieve marginal epidemiological benefits at disproportionate psychological costs. The psychological pathway (via behavioral volatility) was 145 times stronger than the epidemiological pathway, with 68.5% mediation.

These findings suggest that **communication tone is a modifiable lever** that independently shapes public health outcomes. Authoritative messaging—providing clear guidance with institutional backing—achieves comparable epidemic control while preserving population well-being.

## Limitations

Results derive from simulated agents; validation in real-world policy experiments is needed. The 30-day simulation window may not capture longer-term dynamics.

## Conclusion

Policy makers should consider communication tone as an independent determinant of public health outcomes, not merely a tool for behavior change. Fear-based messaging induces behavioral instability that harms well-being without proportionate epidemiological benefit.

---

**Technical Details**: 100 agents, 30 days, 10 runs per policy (N = 3,000 observations). LLM: Google Gemini Flash, temperature = 0.0. Code available upon request.
