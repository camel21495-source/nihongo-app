# nihongo-app 盲审分歧终审仲裁包（dispute_packet.md）

- **生成时间**: `2026-12-29T12:14:26.541914+00:00`
- **待仲裁条数**: `21`

## 仲裁规则
- 锁定字段（`headword` / `reading` / `pos` / `pitch_accent` / `pattern`）严禁修改。
- 输出保存为 `data/queues/arbitration_result.jsonl`，每行一个 JSON 对象：
  `{"id":"...","decision":"ACCEPT|REWRITE|DROP","revised_example_ja":"...","revised_example_zh":"...","revised_meaning_zh":"...","reason":"..."}`

### 1. `w_000109` (vocab / N5)
```json
{
  "id": "w_000109",
  "source_fact_id": "w_000109",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "一昨日",
  "reading": "おととい",
  "pos": [
    "n",
    "adv"
  ],
  "pitch_accent": "3",
  "word_layer": "wago",
  "meaning_zh": "前天",
  "example_ja": "一昨日買ったばかりの傘をバスに忘れてしまった。",
  "example_zh": "我把前天刚买的伞忘在公交车上了。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:04:14.044164+00:00",
  "senses": [
    {
      "gloss_zh": "前天",
      "register": "日常口语",
      "occasion_zh": "指今天往前推两天的那一天。写作「一昨日」读作「おととい」（熟字训），正式书面语中可读作「いっさくじつ」。",
      "example": {
        "ja": "一昨日買ったばかりの傘をバスに忘れてしまった。",
        "zh": "我把前天刚买的伞忘在公交车上了。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000109",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "我昨天刚买的伞忘在了公交车上。",
    "pass": false,
    "reason": "原文提到的是前天买的伞，而回译中说成是昨天买的伞，时间点不一致。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 原文提到的是前天买的伞，而回译中说成是昨天买的伞，时间点不一致。 (back_zh=我昨天刚买的伞忘在了公交车上。)"
  ]
}
```

### 2. `w_000110` (vocab / N5)
```json
{
  "id": "w_000110",
  "source_fact_id": "w_000110",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "一昨年",
  "reading": "おととし",
  "pos": [
    "n",
    "adv"
  ],
  "pitch_accent": "2",
  "word_layer": "wago",
  "meaning_zh": "前年",
  "example_ja": "一昨年の夏、家族みんなで北海道を旅行しました。",
  "example_zh": "前年夏天，我们全家一起去北海道旅行了。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:04:14.044164+00:00",
  "senses": [
    {
      "gloss_zh": "前年",
      "register": "日常口语",
      "occasion_zh": "指今年往前推两年的那一年。写作「一昨年」读作「おととし」（熟字训），正式书面语中常读作「いっさくねん」。",
      "example": {
        "ja": "一昨年の夏、家族みんなで北海道を旅行しました。",
        "zh": "前年夏天，我们全家一起去北海道旅行了。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000110",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "去年夏天，全家一起去北海道旅行了。",
    "pass": false,
    "reason": "原文提到的是前年夏天，而回译中说成是去年夏天，时间点不一致。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 原文提到的是前年夏天，而回译中说成是去年夏天，时间点不一致。 (back_zh=去年夏天，全家一起去北海道旅行了。)"
  ]
}
```

### 3. `w_000124` (vocab / N5)
```json
{
  "id": "w_000124",
  "source_fact_id": "w_000124",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "降りる",
  "reading": "おりる",
  "pos": [
    "v1",
    "vi"
  ],
  "pitch_accent": "2",
  "word_layer": "wago",
  "meaning_zh": "（从车、船等）下来、下车；（从高处）往下走、下降",
  "example_ja": "次の駅で電車を降りて、地下鉄に乗り換えます。",
  "example_zh": "我在下一站下电车，然后换乘地铁。",
  "etymology_tier": "consensus",
  "etymology_note": "由古典日语上二段动词「降る（おる）」演变而来的现代一段动词。",
  "anchor_ref": "kaikki:ja:降りる|https://en.wiktionary.org/wiki/%E9%99%8D%E3%82%8A%E3%82%8B#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:04:14.044164+00:00",
  "senses": [
    {
      "gloss_zh": "（从车、船等）下来、下车",
      "register": "通用",
      "occasion_zh": "与「乗る（乘坐）」相对，表示离开交通工具时用助词「を」（如「バスを降りる」）。",
      "example": {
        "ja": "次の駅で電車を降りて、地下鉄に乗り換えます。",
        "zh": "我在下一站下电车，然后换乘地铁。"
      }
    },
    {
      "gloss_zh": "（从高处）往下走、下降",
      "register": "通用",
      "occasion_zh": "指走下楼梯、山坡或从屋顶等高处下来，多写作「下りる」，与「上る・登る」相对。",
      "kanji_note": "下りる",
      "example": {
        "ja": "エレベーターが混んでいたので、階段で下りました。",
        "zh": "因为电梯很挤，所以我走楼梯下来了。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000124",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "在下一站下车，然后换乘地铁。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": false,
    "reason": "例句2（index 1）「エレベーターが混んでいたので、階段で下りました。」使用了汉字「下りました（下りる）」，与目标词条「降りる（おりる）」用字不一致（易与下りる混淆，且现代日语下楼梯虽可写作下りる，但作为「降りる」词条例句建议核对用字或改为更典型的「降りる」用法）。"
  },
  "dispute_reasons": [
    "CHECK_B: 例句2（index 1）「エレベーターが混んでいたので、階段で下りました。」使用了汉字「下りました（下りる）」，与目标词条「降りる（おりる）」用字不一致（易与下りる混淆，且现代日语下楼梯虽可写作下りる，但作为「降りる」词条例句建议核对用字或改为更典型的「降りる」用法）。"
  ]
}
```

### 4. `w_000125` (vocab / N5)
```json
{
  "id": "w_000125",
  "source_fact_id": "w_000125",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "終わる",
  "reading": "おわる",
  "pos": [
    "v5r",
    "vi",
    "vt",
    "suf"
  ],
  "pitch_accent": "0",
  "word_layer": "wago",
  "meaning_zh": "结束、完毕；做完、完成（某事）",
  "example_ja": "午後の授業は四時半に終わります。",
  "example_zh": "下午的课四点半结束。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:04:14.044164+00:00",
  "senses": [
    {
      "gloss_zh": "结束、完毕",
      "register": "通用",
      "occasion_zh": "表示会议、课程、季节等自然地告一段落（自动词，如「授業が終わる」），也可接在动词连用形后构成复合动词（如「読み終わる」）。",
      "example": {
        "ja": "午後の授業は四時半に終わります。",
        "zh": "下午的课四点半结束。"
      }
    },
    {
      "gloss_zh": "做完、完成（某事）",
      "register": "日常口语",
      "occasion_zh": "口语中也可用「仕事を終わる」带宾语表示把某件事做完，但更规范的说法常使用他动词「終える（おえる）」。",
      "example": {
        "ja": "宿題を終わってから、友達とゲームをします。",
        "zh": "做完作业后，我和朋友一起玩游戏。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000125",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "下午的课在四点半结束。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": false,
    "reason": "例句2（index 1）「宿題を終わってから、友達とゲームをします。」自他动词/助词搭配不自然。「終わる」通常作自动词，现代日语中「宿題を終わる」带有明显不自然感，应改为「宿題が終わってから」或使用他动词「宿題を終えてから」。"
  },
  "dispute_reasons": [
    "CHECK_B: 例句2（index 1）「宿題を終わってから、友達とゲームをします。」自他动词/助词搭配不自然。「終わる」通常作自动词，现代日语中「宿題を終わる」带有明显不自然感，应改为「宿題が終わってから」或使用他动词「宿題を終えてから」。"
  ]
}
```

### 5. `w_000151` (vocab / N5)
```json
{
  "id": "w_000151",
  "source_fact_id": "w_000151",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "辛い",
  "reading": "からい",
  "pos": [
    "adj-i"
  ],
  "pitch_accent": "2",
  "word_layer": "wago",
  "meaning_zh": "辣的、辛辣的；咸的（多见于关东/东部方言或老说法）",
  "example_ja": "私はあまり辛い料理が得意ではありません。",
  "example_zh": "我不太能吃辣的菜。",
  "etymology_tier": "consensus",
  "etymology_note": "源自上代日语，最早见于 720 年《日本书纪》，追溯至原始日语 *kara。",
  "anchor_ref": "kaikki:ja:辛い|https://en.wiktionary.org/wiki/%E8%BE%9B%E3%81%84#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_2",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:03:55.132449+00:00",
  "senses": [
    {
      "gloss_zh": "辣的、辛辣的",
      "register": "通用",
      "occasion_zh": "形容辣椒、咖喱、芥末等带来的刺激性辣味，是现代日常最主要的义项，如「辛いラーメン」。",
      "example": {
        "ja": "私はあまり辛い料理が得意ではありません。",
        "zh": "我不太能吃辣的菜。"
      }
    },
    {
      "gloss_zh": "咸的（多见于关东/东部方言或老说法）",
      "register": "日常口语",
      "occasion_zh": "除辣味外，也可表示“盐分重、发咸”，常见于「塩辛い」或关西以东部分地区的日常表达中。",
      "example": {
        "ja": "このスープは少し塩気が強くて、私には辛いです。",
        "zh": "这道汤盐放得稍微多了点，对我来说有点咸。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000151",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "我不太擅长吃辛辣的食物。",
    "pass": false,
    "reason": "back_zh 中的“擅长”与 original_zh 中的“能吃”意思相反，且缺少了“辣的菜”这一关键信息。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: back_zh 中的“擅长”与 original_zh 中的“能吃”意思相反，且缺少了“辣的菜”这一关键信息。 (back_zh=我不太擅长吃辛辣的食物。)"
  ]
}
```

### 6. `w_000156` (vocab / N5)
```json
{
  "id": "w_000156",
  "source_fact_id": "w_000156",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "可愛い",
  "reading": "かわいい",
  "pos": [
    "adj-i"
  ],
  "pitch_accent": "3",
  "word_layer": "wago",
  "meaning_zh": "可爱的、讨人喜欢的；小巧精致的、甜美的",
  "example_ja": "駅前の雑貨屋で、とても可愛い猫のマグカップを見つけました。",
  "example_zh": "我在车站前的杂货店里发现了一个非常可爱的猫咪马克杯。",
  "etymology_tier": "consensus",
  "etymology_note": "由古形「かわゆい」音变而来（/kawajui/ → /kawaiː/）；汉字写法「可愛い」属借字（当て字），「愛」在此为不规则训读。",
  "anchor_ref": "kaikki:ja:可愛い|https://en.wiktionary.org/wiki/%E5%8F%AF%E6%84%9B%E3%81%84#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_2",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:03:55.132449+00:00",
  "senses": [
    {
      "gloss_zh": "可爱的、讨人喜欢的",
      "register": "日常口语",
      "occasion_zh": "形容小孩、小动物、饰品、衣服等小巧讨喜、让人产生怜爱感的对象；书写中也常用平假名「かわいい」。",
      "example": {
        "ja": "駅前の雑貨屋で、とても可愛い猫のマグカップを見つけました。",
        "zh": "我在车站前的杂货店里发现了一个非常可爱的猫咪马克杯。"
      }
    },
    {
      "gloss_zh": "小巧精致的、甜美的",
      "register": "日常口语",
      "occasion_zh": "在现代口语中审美范围很广，也可用来赞美咖啡厅装修、点心造型或整体气质柔和精致。",
      "example": {
        "ja": "このカフェのいちごケーキは見た目も可愛くておいしいです。",
        "zh": "这家咖啡馆的草莓蛋糕外观也很精致，味道又好吃。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000156",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "我在车站前的杂货店发现了一个非常可爱的小猫形状的马克杯。",
    "pass": false,
    "reason": "back_zh 中的“小猫形状的马克杯”与 original_zh 中的“猫咪马克杯”意思不同，且缺少了“非常可爱”这一描述。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: back_zh 中的“小猫形状的马克杯”与 original_zh 中的“猫咪马克杯”意思不同，且缺少了“非常可爱”这一描述。 (back_zh=我在车站前的杂货店发现了一个非常可爱的小猫形状的马克杯。)"
  ]
}
```

### 7. `w_000158` (vocab / N5)
```json
{
  "id": "w_000158",
  "source_fact_id": "w_000158",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "外国",
  "reading": "がいこく",
  "pos": [
    "n",
    "adj-no"
  ],
  "pitch_accent": "0",
  "word_layer": "kango",
  "meaning_zh": "外国、国外",
  "example_ja": "いつか仕事で外国に住んでみたいと思っています。",
  "example_zh": "我想以后有机会因为工作去国外住一段时间。",
  "etymology_tier": "compound_analysis",
  "etymology_note": "由「外（外部、他方）」与「国（国家）」组合而成的汉语词，指本国以外的国家。",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_2",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:03:55.132449+00:00",
  "senses": [
    {
      "gloss_zh": "外国、国外",
      "register": "通用",
      "occasion_zh": "泛指自己所在国家以外的地区，如「外国へ行く」「外国の料理」「外国語」。与偏书面/客气的「海外」相比更基础常用。",
      "example": {
        "ja": "いつか仕事で外国に住んでみたいと思っています。",
        "zh": "我想以后有机会因为工作去国外住一段时间。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000158",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "我梦想着有一天能在国外工作生活。",
    "pass": false,
    "reason": "back_zh 中的“梦想着有一天能在国外工作生活”与 original_zh 中的“有机会因为工作去国外住一段时间”意思不同，且缺少了“住一段时间”这一关键信息。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: back_zh 中的“梦想着有一天能在国外工作生活”与 original_zh 中的“有机会因为工作去国外住一段时间”意思不同，且缺少了“住一段时间”这一关键信息。 (back_zh=我梦想着有一天能在国外工作生活。)"
  ]
}
```

### 8. `w_000171` (vocab / N5)
```json
{
  "id": "w_000171",
  "source_fact_id": "w_000171",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "切符",
  "reading": "きっぷ",
  "pos": [
    "n"
  ],
  "pitch_accent": "0",
  "word_layer": "wago",
  "meaning_zh": "车票、门票",
  "example_ja": "改札口を通る前に、自動販売機で東京までの切符を買いました。",
  "example_zh": "在通过检票口前，我在自动售票机买了去东京的车票。",
  "etymology_tier": "compound_analysis",
  "etymology_note": "由动词「切る（切割）」与名词「符（对半剖开的凭证、符券）」复合而成，指车票、门票等票证。",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_2",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:03:55.132449+00:00",
  "senses": [
    {
      "gloss_zh": "车票、门票",
      "register": "通用",
      "occasion_zh": "多指电车、地铁、长途汽车的纸质车票（如「切符を買う」「切符売り場」）；现代电子乘车卡普及后，也常与「ICカード」区分使用。",
      "example": {
        "ja": "改札口を通る前に、自動販売機で東京までの切符を買いました。",
        "zh": "在通过检票口前，我在自动售票机买了去东京的车票。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000171",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "在通过检票口之前，我在自动售货机买了到东京的车票。",
    "pass": false,
    "reason": "原文中的‘自动售票机’与逆向回译中的‘自动售货机’不同，应为‘自动售票机’。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": false,
    "reason": "examples_ja[0] 「改札口を通る前に、自動販売機で東京までの切符を買いました。」 — 電車などの切符を買う機械は自然で正確な現代日本語では「券売機」または「自動券売機」と言い、「自動販売機」（通常は飲料・食品などの自販機）は不自然なコロケーションです。"
  },
  "dispute_reasons": [
    "CHECK_A: 原文中的‘自动售票机’与逆向回译中的‘自动售货机’不同，应为‘自动售票机’。 (back_zh=在通过检票口之前，我在自动售货机买了到东京的车票。)",
    "CHECK_B: examples_ja[0] 「改札口を通る前に、自動販売機で東京までの切符を買いました。」 — 電車などの切符を買う機械は自然で正確な現代日本語では「券売機」または「自動券売機」と言い、「自動販売機」（通常は飲料・食品などの自販機）は不自然なコロケーションです。"
  ]
}
```

### 9. `w_000173` (vocab / N5)
```json
{
  "id": "w_000173",
  "source_fact_id": "w_000173",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "九",
  "reading": "きゅう",
  "pos": [
    "num"
  ],
  "pitch_accent": "1",
  "word_layer": "kango",
  "meaning_zh": "九（数字 9）",
  "example_ja": "このエレベーターは九階まで止まらずに行きます。",
  "example_zh": "这部电梯直达九楼，中间不停。",
  "etymology_tier": "consensus",
  "etymology_note": "源自中古汉语「九」（*kjuwX），为汉音读法（吴音读作「く」）。",
  "anchor_ref": "kaikki:ja:九|https://en.wiktionary.org/wiki/%E4%B9%9D#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_2",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:03:55.132449+00:00",
  "senses": [
    {
      "gloss_zh": "九（数字 9）",
      "register": "通用",
      "occasion_zh": "现代日语中读作「きゅう」最为常用，但在「九月（くがつ）」「九時（くじ）」等固定搭配中保留读音「く」。",
      "example": {
        "ja": "このエレベーターは九階まで止まらずに行きます。",
        "zh": "这部电梯直达九楼，中间不停。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000173",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "这个电梯不会停在九楼，会直接过去。",
    "pass": false,
    "reason": "原文中的‘直达九楼，中间不停’与逆向回译中的‘不会停在九楼，会直接过去’意思不完全相同，应为‘不会停在九楼，会直接到达。’"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 原文中的‘直达九楼，中间不停’与逆向回译中的‘不会停在九楼，会直接过去’意思不完全相同，应为‘不会停在九楼，会直接到达。’ (back_zh=这个电梯不会停在九楼，会直接过去。)"
  ]
}
```

### 10. `w_000176` (vocab / N5)
```json
{
  "id": "w_000176",
  "source_fact_id": "w_000176",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "兄弟",
  "reading": "きょうだい",
  "pos": [
    "n"
  ],
  "pitch_accent": "1",
  "word_layer": "kango",
  "meaning_zh": "兄弟姐妹",
  "example_ja": "私には兄が一人と妹が一人いて、三人兄弟です。",
  "example_zh": "我有一个哥哥和一个妹妹，我们是兄妹三人。",
  "etymology_tier": "consensus",
  "etymology_note": "源自中古汉语「兄弟」；「兄」（きょう）与「弟」（だい）均取吴音读法。",
  "anchor_ref": "kaikki:ja:兄弟|https://en.wiktionary.org/wiki/%E5%85%84%E5%BC%9F#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_2",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:03:55.132449+00:00",
  "senses": [
    {
      "gloss_zh": "兄弟姐妹",
      "register": "通用",
      "occasion_zh": "在现代日语口语中，「兄弟」不仅指哥哥和弟弟，也常泛指包含姐妹在内的所有同辈手足（询问时常用「ご兄弟は何人ですか」）。",
      "example": {
        "ja": "私には兄が一人と妹が一人いて、三人兄弟です。",
        "zh": "我有一个哥哥和一个妹妹，我们是兄妹三人。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000176",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "我有一个哥哥和一个妹妹，是三兄弟。",
    "pass": false,
    "reason": "关键动词错误，原文是兄妹三人，译文是三兄弟。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 关键动词错误，原文是兄妹三人，译文是三兄弟。 (back_zh=我有一个哥哥和一个妹妹，是三兄弟。)"
  ]
}
```

### 11. `w_000179` (vocab / N5)
```json
{
  "id": "w_000179",
  "source_fact_id": "w_000179",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "切る",
  "reading": "きる",
  "pos": [
    "v5r",
    "vt",
    "suf"
  ],
  "pitch_accent": "1",
  "word_layer": "wago",
  "meaning_zh": "切、剪、割；关掉（电源）、挂断（电话）",
  "example_ja": "夕飯のカレーを作るために、にんじんとじゃがいもを切りました。",
  "example_zh": "为了做晚饭的咖喱，我切了胡萝卜和土豆。",
  "etymology_tier": "consensus",
  "etymology_note": "源自上代日语「ki₁ru」，追溯至原始日语 *kiru，与宫古语、冲绳语等琉球诸语同源。",
  "anchor_ref": "kaikki:ja:切る|https://en.wiktionary.org/wiki/%E5%88%87%E3%82%8B#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_2",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:03:55.132449+00:00",
  "senses": [
    {
      "gloss_zh": "切、剪、割",
      "register": "通用",
      "occasion_zh": "使用刀具、剪刀等将物体分开，如「紙を切る」「野菜を切る」「髪を切る」。",
      "example": {
        "ja": "夕飯のカレーを作るために、にんじんとじゃがいもを切りました。",
        "zh": "为了做晚饭的咖喱，我切了胡萝卜和土豆。"
      }
    },
    {
      "gloss_zh": "关掉（电源）、挂断（电话）",
      "register": "通用",
      "occasion_zh": "引申表示切断线路、连接或开关，如「電源を切る」「エアコンを切る」「電話を切る」。",
      "example": {
        "ja": "寝る前には、必ずエアコンと部屋の電気を切ってください。",
        "zh": "睡觉前，请务必关掉空调和房间的灯。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000179",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "为了做晚饭的咖喱，我把胡萝卜和土豆切好了。",
    "pass": false,
    "reason": "动词时态错误，原文是切了，译文是切好了。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 动词时态错误，原文是切了，译文是切好了。 (back_zh=为了做晚饭的咖喱，我把胡萝卜和土豆切好了。)"
  ]
}
```

### 12. `w_000187` (vocab / N5)
```json
{
  "id": "w_000187",
  "source_fact_id": "w_000187",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "下さい",
  "reading": "ください",
  "pos": [
    "exp"
  ],
  "pitch_accent": "3",
  "word_layer": "wago",
  "meaning_zh": "请给我……；请……（礼貌请求）",
  "example_ja": "すみません、冷たいお水をもう一杯下さい。",
  "example_zh": "不好意思，请再给我一杯冰水。",
  "etymology_tier": "consensus",
  "etymology_note": "源自「くれる」的尊敬动词「くださる（赐予）」的命令形演变而来，用于礼貌地请求对方给予或做某事。",
  "anchor_ref": "kaikki:ja:下さい|https://en.wiktionary.org/wiki/%E4%B8%8B%E3%81%95%E3%81%84#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_3",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:04:32.475334+00:00",
  "senses": [
    {
      "gloss_zh": "请给我……",
      "register": "礼貌用语",
      "occasion_zh": "接在「名词＋を」后面，常用于点餐、购物或向他人索取物品；日常写作用假名「ください」也很常见。",
      "example": {
        "ja": "すみません、冷たいお水をもう一杯下さい。",
        "zh": "不好意思，请再给我一杯冰水。"
      }
    },
    {
      "gloss_zh": "请……（礼貌请求）",
      "register": "礼貌用语",
      "occasion_zh": "接在动词て形之后，表示礼貌地请对方做某事。按现代公文与出版习惯，作补助成分时通常写作平假名「ください」。",
      "example": {
        "ja": "書類の内容を確認したら、右下の欄に名前を書いてください。",
        "zh": "确认文件的内容后，请在右下角的栏里写上名字。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000187",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "不好意思，请再给我一杯冷水。",
    "pass": false,
    "reason": "原文提到的是冰水，逆向回译中省略了“冰”字，仅提到冷水。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 原文提到的是冰水，逆向回译中省略了“冰”字，仅提到冷水。 (back_zh=不好意思，请再给我一杯冷水。)"
  ]
}
```

### 13. `w_000197` (vocab / N5)
```json
{
  "id": "w_000197",
  "source_fact_id": "w_000197",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "車",
  "reading": "くるま",
  "pos": [
    "n"
  ],
  "pitch_accent": "0",
  "word_layer": "wago",
  "meaning_zh": "汽车、轿车；带轮器具、车轮",
  "example_ja": "週末は家族で車を借りて、海の方までドライブに行く予定だ。",
  "example_zh": "周末打算和家人租辆车，开车去海边兜风。",
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_3",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:04:32.475334+00:00",
  "senses": [
    {
      "gloss_zh": "汽车、轿车",
      "register": "通用",
      "occasion_zh": "现代日语最常用的义项，指日常驾驶的私家车、出租车等机动车辆。",
      "example": {
        "ja": "週末は家族で車を借りて、海の方までドライブに行く予定だ。",
        "zh": "周末打算和家人租辆车，开车去海边兜风。"
      }
    },
    {
      "gloss_zh": "带轮器具、车轮",
      "register": "通用",
      "occasion_zh": "广义上也可指手推车、轮椅或机械中的滚轮、车轮部件。",
      "example": {
        "ja": "重い荷物を運ぶときに、車付きの台車があると本当に助かる。",
        "zh": "搬重物的时候，要是有带轮子的小推车就帮大忙了。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000197",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "周末打算租辆车和家人一起去海边兜风。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": false,
    "reason": "examples_ja[1] 「重い荷物を運ぶときに、車付きの台車があると本当に助かる。」 — 台車はそもそも車輪が付いている道具であり意味が重複して不自然です。また「車付き」は現代語では通常「自動車が付いている」の意味になりやすく、車輪の意味なら「車輪付き」「キャスター付き」と言うべきで、N5の「車（くるま）」の用例としても不適切です。"
  },
  "dispute_reasons": [
    "CHECK_B: examples_ja[1] 「重い荷物を運ぶときに、車付きの台車があると本当に助かる。」 — 台車はそもそも車輪が付いている道具であり意味が重複して不自然です。また「車付き」は現代語では通常「自動車が付いている」の意味になりやすく、車輪の意味なら「車輪付き」「キャスター付き」と言うべきで、N5の「車（くるま）」の用例としても不適切です。"
  ]
}
```

### 14. `w_000217` (vocab / N5)
```json
{
  "id": "w_000217",
  "source_fact_id": "w_000217",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "此方",
  "reading": "こちら",
  "pos": [
    "pn"
  ],
  "pitch_accent": "0",
  "word_layer": "wago",
  "meaning_zh": "这边、这个方向；这位（介绍他人）；我方、这边（电话或对话）",
  "example_ja": "お手洗いはこの奥を曲がって、こちら側にございます。",
  "example_zh": "洗手间在这边往里拐的这一侧。",
  "etymology_tier": "consensus",
  "etymology_note": "由「こち（这个方向、这侧）」加表大致范围的后缀「ら」构成。",
  "anchor_ref": "kaikki:ja:こちら|https://en.wiktionary.org/wiki/%E3%81%93%E3%81%A1%E3%82%89#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_3",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:04:32.475334+00:00",
  "senses": [
    {
      "gloss_zh": "这边、这个方向",
      "register": "礼貌用语",
      "occasion_zh": "比「こっち」更礼貌，常用于引路、说明方位或指向说话人这一侧；现代日语多写作平假名「こちら」。",
      "example": {
        "ja": "お手洗いはこの奥を曲がって、こちら側にございます。",
        "zh": "洗手间在这边往里拐的这一侧。"
      }
    },
    {
      "gloss_zh": "这位（介绍他人）",
      "register": "礼貌用语",
      "occasion_zh": "用于礼貌地向对方介绍身边的人，如「こちらは佐藤さんです」。",
      "example": {
        "ja": "こちらは同じ部署で働いている後輩の中村さんです。",
        "zh": "这位是和我同部门共事的晚辈中村。"
      }
    },
    {
      "gloss_zh": "我方、这边（电话或对话）",
      "register": "礼貌用语",
      "occasion_zh": "在电话、邮件或商谈中礼貌地指代自己、本公司或己方所在处。",
      "example": {
        "ja": "詳しい資料は、こちらから後ほどメールでお送りします。",
        "zh": "详细资料我们这边稍后会通过邮件发给您。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000217",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "洗手间在这边拐角处。",
    "pass": false,
    "reason": "原句具体指出了洗手间的位置是在“往里拐的这一侧”，而回译只是简单地描述为“拐角处”，信息不完全一致。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": false,
    "reason": "examples_ja[0] 「お手洗いはこの奥を曲がって、こちら側にございます。」 — 「この奥を曲がって」（少し離れた先へ進んで曲がる）と近称の「こちら側に」の指示関係が噛み合わず、道案内として不自然です。「右手（左手）にございます」「あちら側にございます」または「こちらでございます（案内しながら）」の方が自然です。"
  },
  "dispute_reasons": [
    "CHECK_A: 原句具体指出了洗手间的位置是在“往里拐的这一侧”，而回译只是简单地描述为“拐角处”，信息不完全一致。 (back_zh=洗手间在这边拐角处。)",
    "CHECK_B: examples_ja[0] 「お手洗いはこの奥を曲がって、こちら側にございます。」 — 「この奥を曲がって」（少し離れた先へ進んで曲がる）と近称の「こちら側に」の指示関係が噛み合わず、道案内として不自然です。「右手（左手）にございます」「あちら側にございます」または「こちらでございます（案内しながら）」の方が自然です。"
  ]
}
```

### 15. `w_000220` (vocab / N5)
```json
{
  "id": "w_000220",
  "source_fact_id": "w_000220",
  "item_type": "vocab",
  "jlpt_level": "N5",
  "headword": "子供",
  "reading": "こども",
  "pos": [
    "n"
  ],
  "pitch_accent": "0",
  "word_layer": "wago",
  "meaning_zh": "孩子、小孩；子女、儿女",
  "example_ja": "休日の午後は、近所の公園が子供たちのにぎやかな声であふれている。",
  "example_zh": "假日的午后，附近的公园里充满了孩子们热闹的声音。",
  "etymology_tier": "consensus",
  "etymology_note": "源自上代日语「子（こ）＋共（ども，复数后缀）」，古时专指复数的“孩子们”，后演变为单复数通用。",
  "anchor_ref": "kaikki:ja:子供|https://en.wiktionary.org/wiki/%E5%AD%90%E4%BE%9B#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:vocab_m2_3",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:04:32.475334+00:00",
  "senses": [
    {
      "gloss_zh": "孩子、小孩",
      "register": "通用",
      "occasion_zh": "泛指年幼的儿童；在现代教育、公文等场合也常见「子ども」的写法。",
      "example": {
        "ja": "休日の午後は、近所の公園が子供たちのにぎやかな声であふれている。",
        "zh": "假日的午后，附近的公园里充满了孩子们热闹的声音。"
      }
    },
    {
      "gloss_zh": "子女、儿女",
      "register": "通用",
      "occasion_zh": "用于表示与父母之间的亲属关系（即使子女已经成年），如「子供がいる」。",
      "example": {
        "ja": "姉は結婚してから二年たって、今は二人の子供の母親になっている。",
        "zh": "姐姐结婚两年后，现在已经是两个孩子的妈妈了。"
      }
    }
  ],
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "w_000220",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "周末的午后，附近的公园里充满了孩子们的欢声笑语。",
    "pass": false,
    "reason": "原句强调的是“热闹的声音”，而回译则具体化为“欢声笑语”，虽然意思相近但不完全一致。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 原句强调的是“热闹的声音”，而回译则具体化为“欢声笑语”，虽然意思相近但不完全一致。 (back_zh=周末的午后，附近的公园里充满了孩子们的欢声笑语。)"
  ]
}
```

### 16. `g_0036` (grammar / N5)
```json
{
  "id": "g_0036",
  "source_fact_id": "g_0036",
  "item_type": "grammar",
  "jlpt_level": "N5",
  "pattern": "Verb-た",
  "connection": "Ichidan: drop る, add た",
  "match_hint": "ました",
  "scene_tags": [
    "日常",
    "职场"
  ],
  "meaning_zh": "过去式／动作完成（普通体）",
  "four_stage": {
    "origin": "「た形」在日语动词活用体系中与「て形」采用完全平行的音便规则，二者在形式与功能上构成紧密配对的姐妹活用形，是掌握日语时态、体貌与复合句型的核心枢纽。",
    "shift": "在语言演变过程中，它由表示“动作完成后留存的状态”逐步扩展为兼有“完成”与“过去”双重视角的句尾标记，既能定格已发生的事件，也能在名词前作定语表达已完成的状态。",
    "modern_usage": "现代日语中，「た形」是普通体肯定过去式的标准形态（礼貌体对应「～ました」）。此外，它还广泛用于「～たことがある」（经历）、「～たり～たり」（列举）及「～た後で」（之后）等后续句型。",
    "nuance": "需要注意「た」并不总等于中文的“昨天”，有时它表达说话人刚刚发现、确认或回忆起的状态（如「あ、鍵があった」“啊，找到钥匙了”）。结合上下文时间词与动作性质判断更准确。"
  },
  "example_ja": "今朝、新しい駅の前で先生に会いました。",
  "example_zh": "今天早上我在新车站前见到了老师。",
  "quiz": {
    "question": "五段動詞「書く」の正しい「た形」はどれか。",
    "options": [
      "書いた",
      "書きた",
      "書んだ",
      "書った"
    ],
    "answer_index": 0,
    "explanation": "以「く」结尾的五段动词发生イ音便，接「た」时变为「いた」，因此「書く」的た形是「書いた」。"
  },
  "confusable_ids": [],
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:grammar_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:05:17.229815+00:00",
  "pattern_zh": "动词た形",
  "connection_zh": "一段动词去掉词尾「る」加「た」；五段动词按促音便、拨音便、イ音便规则接「た／だ」；「する→した」「くる→きた」「いく→いった」",
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "g_0036",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "今天早上我在新站前遇到了老师。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": false,
    "reason": "example_ja「今朝、新しい駅の前で先生に会いました。」は丁寧過去形「会いました」のみを用いており、target の普通過去形「Verb-た（た形）」（例：会った）を例示していない。"
  },
  "dispute_reasons": [
    "CHECK_B: example_ja「今朝、新しい駅の前で先生に会いました。」は丁寧過去形「会いました」のみを用いており、target の普通過去形「Verb-た（た形）」（例：会った）を例示していない。"
  ]
}
```

### 17. `g_0040` (grammar / N5)
```json
{
  "id": "g_0040",
  "source_fact_id": "g_0040",
  "item_type": "grammar",
  "jlpt_level": "N5",
  "pattern": "Verb-ない",
  "connection": "Ichidan: drop る, add ない",
  "match_hint": "ない",
  "scene_tags": [
    "日常",
    "职场"
  ],
  "meaning_zh": "普通体否定（不……／没打算……）",
  "four_stage": {
    "origin": "「ない」可追溯至上代日语（《古事记》等文献已有记载）的形容词化否定成分，与古语否定助动词「ぬ」以及上代・古典后缀「なふ」存在同源关联，词性活用完全遵循一类形容词规则。",
    "shift": "在历史上，「ない」最初在东国方言与口语中广泛用于否定判断，随后逐步在现代标准日语中取代了文言「ず／ぬ」的主导地位，成为普通体动词否定系统的核心构件。",
    "modern_usage": "现代日语中接在动词未然形后构成普通体非过去否定，如「食べない」「行かない」。同时它也是「～ないでください」「～なくてもいい」「～なければならない」等重要语法结构的起点。",
    "nuance": "与礼貌体「ません」语义完全对应，但「ない」用于亲近的朋友、家人、日记或复句内部（如「～ないと思う」）。特别注意存在动词「ある」的否定形就是单独的「ない」，不是「あらない」。"
  },
  "example_ja": "明日は早いから、あまり遅くまで起きない。",
  "example_zh": "因为明天要早起，所以我不会熬到太晚。",
  "quiz": {
    "question": "五段動詞「買う」の正しい「ない形」はどれか。",
    "options": [
      "買わない",
      "買えない",
      "買あない",
      "買いない"
    ],
    "answer_index": 0,
    "explanation": "以「う」结尾的五段动词接「ない」时，词尾「う」必须变为「わ」而不是「あ」，因此「買う」变为「買わない」。"
  },
  "confusable_ids": [],
  "etymology_tier": "consensus",
  "etymology_note": "源自上代日语（首见于公元 712 年《古事记》）的形容词型否定成分，与古语「ぬ」「なふ」同源。",
  "anchor_ref": "kaikki:ja:ない|https://en.wiktionary.org/wiki/%E3%81%AA%E3%81%84#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:grammar_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:05:17.229815+00:00",
  "pattern_zh": "动词ない形",
  "connection_zh": "一段动词去掉词尾「る」加「ない」；五段动词词尾变为あ段假名加「ない」（「う→わ」）；「する→しない」「くる→こない」「ある→ない」",
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "g_0040",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "明天很早，不要起得太晚。",
    "pass": false,
    "reason": "关键动词错误。原句表达的是‘明天要早起，所以不会熬夜’，而回译句表达的是‘明天很早，不要起得太晚’，意思相反。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 关键动词错误。原句表达的是‘明天要早起，所以不会熬夜’，而回译句表达的是‘明天很早，不要起得太晚’，意思相反。 (back_zh=明天很早，不要起得太晚。)"
  ]
}
```

### 18. `g_0042` (grammar / N5)
```json
{
  "id": "g_0042",
  "source_fact_id": "g_0042",
  "item_type": "grammar",
  "jlpt_level": "N5",
  "pattern": "X + から",
  "connection": "Noun + から",
  "match_hint": "から",
  "scene_tags": [
    "日常",
    "职场",
    "租房"
  ],
  "meaning_zh": "从……（时间、地点、来源的起点）",
  "four_stage": {
    "origin": "词源来自上代日语名词「柄（から）」（意为“起源、来历、本来”），可追溯至原始日语词根 *kara，在琉球语等近缘方言中也保留着对应的同源形式。",
    "shift": "它从最初指代“出处与根源”的名词逐步虚化为格助词，先用于标示物理空间的出发点与时间起点，随后进一步抽象化，扩展出表示制作原料、信息来源乃至原因理由的用法。",
    "modern_usage": "现代日语中接在名词后标出起点，常与「まで」配对划定区间（如「九時から五時まで働きます」「家から駅まで歩きます」）；接在句子后则表示原因理由（“因为……”）。",
    "nuance": "表示起点时，书面或正式通知中也常见「より」，但日常口语里几乎都用「から」。此外，强调起点本身也可表示“从……（这个人）那里收到”，此时「から」与「に」有时可互换。"
  },
  "example_ja": "授業は午後の二時から始まります。",
  "example_zh": "课程从下午两点开始。",
  "quiz": {
    "question": "「銀行は午前九時（　）午後三時まで開いています。」の空欄に入る助詞はどれか。",
    "options": [
      "から",
      "を",
      "と",
      "へ"
    ],
    "answer_index": 0,
    "explanation": "表示时间或空间的起点并与「まで」呼应构成“从……到……”区间时，应使用格助词「から」。"
  },
  "confusable_ids": [],
  "etymology_tier": "consensus",
  "etymology_note": "源自上代日语名词「柄（から）」（起源、出处），虚化为表示时间、空间起点及原因的格助词。",
  "anchor_ref": "kaikki:ja:から|https://en.wiktionary.org/wiki/%E3%81%8B%E3%82%89#Japanese",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:grammar_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:05:17.229815+00:00",
  "pattern_zh": "名词 + から",
  "connection_zh": "表示时间、空间、顺序或来源的名词 + から（常与「～まで」搭配）",
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "g_0042",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "课程将在下午两点开始。",
    "pass": false,
    "reason": "关键动词错误。原句表达的是‘课程从下午两点开始’，而回译句表达的是‘课程将在下午两点开始’，时态不同。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 关键动词错误。原句表达的是‘课程从下午两点开始’，而回译句表达的是‘课程将在下午两点开始’，时态不同。 (back_zh=课程将在下午两点开始。)"
  ]
}
```

### 19. `g_0045` (grammar / N5)
```json
{
  "id": "g_0045",
  "source_fact_id": "g_0045",
  "item_type": "grammar",
  "jlpt_level": "N5",
  "pattern": "X + に",
  "connection": "Noun + に",
  "match_hint": "に",
  "scene_tags": [
    "日常",
    "职场",
    "租房",
    "学术书面"
  ],
  "meaning_zh": "在（时间／存在点）／向、到（目的地）／给（对象）",
  "four_stage": {
    "origin": "「に」是日语格助词体系中覆盖面最广的成员之一，其核心认知意象是“锁定一个具体的点或着落位置”——无论是时间轴上的时刻、空间里的停留点，还是动作的接收端。",
    "shift": "围绕“静态定位与目标落点”这一中心，它的功能从物理位置延伸到抽象的时间点、移动的到达终点、授受与交际的相手对象，乃至动作的目的与状态变化的结果。",
    "modern_usage": "现代日语中 N5 阶段的核心用法包括：① 具体时间（如「七時に起きます」）；② 存在场所（如「机の上に本があります」）；③ 移动终点（如「学校に行きます」）；④ 动作对象（如「友達に会います」）。",
    "nuance": "与「で」相比，「に」强调静态附着或到达的“点”，不强调活动过程；在时间表达上，带数字的具体时刻、星期和日期通常加「に」，而「今日」「明日」「毎日」等相对时间词一般不加「に」。"
  },
  "example_ja": "明日の午前九時に、駅の前で会いましょう。",
  "example_zh": "我们明天上午九点在车站前见面吧。",
  "quiz": {
    "question": "次の文のうち、「に」の使い方が正しいものはどれか。",
    "options": [
      "毎日、七時で起きます。",
      "部屋にテレビがあります。",
      "明日、東京に本を買います。",
      "公園にテニスをしました。"
    ],
    "answer_index": 1,
    "explanation": "表示物品存在的场所时，与存在动词「あります」搭配使用「に」（部屋にテレビがあります）；动作场所应用「で」，具体时间应用「に」。"
  },
  "confusable_ids": [],
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:grammar_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:05:17.229815+00:00",
  "pattern_zh": "名词 + に",
  "connection_zh": "具体时间／存在地点／移动目的地／动作对象名词 + に",
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "g_0045",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "明天上午九点，请在车站前见面。",
    "pass": false,
    "reason": "关键动词错误。原句表达的是‘明天上午九点在车站前见面’，而回译句表达的是‘明天上午九点，请在车站前见面’，语气不同。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 关键动词错误。原句表达的是‘明天上午九点在车站前见面’，而回译句表达的是‘明天上午九点，请在车站前见面’，语气不同。 (back_zh=明天上午九点，请在车站前见面。)"
  ]
}
```

### 20. `g_0049` (grammar / N5)
```json
{
  "id": "g_0049",
  "source_fact_id": "g_0049",
  "item_type": "grammar",
  "jlpt_level": "N5",
  "pattern": "X + まで",
  "connection": "Noun + まで",
  "match_hint": "まで",
  "scene_tags": [
    "日常",
    "职场",
    "租房"
  ],
  "meaning_zh": "到……为止（时间、空间或范围的终点）",
  "four_stage": {
    "origin": "关于「まで」的最终词源目前学界尚无统一定论（虽有学者结合《万叶集》写法提出过若干假说），但可以确定它自上代日语起便已稳固地作为标示极限界限的助词存在。",
    "shift": "在语言使用中，它从标记空间与时间的具体终点边界，逐渐延伸出“连……都／甚至……”的程度极端用法，把一个范围的边界推向出人意料的极限。",
    "modern_usage": "现代日语中常与「から」配合标示区间（如「九時から五時まで」），也可单独接在时间或地点后表示动作持续的终点（如「駅まで迎えに行きます」「明日まで待ってください」）。",
    "nuance": "初学者最容易混淆「まで」和「までに」：「まで」表示持续性动作一直做到那个时间点为止（如「五時まで働きます」）；「までに」则表示一次性动作必须在该期限之前完成（如「五時までに提出します」）。"
  },
  "example_ja": "この図書館は夜の九時まで開いています。",
  "example_zh": "这家图书馆一直开到晚上九点。",
  "quiz": {
    "question": "「月曜日から金曜日（　）毎日学校へ行きます。」に入る正しい助詞はどれか。",
    "options": [
      "で",
      "から",
      "まで",
      "へ"
    ],
    "answer_index": 2,
    "explanation": "与起点「から」搭配表示时间范围终点“到……为止”时，应使用助词「まで」。"
  },
  "confusable_ids": [],
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:grammar_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:05:17.229815+00:00",
  "pattern_zh": "名词 + まで",
  "connection_zh": "时间／空间／程度终点名词 + まで（常与「～から」搭配）",
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "g_0049",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "这个图书馆晚上九点关门。",
    "pass": false,
    "reason": "关键动词错误。原文表示图书馆营业到晚上九点，而回译表示图书馆晚上九点关门。"
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": true,
    "reason": ""
  },
  "dispute_reasons": [
    "CHECK_A: 关键动词错误。原文表示图书馆营业到晚上九点，而回译表示图书馆晚上九点关门。 (back_zh=这个图书馆晚上九点关门。)"
  ]
}
```

### 21. `g_0052` (grammar / N5)
```json
{
  "id": "g_0052",
  "source_fact_id": "g_0052",
  "item_type": "grammar",
  "jlpt_level": "N5",
  "pattern": "X と Y",
  "connection": "Noun + と + Noun ; Person + と + verb",
  "match_hint": "と",
  "scene_tags": [
    "日常",
    "职场",
    "租房"
  ],
  "meaning_zh": "……和……（完全列举）／和……（一起）",
  "four_stage": {
    "origin": "「と」是日语中功能凝练的格助词，围绕“两个元素紧密结合在一起”的基础意象，既可在名词之间建立平等的并列连接，也可将动作主体与同行者绑在同一场景中。",
    "shift": "在句法扩展中，「と」除了连接名词和标出共同动作对象外，还进一步虚化为引用助词，用于将他人的话语、内心思考（如「～と思う」）作为一个整体引入主句谓语。",
    "modern_usage": "现代日语 N5 阶段主要掌握两大功能：① 完全列举名词（如「りんごとみかんを買いました」）；② 表示共同动作的伙伴（如「家族と食事します」「友達と話します」）。",
    "nuance": "与「や」相比，「と」意味着说话人把涉及的对象“全部说完”了，没有遗漏暗示；而「や」则只挑选几个典型例子作为代表，通常暗示“除此之外还有别的”。"
  },
  "example_ja": "休日に、かばんとくつを買いました。",
  "example_zh": "休息日我买了包和鞋子。",
  "quiz": {
    "question": "「机の上にペンとノートがあります。」の意味として最も近いのはどれか。",
    "options": [
      "桌上只有铅笔。",
      "桌上的笔是笔记本的一部分。",
      "桌上除了笔以外什么也没有。",
      "桌上放着笔和笔记本（全部列出）。"
    ],
    "answer_index": 3,
    "explanation": "助词「と」连接名词时表示完全列举，即此处提到的就是全部对象（笔和笔记本）。"
  },
  "confusable_ids": [],
  "etymology_tier": "unknown",
  "etymology_note": "",
  "anchor_ref": "",
  "pipeline_status": "rewritten",
  "model_gen": "subagent:grammar_m2_1",
  "retry_count": 0,
  "generated_at": "2026-12-29T12:05:17.229815+00:00",
  "pattern_zh": "名词1 と 名词2",
  "connection_zh": "名词1 + と + 名词2（完全列举）；人物名词 + と + 动词（共同动作）",
  "lint_errors": [],
  "qa_status": "dispute",
  "review_a": {
    "id": "g_0052",
    "check": "A_back_translation",
    "reviewer": "ollama:qwen2.5:7b",
    "back_zh": "周末的时候，我买了一个手提包和一双鞋。",
    "pass": true,
    "reason": ""
  },
  "review_b": {
    "reviewer": "subagent:jp-proofreader-m2-merged",
    "pass": false,
    "reason": "quiz_ja.options がすべて中国語（簡体字）になっており、日本語の問題文および他の全 grammar 項目の quiz_ja（日本語の選択肢）と不統一である。"
  },
  "dispute_reasons": [
    "CHECK_B: quiz_ja.options がすべて中国語（簡体字）になっており、日本語の問題文および他の全 grammar 項目の quiz_ja（日本語の選択肢）と不統一である。"
  ]
}
```
