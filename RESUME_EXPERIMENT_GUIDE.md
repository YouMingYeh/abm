# 斷點續跑功能使用指南

## 功能說明

斷點續跑功能讓你可以：
- ✅ 隨時 Ctrl+C 中斷實驗
- ✅ 自動跳過已完成的 runs
- ✅ 從中斷處繼續執行
- ✅ 支援增量實驗（例如：先跑 5 runs，後續加到 10 runs）

## 使用方法

### 1. 開始新實驗（正常執行）

```bash
python3 run_experiment.py compare_models \
  --models llm --policy all \
  --days 14 --runs 10 --workers 1
```

**輸出範例**：
```
============================================================
🔬 MODEL COMPARISON EXPERIMENT
============================================================
Output: results/model_comparison_20251106_153705
...
```

**記住這個目錄名稱**：`results/model_comparison_20251106_153705`

---

### 2. 中斷實驗（按 Ctrl+C）

實驗會立即停止。已完成的 runs 會保存在各自的子目錄中：
```
results/model_comparison_20251106_153705/
├── llm_authoritative_run0/  ✅ 完成
├── llm_authoritative_run1/  ✅ 完成
├── llm_authoritative_run2/  ⏸️ 中斷（未完成）
└── experiment_config.json
```

---

### 3. 繼續執行（使用 --resume）

```bash
python3 run_experiment.py compare_models \
  --resume results/model_comparison_20251106_153705 \
  --workers 1
```

**注意**：
- `--resume` 參數指向之前的實驗目錄
- 其他參數（days, runs, models, policy）會從 `experiment_config.json` 自動讀取
- 但你仍可以手動指定 `--workers` 來調整並行數

**輸出範例**：
```
🔄 RESUMING EXPERIMENT from: results/model_comparison_20251106_153705
   Using saved policies: ['authoritative', 'advisory', 'fear_based']
   Saved models: ['llm']

🔍 Checking for completed runs...
✅ Found 2 completed runs
📊 Remaining: 28 runs to complete

✅ [3/30] llm authoritative (run2) → Attack: 54.0% | Peak: 29.0% (d6) | Vol:3.26 | QoL: -0.4
...
```

---

### 4. 增量實驗（擴展 runs 數量）

**情境**：你先跑了 5 runs，後來想增加到 10 runs

**第一次執行**：
```bash
python3 run_experiment.py compare_models \
  --models llm --policy all \
  --days 14 --runs 5 --workers 1
```

**擴展到 10 runs**：
```bash
# 修改 experiment_config.json 中的 runs_per_condition: 5 → 10
# 或者直接指定 --runs 10 並使用 --resume

python3 run_experiment.py compare_models \
  --resume results/model_comparison_20251106_153705 \
  --runs 10 --workers 1
```

系統會自動跑 run5-run9（跳過已完成的 run0-run4）

---

## 完成條件檢查

系統通過以下條件判斷 run 是否完成：

1. **輸出目錄存在**：`llm_authoritative_run0/`
2. **必需文件存在**：
   - `epidemic_summary.csv`（疫情總結）
3. **LLM 模型額外要求**：
   - `qol/` 目錄下至少有 1 個 QoL 文件

如果以上任一條件不滿足，該 run 會被重新執行。

---

## 常見使用場景

### 場景 1: Rate Limit 分段執行

**問題**：30 runs 需要 48 小時，但我只能跑 8 小時

**解決方案**：
```bash
# Day 1: 跑 8 小時（~10 runs）
python3 run_experiment.py compare_models \
  --models llm --policy all \
  --days 14 --runs 10 --workers 1

# 8 小時後按 Ctrl+C 中斷

# Day 2: 繼續跑
python3 run_experiment.py compare_models \
  --resume results/model_comparison_20251106_153705 \
  --workers 1

# Day 3: 再繼續跑
python3 run_experiment.py compare_models \
  --resume results/model_comparison_20251106_153705 \
  --workers 1
```

---

### 場景 2: 實驗失敗重跑

**問題**：某個 run 因為網路問題失敗了

**解決方案**：
```bash
# 刪除失敗的 run 目錄
rm -rf results/model_comparison_20251106_153705/llm_authoritative_run5

# 重新執行（只會跑被刪除的 run5）
python3 run_experiment.py compare_models \
  --resume results/model_comparison_20251106_153705 \
  --workers 1
```

---

### 場景 3: 快速驗證

**問題**：我想先跑 2 runs 確認設定沒問題，再跑完整實驗

**解決方案**：
```bash
# 先跑 2 runs 測試
python3 run_experiment.py compare_models \
  --models llm --policy advisory \
  --days 14 --runs 2 --workers 1

# 確認沒問題後，擴展到 10 runs + 3 policies
# 需要手動編輯 experiment_config.json:
# - runs_per_condition: 2 → 10
# - policies: ["advisory"] → ["authoritative", "advisory", "fear_based"]

# 然後繼續執行
python3 run_experiment.py compare_models \
  --resume results/model_comparison_20251106_153705 \
  --workers 1
```

---

## 時間估算

根據你的實驗設定：
- **單個 14 天 run**：~54 分鐘（受 15 RPM rate limit 限制）
- **30 runs 總時間**：~27 小時

**建議分段執行**：
- Day 1：跑 8 小時 → 完成 ~9 runs
- Day 2：跑 8 小時 → 完成 ~9 runs
- Day 3：跑 11 小時 → 完成剩餘 ~12 runs

每次用 Ctrl+C 中斷，下次用 `--resume` 繼續。

---

## 注意事項

⚠️ **不要刪除或移動實驗目錄**
- 系統依賴目錄結構來判斷進度
- 如果目錄被移動，需要更新 `--resume` 參數

⚠️ **不要修改已完成的 run 目錄**
- 系統會跳過已完成的 runs
- 如果想重跑某個 run，刪除整個 run 目錄

⚠️ **Workers 設定**
- LLM 實驗建議 `--workers 1`（避免超過 rate limit）
- Rule-based 可以用 `--workers 4`（無 rate limit）

✅ **安全實踐**
- 定期備份 results 目錄
- 使用版本控制追蹤 experiment_config.json
- 記錄實驗目錄名稱以便後續恢復

---

## 疑難排解

### Q: 為什麼 resume 後顯示 "0 completed runs"？

**可能原因**：
1. 之前的 runs 沒有完成（缺少必需文件）
2. 目錄結構不正確

**檢查方法**：
```bash
# 查看實驗目錄內容
ls -la results/model_comparison_20251106_153705/

# 檢查某個 run 是否完成
ls -la results/model_comparison_20251106_153705/llm_authoritative_run0/
# 應該看到 epidemic_summary.csv 和 qol/ 目錄
```

---

### Q: 可以改變實驗參數嗎（例如改天數）？

**回答**：不建議。系統設計為保持實驗一致性。

**如果一定要改**：
1. 手動編輯 `experiment_config.json`
2. 刪除所有已完成的 run 目錄（重新開始）
3. 或者直接開始新實驗（不使用 --resume）

---

### Q: 如何查看當前進度？

```bash
# 查看已完成的 runs 數量
ls results/model_comparison_20251106_153705/ | grep -c "run"

# 查看 comparison_results.csv（如果存在）
cat results/model_comparison_20251106_153705/comparison_results.csv
```

---

## 示範：完整工作流程

```bash
# ===== Day 1 =====
# 開始新實驗
python3 run_experiment.py compare_models \
  --models llm --policy all \
  --days 14 --runs 10 --workers 1

# Output: results/model_comparison_20251106_153705
# 跑了 8 小時，完成 9 runs
# 按 Ctrl+C 中斷

# ===== Day 2 =====
# 繼續執行
python3 run_experiment.py compare_models \
  --resume results/model_comparison_20251106_153705 \
  --workers 1

# 又跑了 8 小時，完成 9 runs（共 18/30）
# 按 Ctrl+C 中斷

# ===== Day 3 =====
# 最後衝刺
python3 run_experiment.py compare_models \
  --resume results/model_comparison_20251106_153705 \
  --workers 1

# 跑了 11 小時，完成剩餘 12 runs
# 實驗完成！

# ===== 分析結果 =====
python3 analysis/analyze_experiment_results.py \
  --input-dir results/model_comparison_20251106_153705

python3 analysis/create_professor_plots.py \
  --data-dir results/model_comparison_20251106_153705
```

祝實驗順利！🚀
