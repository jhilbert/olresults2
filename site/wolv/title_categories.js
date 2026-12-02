/* Normalize equivalent labels only; never merge distinct age boundaries. */
(function(root){
 function normalize(value){
  const raw=String(value||'').trim().replace(/[–—−]/g,'-').replace(/\s+/g,' ');
  let m=raw.match(/^([DH])\s*(?:bis\s*|-\s*)(\d+)$/i);
  if(m)return `${m[1].toUpperCase()}-${m[2]}`;
  m=raw.match(/^([DH])\s*(\d+)\s*(?:bis|-)\s*(\d+)$/i);
  if(m)return `${m[1].toUpperCase()}${m[2]}-${m[3]}`;
  m=raw.match(/^([DH])\s*(?:ab\s*)?(\d+)\s*-?$/i);
  if(m){const n=Number(m[2]); if([12,14,16,18].includes(n))return `${m[1].toUpperCase()}-${n}`; if(n>=35)return `${m[1].toUpperCase()}${n}-`; return `${m[1].toUpperCase()}${n}${/\-\s*$|\bab\s/i.test(raw)?'-':''}`;}
  if(/^(?:DH|DAHE)\s*-?\s*12$/i.test(raw)||/^(?:Damen|D)\s*(?:und|\+)\s*(?:Herren|H)\s*-?\s*12$/i.test(raw))return 'DH-12';
  return raw;
 }
 root.WolvTitleCategories={normalize};if(typeof module!=='undefined')module.exports={normalize};
})(typeof globalThis==='undefined'?this:globalThis);
