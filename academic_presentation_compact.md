---
marp: true
theme: gaia
paginate: true
backgroundColor: #fff
style: |
  section {
    font-size: 28px;
  }
  h1 {
    font-size: 36px;
  }
  h2 {
    font-size: 32px;
  }
  table {
    font-size: 22px;
  }
  li {
    font-size: 24px;
  }
---

<!-- _class: lead -->

# Language-Driven ABM of Epidemic Dynamics

**Government Communication Impact on Disease Transmission**

Youming Ye | August 2024

---

# Research Question

**How do government communication styles affect epidemic outcomes through behavioral changes?**

- Language → Behavior → Transmission
- LLM integration with SEIRD models
- Three-layer data architecture

---

# Methods: Design

**4 Policy Styles** (3 runs each, 30 days)

| Style | Description |
|-------|-------------|
| Authoritative | Command-based |
| Advisory | Recommendations |
| Fear-based | Threat-oriented |
| Informational | Neutral facts |

**ABM**: 100 agents, 25×25 grid, SEIRD model

---

# Methods: LLM Integration

- **Model**: Gemini 2.0-flash
- **Sampling**: 10% agents/day
- **Decisions**: Go out, wear mask
- **Memory**: 20 items buffer

**SEIRD**: R₀=2.0-2.5, 5d incubation, 2% mortality

---

# Data Quality

| Policy | Run1 | Run2 | Run3 |
|--------|------|------|------|
| Authoritative | ✓ | ✓ | ✓ |
| Advisory | ✓ | ✓ | ✗ |
| Informational | ✓ | ✓ | ✓ |
| Fear-based | ✗ | ✗ | ✗ |

**Issue**: Fear-based terminated early (behavioral lockdown)

---

# Results: Infections

![bg right:50% fit](time_series_comparison.png)

| Policy | Total Infections |
|--------|-----------------|
| Advisory | 65.0 ± 1.4 |
| Informational | 54.3 ± 8.5 |
| Authoritative | 44.7 ± 12.5 |

**ANOVA**: F(2,5)=1.82, p=0.255 (NS)

---

# Results: Trade-offs

![bg right:50% fit](enhanced_tradeoff_plot.png)

**Finding**: Clear trade-off between infection control and QoL

All policies: QoL ≈ -6.5

---

# Behavioral Patterns

![bg right:45% fit](behavioral_changes.png)

**Mask rates**: 75-79%
**Variance**: Advisory highest
**Key**: Language affects consistency

---

# Limitations

1. **Sample size**: n=3 insufficient
2. **LLM sampling**: Only 10%
3. **Fear-based failure**: System paralysis
4. **Binary decisions**: Oversimplified

---

# Conclusions

✓ **LLM-ABM integration viable**
✓ **Differential policy effects observed**
✗ **No statistical significance** (p=0.255)
⚠️ **High variance unexplained**

**Need**: 10-20 runs for power

---

# Next Steps

**Immediate**
- Fix fear-based termination
- Increase sample size

**Future**
- Mixed strategies
- Network effects
- Cultural factors

---

<!-- _class: lead -->

# Thank You

**Questions?**

Data: `parallel_30day_experiment/`
Code: GitHub repository