# 🧮 **Current Transmission Probability Setup - Detailed Analysis**

## 🦠 **Base Transmission Parameters**

### **Core Settings:**
- **Base transmission rate**: 20% per contact
- **Mask effectiveness**:
  - No masks: 100% transmission rate (1.0x)
  - One mask: 50% transmission rate (0.5x) 
  - Both masked: 25% transmission rate (0.25x)

---

## 📊 **Transmission Probability Calculation Matrix**

### **1. Agent Health State Multipliers:**

| **Source Agent State** | **Transmission Rate** | **Notes** |
|------------------------|----------------------|-----------|
| **Susceptible** | 0% | Cannot transmit |
| **Exposed** | 6% (0.20 × 0.3) | Pre-symptomatic transmission |
| **Infected** | 20% (base rate) | Full transmission capability |
| **Recovered** | 0% | Immune, cannot transmit |
| **Dead** | 0% | Cannot transmit |

### **2. Location-Based Modifiers:**

| **Interaction Location** | **Rate Modifier** | **Final Rate** |
|--------------------------|-------------------|----------------|
| **Both outside** | 1.0x | Full rate |
| **Mixed (home/outside)** | 1.0x | Full rate |
| **Both at home** | 0.5x | **50% reduction for isolation** |

### **3. Mask Combinations:**

| **Mask Status** | **Multiplier** | **Example: Infected→Susceptible** |
|-----------------|----------------|-----------------------------------|
| **No masks** | 1.0x | 20% |
| **Source masked** | 0.5x | 10% |
| **Target masked** | 0.5x | 10% |
| **Both masked** | 0.25x | **5%** |

---

## 🎯 **Complete Probability Examples**

### **Scenario 1: Infected Agent Outside, No Masks**
```
Base rate: 20%
Health modifier: 1.0x (infected)
Location modifier: 1.0x (outside)
Mask modifier: 1.0x (no masks)
Final rate: 20% × 1.0 × 1.0 × 1.0 = 20%
```

### **Scenario 2: Exposed Agent Outside, Both Masked**
```
Base rate: 20%
Health modifier: 0.3x (exposed)
Location modifier: 1.0x (outside)
Mask modifier: 0.25x (both masked)
Final rate: 20% × 0.3 × 1.0 × 0.25 = 1.5%
```

### **Scenario 3: Infected Agent at Home (Isolated)**
```
Base rate: 20%
Health modifier: 1.0x (infected)
Location modifier: 0.5x (both at home)
Mask modifier: 1.0x (no masks)
Final rate: 20% × 1.0 × 0.5 × 1.0 = 10%
```

### **Scenario 4: Infected Agent at Home + Both Masked**
```
Base rate: 20%
Health modifier: 1.0x (infected)
Location modifier: 0.5x (both at home)
Mask modifier: 0.25x (both masked)
Final rate: 20% × 1.0 × 0.5 × 0.25 = 2.5%
```

---

## 🔬 **COVID-19 Realism Features**

### **✅ Pre-symptomatic Transmission (NEW!)**
- **Exposed agents can spread disease** at 30% rate
- Models real-world asymptomatic transmission
- Allows silent spread during incubation period

### **✅ Mandatory Isolation (ENHANCED!)**
- **Infected agents must stay home** (100% compliance)
- Realistic assumption: symptomatic people isolate
- No more random non-compliance

### **✅ Reduced Home Transmission**
- **50% reduction** when both agents at home
- Models better ventilation, distancing at home
- Isolation effectiveness reward

### **✅ Mask Effectiveness Hierarchy**
```
No protection:     20% → 10% → 5% → 2.5%
                   ↓      ↓     ↓     ↓
              No masks → 1 mask → Both → Home+Both
```

---

## 📈 **Expected Epidemic Dynamics**

### **Wave Patterns:**
1. **Exposed agents** create initial silent spread
2. **Infected agents** isolated but can still transmit at home
3. **Home transmission** reduced but not eliminated
4. **Mask adoption** provides significant protection
5. **Multiple contact chances** per hour increase cumulative risk

### **Risk Hierarchy (Highest to Lowest):**
1. 🔴 **Exposed unmasked outside** (6% per contact)
2. 🟠 **Infected unmasked at home** (10% per contact)  
3. 🟡 **Exposed masked outside** (3% per contact)
4. 🟢 **Infected both masked at home** (2.5% per contact)

## 🎯 **Research Applications**

This setup enables studying:
- **Silent transmission** during incubation
- **Isolation effectiveness** vs. complete lockdown
- **Mask mandate impact** on epidemic curves
- **Home vs. community** transmission patterns
- **Pre-symptomatic detection** strategies

**The model now provides realistic, nuanced transmission dynamics that capture COVID-19's complex spread patterns!** 🦠📊
