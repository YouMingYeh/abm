# 語言驅動疫情模擬：綜合分析系統

根據宣緯教授的建議，本分析系統實現了以下研究方向：

## 🎯 核心功能

### 1. 語意線索提取系統
- **位置**: `analysis/semantic_analyzer.py`
- **功能**: 自動標記agent反思中的關鍵語意
- **語意類別**: 
  - 擔心情緒 (worry)
  - 風險評估 (risk_assessment)
  - 避免意圖 (avoidance_intention)
  - 社會壓力 (social_pressure)
  - 經濟考量 (economic_concern)

### 2. 批次實驗框架
- **位置**: `analysis/batch_experiment.py`
- **功能**: 每種政策語境執行多次模擬
- **預設**: 每種政策10次模擬
- **支援**: 並行處理，統計分析

### 3. 核心指標定義
- **位置**: `analysis/metrics_definitions.py`
- **關鍵指標**:
  - `go_out_rate`: 外出工作率
  - `infected_peak_day`: 感染高峰日
  - `total_cases`: 累積感染數
  - `mask_wearing_rate`: 戴口罩比例
  - `behavioral_change_rate`: 行為變化率
  - `semantic_anxiety_level`: 語言焦慮程度

### 4. 統計分析模組
- **位置**: `analysis/statistical_analyzer.py`
- **功能**: 
  - 描述性統計
  - ANOVA檢驗
  - 兩兩比較t檢驗
  - 效應量計算 (Cohen's d)
  - 統計顯著性檢驗

### 5. 視覺化系統
- **位置**: `analysis/visualization.py`
- **輸出**: 
  - 核心指標比較圖
  - 時間序列趨勢圖
  - 語言分析結果圖
  - 統計顯著性圖
  - 綜合儀表板

## 🚀 快速開始

### 1. 安裝依賴
```bash
pip install -r analysis_requirements.txt
```

### 2. 運行綜合分析
```bash
# 預設設置：每種政策10次模擬
python3 run_comprehensive_analysis.py

# 自定義設置：每種政策20次模擬，使用8個並行工作者
python3 run_comprehensive_analysis.py --runs 20 --workers 8

# 僅分析現有結果（跳過模擬）
python3 run_comprehensive_analysis.py --skip-simulation
```

### 3. 查看結果
```bash
# 結果目錄結構
comprehensive_analysis/
├── batch_experiment_20250117_140000/    # 批次實驗結果
├── visualizations/                      # 視覺化文件
├── final_comprehensive_report.md        # 最終報告
└── analysis.log                        # 分析日誌
```

## 📊 分析流程

```
1. 批次實驗執行
   ↓
2. 語意線索提取
   ↓
3. 核心指標計算
   ↓
4. 統計顯著性檢驗
   ↓
5. 視覺化生成
   ↓
6. 綜合報告產出
```

## 🔍 使用範例

### 單獨使用語意分析器
```python
from analysis.semantic_analyzer import SemanticAnalyzer

analyzer = SemanticAnalyzer()
indicators = analyzer.extract_semantic_indicators(agent_memories, agent_id)
```

### 單獨使用統計分析器
```python
from analysis.statistical_analyzer import StatisticalAnalyzer

stat_analyzer = StatisticalAnalyzer()
results = stat_analyzer.analyze_policy_comparison(policy_results)
```

### 單獨使用視覺化系統
```python
from analysis.visualization import VisualizationSystem

viz_system = VisualizationSystem()
viz_system.create_core_metrics_comparison(comparative_analysis)
```

## 📈 關鍵指標解釋

### 主要指標（教授建議的三個核心指標）
- **go_out_rate**: 反映經濟活動與健康風險的權衡
- **infected_peak_day**: 疫情傳播速度，影響醫療資源配置
- **total_cases**: 政策對疫情整體控制效果

### 輔助指標
- **mask_wearing_rate**: 個人防護行為採用程度
- **behavioral_change_rate**: 政策對行為影響的敏感度
- **semantic_anxiety_level**: 政策溝通對心理狀態的影響

## 🎨 視覺化輸出

系統會自動生成以下類型的圖表：

1. **核心指標比較圖**: 柱狀圖顯示不同政策的效果
2. **時間序列圖**: 顯示指標隨時間的變化趨勢
3. **語言分析圖**: 語意類別分佈和預測能力
4. **統計顯著性圖**: 顯示統計檢驗結果
5. **綜合儀表板**: 整合所有關鍵資訊

## 📝 報告格式

最終報告包含以下章節：

1. **執行摘要**: 研究目標和主要發現
2. **關鍵發現**: 統計顯著性結果和政策建議
3. **語言分析洞察**: 語意線索分析結果
4. **視覺化結果**: 所有生成的圖表清單
5. **研究方法**: 實驗設計和分析流程
6. **後續研究方向**: 未來可能的擴展

## 🔧 技術細節

### 語意分析
- 使用正則表達式匹配關鍵語意模式
- 支援中文和英文語意提取
- 計算信心指數來量化語意強度

### 統計分析
- 使用scipy進行統計檢驗
- 計算Cohen's d效應量
- 提供統計顯著性解釋

### 視覺化
- 使用matplotlib和seaborn生成圖表
- 支援中文字體顯示
- 提供多種圖表類型

## 💡 研究貢獻

1. **方法論貢獻**: 提出「語言驅動行為 + 顯式傳染」的分層式框架
2. **實證貢獻**: 量化不同政策語境對群體行為的影響
3. **技術貢獻**: 建立可重複的語言分析與行為預測系統
4. **政策貢獻**: 為政策制定者提供基於數據的溝通策略建議

## 🤝 使用建議

1. **初次使用**: 建議從小規模實驗開始（--runs 3）
2. **深入分析**: 使用預設設置（--runs 10）進行完整分析
3. **發表準備**: 使用更多重複（--runs 20-30）確保統計穩定性
4. **定期備份**: 實驗結果包含大量數據，建議及時備份

## 📞 支援

如有技術問題或建議，請參考：
- 主要代碼文件中的詳細文檔
- 生成的分析日誌文件
- 統計分析報告中的解釋說明