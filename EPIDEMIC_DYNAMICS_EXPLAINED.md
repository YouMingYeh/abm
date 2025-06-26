# 🦠 **Current Epidemic Dynamics Explained**

## 📋 **SEIR Model Implementation**

Our ABM uses a **Susceptible-Exposed-Infected-Recovered (SEIR)** model with the following disease progression:

### **Health States & Transitions:**

```
S (Susceptible) → E (Exposed) → I (Infected) → R (Recovered)
                                     ↓
                                 ✗ (Dead)
```

### **1. Key Parameters:**

```python
# From TransmissionEngine.__init__():
base_transmission_rate = 0.20    # 20% chance per contact
incubation_period = 48           # 48 hours (2 days) to become infectious
infectious_period = 168          # 168 hours (7 days) to recover
mortality_rate = 0.02            # 2% chance of death
```

### **2. Disease Progression Timeline:**

| **Stage** | **Duration** | **Description** | **Visual** |
|-----------|--------------|-----------------|------------|
| **Susceptible** | Indefinite | Healthy, can be infected | `S` (Green) |
| **Exposed** | 48 hours | Infected but not yet contagious | `E` (Yellow) |
| **Infectious** | 168 hours | Actively spreading disease | `I` (Red) |
| **Recovered** | Permanent | Immune to reinfection | `R` (Magenta) |
| **Dead** | Permanent | 2% mortality rate | `✗` (White) |

### **3. Transmission Mechanics:**

#### **Contact-Based Transmission:**
- **Agents must be in the same grid cell** to interact
- **Base transmission rate**: 20% per contact
- **Modified by factors**: masks, personality, health state

#### **Transmission Probability Calculation:**
```python
def calculate_transmission_probability(source_agent, target_agent):
    # Base rate
    prob = base_transmission_rate  # 0.20
    
    # Mask effectiveness reduces transmission
    if source_agent.mask_behavior == WEARING_MASK:
        prob *= (1 - mask_effectiveness)  # ~50% reduction
    
    if target_agent.mask_behavior == WEARING_MASK:
        prob *= (1 - mask_effectiveness)  # ~50% reduction
    
    # Personality factors (risk aversion, health consciousness)
    prob *= personality_modifiers
    
    return prob
```

### **4. Mask Behavior:**

#### **Mask Decision Factors:**
- **Infection Rate**: Higher community infection → more mask wearing
- **Personality**: 
  - `risk_aversion` (40% weight)
  - `health_consciousness` (40% weight) 
  - `sociability` (20% weight, inverse)
- **Health State**: Infected agents more likely to mask up

#### **Mask Effectiveness:**
- **~50% reduction** in transmission probability
- **Applied to both** source and target if wearing masks

### **5. Agent Behavior & Disease Spread:**

#### **Movement Patterns:**
- **Night (🌌)**: Most agents at home, limited contact
- **Dawn (🌅)**: Agents start leaving home
- **Day (☀️)**: Peak activity, maximum mixing
- **Evening (🌆)**: Agents returning home

#### **Isolation Behavior:**
- **Infected agents** have a chance to self-isolate
- **Compliance varies** by personality (health consciousness)
- **Dead agents** cannot move

### **6. Current Display System:**

#### **Individual Agents:**
- `S` = Susceptible (Green)
- `E` = Exposed (Yellow) 
- `I` = Infected (Red)
- `R` = Recovered (Magenta)
- `✗` = Dead (White)

#### **Groups (Multiple Agents in Same Cell):**
- `2S` = 2 susceptible agents (Green)
- `3I` = 3 agents with at least 1 infected (Red)
- `4E` = 4 agents with at least 1 exposed (Yellow)

**Color Priority**: Dead > Infected > Exposed > Recovered > Susceptible

## 🔬 **Realistic Epidemic Features:**

### **✅ What We Have:**
- **SEIR disease progression** with realistic timelines
- **Contact-based transmission** (spatial proximity required)
- **Mask behavior** based on risk perception
- **Self-isolation** for infected individuals
- **Personality-driven behavior** (risk aversion, health consciousness)
- **Time-of-day activity patterns** affecting contact rates

### **📊 Key Metrics Tracked:**
- **S-E-I-R-D counts** over time
- **Mask wearing rates** by infection level
- **Transmission events** and success rates
- **Contact patterns** by location and time
- **Agent mobility** and gathering sizes

## 🎯 **Research Applications:**

This setup allows studying:
- **Disease spread patterns** in different population densities
- **Effectiveness of mask mandates** and voluntary compliance
- **Impact of personality differences** on epidemic outcomes
- **Spatial clustering** of infections
- **Timing of interventions** (masks, isolation, etc.)

The model provides a **realistic, agent-based simulation** of epidemic dynamics with individual behavioral variation and spatial contact patterns! 🦠📊
