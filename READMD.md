# 報告稿 — 以「語言驅動」多代理人架構觀察公共訊息對疫情與效益的影響

## 一、研究動機與問題意識

在真實世界中，政府公開的疫情訊息與其敘事語言，往往透過影響市民「說什麼、想什麼、做什麼」來改變接觸網路，進而影響整體健康與經濟效益。本計畫以此為出發點，欲**量化下列關係**，為政策執行者提供可行的溝通與介入建議：

> **政策語言 → 個體決策（外出／戴口罩／自我隔離） → 個體效益與群體感染曲線**

---

## 二、概念框架：語言層 ‑ 行為層 ‑ 傳染層

| 層級      | 內容                | 運作方式             | 可檢驗要素      |
| ------- | ----------------- | ---------------- | ---------- |
| **語言層** | 政策公告、市民對話、內在思考    | 大型語言模型（LLM）輸出文字  | 詞彙情緒、話題演化  |
| **行為層** | 外出 / 外出戴口罩 / 自我隔離 | 直接採用 LLM 給出的行為標籤 | 行為分佈、口罩覆蓋率 |
| **傳染層** | SEIRD 感染轉移        | 顯式公式；口罩降低傳染係數    | 感染曲線、死亡總數  |

**優勢**：語言層確保擬真互動；傳染層保留可驗證的流行病學結構。

---

## 三、代理人與記憶模型

### 1. 人口與空間

* 100 位市民，活動於 50×50 離散格；23 點前回家模擬日常節奏。

### 2. 語言事件六類（同時作為記憶類型）

| 類別        | 範例                        | 角色   |
| --------- | ------------------------- | ---- |
| Policy    | 「⚠️ 昨日新增 12 例…」           | 政府公告 |
| Dialogue  | 「我今天決定戴口罩。」               | 市民對話 |
| Thought   | 「病例增加，我有點擔心。」             | 個體私語 |
| Action    | `go_out_mask`、`stay_home` | 行為標籤 |
| State     | 「你目前健康＝S」                 | 系統回饋 |
| Infection | 「你被感染，從今日起隔離」             | 關鍵事件 |

### 3. 記憶機制

* **容量 50 條**，先進先出；溢出時 LLM 生成 1 句摘要替代舊內容。
* 決策前，系統擷取最近 12 小時高權重事件，生成「情境摘要」供 LLM 使用。

---

## 四、每日語言與行為流程

| 時段    | 語言活動                           | 上限句數 |
| ----- | ------------------------------ | ---- |
| 00:00 | 政府公告 (Policy)                  | 1    |
| 每小時   | 市民反思 (Thought) + 行為標籤 (Action) | 1+1  |
| 相遇時   | 同格分享 Thought → Dialogue 1 句    | 每人 1 |
| 健康變動  | Infection / State 1 句（如有）      | 0–1  |

> 單人單小時最多 3 句自然語言，既保語意豐富又控管成本。

---

## 五、行為—效益—風險結構

| 行為     | 個體效益 (分/時) | 傳染係數調整                     |
| ------ | ---------- | -------------------------- |
| 外出     | +5         | β (基準)                     |
| 外出且戴口罩 | +3         | β×0.5 (單人戴) / β×0.25 (雙人戴) |
| 自我隔離   | 0          | 0                          |
| 感染隔離   | −5         | 0                          |

> 口罩效應以係數方式嵌入傳染層；模型透明、可重複。

---

## 六、評估指標

1. **個體層**：得分分佈、口罩使用率、外出率。
2. **群體層**：感染曲線 I(t)、累積死亡 D、平均效益分。
3. **語言→行為鏈**：政策語言情緒 → 對話焦慮詞比重 → 行為轉換率。

---

## 七、預期貢獻

* **方法論**：提出「語言驅動行為 + 顯式傳染」的分層式框架，兼具擬真與可驗證性。
* **政策建議**：量化不同政策敘事（警告/建議/中性）對群體效益的邊際效果，供決策者優化溝通策略。

---

## 八、工作時程

| 里程碑           | 目標日期   |
| ------------- | ------ |
| 架構與 prompt 完成 | 6 / 30 |
| 30 次蒙地卡羅實驗    | 7 / 10 |
| 方法章 + 初步結果    | 7 / 15 |
| 擴充 LLM 行為細節   | 8 月初   |
| 完整論文撰寫        | 暑期結束   |

---

> 本文件聚焦**機制與概念**，易於學術審閱；如需技術細節與程式描述，可另行附錄。

---

## 九、技術實作步驟（Step‑by‑Step）

> 依照先建環境 → 實作模組 → 整合排程 → 實驗與分析 的順序展開。

### 1. 環境與專案初始化

1. **Python 版本**：3.11 以上。
2. 建立虛擬環境並安裝主要套件：

   ```bash
   python -m venv venv && source venv/bin/activate
   pip install mesa langchain openai tiktoken pydantic pandas matplotlib orjson
   ```
3. 建立 **.env** 存放金鑰：

   ```bash
   OPENAI_API_KEY=sk-...
   OPENAI_API_BASE=https://api.openai.com/v1
   ```
4. 建議的資料夾結構：

   ```text
   /src
     ├─ models/      # Agent, Governor, Memory dataclass
     ├─ prompts/     # .jinja2 或 .txt 模板
     ├─ engine/      # infection.py, scheduler.py
     ├─ experiments/ # 參數 YAML 與 Monte-Carlo 腳本
     └─ notebooks/   # 分析與視覺化
   ```

### 2. 定義資料模型

* 使用 **Pydantic** 確保 LLM JSON 格式正確。

  ```python
  class MemoryItem(BaseModel):
      type: Literal['Policy','Dialogue','Thought','Action','State','Infection']
      ts:  datetime
      content: str

  class Agent(BaseModel):
      id: int
      x: int; y: int
      home: tuple[int,int]
      risk_att: float
      health: Literal['S','E','I','R','D'] = 'S'
      score: int = 0
      mask: bool = False
      memory: deque[MemoryItem] = Field(default_factory=lambda: deque(maxlen=50))
  ```

### 3. Prompt 模板設計

| 模板                      | 作用                     | 主要欄位                            |
| ----------------------- | ---------------------- | ------------------------------- |
| `policy.jinja2`         | 生成政府公告                 | `new_cases`                     |
| `agent_decision.jinja2` | 生成行為、Thought、utterance | `health`, `risk_att`, `context` |
| `dialogue.jinja2`       | 生成互動摘要                 | 雙方 utterance                    |
| `summary.jinja2`        | 精簡溢出記憶                 | 舊條目                             |

> **格式驗證**：以 `guardrails` 或 `pydantic.parse_raw()` 驗證 JSON；失敗則自動重試一次。

### 4. 感染引擎 `infection.py`

```python
BETA = 0.20
MASK_FACTOR = {0: 1.0, 1: 0.5, 2: 0.25}

def transmit(a, b):
    if 'I' not in (a.health, b.health):
        return
    beta = BETA * MASK_FACTOR[a.mask + b.mask]
    if a.health == 'I' and b.health == 'S' and random() < beta:
        b.health, b.incubation = 'E', 48
    if b.health == 'I' and a.health == 'S' and random() < beta:
        a.health, a.incubation = 'E', 48
```

### 5. Scheduler 與空間

* 以 **Mesa** 建立 `MultiGrid(50, 50, torus=False)`；夜間利用 `toward_home()` 確保回家。
* `EpidemicModel.step()`：

  1. 00:00 廣播政策 (Gov LLM)
  2. 24 小時迴圈：

     * 代理決策 (Agent LLM)
     * 移動與得分
     * 對話生成 → 寫記憶
     * 感染計算
  3. 深夜處理 E/I→下階段
  4. DataCollector 收資料

### 6. LLM 呼叫最佳化

* **批次**：以 asyncio.gather() 併發 20\~40 請求/秒。
* **情境摘要** 限 300 token；對話摘要限 50 token。
* **快取**：對相同輸入雜湊值以 Redis 或檔案快取，減少重複費用。

### 7. 指標計算與視覺化

* `results.parquet` → pandas → matplotlib：
  `I(t)`, `R(t)`, `mask_rate(t)`, `avg_score(t)`。
* 進一步以 `textblob` 或 `LIWC` 分析 Dialogue 情緒。

### 8. Monte‑Carlo 實驗腳本

```bash
python -m src.experiments.run --runs 30 \
    --policy_tone warning neutral encouraging \
    --n_days 60 --seed 42
```

* 產生 `experiments/out/*.parquet`，再以 Jupyter 加總 95% CI。

### 9. 成本與資源估算

| 指標      | 粗估                                             |
| ------- | ---------------------------------------------- |
| LLM 呼叫數 | 100 agents × 24 h × 3 prompt × 50 天 = **360k** |
| Token 數 | \~400 token/req → 144M token                   |
| 花費      | OpenAI gpt-4o 約 \$144 (@\$1/M)                 |
| 最佳化     | 減少 Thought 長度、增加快取，可再降一半                       |

### 10. DevOps 與重現性

1. GitHub + pre‑commit：`black`, `ruff`, `mypy`。
2. GitHub Actions：pytest + 動態 Secrets；非正式環境用 `dummy_api_key`。
3. Hydra/OmegaConf 管理 YAML 參數；實驗結果自動標註 commit SHA。

---

完成以上 10 步，即可從零建置完整的 LLM‑ABM 疫情模擬平台，並對政策語言、個體決策與群體效益進行系統化量化分析。
