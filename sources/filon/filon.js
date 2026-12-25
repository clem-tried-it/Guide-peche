/* Filon, l'hebdomadaire : la semaine se lit en direct (débits, estimations, météo, heures), le reste vient de contenu.js. */
const $=i=>document.getElementById(i),el=(t,c,...x)=>{const e=document.createElement(t);if(c)e.className=c;e.append(...x.filter(y=>y!=null&&y!==""));return e};
const PAGE="https://htmlpreview.github.io/?https://github.com/clem-tried-it/Guide-peche/blob/debits/",CARTE="https://claude.ai/artifact/KSCRcUrtqh6tEjPUVLUvFb",ADRESSE=PAGE+"filon.html";
const T={
fr:{loc:"fr-BE",titre:"Filon",num:n=>"Numéro "+n,beta:"bêta",b:{semaine:"Semaine",poste:"Poste",heure:"Heure",leurre:"Leurre",vf:"Vrai ou faux",dossier:"Dossier"},
 du:(a,b)=>"Du "+a+" au "+b,auj:"Aujourd’hui",r:{s:"la Sambre",m:"la Meuse"},n:{s:"Sambre",m:"Meuse"},et:" et ",
 e:{vite:["monte très vite","montent très vite"],debut:["se réveille","se réveillent"],monte:["monte","montent"],fort:["est forte","sont fortes"],baisse:["redescend","redescendent"],haut:["reste haute","restent hautes"]},calme:"Eau calme",basse:"Eau basse et calme",lit:"Lecture des débits…",sans:"Débits pas encore estimés",illis:"Débits illisibles pour l’instant",
 q:(s,m)=>[s&&"Sambre "+s,m&&"Meuse "+m].filter(Boolean).join(", ")+" m³/s",raf:v=>"rafales à "+v+" km/h",mm:v=>v+" mm de pluie",neige:"neige",gel:v=>v+" °C au petit matin",
 acc:{vite:r=>cap(r)+" monte très vite. Restez loin du bord.",debut:r=>"C’est maintenant : "+r+" se réveille.",monte:r=>cap(r)+" monte : c’est le moment d’y aller.",fort:r=>cap(r)+" est forte : cherchez les darses et les abris.",baisse:r=>cap(r)+" redescend.",reveil:(j,r)=>cap(j)+", "+r+" peut se réveiller.",remonte:j=>cap(j)+", elle peut remonter.",demain:"demain",dort:"L’eau dort.",lent:"Rien ne bouge cette semaine : pêchez lent, au ras du fond.",suite:"C’est un bon moment.",rien:"La semaine de pêche en Wallonie."},
 legende:(s,m)=>"Plus le lit est large, plus le débit est fort. L’eau montre le débit mesuré, puis estimé ; le sable, jusqu’où il peut aller avec l’erreur habituelle"+(s?" ("+s+" % sur la Sambre et "+m+" % sur la Meuse à sept jours)":"")+".",ancien:d=>"Débits du "+d+" : le service ne répond pas.",toucher:"Touchez un jour pour le préparer dans le Roadbook.",
 dort:"Tant que l’eau dort",monte:"Dès qu’elle monte",ici:r=>"en ce moment sur "+r,carte:"Carte",de:(a)=>"de "+a,a:b=>"à "+b,h:(h,m)=>h+"\u00a0h"+(m?"\u00a0"+String(m).padStart(2,"0"):""),
 soir:(c,f,p)=>"Cette semaine, le soleil se couche vers "+c+" et la pêche s’arrête à "+f+". Soyez en place dès "+p+", sans bruit.",ferme:(n,d)=>"Sandre, perche et brochet restent ouverts jusqu’au "+d+" : encore "+n+" jours.",ferme0:d=>"Sandre, perche et brochet sont fermés jusqu’au "+d+".",
 lire:"Lire le dossier",replier:"Replier le dossier",vrai:"Vrai",faux:"Faux",etude:"L’étude",score:"Votre score",part:"Partager ce numéro",copie:"Lien copié",autres:"À côté",liens:["Carte","Débits","Roadbook"],src:"Sources",
 sources:["Débits : SPW, relevés horaires de Landelies (Sambre) et de Chooz (Meuse). Estimations : calcul maison d’après la pluie prévue. Météo : Open-Meteo, à Charleroi. Photo aérienne : SPW, orthophotos 2026, CC BY 4.0. Formes et courants : dessins calculés, sans échelle."],
 aria:"La largeur du lit de la Sambre et de la Meuse, des trois derniers jours aux sept prochains. Les valeurs sont écrites jour par jour.",ariaH:(a,b,c,d)=>"La course du soleil. Les bonnes heures : de "+a+" à "+b+", puis de "+c+" à "+d+"."},
en:{loc:"en-GB",titre:"Filon",num:n=>"Issue "+n,beta:"beta",b:{semaine:"Week",poste:"Place",heure:"Hour",leurre:"Lure",vf:"True or false",dossier:"Report"},
 du:(a,b)=>"From "+a+" to "+b,auj:"Today",r:{s:"the Sambre",m:"the Meuse"},n:{s:"Sambre",m:"Meuse"},et:" and ",
 e:{vite:["is rising very fast","are rising very fast"],debut:["wakes up","wake up"],monte:["is rising","are rising"],fort:["runs high","run high"],baisse:["is dropping","are dropping"],haut:["stays high","stay high"]},calme:"Calm water",basse:"Low, calm water",lit:"Reading the flows…",sans:"No flow estimate yet",illis:"Flows cannot be read right now",
 q:(s,m)=>[s&&"Sambre "+s,m&&"Meuse "+m].filter(Boolean).join(", ")+" m³/s",raf:v=>"gusts of "+v+" km/h",mm:v=>v+" mm of rain",neige:"snow",gel:v=>v+" °C at dawn",
 acc:{vite:r=>cap(r)+" is rising very fast. Stay well back from the edge.",debut:r=>"It is happening now: "+r+" wakes up.",monte:r=>cap(r)+" is rising: time to go.",fort:r=>cap(r)+" runs high: look for basins and shelter.",baisse:r=>cap(r)+" is dropping.",reveil:(j,r)=>cap(j)+", "+r+" may wake up.",remonte:j=>cap(j)+", it may rise again.",demain:"tomorrow",dort:"The water sleeps.",lent:"Nothing moves this week: fish slow, tight to the bed.",suite:"It is a good time.",rien:"The fishing week in Wallonia."},
 legende:(s,m)=>"The wider the bed, the stronger the flow. Water shows the measured, then the expected flow; sand shows how far it may go with the usual error"+(s?" ("+s+"% on the Sambre and "+m+"% on the Meuse seven days ahead)":"")+".",ancien:d=>"Flows from "+d+": the service is not answering.",toucher:"Tap a day to plan it in the Roadbook.",
 dort:"While the water sleeps",monte:"As soon as it rises",ici:r=>"right now on "+r,carte:"Map",de:a=>"from "+a,a:b=>"to "+b,h:(h,m)=>h+":"+String(m).padStart(2,"0"),
 soir:(c,f,p)=>"This week the sun sets around "+c+" and fishing stops at "+f+". Be in place from "+p+", quietly.",ferme:(n,d)=>"Zander, perch and pike stay open until "+d+": "+n+" days left.",ferme0:d=>"Zander, perch and pike are closed until "+d+".",
 lire:"Read the report",replier:"Close the report",vrai:"True",faux:"False",etude:"The study",score:"Your score",part:"Share this issue",copie:"Link copied",autres:"Next door",liens:["Map","Flows","Roadbook"],src:"Sources",
 sources:["Flows: SPW, hourly readings at Landelies (Sambre) and Chooz (Meuse). Estimates: our own computation from the rain forecast. Weather: Open-Meteo, at Charleroi. Aerial photo: SPW, 2026 orthophotos, CC BY 4.0. Shapes and currents: computed drawings, not to scale."],
 aria:"The width of the Sambre and Meuse beds, from the last three days to the next seven. Values are written day by day.",ariaH:(a,b,c,d)=>"The path of the sun. The good hours: from "+a+" to "+b+", then from "+c+" to "+d+"."}};
const cap=s=>s.charAt(0).toUpperCase()+s.slice(1),nb=(v,d=0)=>v.toLocaleString(T[l].loc,{minimumFractionDigits:d,maximumFractionDigits:d}),q3=v=>v==null?"":nb(v,v<10?1:0);
/* La langue : celle que demande le lien (#lang=en), sinon celle déjà choisie sur une de ces pages, sinon celle du téléphone. */
let l=null;try{l=(location.hash.match(/\blang=(fr|en)\b/)||[])[1]||null;if(l)localStorage.setItem("langue",l);else l=localStorage.getItem("langue")}catch(e){}if(!T[l])l=/^fr/i.test(navigator.language||"fr")?"fr":"en";
const fmt=(d,o)=>new Intl.DateTimeFormat(T[l].loc,{timeZone:"UTC",...o}).format(new Date(d+"T12:00:00Z")),jourL=d=>fmt(d,{weekday:"long",day:"numeric"}),jourM=d=>fmt(d,{weekday:"long",day:"numeric",month:"long"}),dateM=d=>fmt(d,{day:"numeric",month:"long"}),hm=m=>T[l].h(Math.floor(m/60),Math.round(m)%60);

/* --- Les données : en direct, sinon l'instantané de la parution --- */
const RIV=[{k:"s",base:9,...STA[1]},{k:"m",base:14,...STA[0]}],NJ=8;
let D=null,M=null,ERR=null,vieux=false,lu=false;const frais=()=>Date.now()-I.t*MIN<3*J,secours=pv=>RIV.map(c=>etat(c,I.s[c.id].map(p=>({t:p[0]*MIN,v:p[1]})),pv[c.id]));
const serieDe=(rep,id)=>{const b=(rep||[]).find(x=>+x.ts_id===id);return b&&b.data?b.data.filter(p=>p[1]!=null).map(p=>({t:Date.parse(p[0]),v:+p[1]})):[]};
const etat=(c,s,prev)=>s.length<12?null:{q:s[s.length-1].v,at:s[s.length-1].t,m24:moy(s,s[s.length-1].t,0,24)||s[s.length-1].v,ph:phase(s,c.abs),vite:rapide(s,c.abs),s,prev:prev||{}};
/* l'erreur habituelle : la médiane des écarts entre les estimations passées et le débit réellement mesuré, par nombre de jours d'avance */
function erreurs(csv){const L=csv.trim().split(/\r?\n/).map(x=>x.split(",")),h=L.shift(),k=n=>h.indexOf(n),o={};for(const c of RIV){const g={};for(const x of L){if(x[k("Station")]!==c.csv||x[k("Erreur_pct")]==="")continue;(g[+x[k("Horizon")]]=g[+x[k("Horizon")]]||[]).push(Math.abs(+x[k("Erreur_pct")]))}o[c.k]=[...Array(NJ+1).keys()].map(j=>{const a=(g[j]||[]).sort((x,y)=>x-y);return a.length>9?a[a.length>>1]/100:null})}
 for(const c of RIV){const a=o[c.k];a[0]=0;for(let j=1;j<=NJ;j++)a[j]=Math.max(a[j]??a[j-1],a[j-1])}return o}
async function lireDebits(){const u=KIWIS.replace(/ts_id=[\d,]+/,"ts_id="+RIV.map(c=>c.id).join()),[k,p]=await Promise.allSettled([json(u,2e4),fetch(PREV).then(r=>r.ok?r.text():Promise.reject())]);
 let pv=null;if(p.status==="fulfilled"){try{pv=prevues(p.value);ERR=erreurs(p.value)}catch(e){}}pv=pv||(frais()?I.prev:{});ERR=ERR||I.err;
 let R=null;if(k.status==="fulfilled")R=RIV.map(c=>etat(c,serieDe(k.value,c.id),pv[c.id]));vieux=!R||!R.some(Boolean);
 if(vieux&&frais())R=secours(pv);D=R&&R.some(Boolean)?R:null;lu=true}
async function lireMeteo(){try{const j=await json("https://api.open-meteo.com/v1/forecast?latitude=50.41&longitude=4.44&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,wind_gusts_10m_max&timezone=Europe%2FBrussels&forecast_days="+(NJ+1));M=j.daily}catch(e){M=I.meteo}}
const meteoDe=d=>{const i=M?M.time.indexOf(d):-1;return i<0||M.temperature_2m_max[i]==null?null:{c:M.weather_code[i],t:M.temperature_2m_max[i],n:M.temperature_2m_min[i],p:M.precipitation_sum[i],v:M.wind_gusts_10m_max[i]}};

/* --- La lecture jour par jour : calme, se réveille, monte, forte, reste haute, redescend --- */
function lecture(){const d0=jourDe(Date.now()),js=[...Array(NJ)].map((_,i)=>plusJours(d0,i));
 const parR=RIV.map((c,ri)=>{const r=D&&D[ri];if(!r)return js.map(()=>null);const o=[];let av=r.m24,pic=0;js.forEach((d,i)=>{const q=i?r.prev[d]:r.q;if(q==null){o.push(null);return}const n=q/normale(c,instant(d,720));let e;
   if(!i)e=r.vite?"vite":r.ph==="debut"?"debut":r.ph==="montee"||r.ph==="hausse"?"monte":r.ph==="decrue"||(r.ph==="baisse"&&n>1.3)?"baisse":n>2.2?"fort":"calme";
   else{const df=q-av,ch=df/av,p=o[i-1]&&o[i-1].e;e=ch>.15&&df>=c.abs/2?(p==="debut"||p==="monte"||p==="vite"?"monte":"debut"):ch<-.13&&-df>=c.abs/2?"baisse":n>2.2?"fort":pic&&q>.8*pic&&["debut","monte","haut","fort"].includes(p)?"haut":"calme";av=q}
   if(["debut","monte","vite","fort"].includes(e))pic=Math.max(pic,q);o.push({q,n,e})});return o});
 return js.map((d,i)=>({d,i,r:parR.map(x=>x[i])}))}
const ORDRE=["vite","debut","monte","fort","haut","baisse"];
function phrase(j){const t=T[l],x=j.r.map((r,k)=>r&&{...r,k:RIV[k].k}).filter(Boolean);if(!x.length)return lu?(j.i?t.sans:t.illis):t.lit;const g=ORDRE.map(e=>[e,x.filter(r=>r.e===e)]).filter(a=>a[1].length);if(!g.length)return x.every(r=>r.n<.6)?t.basse:t.calme;return cap(g.map(([e,a])=>a.map(r=>t.r[r.k]).join(t.et)+" "+t.e[e][a.length>1?1:0]).join(", "))}
function ciel(m){const t=T[l],o=[];if(!m)return"";if([71,73,75,77,85,86].includes(m.c))o.push(t.neige);else if(m.p>=8)o.push(t.mm(nb(m.p)));if(m.v>=50)o.push(t.raf(nb(m.v)));if(m.n<=-3)o.push(t.gel(nb(m.n)));return o.join(", ")}
const NUAGE="M7.500 18.500h9.300a3.700 3.700 0 0 0 .6-7.350 5.500 5.500 0 0 0-10.700-.9A4.200 4.200 0 0 0 7.500 18.500z",HAUT="M7.500 14.500h9.300a3.500 3.500 0 0 0 .5-6.950 5.300 5.300 0 0 0-10.300-.8A3.900 3.900 0 0 0 7.500 14.500z";
const ICI={soleil:"M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zM12 3.200v1.600M12 19.200v1.600M3.200 12h1.600M19.200 12h1.600M5.800 5.800l1.100 1.100M17.100 17.100l1.100 1.100M18.200 5.800l-1.100 1.100M6.900 17.100l-1.100 1.100",mi:"M8 9.700A3.600 3.600 0 0 1 14.600 7M10.500 2.800v1.300M4.300 9h1.300M5.900 4.500l1 1M15.200 4.500l-1 1M8.500 19.500h8a3.300 3.300 0 0 0 .5-6.550 4.900 4.900 0 0 0-9.500-.7A3.700 3.700 0 0 0 8.500 19.500z",nuage:NUAGE,brume:"M4 9h13M7 13h13M4 17h13",pluie:HAUT+"M9 17.500l-.8 2.500M13 17.500l-.8 2.500M17 17.500l-.8 2.500",neige:HAUT+"M8.500 18h.01M12 20h.01M15.500 18h.01",orage:HAUT+"M12.500 12l-2.200 4h3.200l-2.200 4"};
const signe=c=>c===0?"soleil":c<3?"mi":c===3?"nuage":c<50?"brume":[71,73,75,77,85,86].includes(c)?"neige":c>94?"orage":"pluie";
const ic=n=>{const s=document.createElementNS("http://www.w3.org/2000/svg","svg"),p=document.createElementNS("http://www.w3.org/2000/svg","path");s.setAttribute("viewBox","0 0 24 24");s.setAttribute("class","ic");s.setAttribute("aria-hidden","true");p.setAttribute("d",ICI[n]);s.append(p);return s};

/* --- Affichage --- */
let L=[];
function semaine_(){const t=T[l],b=$("jours");L=lecture();const cle=L.find(j=>j.r.some(r=>r&&r.e==="debut"));b.textContent="";
 for(const j of L){const m=meteoDe(j.d),a=el("a","jour"+(j===cle?" cle":""));a.href=PAGE+"roadbook.html#jour="+j.d;a.target="_blank";a.rel="noopener";
  const h=el("b","",j.i?cap(jourL(j.d)):t.auj),c=ciel(m);a.append(el("span","tj",h,m?el("span","ciel",ic(signe(m.c)),nb(m.t)+" °C"):null),el("span","dit",phrase(j)+(c?", "+c:"")));const q=t.q(j.r[0]&&q3(j.r[0].q),j.r[1]&&q3(j.r[1].q));if(j.r.some(Boolean))a.append(el("small","",q));b.append(a)}
 $("sur-semaine").textContent=t.du(jourL(L[0].d),jourM(L[NJ-1].d));
 const e=ERR&&ERR.s[7]?ERR:null;$("legende").textContent=t.legende(e&&nb(e.s[7]*100),e&&nb(e.m[7]*100))+(vieux&&D?" "+t.ancien(dateM(jourDe(I.t*MIN))):"");$("toucher").textContent=t.toucher;
 /* la phrase de couverture : ce qui se passe, ou le premier réveil attendu */
 const now=L[0].r.map((r,k)=>r&&{e:r.e,k:RIV[k].k}).filter(r=>r&&r.e!=="calme").sort((a,b)=>ORDRE.indexOf(a.e)-ORDRE.indexOf(b.e))[0],p=L.slice(1).find(j=>j.r.some(r=>r&&r.e==="debut"));let s;
 if(!D)s=t.acc.rien;else if(now&&now.e!=="baisse"&&t.acc[now.e])s=t.acc[now.e](t.r[now.k]);else{const k=p&&RIV[p.r.findIndex(r=>r&&r.e==="debut")].k,j=p&&(p.i===1?t.acc.demain:l==="en"?"on "+fmt(p.d,{weekday:"long"}):fmt(p.d,{weekday:"long"}));
  s=(now&&now.e==="baisse"?t.acc.baisse(t.r[now.k]):t.acc.dort)+" "+(p?(now&&now.k===k?t.acc.remonte(j):t.acc.reveil(j,t.r[k])):now?t.acc.suite:t.acc.lent)}
 $("accroche").textContent=s;$("couv").dataset.ton=now&&now.e==="vite"?"vite":"";
 /* « en ce moment » à côté du bon cas */
 const mt=L[0].r.map((r,k)=>r&&["debut","monte","vite"].includes(r.e)?RIV[k].k:null).filter(Boolean),dt=L[0].r.map((r,k)=>r&&r.e==="calme"?RIV[k].k:null).filter(Boolean);
 for(const x of document.querySelectorAll(".cas")){const a=x.dataset.cas==="monte"?mt:dt;x.querySelector("i").textContent=a.length?t.ici(a.map(k=>t.r[k]).join(t.et)):""}}
/* tous les jours ont la même hauteur, celle du plus long : pluie, neige et rafales peuvent ajouter une ligne */
function caler(){const b=$("jours"),js=[...b.children];b.style.removeProperty("--j");if(!js.length)return;const x=Math.max(...js.map(a=>[...a.children].reduce((s,e)=>s+e.offsetHeight+2,10)));if(x>js[0].offsetHeight)b.style.setProperty("--j",Math.ceil(x)+"px")}
function rivieres(){caler();const cv=$("rivieres"),z=$("semaine"),w=cv.clientWidth,H0=z.querySelector(".vue").offsetHeight,js=[...document.querySelectorAll(".jour")];if(!w||!js.length)return;const hj=js[0].offsetHeight,H=H0+$("jours").offsetHeight,k=Math.min(devicePixelRatio||1,innerWidth>700?1.5:2.25),m=k*(w>260?1.25:1),W1=Math.round(w*k),H1=Math.round(H*k);cv.style.height=H+"px";
 if(!D){cv.width=W1;cv.height=H1;return}
 const now=Date.now(),d0=L[0].d,y=t=>(H0+hj/2+(t-instant(d0,720))/J*hj)*k,n=H1,canaux=[],max=w*.205*k,ech=Math.max(1,w/198)*k;let red=1;const P=RIV.map((c,ri)=>{const r=D[ri];if(!r)return null;const X=[],Q=[],Z=[];
   for(let t=r.at-Math.ceil((H0/hj+2)*4)*6*H_;t<r.at-1;t+=6*H_){const v=moyC(r.s,t,3);if(v){X.push(y(t));const g=v/normale(c,t)*c.base*ech;Q.push(g);Z.push(g)}}
   const g0=r.q/normale(c,r.at)*c.base*ech;X.push(y(r.at));Q.push(g0);Z.push(g0);
   for(let i=1;i<=NJ;i++){const d=plusJours(d0,i),q=r.prev[d];if(q==null)break;const t=instant(d,720);if(t<=r.at+3*H_)continue;const g=q/normale(c,t)*c.base*ech;X.push(y(t));Q.push(g);Z.push(g*(1+(ERR?ERR[c.k][i]:.3)))}
   red=Math.min(red,max/Math.max(...Z.filter((_,i)=>X[i]>-20*k),1));return{X,Q,Z,fin:X[X.length-1]}});
 P.forEach((p,ri)=>{if(!p)return;const cx=w*(ri?.745:.262)*k,q=lisser(p.X,p.Q.map(v=>Math.max(2.6*k,v*red)),n),s=lisser(p.X,p.Z.map(v=>Math.max(2.6*k,v*red)),n),c=new Float32Array(n);for(let i=0;i<n;i++){c[i]=cx+(4.6*Math.sin(i/k/88+ri*2.4)+2.2*Math.sin(i/k/37+ri))*k;s[i]=s[i]+2.8*k;q[i]=Math.min(q[i],s[i]-2*k)}canaux.push({sens:"v",c,s,e:q,de:-60*k,a:p.fin<H1-hj*k*.6?p.fin+hj*k*.3:H1+60*k})});
 creuser(cv,W1,H1,m,canaux);cv.setAttribute("aria-label",T[l].aria);
 for(const[i,s]of[[0,"nom-s"],[1,"nom-m"]]){const e=$(s);e.textContent=P[i]?T[l].n[RIV[i].k]:"";e.style.left=(cv.offsetLeft+w*(i?.745:.262))+"px"}}
const H_=36e5,moyC=(s,t,h)=>{const w=s.filter(p=>Math.abs(p.t-t)<=h*H_);return w.length?w.reduce((a,p)=>a+p.v,0)/w.length:null};
/* La journée : la course du soleil, creusée ; de l'eau aux heures où le sandre bouge */
function heures(){const d=jourDe(Date.now()),s=legal(d),c5=m=>Math.round(m/5)*5;return{d,...s,m1:c5(s.lever+15),s0:c5(s.coucher-30)}}
function soleilHaut(d,min){const n=(Date.parse(d+"T12:00:00Z")/J-10957.5),r=Math.PI/180,de=Math.asin(Math.sin(23.44*r)*Math.sin((280.46+.985647*n+1.915*Math.sin((357.53+.9856*n)*r))*r)),x=soleil(d),mi=(x.lever+x.coucher)/2,la=50.6*r;return Math.asin(Math.sin(la)*Math.sin(de)+Math.cos(la)*Math.cos(de)*Math.cos((min-mi)/4*r))/r}
function journee(){const cv=$("arc"),w=cv.clientWidth,h=cv.clientHeight;if(!w)return;const x=heures(),t=T[l],k=Math.min(devicePixelRatio||1,w>700?1.5:2.25),W=Math.round(w*k),H=Math.round(h*k),m=k*(w>520?1.4:1),g=w>520,xa=w*.085*k,xb=w*.915*k,yb=h*(g?.60:.585)*k,yh=h*(g?.16:.17)*k,X=[],Y=[];
 const e=[...Array(41)].map((_,i)=>{const mn=x.de+(x.a-x.de)*i/40;return[mn,soleilHaut(x.d,mn)]}),mx=Math.max(...e.map(a=>a[1])),mi=Math.min(...e.map(a=>a[1]));for(const[mn,z]of e){X.push(xa+(xb-xa)*(mn-x.de)/(x.a-x.de));Y.push(yb-(z-mi)/(mx-mi)*(yb-yh))}
 const n=W,c=lisser(X,Y,n),s=new Float32Array(n),q=new Float32Array(n),px=mn=>xa+(xb-xa)*(mn-x.de)/(x.a-x.de),A=px(x.m1),B=px(x.s0),r=(g?15:10.5)*k;for(let i=0;i<n;i++){s[i]=r;q[i]=(r-2.2*k)*Math.max(1-pente(A-16*k,A+5*k,i),pente(B-5*k,B+16*k,i))}
 creuser(cv,W,H,m,[{sens:"h",c,s,e:q,de:xa,a:xb}]);const pose=(id,a,b)=>{const z=$(id);z.textContent="";z.append(el("b","",hm(a)),el("span","",t.a(hm(b))))};pose("h-matin",x.de,x.m1);pose("h-soir",x.s0,x.a);cv.setAttribute("aria-label",t.ariaH(hm(x.de),hm(x.m1),hm(x.s0),hm(x.a)))}
const riche=(s,t)=>{const p=el("p");s.split("{carte}").forEach((x,i)=>{if(i){const a=el("a","",t.carte);a.href=CARTE;a.target="_blank";a.rel="noopener";p.append(a)}p.append(x)});return p};
/* un morceau de dossier : une chaîne = un paragraphe ; {h} = un sous-titre ; {l:[…]} = une liste ; {img,note} = une image de img/, embarquée par assembler.py */
let ouvert=false;const bloc=x=>{if(typeof x==="string")return el("p","",x);if(x.h)return el("h3","sous",x.h);if(x.l)return el("ul","puces",...x.l.map(i=>el("li","",i)));const m=el("img");m.src=IMAGES[x.img];m.alt=x.note||"";m.loading="lazy";return el("figure","",m,x.note?el("figcaption","note",x.note):null)};
const rep={};
function textes(){const t=T[l],N=NUMERO[l];document.documentElement.lang=l;document.title=t.titre+" · Science & Pêche";
 $("numero").textContent=[t.num(NUMERO.n),NUMERO.beta?t.beta:"",cap(dateM(NUMERO.le))+" "+NUMERO.le.slice(0,4)].filter(Boolean).join(" · ").replace(/^/,"");
 for(const k in t.b)$("t-"+k).textContent=t.b[k];for(const k of["poste","heure","leurre","vf","dossier"])$("sur-"+k).textContent=N[k].sur;
 for(const k of["poste","leurre"]){const c=$("c-"+k);c.textContent="";for(const p of N[k].p)c.append(el("p","",p));for(const q of["dort","monte"]){const x=el("div","cas",el("h3","",t[q]+" ",el("i")),riche(N[k][q],t));x.dataset.cas=q;c.append(x)}if(N[k].note)c.append(el("p","note",N[k].note))}
 const x=heures(),h=$("c-heure");h.textContent="";for(const p of N.heure.p)h.append(el("p","",p));h.append(el("p","fort",t.soir(hm(x.coucher),hm(x.a),hm(x.s0))),el("p","",N.heure.apres));
 const o=ouverture("sandre",x.d);h.append(el("p","note",o.ok?t.ferme(Math.round((Date.parse(o.fin)-Date.parse(x.d))/J),dateM(o.fin)):t.ferme0(dateM(o.le))));
 vf();const d=$("c-dossier"),D_=N.dossier;d.textContent="";d.append(el("h3","grand",D_.h),...D_.p.map(bloc));
 if(D_.suite){const z=el("div","suite",...D_.suite.map(bloc)),b=el("button","ouvrir",ouvert?t.replier:t.lire);z.hidden=!ouvert;b.type="button";b.onclick=()=>{ouvert=!ouvert;z.hidden=!ouvert;b.textContent=ouvert?t.replier:t.lire;b.setAttribute("aria-expanded",ouvert)};b.setAttribute("aria-expanded",ouvert);d.append(b,z)}if(D_.note)d.append(el("p","note",D_.note));
 $("part").textContent=t.part;$("autres").textContent="";t.liens.forEach((n,i)=>{const a=el("a","",n);a.href=[CARTE,PAGE+"debits.html",PAGE+"roadbook.html"][i];a.target="_blank";a.rel="noopener";$("autres").append(a)});
 $("src-t").textContent=t.src;const s=$("src");s.textContent="";s.append(...[...t.sources,N.lues].map(p=>el("p","",p)));const u=el("ul");for(const[n,doi]of NUMERO.etudes){const a=el("a","",n);a.href="https://doi.org/"+doi;a.target="_blank";a.rel="noopener";u.append(el("li","",a))}s.append(u);
 for(const b of document.querySelectorAll("[data-l]"))b.setAttribute("aria-pressed",b.dataset.l===l)}
function vf(){const t=T[l],N=NUMERO[l].vf,z=$("c-vf");z.textContent="";const ol=el("ol");N.q.forEach((q,i)=>{const li=el("li",rep[i]==null?"":"vu",el("h3","","« "+q.d.replace(/\.$/,"")+" »"));if(l==="en")li.firstChild.textContent="“"+q.d.replace(/\.$/,"")+"”";
  if(rep[i]==null){const c=el("div","choix");for(const v of[true,false]){const b=el("button","",v?t.vrai:t.faux);b.type="button";b.onclick=()=>{rep[i]=v;vf();const y=$("c-vf").querySelectorAll("li")[i].querySelector(".rep");y.focus({preventScroll:true})};c.append(b)}li.append(c)}
  else{const a=el("a","",t.etude);a.href="https://doi.org/"+NUMERO.etudes[q.s][1];a.target="_blank";a.rel="noopener";const r=el("div","rep "+(rep[i]===q.v?"juste":"rate"),el("b","",q.r+"."),el("p","",q.t+" ",a));r.tabIndex=-1;li.append(r)}ol.append(li)});z.append(ol);
 const n=Object.keys(rep).length;if(n===N.q.length){const s=N.q.filter((q,i)=>rep[i]===q.v).length;const p=el("p","score",N.fin[s]);p.setAttribute("role","status");z.append(p)}}
$("part").onclick=async()=>{const b=$("part"),d={title:"Filon · Science & Pêche",text:$("accroche").textContent,url:ADRESSE};try{if(navigator.share)await navigator.share(d);else{await navigator.clipboard.writeText(d.url);b.textContent=T[l].copie;setTimeout(()=>b.textContent=T[l].part,1800)}}catch(e){}};
for(const b of document.querySelectorAll("[data-l]"))b.onclick=()=>{l=b.dataset.l;try{localStorage.setItem("langue",l)}catch(e){}textes();semaine_();rivieres();journee()};
/* tout de suite l'instantané de la parution s'il est récent, puis le direct le remplace */
if(frais()){D=secours(I.prev);ERR=I.err;M=I.meteo}
textes();semaine_();
let tr;const revoir=()=>{clearTimeout(tr);tr=setTimeout(()=>{rivieres();journee()},50)};new ResizeObserver(revoir).observe($("semaine"));new ResizeObserver(revoir).observe($("arc"));
const charger_=()=>Promise.all([lireDebits(),lireMeteo()].map(p=>p.then(()=>{semaine_();revoir()},()=>{})));charger_();
let vuLe=Date.now();document.addEventListener("visibilitychange",()=>{if(!document.hidden&&Date.now()-vuLe>9e5){vuLe=Date.now();textes();charger_()}});
