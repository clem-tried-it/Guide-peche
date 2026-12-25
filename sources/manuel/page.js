/* Manuel d'utilisation : parties en bandeaux, rubriques repliées, recherche, captures. IMG (deux adresses pour les captures) et BANDES sont remplis par assembler.py. Les textes se dessinent comme ceux de l'Aide (SP.riche et SP.bloc, commun/menu.js). */
{
const $=i=>document.getElementById(i),{el,fin,adresse}=SP;   /* menu.js : éléments, espaces insécables, adresses des pages */
const T={fr:FR,en:EN};
/* La langue : celle que demande le lien (#lang=en), sinon celle déjà choisie sur une de ces pages, sinon celle du téléphone. */
let l=null;try{l=(location.hash.match(/\blang=(fr|en)\b/)||[])[1]||null;if(l)localStorage.setItem("langue",l);else l=localStorage.getItem("langue")}catch(e){}if(!T[l])l=/^fr/i.test(navigator.language||"fr")?"fr":"en";
let t=T[l];document.documentElement.lang=l;
const O={lien:"lien",la:id=>t.parties.some(p=>p.id===id||(p.r||[]).some(r=>r[0]===id)),aller:id=>aller(id)},riche=s=>SP.riche(s,O);
/* une capture : chargée à l'ouverture de sa rubrique ; si la première adresse ne répond pas, la seconde ; sinon le texte reste seul */
const vue=c=>{const f=c.img+"-"+l+".webp",i=el("img",{src:IMG[0]+f,width:640,height:1248,alt:""}),v=el("figure",{class:"vue"},el("button",{type:"button","aria-label":t.agrandir+(l==="fr"?" : ":": ")+c.a,onclick:()=>{$("grandi").src=i.src;$("grandi").alt=c.a;$("grand").showModal();$("grand").scrollTop=0}},i),el("figcaption",{class:"note"},fin(c.a)));
 let k=0;i.onerror=()=>{if(++k<IMG.length)i.src=IMG[k]+f;else v.remove()};return v};
const bloc=c=>c.img?vue(c):SP.bloc(c,O);
/* sur un téléphone, la capture vient après le premier paragraphe */
const large=matchMedia("(min-width:760px)"),ranger=c=>{const i=c.findIndex(x=>x.img);if(i<0)return c;const r=c.slice(),v=r.splice(i,1)[0];r.splice(large.matches||typeof r[0]!=="string"?0:1,0,v);return r};
const ouvertes=new Set();
/* une rubrique : son contenu n'est construit qu'au premier toucher */
const rubrique=([id,ti,,c],ici)=>{const d=el("details",{class:"rub",id:ici&&"r-"+id,open:ici?ouvertes.has(id):false},el("summary",null,el("h3",null,fin(ti)))),remplir=()=>{if(d.children.length<2)d.append(el("div",{class:"texte"},ranger(c).map(bloc)))};
 if(d.open)remplir();d.querySelector("summary").addEventListener("click",remplir);d.addEventListener("toggle",()=>{if(d.open)remplir();if(ici)d.open?ouvertes.add(id):ouvertes.delete(id)});d.remplir=remplir;return d};
const bandeau=(n,p,o)=>el(n,{class:"bandeau",...o},el("img",{src:BANDES[p.id],width:1000,height:270,alt:""}),el("div",null,el("p",null,fin(p.s)),el("h2",null,p.t)));
function parties(){$("parties").replaceChildren(...t.parties.map(p=>{if(!p.r)return bandeau("a",p,{href:adresse(p.page)});
 const d=el("details",{class:"partie",id:"p-"+p.id,open:ouvertes.has(p.id)},bandeau("summary",p),p.d&&el("div",{class:"intro"},el("p",null,riche(p.d)),p.page&&el("a",{class:"ouvrir",href:adresse(p.page)},t.ouvrir)),p.r.map(r=>rubrique(r,true)));d.addEventListener("toggle",()=>d.open?ouvertes.add(p.id):ouvertes.delete(p.id));return d}))}
/* aller à une partie ou à une rubrique */
function aller(id,arrivee){const p=t.parties.find(p=>p.id===id||(p.r||[]).some(r=>r[0]===id));if(!p||!p.r)return false;if($("q").value){$("q").value="";chercher()}
 $("p-"+p.id).open=true;let c=$("p-"+p.id);if(p.id!==id){c=$("r-"+id);c.remplir();c.open=true}requestAnimationFrame(()=>{c.scrollIntoView({block:"start"});if(!arrivee)c.querySelector("summary").focus({preventScroll:true})});return true}
/* --- la recherche : tous les mots, dans les titres d'abord, puis dans les textes --- */
const norme=s=>s.normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[’']/g," ").replace(/œ/g,"oe").toLowerCase(),plat=c=>typeof c==="string"?c:[c.h,c.a,...(c.l||[]),...(c.n||[]),...(c.t||[]).flat()].filter(Boolean).join(" ");
const INDEX={},index=()=>INDEX[l]||(INDEX[l]=t.parties.flatMap(p=>(p.r||[]).map((r,i)=>({p,r,a:norme(r[1]+" "+r[2]),b:norme(p.t+" "+(i?"":p.s+" "+(p.d||"")+" ")+r[3].map(plat).join(" ").replace(/\*\*|\{\{\w+\}\}|\[\[.+?\||\]\]/g,""))}))));
function chercher(){const m=norme($("q").value).split(/[^a-z0-9³²/]+/).filter(x=>x.length>1),on=m.length>0;$("effacer").hidden=!$("q").value;$("tout").hidden=on;$("trouve").hidden=!on;if(!on){$("combien").textContent="";return}
 const debut=(s,x)=>(" "+s).includes(" "+x),R=index().map(o=>({...o,n:m.every(x=>debut(o.a,x)||debut(o.b,x))?m.reduce((s,x)=>s+(debut(o.a,x)?3:1),0):0})).filter(o=>o.n),max=Math.max(0,...R.map(o=>o.n)),bons=R.length>9?R.filter(o=>o.n>=max):R,L=(bons.length?bons:R).slice(0,16);
 $("combien").textContent=L.length?t.trouve(L.length):"";
 const g=new Map();for(const o of L)g.set(o.p,[...(g.get(o.p)||[]),o.r]);
 $("trouve").replaceChildren(...L.length?[...g].flatMap(([p,r])=>[el("h2",null,p.t),...r.map(x=>rubrique(x,false))]):[el("p",{class:"rien"},fin(t.rien))]);if(L.length===1){const d=$("trouve").querySelector("details");d.remplir();d.open=true}}
function langue(x){l=x;t=T[x];document.documentElement.lang=x;document.title=t.titre+" · Science & Pêche";$("titre").textContent=t.titre;$("sous").textContent=t.sous;$("signe").replaceChildren(...t.signe.flatMap((x,i)=>[i?el("i",null," · "):"",el("span",null,x)]));$("q").placeholder=t.ex;$("q").setAttribute("aria-label",t.cherche);$("effacer").setAttribute("aria-label",t.effacer);$("fermer").setAttribute("aria-label",t.fermer);
 document.querySelectorAll("[data-l]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.l===x)));parties();chercher();
 $("veuxT").textContent=t.veux;$("veuxL").replaceChildren(...t.veuxL.map(([id,s])=>el("li",null,el("button",{type:"button",onclick:()=>aller(id)},fin(s)))));$("pied").textContent=t.pied}
document.querySelectorAll("[data-l]").forEach(b=>b.onclick=()=>{try{localStorage.setItem("langue",b.dataset.l)}catch(e){}langue(b.dataset.l)});
$("q").oninput=chercher;$("q").onkeydown=e=>{if(e.key==="Enter")$("q").blur();if(e.key==="Escape"){$("q").value="";chercher()}};$("effacer").onclick=()=>{$("q").value="";chercher();$("q").focus()};
$("grand").onclick=()=>$("grand").close();large.addEventListener("change",()=>langue(l));
/* #voir=carte ou #voir=fosses ; htmlpreview sert la page avec une balise <base>, les ancres ordinaires n'y marchent pas */
const voir=()=>{const m=location.hash.match(/\bvoir=(\w+)/);if(m)aller(m[1],true)};
langue(l);voir();addEventListener("hashchange",voir);
}
