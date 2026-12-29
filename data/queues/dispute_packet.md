# nihongo-app 盲审分歧终审仲裁包（dispute_packet.md）

- **生成时间**: `2026-12-29T08:22:48.526877+00:00`
- **待仲裁条数**: `7`

## 仲裁规则
- 锁定字段（`headword` / `reading` / `pos` / `pitch_accent` / `pattern`）严禁修改。
- 输出保存为 `data/queues/arbitration_result.jsonl`，每行一个 JSON 对象：
  `{"id":"...","decision":"ACCEPT|REWRITE|DROP","revised_example_ja":"...","revised_example_zh":"...","revised_meaning_zh":"...","reason":"..."}`

### 1. `w_000001` (vocab / N5)
```json
{
  "id": "w_000001",
  "source_fact_id": "w_000001",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "会う",
  "reading": "あう",
  "pos": [
    "v5u",
    "vi"
  ],
  "pitch_accent": "1",
  "word_layer": "wago",
  "meaning_zh": "遇见；会面",
  "example_ja": "友達と会うために、公園で待ち合わせた。",
  "example_zh": "为了遇见朋友，我们在公园里碰面了。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "ollama:qwen2.5:7b",
  "retry_count": 0,
  "qa_status": "dispute",
  "generated_at": "2026-12-29T08:18:15.821104+00:00",
  "lint_errors": [],
  "review_a": {
    "id": "w_000001",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "为了和朋友见面，我们在公园里碰头了。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "antigravity-subagent:jp-proofreader",
    "pass": false,
    "reason": "「会うために…待ち合わせた」は意味が重複している（「待ち合わせる」に「会う」意味が含まれるため不自然）。「友達と話すために、公園で待ち合わせた」や「友達に会うために、公園へ行った」のようにするのが自然。"
  },
  "dispute_reasons": [
    "CHECK_B: 「会うために…待ち合わせた」は意味が重複している（「待ち合わせる」に「会う」意味が含まれるため不自然）。「友達と話すために、公園で待ち合わせた」や「友達に会うために、公園へ行った」のようにするのが自然。"
  ]
}
```

### 2. `w_000002` (vocab / N5)
```json
{
  "id": "w_000002",
  "source_fact_id": "w_000002",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "青",
  "reading": "あお",
  "pos": [
    "n",
    "adj-no",
    "pref"
  ],
  "pitch_accent": "1",
  "word_layer": "wago",
  "meaning_zh": "蓝色",
  "example_ja": "青い空が広がっている。",
  "example_zh": "蓝色的天空展现在眼前。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "ollama:qwen2.5:7b",
  "retry_count": 0,
  "qa_status": "dispute",
  "generated_at": "2026-12-29T08:18:15.821104+00:00",
  "lint_errors": [],
  "review_a": {
    "id": "w_000002",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "蔚蓝的天空延伸开来。",
    "pass": false,
    "reason": "关键名词错误。原文中的“蓝色的天空”在逆向回译中被翻译为“蔚蓝的天空”，虽然蔚蓝是蓝色的一种，但原文中并未强调蓝色的深浅，因此不完全等同。"
  },
  "review_b": {
    "reviewer": "antigravity-subagent:jp-proofreader",
    "pass": false,
    "reason": "見出し語が名詞「青」なのに、例文ではイ形容詞「青い」しか使われておらず、見出し語「青」の用法になっていない。"
  },
  "dispute_reasons": [
    "CHECK_A: 关键名词错误。原文中的“蓝色的天空”在逆向回译中被翻译为“蔚蓝的天空”，虽然蔚蓝是蓝色的一种，但原文中并未强调蓝色的深浅，因此不完全等同。 (back_zh=蔚蓝的天空延伸开来。)",
    "CHECK_B: 見出し語が名詞「青」なのに、例文ではイ形容詞「青い」しか使われておらず、見出し語「青」の用法になっていない。"
  ]
}
```

### 3. `w_000003` (vocab / N5)
```json
{
  "id": "w_000003",
  "source_fact_id": "w_000003",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "青い",
  "reading": "あおい",
  "pos": [
    "adj-i"
  ],
  "pitch_accent": "2",
  "word_layer": "wago",
  "meaning_zh": "蓝色的",
  "example_ja": "青い空は夏の印象を深める。",
  "example_zh": "蓝色的天空加深了夏天的印象。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "ollama:qwen2.5:7b",
  "retry_count": 0,
  "qa_status": "dispute",
  "generated_at": "2026-12-29T08:18:15.821104+00:00",
  "lint_errors": [],
  "review_a": {
    "id": "w_000003",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "蔚蓝的天空让夏天的印象更加深刻。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "antigravity-subagent:jp-proofreader",
    "pass": false,
    "reason": "「青い空は夏の印象を深める」は翻訳調・不自然なコロケーション。通常「印象を深める」は人や既知の対象への認識に使い、情景が季節感を与える場合は「夏らしさを感じさせる」「夏を印象づける」などが自然。"
  },
  "dispute_reasons": [
    "CHECK_B: 「青い空は夏の印象を深める」は翻訳調・不自然なコロケーション。通常「印象を深める」は人や既知の対象への認識に使い、情景が季節感を与える場合は「夏らしさを感じさせる」「夏を印象づける」などが自然。"
  ]
}
```

### 4. `w_000004` (vocab / N5)
```json
{
  "id": "w_000004",
  "source_fact_id": "w_000004",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "赤",
  "reading": "あか",
  "pos": [
    "n",
    "adj-no"
  ],
  "pitch_accent": "1",
  "word_layer": "wago",
  "meaning_zh": "红色",
  "example_ja": "赤い花が咲いています。",
  "example_zh": "红花正在绽放。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "ollama:qwen2.5:7b",
  "retry_count": 0,
  "qa_status": "dispute",
  "generated_at": "2026-12-29T08:18:15.821104+00:00",
  "lint_errors": [],
  "review_a": {
    "id": "w_000004",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "红花正在绽放。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "antigravity-subagent:jp-proofreader",
    "pass": false,
    "reason": "見出し語が名詞「赤」なのに、例文ではイ形容詞「赤い」しか使われておらず、見出し語「赤」の用法になっていない。"
  },
  "dispute_reasons": [
    "CHECK_B: 見出し語が名詞「赤」なのに、例文ではイ形容詞「赤い」しか使われておらず、見出し語「赤」の用法になっていない。"
  ]
}
```

### 5. `w_000008` (vocab / N5)
```json
{
  "id": "w_000008",
  "source_fact_id": "w_000008",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "開く",
  "reading": "あく",
  "pos": [
    "v5k",
    "vi",
    "vt"
  ],
  "pitch_accent": "0",
  "word_layer": "wago",
  "meaning_zh": "打开",
  "example_ja": "窓を開きます。",
  "example_zh": "我打开了窗户。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "ollama:qwen2.5:7b",
  "retry_count": 0,
  "qa_status": "dispute",
  "generated_at": "2026-12-29T08:18:15.821104+00:00",
  "lint_errors": [],
  "review_a": {
    "id": "w_000008",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "打开窗户。",
    "pass": false,
    "reason": "省略主语。原文中明确提到“我打开了窗户”，而逆向回译中省略了主语，导致意思不完全相同。"
  },
  "review_b": {
    "reviewer": "antigravity-subagent:jp-proofreader",
    "pass": false,
    "reason": "自動詞「開く（あく）」に目的格の助詞「を」を取っており誤用。自動詞として使うなら「窓が開きます」（他動詞なら「開ける」で「窓を開けます」）。"
  },
  "dispute_reasons": [
    "CHECK_A: 省略主语。原文中明确提到“我打开了窗户”，而逆向回译中省略了主语，导致意思不完全相同。 (back_zh=打开窗户。)",
    "CHECK_B: 自動詞「開く（あく）」に目的格の助詞「を」を取っており誤用。自動詞として使うなら「窓が開きます」（他動詞なら「開ける」で「窓を開けます」）。"
  ]
}
```

### 6. `w_004685` (vocab / N1)
```json
{
  "id": "w_004685",
  "source_fact_id": "w_004685",
  "item_type": "vocab",
  "jlpt_level": "N1",
  "headword": "嗚呼",
  "reading": "ああ",
  "pos": [
    "int"
  ],
  "pitch_accent": "1",
  "word_layer": "wago",
  "meaning_zh": "啊，哎呀，唉（书面色彩较重的感叹词，表示深切的感叹、懊悔、失望、赞叹或恍然大悟；现代日常口语多写作平假名「ああ」，汉字「嗚呼」多用于文学、歌词或庄重语境）。",
  "example_ja": "嗚呼、もう少し早く連絡していれば、こんな行き違いは防げたのに。",
  "example_zh": "唉，要是再早一点联系的话，本来就能避免这种误会了。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "antigravity-subagent:vocab-hq",
  "retry_count": 0,
  "qa_status": "dispute",
  "generated_at": "2026-12-29T08:20:52.247033+00:00",
  "lint_errors": [],
  "review_a": {
    "id": "w_004685",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "唉，如果早点联系的话，就不会出现这样的误会了。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "antigravity-subagent:jp-proofreader",
    "pass": false,
    "reason": "漢字表記「嗚呼」は極めて文語的・大げさな詠嘆表現であり、日常口語的な後続文「もう少し早く連絡していれば、こんな行き違いは防げたのに」と文体・語感がちぐはぐで不自然。現代の日常文なら仮名書き「ああ」とし、「嗚呼」を示すなら文学的・詠嘆的な文脈に合わせるべき。"
  },
  "dispute_reasons": [
    "CHECK_B: 漢字表記「嗚呼」は極めて文語的・大げさな詠嘆表現であり、日常口語的な後続文「もう少し早く連絡していれば、こんな行き違いは防げたのに」と文体・語感がちぐはぐで不自然。現代の日常文なら仮名書き「ああ」とし、「嗚呼」を示すなら文学的・詠嘆的な文脈に合わせるべき。"
  ]
}
```

### 7. `w_004689` (vocab / N1)
```json
{
  "id": "w_004689",
  "source_fact_id": "w_004689",
  "item_type": "vocab",
  "jlpt_level": "N1",
  "headword": "間柄",
  "reading": "あいだがら",
  "pos": [
    "n"
  ],
  "pitch_accent": "0",
  "word_layer": "wago",
  "meaning_zh": "（人与人之间的）关系，交情，来往。（多用于形容熟人、朋友、亲属或同事间的亲疏关系，语感较庄重或客气；常见搭配：親しい間柄／信頼できる間柄／相談する間柄。）",
  "example_ja": "彼とは学生時代からの長い間柄なので、困ったときはすぐ相談できる。",
  "example_zh": "我和他是从学生时代起就认识的老交情，遇到困难时马上就能商量。",
  "etymology_tier": "compound_analysis",
  "etymology_note": "复合词：由「間（あいだ，之间／关系）」与「柄（がら，性质／特征）」组合而成，指人与人之间的关系。",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "antigravity-subagent:vocab-hq",
  "retry_count": 0,
  "qa_status": "dispute",
  "generated_at": "2026-12-29T08:20:52.247033+00:00",
  "lint_errors": [],
  "review_a": {
    "id": "w_004689",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "我们是从小学就认识的朋友，所以遇到困难可以直接找他商量。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "antigravity-subagent:jp-proofreader",
    "pass": false,
    "reason": "「長い間柄」は不自然なコロケーション。「間柄」は関係の性質や親しさ（「親しい間柄」「気心の知れた間柄」等）を表す語であり、期間の長さを示す「長い」とは結びつきにくい（「長い付き合い」との混交と思われる）。"
  },
  "dispute_reasons": [
    "CHECK_B: 「長い間柄」は不自然なコロケーション。「間柄」は関係の性質や親しさ（「親しい間柄」「気心の知れた間柄」等）を表す語であり、期間の長さを示す「長い」とは結びつきにくい（「長い付き合い」との混交と思われる）。"
  ]
}
```
