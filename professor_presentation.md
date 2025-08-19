---
marp: true
theme: gaia
paginate: true
backgroundColor: #fff
---

<!-- _class: lead -->

# 語言驅動流行病模擬研究
## Language-Driven Epidemic Simulation

**ABM with LLM Integration**
30-Day Experiment Results

---

# 研究執行狀況
## Research Execution Status

| Policy Type | Runs | Data Status |
|------------|------|-------------|
| **權威型** Authoritative | 3 | ✅ Complete (30 days) |
| **建議型** Advisory | 3 | ✅ Complete (30 days) |
| **恐懼型** Fear-based | 3 | ⚠️ Day 0 only |
| **資訊型** Informational | 3 | ✅ Complete (30 days) |

**Generated:** 3 visualizations + 1 comprehensive report

---

# 關鍵發現 1：感染控制
## Key Finding 1: Infection Control

![bg right:50% fit](time_series_comparison.png)

**總感染人數**
- 資訊型: 56.3 ± 8.5
- 建議型: 45.3 ± 29.9
- 權威型: 44.7 ± 12.5
- 恐懼型: 3.0 ± 0.0*

*Data incomplete

---

# 關鍵發現 2：生活品質
## Key Finding 2: Quality of Life

**平均 QoL 分數**

```
權威型: -6.42 😔
建議型: -6.78 😟 (最低)
資訊型: -6.71 😔
恐懼型: +4.21 😊 (僅第0天)
```

**發現**: 嚴格控制導致生活品質下降

---

# 效益-風險權衡
## Benefit-Risk Trade-off

![bg right:55% fit](tradeoff_plot.png)

**理想區域**
低感染 + 高QoL

**現實困境**
- 沒有政策能同時優化
- 存在明顯張力

---

# 行為模式分析
## Behavioral Pattern Analysis

![bg right:50% fit](behavioral_changes.png)

**口罩佩戴率**
- 資訊型: 79%
- 權威型: 78%
- 建議型: 75%

**外出率**
- 建議型: 14%
- 資訊型: 12.7%
- 權威型: 12.2%

---

<!-- _class: lead -->

# ⚠️ 重要發現
## Critical Finding

## **高變異度問題**
## High Variance Issue

---

# 變異度分析
## Variance Analysis

**感染峰值變異度**

| Policy | Variance | Interpretation |
|--------|----------|----------------|
| 建議型 | 420.7 | 極高不確定性 |
| 權威型 | 106.9 | 中等變異 |
| 資訊型 | 88.2 | 相對穩定 |

> 同一政策的結果差異極大！

---

# 統計檢定結果
## Statistical Testing

**ANOVA Test (感染人數)**
- F-statistic: **3.930**
- p-value: **0.0540**
- 結論: p > 0.05

❌ **未達統計顯著**

💡 需要更多運行次數 (建議 10-20 次)

---

# 理論洞察 1
## Theoretical Insight 1

### **語言-行為關聯**
### Language-Behavior Nexus

- 🎯 權威型 → 一致但負面反應
- 🎲 建議型 → 高度個體化，不可預測
- 📊 資訊型 → 控制差但穩定

---

# 理論洞察 2
## Theoretical Insight 2

### **社會行為動態穩定性**
### Social Behavioral Stability

語言影響的不只是**均值**，更是**變異度**

- 高變異度 = 社會極化？
- 高變異度 = 信任危機？
- **穩定性本身是重要指標**

---

# 三層架構驗證
## Three-Layer Architecture

```mermaid
graph TD
    A[語言層 Language] --> B[行為層 Behavior]
    B --> C[傳播層 Transmission]
    C --> D[疫情結果 Outcomes]
```

✅ **概念驗證成功**
但需要更多數據支持統計推論

---

# 立即行動項目
## Immediate Actions

1. **修復恐懼型模擬** 🔧
   - 檢查為何Day 0終止
   
2. **增加運行次數** 📈
   - 每個政策至少10次
   
3. **提取語言樣本** 📝
   - 分析agent反思內容

---

# 中期發展方向
## Medium-term Development

**語義分析模組**
- Anxiety level quantification
- Trust metrics
- Compliance indicators

**時間動態分析**
- Policy effect decay curves
- Critical turning points

**參數敏感度**
- Network size variations
- Transmission rate tests

---

# 長期研究願景
## Long-term Vision

### **混合政策設計**
Dynamic strategy switching

### **個體異質性**
Age, occupation, risk preference

### **跨文化比較**
Cultural context effects

---

<!-- _class: lead -->

# 結論
## Conclusions

**成功驗證語言驅動ABM可行性** ✅

**揭示溝通風格的複雜影響** 🔍

**高變異度暗示系統不穩定性** ⚠️

---

# 技術附註
## Technical Notes

**分析工具**
`analyze_experiment_results.py`

**生成檔案**
- `time_series_comparison.png`
- `tradeoff_plot.png`
- `behavioral_changes.png`
- `research_report_for_professor.txt`

**數據位置**
`parallel_30day_experiment/`

---

<!-- _class: lead -->

# 謝謝！
## Thank You!

**Questions?**

葉又銘
ABM Language-Driven Simulation Project