// 可插拔双端音频调度器（纯 ES Module）
// 已按 Step 9 人工闸门 A（approved_voice.json）支持双音色路由：
// - 1.0x 正常语速 -> primary_voice（四国めたん）
// - 0.75x 慢速清晰 -> slow_voice（九州そら）
// 兼容旧版单 voice_id 配置，预留可选离线音频扩展包解析钩子，未命中时回退系统原生 TTS。

const SUPPORTED_RATES = new Set([0.75, 1.0]);

export function createAudioScheduler(options = {}) {
  let approvedConfig = options.approvedVoiceConfig || null;
  let activeAudio = null;
  const resolveOfflineUrl = typeof options.resolveOfflineUrl === "function" ? options.resolveOfflineUrl : null;
  const invoke = options.invoke || (typeof window !== "undefined" ? window.__TAURI__?.core?.invoke : null);

  function stopActiveAudio() {
    if (activeAudio) {
      try {
        activeAudio.pause();
        activeAudio.currentTime = 0;
      } catch {
        // 忽略停止异常
      }
      activeAudio = null;
    }
  }

  function pickVoiceForRate(rate) {
    if (!approvedConfig) return null;
    if (rate === 0.75 && approvedConfig.slow_voice?.id) {
      return approvedConfig.slow_voice;
    }
    if (approvedConfig.primary_voice?.id) {
      return approvedConfig.primary_voice;
    }
    if (approvedConfig.voice_id) {
      return {
        id: approvedConfig.voice_id,
        name: approvedConfig.voice_name || approvedConfig.voice_id,
        engine: approvedConfig.engine || "system_tts",
        speaker_id: approvedConfig.speaker_id ?? null,
        rate,
      };
    }
    return null;
  }

  return {
    /** 是否已通过人工闸门 A 拍板最终音色 */
    isGateAApproved() {
      return Boolean(approvedConfig && (approvedConfig.primary_voice?.id || approvedConfig.voice_id));
    },

    setApprovedVoiceConfig(config) {
      approvedConfig = config;
    },

    /** 返回当前生效的署名列表（用于 App 关于页与 README） */
    getRequiredCredits() {
      if (!approvedConfig) return [];
      if (Array.isArray(approvedConfig.required_credits)) return [...approvedConfig.required_credits];
      return approvedConfig.credit_required ? [approvedConfig.credit_required] : [];
    },

    /** 构造标准化朗读请求参数（支持 0.75x 九州そら 与 1.0x 四国めたん 双音色路由，以及按词/义项例句/语法例句精确索引离线音频） */
    buildRequest(text, rate = 1.0, itemId = null, clipKey = "word") {
      const safeRate = SUPPORTED_RATES.has(Number(rate)) ? Number(rate) : 1.0;
      const selectedVoice = pickVoiceForRate(safeRate);
      const offlineUrl = resolveOfflineUrl && itemId ? resolveOfflineUrl(itemId, safeRate, selectedVoice, clipKey, text) : null;
      return {
        text: String(text || "").trim(),
        itemId,
        clipKey,
        language: "ja-JP",
        voiceEngine: selectedVoice?.engine || null,
        voiceId: selectedVoice?.id || null,
        voiceName: selectedVoice?.name || null,
        speakerId: selectedVoice?.speaker_id ?? null,
        offlineUrl,
        rate: safeRate,
        pitch: 1.0,
        volume: 1.0,
        queueMode: "flush",
        fallbackStrategy: approvedConfig?.fallback_strategy || "system_only",
        gateApproved: this.isGateAApproved(),
      };
    },

    /** 执行朗读：优先离线 VOICEVOX MP3 -> 其次 Tauri 原生 TTS -> 再其次浏览器 speechSynthesis。 */
    async speak(text, rate = 1.0, itemId = null, clipKey = "word") {
      const payload = this.buildRequest(text, rate, itemId, clipKey);
      if (!payload.text) {
        return { ok: false, engine: "none", reason: "empty_text" };
      }

      if (payload.offlineUrl && typeof Audio !== "undefined") {
        try {
          stopActiveAudio();
          const audio = new Audio(payload.offlineUrl);
          activeAudio = audio;
          audio.onended = () => {
            if (activeAudio === audio) activeAudio = null;
          };
          await audio.play();
          return { ok: true, engine: "offline-pack", payload };
        } catch {
          stopActiveAudio();
          // 扩展包缺失或播放失败时自动回退系统原生 TTS
        }
      }

      if (typeof invoke === "function") {
        try {
          const ttsPayload = {
            text: payload.text,
            language: payload.language,
            rate: payload.rate,
            pitch: payload.pitch,
            volume: payload.volume,
            queueMode: payload.queueMode,
          };
          // 仅当音色属于系统原生 TTS 时传递 voiceId，避免将 VOICEVOX 离线 ID 传给 Android/Windows 原生引擎覆盖 ja-JP
          if (payload.voiceEngine === "system_tts" && payload.voiceId) {
            ttsPayload.voiceId = payload.voiceId;
          }
          await invoke("plugin:tts|speak", { payload: ttsPayload });
          return { ok: true, engine: "tauri-tts", payload };
        } catch (err) {
          if (typeof window === "undefined" || !("speechSynthesis" in window)) {
            return { ok: false, engine: "tauri-tts", reason: String(err?.message || err) };
          }
        }
      }

      if (typeof window !== "undefined" && "speechSynthesis" in window) {
        window.speechSynthesis.cancel();
        const utter = new SpeechSynthesisUtterance(payload.text);
        utter.lang = "ja-JP";
        utter.rate = payload.rate;
        window.speechSynthesis.speak(utter);
        return { ok: true, engine: "web-speech-synthesis", payload };
      }

      return {
        ok: false,
        engine: "unavailable",
        reason: this.isGateAApproved()
          ? "当前环境未命中离线音频包且缺少可用日语 TTS 引擎，请检查系统语音包。"
          : "人工闸门 A（approved_voice.json）尚未定稿，且当前环境无系统 TTS 引擎。",
      };
    },
  };
}
