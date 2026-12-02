// Node.js 22+: download timed lyrics without the audio, then export UTF-8 SubRip.
import {mkdirSync} from 'node:fs';
import {dirname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';
import {atomic, downloadLyrics, stem} from './netease.mjs';

function cuesFromLrc(lrc) {
  // Positive offsets advance the lyric relative to the audio.
  const offset = Number(lrc.match(/^\[offset\s*:\s*([+-]?\d+)\]/im)?.[1] ?? 0);
  const stamp = /\[(\d+):([0-5]\d)(?:[.:](\d{1,3}))?\]/g;
  const byTime = new Map();
  for (const raw of lrc.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line.startsWith('[')) continue;
    const tags = [...line.matchAll(stamp)];
    if (tags.length === 0 || tags[0].index !== 0) continue;
    const last = tags.at(-1);
    const text = line.slice(last.index + last[0].length).trim();
    for (const [, min, sec, fraction = ''] of tags) {
      const start = Math.max(0, Number(min)*60_000 + Number(sec)*1_000 + Number(fraction.padEnd(3, '0')) - offset);
      if (!byTime.has(start)) byTime.set(start, new Set());
      if (text && !/^(作词|作曲|制作人)\s*[:：]/.test(text)) byTime.get(start).add(text);
    }
  }
  const rows = [...byTime.entries()].sort(([a], [b]) => a - b);
  return rows.flatMap(([start, lines], i) => {
    if (!lines.size) return [];
    const end = i + 1 < rows.length ? Math.min(start + 7_000, rows[i + 1][0]) : start + 3_300;
    return [{start, end, text: [...lines].join('\n')}];
  });
}

function timestamp(ms) {
  const clock = [Math.floor(ms / 3_600_000), Math.floor(ms / 60_000) % 60, Math.floor(ms / 1_000) % 60];
  return clock.map(n => String(n).padStart(2, '0')).join(':') + ',' + String(ms % 1_000).padStart(3, '0');
}

try {
  const {values: {output, help}} = parseArgs({options: {output: {type:'string'}, help: {type:'boolean', short:'h'}}});
  if (help) {
    console.log('node scripts/download_srt.mjs [--output 字幕文件.srt]');
  } else {
    const file = output ? resolve(output) : fileURLToPath(new URL(`../lyric/${stem}.srt`, import.meta.url));
    const cues = cuesFromLrc(downloadLyrics().lrc.lyric);
    if (!cues.length) throw Error('没有可导出的歌词行。');
    const srt = cues.map(({start, end, text}, i) => `${i + 1}\n${timestamp(start)} --> ${timestamp(end)}\n${text}\n`).join('\n');
    mkdirSync(dirname(file), {recursive:true});
    atomic(file, srt);
    console.log(`已导出 ${cues.length} 条字幕：${file}`);
  }
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
