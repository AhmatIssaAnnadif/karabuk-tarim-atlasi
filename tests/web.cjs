// Tarayıcı arayüz mantığı için basit DOM taklidi.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const html=fs.readFileSync(require('node:path').join(__dirname,'../index.html'),'utf8');
const els={};
const borders=[...html.matchAll(/data-idx="(\d+)"/g)].map(m=>({dataset:{idx:m[1]},setAttribute(key,val){this[key]=val;}}));
const ctx=vm.createContext({Option:class{},document:{
  getElementById(id){assert.ok(html.includes('id="'+id+'"'));return els[id]??={add(){}};},
  querySelectorAll(q){return q==='.sinir'?borders:[];}
}});
vm.runInContext(html.split('<script>')[1].split('</script>')[0],ctx);
assert.equal(els.share.textContent,'%35,30');
assert.equal(els.rate.textContent,'%94,16');
els.selected.onchange({target:{value:'ESK'}});
assert.equal(els.rate.textContent,'%8,46');
for (const [t,k] of [[0,8],[30,4],[40,3],[45,2],[50,1],[90,0]]){
 els.threshold.value=t;els.threshold.oninput();
 assert.equal(borders.filter(x=>x.display==='inline').length,k);
 assert.ok(els.list.innerHTML.includes(k+' / 8'));
}
console.log("İl oranı, ilçe seçimi ve altı eşik senaryosu doğrulandı.");
