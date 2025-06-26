# 🔧 **ABM Parameter Adjustment Guide**

## 📊 **Key Epidemic Parameters**

| **Parameter** | **Default** | **Units** | **Description** |
|---------------|-------------|-----------|-----------------|
| `incubation_period` | 120 | hours | Time from exposure to infectious |
| `infectious_period` | 240 | hours | Duration of infectiousness |
| `immunity_duration` | 1440 | hours | How long immunity lasts |
| `base_transmission_rate` | 0.20 | probability | Base chance of transmission |
| `mortality_rate` | 0.02 | probability | Death rate for infected |

## ⏰ **Time Conversion Helper**

| **Days** | **Hours** | **Use Case** |
|----------|-----------|--------------|
| 1 day | 24 hours | Very short incubation |
| 2 days | 48 hours | Flu-like incubation |
| 3 days | 72 hours | Fast-spreading virus |
| 5 days | 120 hours | **COVID-19 typical** |
| 7 days | 168 hours | Longer incubation |
| 10 days | 240 hours | Extended infectious period |
| 30 days | 720 hours | Short immunity |
| 60 days | 1440 hours | **COVID-19 immunity** |
| 1 year | 8760 hours | Long-term immunity |

## 🦠 **Common Disease Profiles**

### **COVID-19 Realistic:**
```python
incubation_period = 120     # 5 days
infectious_period = 240     # 10 days
immunity_duration = 1440    # 60 days
transmission_rate = 0.15
mortality_rate = 0.02
```

### **Seasonal Flu:**
```python
incubation_period = 48      # 2 days
infectious_period = 120     # 5 days
immunity_duration = 8760    # 1 year
transmission_rate = 0.25
mortality_rate = 0.001
```

### **Severe Pandemic:**
```python
incubation_period = 72      # 3 days
infectious_period = 336     # 14 days
immunity_duration = 720     # 30 days
transmission_rate = 0.30
mortality_rate = 0.05
```

## 🎯 **How to Adjust Parameters**

### **Method 1: Edit settings.py directly**
1. Open `/config/settings.py`
2. Modify values in `EpidemicConfig` class
3. Save and restart simulation

### **Method 2: Use helper functions**
```python
from config.settings import create_custom_epidemic

config = create_custom_epidemic(
    incubation_days=3.0,
    infectious_days=7.0,
    immunity_days=45.0,
    transmission_rate=0.25
)
```

### **Method 3: Use presets**
```python
from config.settings import get_config_by_name

config = get_config_by_name('covid')  # or 'flu', 'severe'
```

## 🔬 **Research Tips**

- **Short incubation** (1-2 days): Fast, explosive outbreaks
- **Long incubation** (7+ days): Slower, sustained spread
- **High transmission** (>0.25): Hard to control epidemics
- **Short immunity** (<30 days): Frequent reinfection waves
- **High mortality** (>0.05): Severe population impact

## ⚡ **Quick Tests**

```bash
# Test different scenarios
python main.py --config covid     # COVID-like
python main.py --config flu       # Flu-like  
python main.py --config severe    # Severe pandemic
```
