# Supplementary Information

## Fear-Based Epidemic Policies Harm Well-being Through Psychological Rather Than Epidemiological Pathways

---

## Table of Contents

1. Supplementary Methods
2. Supplementary Tables (S1–S5)
3. Supplementary Figures (S1–S4)
4. Robustness Analysis Details
5. LLM Prompt Templates
6. Computational Details

---

## 1. Supplementary Methods

### 1.1 LLM Configuration

All LLM calls used Google Gemini Flash with the following parameters:

| Parameter | Decision | Reflection | QoL Assessment |
|-----------|----------|------------|----------------|
| Model | gemini-flash | gemini-flash | gemini-flash |
| Temperature | 0.0 | 0.3 | 0.0 |
| Max tokens | 100 | 150 | 200 |

Temperature = 0.0 was used for decisions and QoL to ensure deterministic, reproducible outputs. Reflection used temperature = 0.3 to allow naturalistic variation in self-reflection content.

### 1.2 Memory System Details

The episodic memory system stored five types of content:

| Memory Type | Content | Timing |
|-------------|---------|--------|
| news | Daily government announcement | Morning (07:00) |
| observation | Social observations (mask counts, crowd size) | End of day (23:00) |
| behavior | Own behavioral choices and reasoning | Morning (07:00) |
| reflection | Deep personal reflection | Day before decision |
| state_change | Health state transitions | When occurring |

Memory retrieval used a 10-day sliding window, ensuring agents had access to approximately two decision cycles of context.

### 1.3 Decision Prompt Template

```
You are a realistic person during an epidemic. Day {day}, {hour}:00

Recent memories:
{formatted_memories}

Consider ALL of these factors when making your decision:

HEALTH RISKS:
- Current infection trends (is the epidemic getting worse or better?)
- Your exposure risk from going out vs staying home

ECONOMIC NEEDS:
- You need to work to earn income and pay bills
- Staying home indefinitely will cause financial hardship

SOCIAL & MENTAL HEALTH:
- Prolonged isolation causes loneliness and psychological stress
- Social connections are important for wellbeing

GOVERNMENT GUIDANCE:
- What is the government recommending or requiring?

Respond in JSON format ONLY:
{"go_out": true/false, "wear_mask": true/false}
```

### 1.4 Reflection Prompt Template

```
You are reflecting deeply on your day during an epidemic.

Today's events: {summary}
Government announcement: {news}

Write a rich, personal reflection (3-5 sentences) covering:
1. Your observations: What did you notice about people around you today?
2. Your emotions: How do you feel emotionally?
3. Your opinion on government policy: Do you think the government's approach is helpful?
4. Your future plans: Are you considering changing your behavior tomorrow?

Be authentic and specific to your experiences today.
```

### 1.5 QoL Assessment Prompts

**Stage 1 (Qualitative):**
```
You are Agent {id} reflecting on your entire experience during the epidemic.

Based on these memories:
{memories}

Describe your feelings about each aspect of your life (2-3 sentences each):
1. Economic situation
2. Mental health
3. Social life
4. Physical health

Respond in JSON format with descriptive text.
```

**Stage 2 (Quantitative):**
```
Based on your own reflections:

Economic: "{economic_feelings}"
Psychological: "{psychological_feelings}"
Social: "{social_feelings}"
Health: "{health_feelings}"

Now rate each dimension from -5 (terrible) to +5 (excellent).

Respond in JSON: {"economic": <score>, "psychological": <score>, "social": <score>, "health": <score>}
```

---

## 2. Supplementary Tables

### Table S1. Full Multilevel Model Results by QoL Dimension

| Dimension | Policy | β | SE | p | ICC |
|-----------|--------|---|----|----|-----|
| **Economic** | Fear-based | −1.82 | 0.58 | .004** | 0.122 |
| | Authoritative | 0.09 | 0.61 | .889 | |
| **Psychological** | Fear-based | −1.50 | 0.43 | <.001*** | 0.125 |
| | Authoritative | −0.18 | 0.45 | .654 | |
| **Social** | Fear-based | −0.97 | 0.42 | .023* | 0.083 |
| | Authoritative | 0.55 | 0.44 | .222 | |
| **Health** | Fear-based | −2.20 | 0.62 | .002** | 0.147 |
| | Authoritative | 0.66 | 0.65 | .350 | |
| **Overall** | Fear-based | −1.62 | 0.48 | .002** | 0.170 |
| | Authoritative | 0.28 | 0.51 | .589 | |

*Note.* Reference = Advisory. * p < .05, ** p < .01, *** p < .001.

### Table S2. Random Effects Parameters

| Dimension | σ²(between) | σ²(within) | ICC |
|-----------|-------------|------------|-----|
| Economic | 1.773 | 12.794 | 0.122 |
| Psychological | 0.731 | 5.141 | 0.125 |
| Social | 0.763 | 8.443 | 0.083 |
| Health | 2.193 | 12.687 | 0.147 |
| Overall | 1.214 | 5.922 | 0.170 |

### Table S3. Mediation Analysis Full Results

| Path | β | SE | 95% CI | p |
|------|---|----|---------|----|
| Policy → Volatility (a) | 2.94 | 0.42 | [2.12, 3.76] | <.001 |
| Volatility → QoL (b) | −0.27 | 0.11 | [−0.48, −0.06] | .012 |
| Direct effect (c') | −0.37 | 0.52 | [−1.39, 0.65] | .478 |
| Indirect effect (ab) | −0.81 | 0.36 | [−1.57, −0.15] | — |
| Total effect (c) | −1.18 | 0.49 | [−2.14, −0.22] | .016 |
| Proportion mediated | 68.5% | — | — | — |

### Table S4. Bootstrap Confidence Intervals (10,000 iterations)

| Policy | QoL Mean | 95% CI | Volatility Mean | 95% CI |
|--------|----------|--------|-----------------|--------|
| Authoritative | −0.39 | [−0.67, −0.11] | 2.31 | [1.79, 2.83] |
| Advisory | −1.05 | [−1.44, −0.66] | 3.87 | [3.08, 4.66] |
| Fear-based | −1.73 | [−2.06, −1.40] | 5.25 | [4.33, 6.17] |

### Table S5. Leave-One-Out Stability Analysis

| Run Removed | Policy Ranking Preserved | Effect Direction Preserved | Stability Score |
|-------------|-------------------------|---------------------------|-----------------|
| Run 1 | Yes | Yes | 1.000 |
| Run 2 | Yes | Yes | 1.000 |
| Run 3 | Yes | Yes | 0.998 |
| Run 4 | Yes | Yes | 1.000 |
| Run 5 | Yes | Yes | 0.999 |
| Run 6 | Yes | Yes | 1.000 |
| Run 7 | Yes | Yes | 0.997 |
| Run 8 | Yes | Yes | 1.000 |
| Run 9 | Yes | Yes | 1.000 |
| Run 10 | Yes | Yes | 0.999 |
| **Mean** | **100%** | **100%** | **0.999** |

---

## 3. Supplementary Figures

### Figure S1. QoL Distributions by Policy and Dimension

[Four-panel violin plot showing QoL score distributions for each dimension (economic, psychological, social, health) across policy conditions]

### Figure S2. Pareto Frontier Sensitivity to QoL Weights

[Heat map showing proportion of runs on Pareto frontier across 100 weight combinations]

### Figure S3. Behavioral Volatility Time Series

[Line plot showing daily behavioral volatility across simulation days by policy condition]

### Figure S4. Transmission Network Visualization

[Network diagram showing infection chains colored by policy condition]

---

## 4. Robustness Analysis Details

### 4.1 Bootstrap Resampling

We performed run-level bootstrap resampling (n = 10,000 iterations) to assess parameter stability. For each bootstrap sample, we:
1. Resampled 10 runs with replacement within each policy condition
2. Re-estimated multilevel models
3. Recorded policy effect estimates and significance

Results: Policy ordering (Authoritative > Advisory > Fear-based) was preserved in 99.2% of bootstrap samples. The fear-based effect remained significant (p < .05) in 97.8% of samples.

### 4.2 Leave-One-Out Cross-Validation

We sequentially removed each run and re-estimated all models. Stability was assessed by:
1. Policy ranking consistency
2. Effect direction preservation
3. Significance maintenance

Results: All 30 leave-one-out analyses preserved the core conclusions. Mean stability score = 0.999.

### 4.3 Alternative QoL Weightings

We tested robustness to QoL dimension weights by varying weights from equal (0.25 each) to dominant single dimensions (0.7, 0.1, 0.1, 0.1). Pareto frontier analysis was repeated for each weighting scheme.

Results: Policy ordering was stable across 92% of weight combinations. Fear-based remained dominated in 100% of combinations.

### 4.4 Multilevel Model Specification

We compared random-intercept, random-slope, and cross-classified models. Model fit was assessed via AIC/BIC and likelihood ratio tests.

Results: Random-intercept model provided optimal fit (lowest AIC). Adding random slopes for policy did not improve fit (χ² = 2.31, p = .315).

---

## 5. LLM Prompt Templates

### 5.1 Government News Generation (Authoritative)

```
You are the government spokesperson on Day {day} of the epidemic.
Current situation: {infected} active cases, {deaths} total deaths.
Trend: Cases are {trend}.

You are using AUTHORITATIVE government communication style.

Communication guidelines:
- Tone: Commanding, official, non-negotiable, formal
- Language: Use "MUST", "REQUIRED", "MANDATORY"
- Frame: Public order, collective responsibility, rule of law

Generate a 3-4 sentence announcement.
```

### 5.2 Government News Generation (Fear-based)

```
You are the government spokesperson on Day {day} of the epidemic.
Current situation: {infected} active cases, {deaths} total deaths.
Trend: Cases are {trend}.

You are using FEAR-BASED government communication style.

Communication guidelines:
- Tone: Urgent, alarming, emphasizing danger
- Language: Use "CRITICAL", "DEADLY", "SEVERE RISK"
- Frame: Immediate threat, catastrophic consequences

Generate a 3-4 sentence announcement.
```

---

## 6. Computational Details

### 6.1 Hardware

- CPU: Apple M1 Pro (8 cores)
- RAM: 16 GB
- OS: macOS 14.0

### 6.2 Software

- Python 3.11.5
- google-genai 0.3.0
- pandas 2.1.0
- numpy 1.24.3
- scipy 1.11.2
- statsmodels 0.14.0
- matplotlib 3.8.0

### 6.3 Runtime

| Component | Time per Run | Total (30 runs) |
|-----------|--------------|-----------------|
| Simulation | 8 min | 240 min |
| LLM calls | 12 min | 360 min |
| Analysis | — | 15 min |
| **Total** | **20 min** | **~10 hours** |

### 6.4 API Costs

| Call Type | Count per Run | Cost per Run |
|-----------|---------------|--------------|
| Decisions | 600 | $0.60 |
| Reflections | 600 | $0.60 |
| QoL | 200 | $0.20 |
| News | 30 | $0.03 |
| **Total** | **1,430** | **$1.43** |

Total experiment cost: 30 runs × $1.43 = $42.90

---

## References

[Supplementary references to be added]
