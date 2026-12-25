/* Menu à trois points et aide : les mêmes sur chaque page de Science & Pêche (24-25/12/2026).
   SP.poser({page:"debits",dans:élément,aide:{fr:[présentation,rubriques],en:[…]}}) met le bouton dans « dans », à appeler AVANT que la page
   branche ses boutons de langue : le menu contient des boutons [data-l] (et [data-lang]) que la page gère comme avant.
   La langue affichée suit <html lang>. Une langue n'entre dans LANGUES que quand toutes les pages existent dans cette langue. */
const SP=(()=>{
const LANGUES=[["fr","Français"],["en","English"]];
const H="https://htmlpreview.github.io/?https://github.com/clem-tried-it/Guide-peche/blob/",A="https://claude.ai/artifact/";
const PAGES={accueil:A+"Vw8BhLYt3vxieQBn7j9TKt",carte:A+"KSCRcUrtqh6tEjPUVLUvFb",namur:A+"RsBfkHDnHRJpjii7AioagA",sambre:A+"WfHTcYe6B44iWXphfpzYyg",canaux:A+"NKBsgPz75KMVjkNFXrnPd4",blaton:A+"JANovS4nXkvSutvXvvr3b4",
 debits:H+"debits/debits.html",roadbook:H+"debits/roadbook.html",filon:H+"debits/filon.html",manuel:H+"debits/manuel.html",legislation:H+"debits/legislation.html",demande:H+"formulaire/demande-spot.html"};
const M={fr:{menu:"Menu",langue:"Langue",aide:"Aide",aideS:"Cette page",manuel:"Manuel d’utilisation",manuelS:"Toutes les pages",loi:"Législation",loiS:"Ce qui est permis aujourd’hui",ici:"Vous y êtes",fermer:"Fermer"},
 en:{menu:"Menu",langue:"Language",aide:"Help",aideS:"This page",manuel:"User manual",manuelS:"Every page",loi:"Regulations",loiS:"What is allowed today",ici:"You are here",fermer:"Close"}};
const l=()=>M[document.documentElement.lang]?document.documentElement.lang:"fr",adresse=(k,voir)=>PAGES[k]+(PAGES[k].startsWith(H)?"#lang="+l()+(voir?"&voir="+voir:""):"");
const el=(n,o,...c)=>{const e=document.createElement(n);for(const k in o||{}){const v=o[k];if(v==null||v===false)continue;if(k==="class")e.className=v;else if(k.startsWith("on"))e.addEventListener(k.slice(2),v);else e.setAttribute(k,v===true?"":v)}e.append(...c.flat(3).filter(x=>x!=null&&x!==false&&x!==""));return e};
/* espaces insécables : ponctuation française, milliers, unités */
const fin=s=>(l()==="fr"?s.replace(/ ([:;?!»%])/g,"\u00a0$1").replace(/« /g,"«\u00a0").replace(/(\d) (\d{3})\b/g,"$1\u00a0$2").replace(/(\d) h( (?=\d))?/g,(m,a,b)=>a+"\u00a0h"+(b?"\u00a0":"")):s).replace(/(\d) (cm|m³\/s|m²|m|min|km)(?![\wÀ-ÿ])/g,"$1\u00a0$2");
/* **gras**, [[rubrique|mots]], [[>page|mots]] ; aller(id) ouvre une rubrique si elle est là, sinon le manuel l'ouvre */
const riche=(s,o)=>{const r=[];let i=0;for(const m of s.matchAll(/\*\*(.+?)\*\*|\[\[(.+?)\|(.+?)\]\]/g)){r.push(fin(s.slice(i,m.index)));i=m.index+m[0].length;const lien=h=>el("a",{class:o.lien,href:h,target:"_blank",rel:"noopener"},fin(m[3]));
 r.push(m[1]!=null?el("b",null,fin(m[1])):m[2][0]===">"?lien(adresse(m[2].slice(1))):o.la(m[2])?el("button",{type:"button",class:o.lien,onclick:()=>o.aller(m[2])},fin(m[3])):lien(adresse("manuel",m[2])))}r.push(fin(s.slice(i)));return r};
const bloc=(c,o)=>typeof c==="string"?el("p",null,riche(c,o)):c.h?el("h4",null,fin(c.h)):c.l?el("ul",null,c.l.map(x=>el("li",null,riche(x,o)))):c.n?el("ol",null,c.n.map(x=>el("li",null,riche(x,o)))):c.t?el("table",null,el("thead",null,el("tr",null,c.t[0].map(x=>el("th",{scope:"col"},fin(x))))),el("tbody",null,c.t.slice(1).map(r=>el("tr",null,r.map(x=>el("td",null,riche(x,o))))))):null;
const svg=(t,d)=>{const e=el("span",{"aria-hidden":"true",style:"display:block"});e.innerHTML='<svg width="'+t+'" height="'+t+'" viewBox="0 0 24 24">'+d+"</svg>";return e.firstChild};
function poser({page,dans,aide,ouvrirAide}){
 let volet=null,voile=null,feuille=null;const b=el("button",{type:"button",class:"sp-points","aria-haspopup":"true","aria-expanded":"false"},svg(26,'<g fill="currentColor"><circle cx="5" cy="12" r="2.100"/><circle cx="12" cy="12" r="2.100"/><circle cx="19" cy="12" r="2.100"/></g>'));
 dans.replaceChildren(b);dans.removeAttribute("role");dans.removeAttribute("aria-label");
 voile=el("div",{class:"sp-voile",hidden:true,onclick:()=>fermer()});volet=el("div",{class:"sp-volet",hidden:true});
 const lgs=el("div",{class:"sp-lgs",role:"group"},LANGUES.map(([k,n])=>el("button",{type:"button","data-l":k,"data-lang":k,lang:k,"aria-label":n},k.toUpperCase()))),liens=el("div");volet.append(lgs,liens);document.body.append(voile,volet);lgs.addEventListener("click",e=>{if(e.target.closest("button"))setTimeout(()=>fermer(),0)});
 const ligne=(k,cible)=>{const t=M[l()],ici=page===cible;return ici?el("p",{class:"sp-li","aria-current":"page"},el("b",null,t[k]),el("span",null,t.ici)):cible?el("a",{class:"sp-li",href:adresse(cible),target:"_blank",rel:"noopener",onclick:()=>setTimeout(fermer,0)},el("b",null,t[k]),el("span",null,t[k+"S"])):el("button",{type:"button",class:"sp-li",onclick:()=>{fermer();(ouvrirAide||montrer)()}},el("b",null,t[k]),el("span",null,t[k+"S"]))};
 const maj=()=>{const t=M[l()];b.setAttribute("aria-label",t.menu);volet.setAttribute("aria-label",t.menu);volet.setAttribute("role","dialog");lgs.setAttribute("aria-label",t.langue);for(const x of lgs.children)x.setAttribute("aria-pressed",String(x.dataset.l===l()));liens.replaceChildren(ligne("aide"),ligne("manuel","manuel"),ligne("loi","legislation"));liens.querySelectorAll("p").forEach(p=>p.style.margin="0");if(feuille&&feuille.open)remplir()};
 const ouvert=()=>!volet.hidden,ouvrir=()=>{const r=b.getBoundingClientRect();volet.style.top=Math.round(r.bottom+2)+"px";volet.style.right=Math.max(10,Math.round(document.documentElement.clientWidth-r.right+2))+"px";voile.hidden=volet.hidden=false;b.setAttribute("aria-expanded","true")};
 function fermer(retour){if(volet.hidden)return;voile.hidden=volet.hidden=true;b.setAttribute("aria-expanded","false");if(retour)b.focus({preventScroll:true})}
 b.addEventListener("click",e=>{e.stopPropagation();ouvert()?fermer():ouvrir()});document.addEventListener("keydown",e=>{if(e.key==="Escape"&&ouvert()){e.stopPropagation();fermer(true)}},true);addEventListener("resize",()=>fermer());
 /* la feuille d'aide : la présentation de la page, ses rubriques repliées, puis le manuel complet */
 const ouvertes=new Set();
 function remplir(){const t=M[l()],[dit,rub]=aide[l()]||aide.fr,ids=new Set(rub.map(r=>r[0])),corps=feuille.lastChild,o={lien:"sp-lien",la:x=>ids.has(x),aller:x=>{const d=corps.querySelector('[data-r="'+x+'"]');d.open=true;d.scrollIntoView({block:"start"})}};
  feuille.setAttribute("aria-label",t.aide);feuille.querySelector("h2").textContent=t.aide;feuille.querySelector(".sp-ferme").setAttribute("aria-label",t.fermer);
  corps.replaceChildren(...[dit&&el("p",{class:"sp-dit"},riche(dit,o)),...rub.map(([id,ti,c])=>{const d=el("details",{class:"sp-rub","data-r":id,open:ouvertes.has(id)},el("summary",null,el("h3",null,fin(ti))),el("div",{class:"sp-texte"},c.map(x=>bloc(x,o))));d.addEventListener("toggle",()=>d.open?ouvertes.add(id):ouvertes.delete(id));return d}),page!=="manuel"&&el("a",{class:"sp-suite",href:adresse("manuel"),target:"_blank",rel:"noopener"},t.manuel)].filter(Boolean))}
 function montrer(id){if(!feuille){feuille=el("dialog",{class:"sp-aide",onclick:e=>{if(e.target===feuille)feuille.close()}},el("div",{class:"sp-tete"},el("h2"),el("button",{type:"button",class:"sp-ferme",onclick:()=>feuille.close()},svg(22,'<path d="M4 4l16 16M20 4L4 20" fill="none" stroke="currentColor" stroke-width="2.400" stroke-linecap="round"/>'))),el("div",{class:"sp-corps"}));feuille.addEventListener("close",()=>{document.documentElement.style.overflow="";b.focus({preventScroll:true})});document.body.append(feuille)}
  remplir();feuille.showModal();document.documentElement.style.overflow="hidden";feuille.lastChild.scrollTop=0;if(typeof id==="string"){const d=feuille.querySelector('[data-r="'+id+'"]');if(d){d.open=true;d.scrollIntoView({block:"start"})}}}
 new MutationObserver(maj).observe(document.documentElement,{attributes:true,attributeFilter:["lang"]});maj();
 return{aide:montrer,fermer,bouton:b}}
return{poser,adresse,el,fin,riche,bloc,PAGES}})();
