// 言葉データの確認。実行: node tests/words.test.js
const assert=require('assert');
const {WORDS,LV,OWN,rev,kana,wordsOf}=require('../app/src/main/assets/words.js');
assert.equal(rev('さんにんでかんがえよう'),'うよえがんかでんにんさ');
assert.equal(kana('ネコ と イヌ!'),'ねこといぬ');
for(const w of WORDS)assert(/^[あ-んゔ]{5,}$/.test(w.k)&&!/[ゃゅょっぁぃぅぇぉ]/.test(w.k),'ひらがな5文字以上でないか、声に出せない文字がある: '+w.k);
for(const w of WORDS)assert(/[一-龥]/.test(w.j)&&!w.j.includes('明日'),'漢字がないか、読みが決まらない: '+w.k);
assert.equal(new Set(WORDS.map(w=>w.k)).size,WORDS.length,'重複あり');
for(let n=0;n<OWN;n++){const c=wordsOf(n);assert(c.length>=20,LV[n][0]+' が少ない');console.log(LV[n][0],c.length)}
