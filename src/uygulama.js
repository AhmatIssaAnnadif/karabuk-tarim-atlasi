const el=id=>document.getElementById(id);
const num=(v,d=0)=>v.toLocaleString("tr-TR",{minimumFractionDigits:d,maximumFractionDigits:d});
const {places,pairs}=data;
const count=key=>places.reduce((a,p)=>a+p[key],0);
const total=count("toplam_da"), unused=count("ekilmeyen_da"), rate=100*unused/total;
const sorted=[...places].sort((a,b)=>b.oran-a.oran);
el("total").textContent=num(total)+" da";
el("unused").textContent=num(unused)+" da";
el("share").textContent="%"+num(rate,2);
el("maximum").textContent=num(pairs[0].fark_pp,2)+" puan";
for(const p of places)el("selected").add(new Option(p.ilce,p.kod));
function choose(code){
  const p=places.find(v=>v.kod===code);
  el("selected").value=code;
  document.querySelectorAll(".ilce").forEach(node=>{
    node.classList.toggle("active",node.dataset.id===code);
    node.setAttribute("aria-pressed",String(node.dataset.id===code));
  });
  el("rate").textContent="%"+num(p.oran,2);
  el("comp").textContent="İl oranının "+num(Math.abs(p.oran-rate),2)+" puan "+(p.oran>=rate?"üstünde":"altında");
  const parts=[["Nadas hariç ekim",p.ekim_da-p.nadas_da,"#228365"],["Nadas",p.nadas_da,"#c3a44c"],["Ekilmeyen",p.ekilmeyen_da,"#b5512c"]];
  el("ratio").innerHTML=parts.map(([name,v,c])=>'<span style="background:'+c+';width:'+v*100/p.toplam_da+'%"></span>').join("");
  el("parts").innerHTML=parts.map(([name,v,c])=>'<div class="part"><span><i style="background:'+c+'"></i>'+name+'</span><b>'+num(v)+' da</b></div>').join("");
  const adj=pairs.filter(q=>q.a===code||q.b===code);
  el("neighbor").textContent="Komşuları — "+adj.map(q=>q.a===code?q.ilce_b:q.ilce_a).join(", ")+".";
  el("table").innerHTML=sorted.map(r=>'<tr class="'+(r.kod===code?'pick':'')+'"><td><button data-go="'+r.kod+'">'+r.ilce+'</button></td><td>'+num(r.toplam_da)+'</td><td>'+num(r.ekim_da-r.nadas_da)+'</td><td>'+num(r.nadas_da)+'</td><td>'+num(r.ekilmeyen_da)+'</td><td>%'+num(r.oran,2)+'</td></tr>').join("");
  document.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>{choose(b.dataset.go);el("selected").scrollIntoView({block:"center"});});
}
function filter(){
  const t=+el("threshold").value;
  el("thresholdText").textContent=t+" puan";
  document.querySelectorAll(".sinir").forEach(n=>n.setAttribute("display",pairs[+n.dataset.idx].fark_pp>=t?"inline":"none"));
  const picked=pairs.filter(q=>q.fark_pp>=t);
  el("list").innerHTML="<strong>"+picked.length+" / "+pairs.length+" komşu çift</strong>"+picked.map(q=>'<div class="line"><span>'+q.ilce_a+' – '+q.ilce_b+'</span><b>'+num(q.fark_pp,2)+' puan</b></div>').join("");
}
el("selected").onchange=e=>choose(e.target.value);
el("threshold").oninput=filter;
document.querySelectorAll(".ilce").forEach(n=>{
  n.onclick=()=>choose(n.dataset.id);
  n.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();choose(n.dataset.id);}};
});
el("reset").onclick=()=>{el("threshold").value=40;choose("YEN");filter();};
el("download").onclick=()=>{
  const rows=[["İlçe","Toplam_da","Nadas_hariç_ekim_da","Nadas_da","Ekilmeyen_da","Oran_yüzde"],...sorted.map(p=>[p.ilce,p.toplam_da,p.ekim_da-p.nadas_da,p.nadas_da,p.ekilmeyen_da,num(p.oran,2)])];
  const a=document.createElement("a");
  a.href=URL.createObjectURL(new Blob(["\ufeff"+rows.map(r=>r.join(";")).join("\r\n")],{type:"text/csv;charset=utf-8"}));
  a.download="karabuk-tarim.csv";a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
};
el("reset").onclick();
