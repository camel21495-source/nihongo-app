// 通用外部 Yomitan .zip 词典本地解析插槽（纯 ES Module，零托管、零外部依赖）
// 仅在用户本地导入时读取，写入独立的 ext_dictionaries / ext_dict_entries 表，绝不污染内置开源底库。

import { sha256Hex } from "./storage.js";

/**
 * 极简纯 JS ZIP 读取器：支持 Stored(0) 与 Deflate(8，利用 DecompressionStream("deflate-raw"))。
 * @param {ArrayBuffer | Uint8Array} buffer
 * @returns {Promise<Map<string, Uint8Array>>}
 */
export async function unzipEntries(buffer) {
  const bytes = buffer instanceof Uint8Array ? buffer : new Uint8Array(buffer);
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);

  // 扫描 End of Central Directory (0x06054b50)
  let eocdOffset = -1;
  for (let i = bytes.length - 22; i >= Math.max(0, bytes.length - 65557); i--) {
    if (view.getUint32(i, true) === 0x06054b50) {
      eocdOffset = i;
      break;
    }
  }
  if (eocdOffset === -1) {
    throw new Error("无效的 ZIP 文件：未找到 EOCD 记录");
  }

  const cdCount = view.getUint16(eocdOffset + 10, true);
  let cdOffset = view.getUint32(eocdOffset + 16, true);
  const decoder = new TextDecoder("utf-8");
  const out = new Map();

  for (let i = 0; i < cdCount; i++) {
    if (view.getUint32(cdOffset, true) !== 0x02014b50) {
      throw new Error("ZIP 中央目录损坏");
    }
    const method = view.getUint16(cdOffset + 10, true);
    const compSize = view.getUint32(cdOffset + 20, true);
    const nameLen = view.getUint16(cdOffset + 28, true);
    const extraLen = view.getUint16(cdOffset + 30, true);
    const commentLen = view.getUint16(cdOffset + 32, true);
    const localOffset = view.getUint32(cdOffset + 42, true);
    const name = decoder.decode(bytes.subarray(cdOffset + 46, cdOffset + 46 + nameLen));

    cdOffset += 46 + nameLen + extraLen + commentLen;
    if (name.endsWith("/")) continue;

    if (view.getUint32(localOffset, true) !== 0x04034b50) {
      throw new Error(`ZIP 本地文件头损坏: ${name}`);
    }
    const lhNameLen = view.getUint16(localOffset + 26, true);
    const lhExtraLen = view.getUint16(localOffset + 28, true);
    const dataStart = localOffset + 30 + lhNameLen + lhExtraLen;
    const compData = bytes.subarray(dataStart, dataStart + compSize);

    if (method === 0) {
      out.set(name, compData.slice());
    } else if (method === 8) {
      if (typeof DecompressionStream === "undefined") {
        throw new Error("当前运行时不支持 DecompressionStream，无法解压 Deflate ZIP");
      }
      const ds = new DecompressionStream("deflate-raw");
      const stream = new Blob([compData]).stream().pipeThrough(ds);
      const ab = await new Response(stream).arrayBuffer();
      out.set(name, new Uint8Array(ab));
    } else {
      throw new Error(`暂不支持的 ZIP 压缩方式 (${method}): ${name}`);
    }
  }
  return out;
}

/**
 * 解析已解包的 Yomitan 词典 JSON（index.json + term_bank_*.json）。
 */
export async function parseYomitanFiles(fileMap, sourceFileName = "local.zip") {
  const indexRaw = fileMap.get("index.json");
  if (!indexRaw) {
    throw new Error("Yomitan 词典包缺少 index.json");
  }
  const indexObj = typeof indexRaw === "string" ? JSON.parse(indexRaw) : JSON.parse(new TextDecoder("utf-8").decode(indexRaw));
  const title = String(indexObj.title || sourceFileName).trim();
  const revision = String(indexObj.revision || "").trim();
  const dictId = (await sha256Hex(`${title}:${revision}:${sourceFileName}`)).slice(0, 16);

  const entries = [];
  for (const [name, content] of fileMap.entries()) {
    if (!/^term_bank_\d+\.json$/.test(name)) continue;
    const rows = typeof content === "string" ? JSON.parse(content) : JSON.parse(new TextDecoder("utf-8").decode(content));
    for (const row of rows) {
      if (!Array.isArray(row) || row.length < 6) continue;
      // Yomitan term_bank 元组格式：[term, reading, definitionTags, rules, score, glossary, sequence, termTags]
      entries.push({
        term: String(row[0] || ""),
        reading: String(row[1] || ""),
        gloss_json: JSON.stringify(row[5] || []),
        sequence: Number.isFinite(row[6]) ? row[6] : null,
      });
    }
  }

  return {
    meta: {
      dict_id: dictId,
      title,
      revision,
      format: "yomitan",
      source_file: sourceFileName,
      entry_count: entries.length,
    },
    entries,
  };
}

/**
 * 从用户本地选择的 .zip ArrayBuffer 导入 Yomitan 词典至独立外部插槽表。
 */
export async function importYomitanZip(storage, arrayBuffer, sourceFileName = "user_dict.zip") {
  const fileMap = await unzipEntries(arrayBuffer);
  const parsed = await parseYomitanFiles(fileMap, sourceFileName);
  await storage.importExtDictionary(parsed.meta, parsed.entries);
  return parsed.meta;
}
