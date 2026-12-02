import {spawnSync} from 'node:child_process';
import {existsSync, readFileSync, renameSync, rmSync, writeFileSync} from 'node:fs';

export const id = 2021168514, title = '袈裟', artist = '卦者灵风', stem = `${artist} - ${title}`;
const host = 'https://music.163.com', curl = process.platform === 'win32' ? 'curl.exe' : 'curl';

export function request(url) {
  const r = spawnSync(curl, ['--fail','--silent','--show-error','--location','--retry','2','--connect-timeout','12','--max-time','75','--proto','=https','--proto-redir','=https','--user-agent','Mozilla/5.0','--referer',host+'/',url], {maxBuffer: 50*1024*1024});
  if (r.error || r.status !== 0) throw Error(r.error?.message || r.stderr.toString().trim());
  return r.stdout;
}

export function api(path, args) {
  return JSON.parse(request(host + path + '?' + new URLSearchParams(args)).toString('utf8'));
}

export function downloadLyrics() {
  let lyrics;
  try {
    lyrics = api('/api/song/lyric/v1', {id, cp:'false', lv:-1, tv:-1, kv:-1, yv:-1, ytv:-1, yrv:-1});
  } catch {}
  if (!lyrics?.lrc?.lyric) lyrics = api('/api/song/lyric', {id, lv:-1, tv:-1, kv:-1});
  if (!/\[\d+:\d{2}(?:[.:]\d{1,3})?\]/.test(lyrics?.lrc?.lyric || '')) {
    throw Error('网易云未提供可用的逐行歌词。');
  }
  return lyrics;
}

export function atomic(path, data, check) {
  if (existsSync(path) && Buffer.from(data).equals(readFileSync(path))) {
    if (check) check(path);
    return;
  }
  const tmp = path + '.' + process.pid + '.part';
  writeFileSync(tmp, data, {flag:'wx'});
  try {
    if (check) check(tmp);
    renameSync(tmp, path);
  } finally {
    rmSync(tmp, {force:true});
  }
}
