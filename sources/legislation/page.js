/* Législation : l'état du jour dans les trois zones, puis les rubriques. Dates et soleil : mêmes fonctions que le Roadbook (moteur.js). */
{
const $=i=>document.getElementById(i),el=(n,o,...c)=>{const e=document.createElement(n);for(const k in o||{}){const v=o[k];if(v==null||v===false)continue;if(k==="class")e.className=v;else if(k.startsWith("on"))e.addEventListener(k.slice(2),v);else e.setAttribute(k,v===true?"":v)}e.append(...c.flat(3).filter(x=>x!=null&&x!==false&&x!==""));return e};
let l=null;try{l=(location.hash.match(/\blang=(fr|en)\b/)||[])[1]||null;if(l)localStorage.setItem("langue",l);else l=localStorage.getItem("langue")}catch(e){}if(!T[l])l=/^fr/i.test(navigator.language||"fr")?"fr":"en";
let t=T[l],z="c",jour=null;const auj=()=>jourDe(Date.now()),leJour=()=>jour||auj();
const dit=(d,o)=>new Intl.DateTimeFormat(t.loc,{timeZone:"UTC",...o}).format(new Date(d+"T12:00:00Z")).replace(/\b1 (?=(janv|févr|mars|avr|mai|juin|juil|août|sept|oct|nov|déc))/,"1er "),maj=s=>s.charAt(0).toUpperCase()+s.slice(1),hm=m=>String(Math.floor(m/60)).padStart(2,"0")+":"+String(m%60).padStart(2,"0");
/* Périodes : [mois-jour de début, état, note], pour chaque zone et chaque rang. M = premier samedi de mars, J = premier samedi de juin. o ouvert, l avec une limite, f fermé. */
const G2=[["01-01","o"],["02-01","f"],["J","o"]],TOUT=[["01-01","o"]],HIVER=[["01-01","o"],["M","f"],["J","o"]],VIVES=[["01-01","f"],["J","o"],["10-01","f"]];
const P={
 c:{sp:G2,br:[["01-01","l","relacher"],["02-01","f"],["J","l","relacher"]],si:TOUT,le:[["01-01","o"],["02-01","f","mouche"],["J","o"]],tr:[["01-01","l","lacs"],["02-01","f"],["M","o"],["10-01","l","lacs"]],ca:TOUT,ba:G2},
 m:{sp:G2,br:G2,si:HIVER,le:[["01-01","o"],["02-01","f"],["M","l","sept"],["J","o"]],tr:[["01-01","f"],["M","o"],["10-01","f"]],ca:HIVER,ba:G2},
 v:{sp:VIVES,br:[["01-01","f"],["M","l","relacher"],["J","o"],["10-01","f"]],si:VIVES,le:[["01-01","f"],["M","o"],["10-01","f"]],tr:[["01-01","f"],["M","o"],["10-01","f"]],ca:VIVES,ba:VIVES}};
const debut=(c,y)=>c==="M"?samedi1(y,3):c==="J"?samedi1(y,6):y+"-"+c;
const etat=(zo,r,d)=>{const y=+d.slice(0,4);let e=null;for(const p of P[zo][r])if(debut(p[0],y)<=d)e=p;return[e[1],e[2]||""]};
/* dernier jour de l'état en cours, ou null s'il dure toute l'année */
const jusque=(zo,r,d)=>{const a=etat(zo,r,d).join();let q=d;for(let i=0;i<370;i++){const n=plusJours(q,1);if(etat(zo,r,n).join()!==a)return q;q=n}return null};
const phrase=(zo,r,d)=>{const[e,n]=etat(zo,r,d),j=jusque(zo,r,d),E=t.etat,le=r==="le";return(e==="f"?(le?E.lf:E.f):le?E.lo:E.o)+" "+(j?E.jusque(dit(j,{day:"numeric",month:"long"})):E.an)+(n?", "+E[n]:"")};
const rang=(d,y)=>(Date.parse(d)-Date.parse(y+"-01-01"))/864e5/((Date.parse((y+1)+"-01-01")-Date.parse(y+"-01-01"))/864e5)*100;
function aujourdhui(){const d=leJour(),s=legal(d),y=+d.slice(0,4);
 $("date").textContent=maj(dit(d,{weekday:"long",day:"numeric",month:"long",...(y!==+auj().slice(0,4)?{year:"numeric"}:{})}));$("heures").replaceChildren(el("span",{class:"aide"},t.heures),el("b",null,hm(s.de)+" "+t.a+" "+hm(s.a)),el("span",{class:"aide"},t.hAide));
 $("choixT").textContent=t.autre;const i=$("choixD");i.value=d;i.setAttribute("aria-label",t.autre);$("retour").hidden=!jour||jour===auj();$("retour").textContent=t.retour;
 $("zones").replaceChildren(...["c","m","v"].map(k=>el("button",{type:"button",role:"radio","aria-checked":String(z===k),onclick:()=>{z=k;aujourdhui()}},t.zones[k])));$("ou").textContent=t.ou[z];
 $("mois").replaceChildren(...[...t.mois].map(m=>el("span",null,m)));
 $("lignes").replaceChildren(...Object.keys(t.rangs).map(r=>{const e=etat(z,r,d)[0],b=el("span",{class:"barre","aria-hidden":"true"}),L=P[z][r].map(p=>[debut(p[0],y),p[1]]);L.forEach((p,k)=>{if(p[1]==="f")return;const a=rang(p[0],y),f=k+1<L.length?rang(L[k+1][0],y):100;b.append(el("i",{class:p[1],style:"left:"+a.toFixed(2)+"%;width:"+(f-a).toFixed(2)+"%"}))});b.append(el("i",{class:"j",style:"left:"+rang(d,y).toFixed(2)+"%"}));return el("li",{"data-e":e},el("p",null,el("b",null,t.rangs[r]),el("span",null,phrase(z,r,d))),b)}));
 $("legende").replaceChildren(...["o","l","f"].map(k=>el("span",null,el("i",{style:"background:"+{o:"#a9d6e6",l:"#e3c793",f:"#3a342b"}[k]}),t.leg[k])));
 $("perime").hidden=d<="2027-12-31";$("perime").textContent=t.perime}
/* **gras**, et les espaces insécables du français et des unités */
const fin=s=>(l==="fr"?s.replace(/ ([:;?!»])/g,"\u00a0$1").replace(/« /g,"«\u00a0"):s).replace(/(\d) (cm|m|€|h|min|km)\b/g,"$1\u00a0$2").replace(/(\d) €/g,"$1\u00a0€");
const gras=s=>fin(s).split("**").map((x,i)=>i%2?el("b",null,x):x);
const lien=(txt,k,cl)=>el("a",{class:cl,href:LIENS[k],target:"_blank",rel:"noopener"},txt);
const bloc=c=>typeof c==="string"?el("p",null,gras(c)):c.h?el("h4",null,c.h):c.l?el("ul",null,c.l.map(x=>el("li",null,gras(x)))):c.b?el("div",{class:"picto"},c.b.map(([x,k])=>lien(x,k,"btn"))):el("table",null,el("thead",null,el("tr",null,c.t[0].map(x=>el("th",{scope:"col"},x)))),el("tbody",null,c.t.slice(1).map(r=>el("tr",null,r.map(x=>el("td",null,gras(x)))))));
const ouvertes=new Set(["tailles"]);
function rubriques(){$("rubriques").replaceChildren(...t.rub.map(([id,ti,c])=>{const d=el("details",{class:"rub",id:"r-"+id,open:ouvertes.has(id)},el("summary",null,el("h3",null,ti)),el("div",{class:"texte"},c.map(bloc)));d.addEventListener("toggle",()=>d.open?ouvertes.add(id):ouvertes.delete(id));return d}))}
function langue(x){l=x;t=T[x];document.documentElement.lang=x;document.title=t.titre+" · Science & Pêche";$("titre").textContent=t.titre;$("sous").textContent=t.sous;document.querySelectorAll("[data-l]").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.l===x)));
 rubriques();aujourdhui();$("pied").replaceChildren(el("p",null,t.pied[0]),el("p",null,t.pied[1],t.src.flatMap(([x,k],i)=>[i?", ":"",lien(x,k)]),t.pied[2]))}
document.querySelectorAll("[data-l]").forEach(b=>b.onclick=()=>{try{localStorage.setItem("langue",b.dataset.l)}catch(e){}langue(b.dataset.l)});
$("choixD").onchange=e=>{jour=/^\d{4}-\d\d-\d\d$/.test(e.target.value)?e.target.value:null;aujourdhui()};$("retour").onclick=()=>{jour=null;aujourdhui()};
/* #voir=darses ouvre une rubrique ; htmlpreview sert la page avec une balise <base>, les ancres ordinaires n'y marchent pas */
const voir=()=>{const m=location.hash.match(/\bvoir=([a-z]+)/),d=m&&$("r-"+m[1]);if(d){d.open=true;requestAnimationFrame(()=>d.scrollIntoView({block:"start"}))}};
langue(l);voir();addEventListener("hashchange",voir);
document.addEventListener("visibilitychange",()=>{if(!document.hidden&&!jour)aujourdhui()});
}
