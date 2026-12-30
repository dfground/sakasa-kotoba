// 言葉データの確認。実行: node tests/words.test.js
const assert=require('assert');
const {WORDS,LV,rev,kana,wordsOf}=require('../app/src/main/assets/words.js');
assert.equal(rev('さんにんでかんがえよう'),'うよえがんかでんにんさ');
assert.equal(kana('ネコ と イヌ!'),'ねこといぬ');
for(const w of WORDS)assert(/^[ぁ-ゖー]{2,}$/.test(w.k),'ひらがな以外: '+w.k);
assert.equal(new Set(WORDS.map(w=>w.k)).size,WORDS.length,'重複あり');
for(let n=0;n<7;n++){const c=wordsOf(n);assert(c.length>=15,LV[n][0]+' が少ない');console.log(LV[n][0],c.length)}
