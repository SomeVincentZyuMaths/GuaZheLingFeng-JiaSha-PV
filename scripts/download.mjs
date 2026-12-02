// Node 22+; run from any directory: node scripts/download.mjs
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {existsSync, mkdirSync, readFileSync, renameSync, rmSync, writeFileSync} from 'node:fs';
const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const id = 2021168514, title = '袈裟', artist = '卦者灵风', stem = artist + ' - ' + title;
const host = 'https://music.163.com', curl = process.platform === 'win32' ? 'curl.exe' : 'curl';
function request(url) {
  const r = spawnSync(curl,['--fail','--silent','--show-error','--location','--retry','2','--connect-timeout','12','--max-time','75','--proto','=https','--proto-redir','=https','--user-agent','Mozilla/5.0','--referer',host+'/',url],{maxBuffer:50*1024*1024});
  if(r.error || r.status !== 0) throw Error(r.error?.message || r.stderr.toString().trim());
  return r.stdout;
}
function api(path,args) { return JSON.parse(request(host+path+'?'+new URLSearchParams(args)).toString('utf8')); }
function md5(b){return createHash('md5').update(b).digest('hex');}
function atomic(path,b,check) {
  if(existsSync(path) && Buffer.from(b).equals(readFileSync(path))) { if(check)check(path); return; }
  const tmp=path+'.'+process.pid+'.part';try{writeFileSync(tmp,b,{flag:'wx'}); if(check)check(tmp); renameSync(tmp,path);}finally{rmSync(tmp,{force:true});}
}
const rows=api('/api/search/get/web',{s:artist+' '+title,type:1,limit:8,offset:0}).result?.songs||[];
const song=rows.find(x=>x.id===id && x.name===title && x.artists.some(a=>a.name===artist));
if(!song) throw Error('网易云返回的歌曲名、歌手或 ID 不匹配。');
const ldir=join(root,'lyric'),mdir=join(root,'music');mkdirSync(ldir,{recursive:true});mkdirSync(mdir,{recursive:true});
let lyrics;
try {lyrics=api('/api/song/lyric/v1',{id,cp:'false',lv:-1,tv:-1,kv:-1,yv:-1,ytv:-1,yrv:-1});} catch {}
if(!lyrics?.lrc?.lyric)lyrics=api('/api/song/lyric',{id,lv:-1,tv:-1,kv:-1});
if(!/\[\d+:\d+\.\d+\]/.test(lyrics?.lrc?.lyric||''))throw Error('网易云未提供可用的逐行歌词。');
let src;
for(const br of [320000,192000,128000]){
 const a=api('/api/song/enhance/player/url',{ids:JSON.stringify([id]),br}).data?.[0];
 if(a?.id===id && a.url && !a.freeTrialInfo && Math.abs((a.time||song.duration)-song.duration)<1500){src=a;break;}
}
if(!src) throw Error('当前地区或账号没有可用的全曲地址。');
const url=new URL(src.url);if(!/(^|\.)music\.(126|163)\.net$/.test(url.hostname) && !/(^|\.)music\.163\.com$/.test(url.hostname)) throw Error('音源不在网易云 CDN 上。');
url.protocol='https:';
const ext=String(src.type||'mp3').toLowerCase();if(!['mp3','flac','m4a','aac'].includes(ext))throw Error('未知音频格式：'+ext);
const file=join(mdir,stem+'.'+ext);let data=existsSync(file)?readFileSync(file):null;
if(!data || !src.md5 || md5(data)!==src.md5.toLowerCase())data=request(url.href);
if((src.size && data.length!==src.size)||(src.md5&&md5(data)!==src.md5.toLowerCase()))throw Error('音频大小或 MD5 与网易云返回值不符。');
function verify(p){
 const proc=spawnSync('ffprobe',['-v','error','-show_entries','format=duration:stream=codec_type','-of','json',p],{encoding:'utf8'});
 if(proc.error||proc.status!==0)throw Error('需要 ffprobe，或下载文件无法解码。');
 const out=JSON.parse(proc.stdout);
 if(!out.streams.some(t=>t.codec_type==='audio') || Math.abs(+out.format.duration-song.duration/1000)>1.5)throw Error('音频时长与歌曲资料不符。');
}
// NCM v1 sometimes encodes the two credit rows as link-rich JSON. Turn them into
// ordinary LRC time tags so media players never display service-specific markup.
function plainLrc(text){
  return text.split(/\r?\n/).map(line=>{
    if(!line.trimStart().startsWith('{'))return line;
    try{const o=JSON.parse(line),ms=Number(o.t),value=o.c?.map(c=>c.tx||'').join('').trim();
      if(!Number.isFinite(ms)||ms<0||!value)return '';
      const z=(n,w)=>String(n).padStart(w,'0');
      return '['+z(Math.floor(ms/60000),2)+':'+z(Math.floor(ms/1000)%60,2)+'.'+z(Math.round(ms)%1000,3)+']'+value;
    }catch{return '';}
  }).filter(s=>s.trim()).join('\n')+'\n';
}
atomic(file,data,verify);atomic(join(ldir,stem+'.lrc'),plainLrc(lyrics.lrc.lyric));
if(/\[\d+,\d+\]/.test(lyrics.yrc?.lyric||''))atomic(join(ldir,stem+'.yrc'),lyrics.yrc.lyric.trimEnd()+'\n');
console.log(artist+'《'+title+'》 | ID '+id+' | '+src.br/1000+' kb/s | '+song.duration/1000+' s | MD5 '+md5(data));console.log(file);console.log(join(ldir,stem+'.lrc'));
