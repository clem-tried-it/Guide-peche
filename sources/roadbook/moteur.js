/* Roadbook, le moteur : dates, soleil, débits, choix des spots, trajets, arrêts, programme. Aucun affichage ici ; essayé par essais.js. */
const TZ="Europe/Brussels",H=36e5,J=864e5,MIN=6e4;
const borne=(v,a,b)=>Math.min(b,Math.max(a,v)),dodo=ms=>new Promise(f=>setTimeout(f,ms));
const km=(a,b)=>{const r=Math.PI/180,x=(b.lo-a.lo)*r*Math.cos((a.la+b.la)/2*r),y=(b.la-a.la)*r;return Math.hypot(x,y)*6371};
const plat=s=>(s||"").toLowerCase().replace(/œ/g,"oe").normalize("NFD").replace(/[\u0300-\u036f]/g,"").replace(/[^a-z0-9]+/g," ").trim();

/* --- Dates et heures : tout est à l'heure de Bruxelles, en minutes depuis minuit du jour choisi --- */
const morceaux=ms=>{const o={};for(const p of new Intl.DateTimeFormat("en-US",{timeZone:TZ,hourCycle:"h23",year:"numeric",month:"numeric",day:"numeric",hour:"numeric",minute:"numeric"}).formatToParts(ms))o[p.type]=+p.value;return o};
const decalage=ms=>{const p=morceaux(ms);return Date.UTC(p.year,p.month-1,p.day,p.hour,p.minute)-Math.floor(ms/MIN)*MIN};
const instant=(d,min)=>{const[y,m,j]=d.split("-").map(Number),u=Date.UTC(y,m-1,j,0,min);return u-decalage(u-decalage(u))};
const jourDe=ms=>{const p=morceaux(ms);return p.year+"-"+String(p.month).padStart(2,"0")+"-"+String(p.day).padStart(2,"0")};
const plusJours=(d,n)=>{const[y,m,j]=d.split("-").map(Number);return new Date(Date.UTC(y,m-1,j+n)).toISOString().slice(0,10)};
const minutesDe=(d,ms)=>Math.round((ms-instant(d,0))/MIN);
const semaine=d=>(new Date(d+"T12:00:00Z").getUTCDay()+6)%7;   // 0 = lundi
/* Lever et coucher à Uccle, l'heure officielle belge ; l'équation du lever, à une ou deux minutes près. */
function soleil(d,la=50.797,lo=4.358){const[y,m,j]=d.split("-").map(Number),r=Math.PI/180,n=Date.UTC(y,m-1,j,12)/J-10957.5,Js=n-lo/360,M=(357.5291+.98560028*Js)%360*r,C=1.9148*Math.sin(M)+.02*Math.sin(2*M)+.0003*Math.sin(3*M),L=(M/r+C+282.9372)%360*r,Jt=Js+.0053*Math.sin(M)-.0069*Math.sin(2*L),sd=Math.sin(L)*Math.sin(23.4397*r),cd=Math.sqrt(1-sd*sd),w=Math.acos((Math.sin(-.833*r)-Math.sin(la*r)*sd)/(Math.cos(la*r)*cd))/r/360,ms=x=>(x+10957.5)*J;return{lever:minutesDe(d,ms(Jt-w)),coucher:minutesDe(d,ms(Jt+w))}}
const legal=d=>{const s=soleil(d);return{...s,de:s.lever-60,a:s.coucher+60}};
/* Jours fériés belges */
const paques=y=>{const a=y%19,b=Math.floor(y/100),c=y%100,d=Math.floor(b/4),e=b%4,f=Math.floor((b+8)/25),g=Math.floor((b-f+1)/3),h=(19*a+b-d-g+15)%30,i=Math.floor(c/4),k=c%4,l=(32+2*e+2*i-h-k)%7,m=Math.floor((a+11*h+22*l)/451),n=h+l-7*m+114;return y+"-"+String(Math.floor(n/31)).padStart(2,"0")+"-"+String(n%31+1).padStart(2,"0")};
const ferie=d=>{const p=paques(+d.slice(0,4));return["01-01","05-01","07-21","08-15","11-01","11-11","12-25"].includes(d.slice(5))||[1,39,50].some(n=>plusJours(p,n)===d)};
/* Périodes d'ouverture en Wallonie (arrêté du 8 décembre 2016 modifié) : brochet, perche et sandre fermés du 1er février au vendredi avant le premier samedi de juin ; silure ouvert toute l'année en eaux calmes. */
const samedi1=(y,m)=>{const j=(6-new Date(Date.UTC(y,m-1,1)).getUTCDay()+7)%7+1;return y+"-"+String(m).padStart(2,"0")+"-"+String(j).padStart(2,"0")};
const ESP=["sandre","perche","brochet","silure"];
const ouverture=(e,d)=>{const y=+d.slice(0,4),juin=samedi1(y,6);if(e==="silure")return{ok:true};return d>=y+"-02-01"&&d<juin?{ok:false,le:juin}:{ok:true,fin:(d>=juin?y+1:y)+"-01-31"}};
/* Tant que le brochet est fermé, leurres et poissons employés comme appâts sont interdits (Maison wallonne de la pêche, 2026) : renvoie le jour de réouverture, sinon null. */
const sansLeurre=d=>{const o=ouverture("brochet",d);return o.ok?null:o.le};

/* --- Données --- */
const TAG=["darse","barrage","rencontre","abri","anse","obstacle","fosse","cassure","pointe","plage","plateau","courbe","plongeante"];
const lire2=a=>{const o=[];let x=0,y=0;for(let i=0;i<a.length;i+=2){x+=a[i];y+=a[i+1];o.push([x/1e5,y/1e5])}return o};
const ap=s=>s.replace(/'/g,"’");
const spotVoisin=(S,v,p,d)=>{let m=null;for(const s of S)if(s.v===v){const x=km(s,p);if(x<d){d=x;m=s}}return m};
function charger(D){
 const S=D.spots.map((o,i)=>({i,la:o[0]/1e5,lo:o[1]/1e5,v:D.voies[o[2]],st:o[3],sys:o[3]>=0?o[3]:D.voies[o[2]][2]==="l"?"l":o[3]===-2?"y":"c",lieu:ap(D.lieux[o[4]]),rep:o[5]<0?"":ap(D.lieux[o[5]]),riv:o[6],tg:TAG.filter((_,k)=>o[7]>>k&1),eau:o[8]/10,den:o[9]/10,sous:o[10]/10,surf:o[11],note:o[12],fl:o[13],pa:{la:(o[0]+o[14])/1e5,lo:(o[1]+o[15])/1e5},pt:o[16],mar:o[17],lan:o[18],ba:{la:(o[0]+o[19])/1e5,lo:(o[1]+o[20])/1e5}}));
 /* chaque morceau de rivière prend la station de ses spots : la Meuse change de station à Namur */
 const eaux=D.eaux.flatMap(e=>{const v=D.voies[e[0]],o={};for(const l of e[2].map(lire2)){const q=l[l.length>>1],s=e[1]<0?null:spotVoisin(S,v,{la:q[0],lo:q[1]},9);(o[s?s.st:e[1]]=o[s?s.st:e[1]]||[]).push(l)}return Object.entries(o).map(([st,l])=>({v,st:+st,l}))});
 return{spots:S,eaux,lacs:D.lacs.map(lire2),interdit:D.interdit.map(lire2),departs:D.departs.map(x=>({n:ap(x[0]),la:x[1]/1e4,lo:x[2]/1e4,r:x[3],k:plat(x[0])})),arrets:D.arrets.map(a=>({t:a[0][0],auto:a[0].includes("*")||a[0][0]==="a",shop:a[0].includes("+"),la:a[1]/1e4,lo:a[2]/1e4,n:a[3],h:D.horaires[a[4]]}))}}

/* --- Débits : mêmes règles que le widget « Rivières » et la page des débits --- */
const STA=[
 {id:301632010,abs:20,n:[318.4,239,181,117.1,69.3,42.8,28.8,23.5,33.2,42.8,89.2,201.2],csv:"Chooz"},
 {id:363665010,abs:5,n:[24.3,18.4,14.3,7.37,5.45,4.14,2.75,2.52,2.56,2.63,7.13,15.8],csv:"Landelies"},
 {id:299988010,abs:1,n:[6.03,5.24,3.3,1.99,1.57,1.28,1.28,1.35,1.43,1.65,2.25,3.64]},
 {id:245548010,abs:25,n:[423.6,331.4,244.6,162.1,99.3,69.8,48.8,47.1,54.1,60.9,132.5,267.6]},
 {id:239042010,abs:25,n:[459.2,374.2,244.5,168.4,80.3,50.8,37.1,42.6,42.7,50.1,125.2,281.2]},
 {id:297828010,abs:6,n:[74.6,75.7,47.6,32.3,17.5,12,6.88,7.39,11.4,12,31.6,59.5]},
 {id:235887010,abs:1.5,n:[5.33,5.29,3.2,2.01,1.62,1.24,1.04,.94,1.01,1.02,2.03,4.39]},
 {id:236852010,abs:5,n:[30.6,40.4,29.8,24.8,20.7,15.3,12.4,13,10.7,11.6,18.9,25.2]}];
const KIWIS="https://hydrometrie.wallonie.be/services/KiWIS/KiWIS?service=kisters&type=queryServices&request=getTimeseriesValues&datasource=0&format=json&ts_id="+STA.map(s=>s.id).join()+"&period=P10D&returnfields=Timestamp,Value";
const PREV="https://raw.githubusercontent.com/clem-tried-it/Guide-peche/main/data/previsions.csv";
const normale=(c,ms)=>{const y=new Date(ms).getUTCFullYear(),y0=Date.UTC(y,0,1),d=(ms-y0)/J,m=c.n.map((_,k)=>(Date.UTC(y,k,15)-y0)/J);let i=m.findIndex(x=>x>d);if(i<0)i=12;const a=i?m[i-1]:m[11]-365,b=i===12?m[0]+365:m[i],w=(d-a)/(b-a);return c.n[(i+11)%12]*(1-w)+c.n[i%12]*w};
const moy=(s,fin,a,b)=>{const w=s.filter(p=>p.t>fin-b*H&&p.t<=fin-a*H);return w.length>=6?w.reduce((x,p)=>x+p.v,0)/w.length:null};
const evol=s=>{const f=s[s.length-1],a=moy(s,f.t,0,24),b=moy(s,f.t,24,48);if(a&&b)return a/b-1;const p=s.filter(p=>p.t<=f.t-24*H).pop();return p&&p.v?f.v/p.v-1:0};
const phase=(s,abs)=>{const z=s[s.length-1],f=z.t,a=moy(s,f,0,24),b=moy(s,f,24,48),c=moy(s,f,48,72),d=abs/2;if(a&&b&&a>1.15*b&&a-b>=d)return z.v<.9*Math.max(...s.filter(p=>p.t>f-24*H).map(p=>p.v))?z.v>1.1*b?"decrue":"baisse":c&&b<=1.1*c?"debut":"montee";if(a&&b&&a<.87*b&&b-a>=d&&c&&b>=1.1*c)return"decrue";const e=evol(s);return e>.1?"hausse":e<-.1?"baisse":"stable"};
const rapide=(s,abs)=>{const f=s[s.length-1].t,val=t=>{const i=s.findIndex(p=>p.t>=t);if(i<0||(i===0&&s[0].t>t))return null;const n=s[i],o=s[i-1];return!o||n.t===t?n.v:o.v+(n.v-o.v)*(t-o.t)/(n.t-o.t)},m3=h=>{const w=[h,h+1,h+2].map(x=>val(f-x*H));return w.includes(null)?null:(w[0]+w[1]+w[2])/3},a=m3(0),b=m3(12);return a!=null&&b!=null&&a>=1.5*b&&a-b>=abs&&a>=.9*Math.max(...[0,3,6,9].map(h=>m3(h)??0))};
/* réponse de KiWIS -> état de chaque station : débit, rapport au débit normal, phase */
function etats(rep){return STA.map(c=>{const b=(rep||[]).find(x=>+x.ts_id===c.id),s=b&&b.data?b.data.filter(p=>p[1]!=null).map(p=>({t:Date.parse(p[0]),v:+p[1]})):[];if(s.length<12)return null;const f=s[s.length-1];return{q:f.v,at:f.t,r:f.v/normale(c,f.t),ph:phase(s,c.abs),vite:rapide(s,c.abs),m24:moy(s,f.t,0,24)||f.v}})}
/* débit estimé pour un jour à venir, d'après previsions.csv du dépôt (dernière estimation de moins de deux jours) */
function prevues(csv){const L=csv.trim().split(/\r?\n/).map(x=>x.split(",")),h=L.shift(),k=n=>h.indexOf(n),o={};for(const s of STA){if(!s.csv)continue;const m=L.filter(x=>x[k("Station")]===s.csv);if(!m.length)continue;const der=m.reduce((a,x)=>x[k("Alerte")]>a?x[k("Alerte")]:a,"");if(Date.now()-Date.parse(der.replace(" ","T")+":00+01:00")>2*J)continue;o[s.id]={};for(const x of m)if(x[k("Alerte")]===der&&x[k("Estime")])o[s.id][x[k("Date_cible")]]=+x[k("Estime")]}return o}
/* Groupe de conditions : B basse ou stable, M début de montée, F eau forte, D début de décrue, C sans courant (canal, lac), ? débit non mesuré */
function groupe(st,E,prev,d){if(st===-1)return{g:"C"};const e=st>=0&&E?E[st]:null;if(!e)return{g:"B",inconnu:true};
 let g=e.vite||e.ph==="montee"||(e.ph==="stable"&&e.r>2.2)?"F":e.ph==="debut"||e.ph==="hausse"?"M":e.ph==="decrue"?"D":e.ph==="baisse"?(e.r>1.3?"D":"B"):"B",vers=null;
 const p=prev&&prev[STA[st].id]&&prev[STA[st].id][d];if(p&&d>jourDe(Date.now())){if(p>1.25*e.m24&&p-e.m24>=STA[st].abs){if(g!=="F")g="M";vers="hausse"}else if(p<.8*e.m24&&e.m24-p>=STA[st].abs){if(g==="M"||g==="F")g="D";vers="baisse"}}
 return{g,...e,prev:p||null,vers}}

/* --- Choix des spots : poids de 0 à 4 par type d'endroit, selon les conditions et le poisson (règles du guide), ajoutés à la note du modèle CC --- */
const POIDS={
sandre:{B:[2,3,2,1,1,3,3,4,2,0,1,1,1],M:[3,3,4,4,3,3,1,2,2,1,0,1,1],F:[4,0,3,4,4,1,0,0,0,0,0,0,0],D:[3,2,4,4,3,3,1,3,2,0,0,1,1],C:[4,1,2,2,3,3,3,4,1,0,1,0,2]},
perche:{B:[3,3,2,2,2,4,3,3,2,0,2,1,1],M:[4,1,2,3,4,3,1,1,1,0,0,0,0],F:[4,0,1,2,4,0,0,0,0,0,0,0,0],D:[3,1,3,3,3,3,1,2,2,1,0,1,0],C:[4,2,2,2,3,4,2,3,2,0,1,0,2]},
brochet:{B:[3,1,2,2,4,2,2,2,2,2,1,0,1],M:[4,0,2,3,4,2,0,1,1,2,0,0,0],F:[4,0,2,3,4,0,0,0,0,0,0,0,0],D:[4,1,2,3,4,2,0,1,1,3,0,0,0],C:[4,0,2,2,4,3,1,2,2,2,1,0,1]},
silure:{B:[2,4,2,2,1,3,4,2,1,0,0,2,1],M:[3,3,4,4,2,2,3,1,1,0,0,1,0],F:[3,1,4,4,3,1,1,0,0,0,0,0,0],D:[2,3,4,4,2,2,3,1,1,0,0,1,0],C:[3,2,2,2,2,2,4,2,1,0,0,0,1]}};
/* Une rivière qui monte, ou qui commence à redescendre, attire : elle ne passe jamais derrière un canal ou un lac pour cette raison. Autour du pic, eau haute et stable : pas de règle, donc rien. */
const elan=(c,e)=>(c.g==="M"?2.6:c.g==="D"?1.8:c.g==="F"&&(c.vite||c.ph==="montee")?2.8:0)*(e==="sandre"||e==="silure"?1:.8);
const froid=d=>[12,1,2,3].includes(+d.slice(5,7));
function noter(s,e,c,d){   // s spot, e poisson, c groupe de conditions, d date
 const w=POIDS[e][c.g],t=s.tg.map(k=>[w[TAG.indexOf(k)],k]).sort((a,b)=>b[0]-a[0]);let n=2.2*t[0][0]+Math.min(3,t.slice(1).reduce((x,y)=>x+(y[0]>1?y[0]-1:0),0))*.5+.32*Math.min(s.note,12);
 if(froid(d)&&(c.g==="B"||c.g==="C")){n+=s.eau>=6?1.2:s.eau>=4?.8:s.eau&&s.eau<1.5?-1.2:0;if(e==="silure")n*=.8}
 n+=elan(c,e);n-=Math.max(0,s.lan-45)/20+s.mar/250;if(s.pt==="p")n+=.5;let p=t[0];if(p[1]==="abri"){const q=t.find(x=>x[1]==="darse"&&x[0]>=2)||t.find(x=>x[1]==="anse"&&x[0]>=2);if(q)p=q}const calme=["darse","anse","abri"],u=t.find(x=>x!==p&&x[0]>=2&&!["plateau","courbe","plage","plongeante","pointe"].includes(x[1])&&!(calme.includes(p[1])&&calme.includes(x[1])));return{n,tag:p[1],tag2:u?u[1]:null,e}}
const PREF={B:["perche","sandre","brochet","silure"],C:["perche","brochet","sandre","silure"],M:["sandre","silure","brochet","perche"],D:["sandre","silure","brochet","perche"],F:["silure","sandre","brochet","perche"]};
function evaluer(s,esp,c,d){const L=esp==="mix"?PREF[c.g]:[esp];let m=null;L.forEach((e,i)=>{if(!ouverture(e,d).ok&&esp==="mix")return;if(e==="silure"&&(s.fl&48)&&d>=samedi1(+d.slice(0,4),3)&&d<samedi1(+d.slice(0,4),6))return;const r=noter(s,e,c,d);if(esp==="mix")r.n-=i*.35+(e==="silure"&&froid(d)?(c.g==="F"?.4:2.2):0);if(!m||r.n>m.n)m=r});return m}
/* Les meilleurs spots d'une zone, espacés et variés. zone(s) -> vrai si le spot est dans le cadre de la carte. */
function choisir(S,zone,esp,cond,d,{exclus=new Set(),n=12,pres=null,depart=null,deja=[]}={}){
 const L=[];for(const s of S){if(exclus.has(s.i)||!zone(s))continue;const m=evaluer(s,esp,cond(s.st),d);if(m)L.push({s,...m,b:m.n-(depart?km(s,depart)/12:0)-(pres?km(s,pres)/3:0)})}
 const pris=[...deja],debut=pris.length,vus={};let centre=pris.length?pris[0].s:null;for(const p of pris)if(p.tag)vus[p.tag]=(vus[p.tag]||0)+1;
 while(pris.length-debut<n&&L.length){let k=-1,v=-1e9;for(let i=0;i<L.length;i++){const x=L[i];let q=x.b-(vus[x.tag]||0)*.9;let proche=1e9;for(const p of pris)proche=Math.min(proche,km(p.s,x.s));if(proche<.45)continue;if(proche<1.2)q-=1.5;if(centre)q-=Math.max(0,km(centre,x.s)-4)/7;if(q>v){v=q;k=i}}if(k<0)break;const x=L.splice(k,1)[0];pris.push(x);vus[x.tag]=(vus[x.tag]||0)+1;centre=centre||x.s}
 return pris.slice(debut)}
/* Où aller : moyenne des cinq meilleurs spots de chaque rivière, à portée du départ */
function classer(S,esp,cond,d,depart){const G=new Map;for(const s of S){if(depart&&km(s,depart)>70)continue;const m=evaluer(s,esp,cond(s.st),d);if(!m)continue;const a=G.get(s.sys)||[];a.push([m.n-(depart?km(s,depart)/12:0),s]);G.set(s.sys,a)}
 return[...G].map(([sys,a])=>{a.sort((x,y)=>y[0]-x[0]);const b=a.slice(0,5);return{sys,n:b.reduce((x,y)=>x+y[0],0)/b.length-(b.length<5?1:0),tete:b.map(y=>y[1])}}).sort((a,b)=>b.n-a.n)}

/* --- Horaires d'ouverture : 1 ouvert, 0 fermé, null inconnu --- */
function ouvert(h,d,min){if(!h)return null;const[sem,spe]=h.split(";"),u=[];if(sem)for(const p of sem.split("|")){const m=p.match(/^(\d?)\*(.*)$/);if(m)for(let i=0;i<(+m[1]||1);i++)u.push(m[2])}
 const dans=t=>t==="x"?0:t==="?"||t==null?null:t.split(" ").some(i=>{const[a,b]=i.split("-").map(x=>+x.slice(0,2)*60+ +x.slice(2));return min>=a&&min<b})?1:0;
 const x=(spe||"").split(",").find(y=>y.startsWith(d.slice(5).replace("-","")+"="));if(x)return dans(x.split("=")[1]);
 return dans(ferie(d)?u[7]:u[semaine(d)])}
const plage=(h,d)=>{if(!h)return"";const[sem,spe]=h.split(";"),u=[];if(sem)for(const p of sem.split("|")){const m=p.match(/^(\d?)\*(.*)$/);if(m)for(let i=0;i<(+m[1]||1);i++)u.push(m[2])}const x=(spe||"").split(",").find(y=>y.startsWith(d.slice(5).replace("-","")+"=")),t=x?x.split("=")[1]:ferie(d)?u[7]:u[semaine(d)];return!t||t==="?"||t==="x"?"":t==="0000-2400"?"24":t.split(" ").map(i=>i.split("-").map(z=>{const hh=+z.slice(0,2)%24;return hh+":"+z.slice(2)}).join("–")).join(", ")};

/* --- Trajets : serveur public OSRM de FOSSGIS (OpenStreetMap), une demande par seconde au plus. Sans réponse : estimation, signalée. --- */
const json=async(u,ms=15e3,o={})=>{const a=new AbortController,m=setTimeout(()=>a.abort(),ms);try{const r=await fetch(u,{...o,signal:a.signal});if(!r.ok)throw new Error("HTTP "+r.status);return await r.json()}finally{clearTimeout(m)}};
const OSRM="https://routing.openstreetmap.de/routed-car/";
let dernierAppel=0,file=Promise.resolve();
const osrm=u=>{const p=file.catch(()=>{}).then(async()=>{const w=dernierAppel+1100-Date.now();if(w>0)await dodo(w);dernierAppel=Date.now();return json(OSRM+u)});file=p;return p};
const cle=p=>p.la.toFixed(4)+","+p.lo.toFixed(4),TR=new Map,co=p=>p.lo.toFixed(5)+","+p.la.toFixed(5);
const estime=(a,b)=>{const d=km(a,b)*1.35;return{s:d<.05?0:(d/45*60+3)*60,m:d*1000,est:true}};
const trajet=(a,b)=>cle(a)===cle(b)?{s:0,m:0}:TR.get(cle(a)+">"+cle(b))||estime(a,b);
async function matrice(P){const u=[...new Map(P.map(p=>[cle(p),p])).values()];if(u.length<2||u.every(a=>u.every(b=>a===b||TR.has(cle(a)+">"+cle(b)))))return true;
 try{const j=await osrm("table/v1/driving/"+u.map(co).join(";")+"?annotations=duration,distance");if(j.code!=="Ok")throw 0;u.forEach((a,i)=>u.forEach((b,k)=>{if(i!==k&&j.durations[i][k]!=null)TR.set(cle(a)+">"+cle(b),{s:j.durations[i][k]*1.1,m:j.distances[i][k]})}));return true}catch(e){return false}}
const TC=new Map;
async function trace(P){const k=P.map(cle).join(";");if(TC.has(k))return TC.get(k);const j=await osrm("route/v1/driving/"+P.map(co).join(";")+"?overview=full&geometries=geojson");if(j.code!=="Ok")throw new Error(j.code);const l=j.routes[0].geometry.coordinates.map(c=>[c[1],c[0]]);TC.set(k,l);return l}

/* --- Arrêts sur le trajet : café, plein, bouffe. On prend ce qui est près de la route, puis OSRM donne le vrai détour (une aire de l'autre côté de l'autoroute sort d'elle-même). --- */
const SERT={cafe:a=>a.t==="a"||a.t==="b"||a.t==="c"||(a.t==="f"&&a.shop)||(a.t==="q"&&a.auto),plein:a=>a.t==="f"||a.t==="a",deux:a=>a.t==="a"||(a.t==="f"&&a.shop),bouffe:a=>a.t==="k"||a.t==="q"||a.t==="r"||a.t==="b"||a.t==="a"};
async function arretsSur(A,type,de,vers,d,min,refus=new Set){
 const c=type+cle(de)+cle(vers)+d+Math.round(min/30);
 let l;try{l=await trace([de,vers])}catch(e){l=[[de.la,de.lo],[vers.la,vers.lo]]}
 const pas=[];let q=null;for(const p of l){const x={la:p[0],lo:p[1]};if(!q||km(q,x)>.15){pas.push(x);q=x}}
 const la0=Math.min(...pas.map(p=>p.la))-.02,la1=Math.max(...pas.map(p=>p.la))+.02,lo0=Math.min(...pas.map(p=>p.lo))-.03,lo1=Math.max(...pas.map(p=>p.lo))+.03,F=ferie(d),L=[];
 for(const a of A){if(!SERT[type](a)||a.la<la0||a.la>la1||a.lo<lo0||a.lo>lo1||refus.has(cle(a)))continue;const o=ouvert(a.h,d,min);if(o===0)continue;let m=1e9;for(const p of pas){const k=km(p,a);if(k<m)m=k}if(m>(a.t==="a"?3:o===1?4.5:type==="bouffe"?3:1.6))continue;
  /* sans horaire connu : une aire d'autoroute est en général ouverte jour et nuit, un commerce est à vérifier, surtout un jour férié */
  const doute=(o===1||a.t==="a"?0:a.t==="f"&&type==="plein"?1:F?14:min<420?8:4)+(type==="cafe"&&a.t==="c"&&o!==1&&min<570?6:0)+(type==="bouffe"&&a.t==="a"?5:0)+(type==="bouffe"&&a.t==="b"?1.5:0),gout=(type!=="bouffe"&&a.t==="a"?-6:0)+(type==="bouffe"&&a.t==="k"?-3:0);L.push({...a,ouv:o,m,p:m*2.5+doute+gout,doute,gout})}
 L.sort((x,y)=>x.p-y.p);const N=L.slice(0,22);if(!N.length)return[];
 try{const P=[de,...N,vers],n=N.length,j=await osrm("table/v1/driving/"+P.map(co).join(";")+"?annotations=duration,distance&sources="+[...Array(n+1).keys()].join(";")+"&destinations="+[...Array(n+1).keys()].map(i=>i+1).join(";"));if(j.code!=="Ok")throw 0;const D=j.durations,M=j.distances,base=D[0][n];
  N.forEach((a,i)=>{TR.set(cle(de)+">"+cle(a),{s:D[0][i]*1.1,m:M[0][i]});TR.set(cle(a)+">"+cle(vers),{s:D[i+1][n]*1.1,m:M[i+1][n]});a.det=Math.max(0,Math.round((D[0][i]+D[i+1][n]-base)*1.1/60))});TR.set(cle(de)+">"+cle(vers),{s:base*1.1,m:M[0][n]})}
 catch(e){N.forEach(a=>{a.det=Math.round(a.m*3)+2;a.est=true})}
 return N.map(a=>({...a,rang:a.det+a.doute+a.gout})).sort((x,y)=>x.rang-y.rang).filter((a,i,T)=>T.findIndex(b=>km(a,b)<.12)===i).slice(0,8)}

/* --- Le programme : une liste d'étapes (spots et arrêts) dans l'ordre --- */
const pointDe=e=>e.k==="spot"?(e.sp?e.sp.pa:e):e;
const pied=e=>e.k==="spot"?Math.ceil((e.sp?e.sp.mar:0)/70):0;
/* minutes entre deux étapes : route, marche, et la marge pour charger et décharger à chaque spot */
function liaison(a,b,marge){const t=trajet(pointDe(a),pointDe(b)),r=Math.round(t.s/60),m=(a.k==="spot"?pied(a)+marge/2:0)+(b.k==="spot"?pied(b)+marge/2:0);return{route:r,total:cle(pointDe(a))===cle(pointDe(b))?0:Math.round(r+m),km:t.m/1000,est:!!t.est}}
function horaire(P,marge){const E=P.s,n=E.length,i0=E.findIndex(e=>e.k==="spot"),dep=P.h?{k:"depart",...P.h}:null,o={e:[],dep:null,ret:null,km:0,est:false};if(!n)return o;
 const L=[];for(let i=0;i<n-1;i++)L.push(liaison(E[i],E[i+1],marge));let t=P.a;const de=[],a=[];const k=Math.max(0,i0);de[k]=t;a[k]=t+E[k].dur;
 for(let i=k-1;i>=0;i--){a[i]=de[i+1]-L[i].total;de[i]=a[i]-E[i].dur}for(let i=k+1;i<n;i++){de[i]=a[i-1]+L[i-1].total;a[i]=de[i]+E[i].dur}
 E.forEach((e,i)=>o.e.push({e,de:de[i],a:a[i],vers:L[i]||null}));L.forEach(l=>{o.km+=l.km;o.est=o.est||l.est});
 if(dep){const x=liaison(dep,E[0],marge),y=liaison(E[n-1],dep,marge);o.dep={t:de[0]-x.total,...x};o.ret={t:a[n-1]+y.total,...y};o.km+=x.km+y.km;o.est=o.est||x.est||y.est}
 o.fin=a[n-1];return o}
/* durées égales pour remplir la journée, au quart d'heure */
function remplir(P,marge){const E=P.s.filter(e=>e.k==="spot");if(!E.length)return;const h=horaire(P,marge),fixe=h.e.reduce((x,y,i)=>x+(y.vers&&i>=h.e.findIndex(z=>z.e.k==="spot")?y.vers.total:0),0)+P.s.slice(P.s.findIndex(e=>e.k==="spot")).reduce((x,e)=>x+(e.k==="spot"?0:e.dur),0),q=Math.floor((P.z-P.a-fixe)/E.length/15)*15;let reste=P.z-P.a-fixe-Math.max(30,q)*E.length;E.forEach(e=>{e.dur=Math.max(30,q);if(reste>=15){e.dur+=15;reste-=15}})}
/* l'ordre qui roule le moins, départ et retour compris ; tous les ordres jusqu'à 7 spots */
function ordonner(L,dep){if(L.length<2)return L;let m=null,mv=1e12;const co=(a,b)=>trajet(pointDe(a),pointDe(b)).s;const go=(p,r,v)=>{if(v>=mv)return;if(!r.length){const w=v+(dep?co(p[p.length-1],dep):0);if(w<mv){mv=w;m=p}return}r.forEach((x,i)=>go([...p,x],r.filter((_,k)=>k!==i),v+(p.length?co(p[p.length-1],x):dep?co(dep,x):0)))};if(L.length>7)return L;go([],L,0);return m}

/* --- Le programme tient dans le lien : rien n'est envoyé à un serveur, le navigateur garde pour lui tout ce qui suit le # --- */
const b64=s=>btoa(String.fromCharCode(...new TextEncoder().encode(s))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"");
const db64=s=>new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g,"+").replace(/_/g,"/")),c=>c.charCodeAt(0)));
const K1={spot:"s",cafe:"c",plein:"p",bouffe:"b",deux:"d"},K2=Object.fromEntries(Object.entries(K1).map(([a,b])=>[b,a])),r4=v=>Math.round(v*1e4),r5=v=>Math.round(v*1e5);
const coder=P=>"r1."+b64(JSON.stringify([P.d,P.a,P.z,P.e,P.n,P.h?[P.h.n,r4(P.h.la),r4(P.h.lo)]:0,P.s.map(e=>e.k==="spot"?["s",e.sp?r5(e.sp.la):r5(e.la),e.sp?r5(e.sp.lo):r5(e.lo),e.dur,e.sp?0:e.nom,e.es||0]:[K1[e.k],r5(e.la),r5(e.lo),e.dur,e.nom,e.t||"",e.det||0,e.ouv??-1,e.hr||"",e.auto?1:0]),P.note||"",P.c||"",P.q||0]));
function decoder(h,S){try{const m=String(h||"").match(/r1\.([\w-]+)/);if(!m)return null;const a=JSON.parse(db64(m[1])),P={d:a[0],a:a[1],z:a[2],e:a[3],n:a[4],h:a[5]?{n:a[5][0],la:a[5][1]/1e4,lo:a[5][2]/1e4}:null,note:a[7]||"",c:a[8]||"",q:a[9]||null,s:[]};
 if(!/^\d{4}-\d\d-\d\d$/.test(P.d)||!(P.a>=0&&P.z<=2880)||!["mix",...ESP].includes(P.e))return null;
 for(const x of a[6]){const la=x[1]/1e5,lo=x[2]/1e5,dur=borne(+x[3]||60,5,900);if(!isFinite(la)||!isFinite(lo)||!K2[x[0]])continue;if(x[0]==="s"){const sp=x[4]?null:S.find(s=>Math.abs(s.la-la)<.0002&&Math.abs(s.lo-lo)<.0003);P.s.push({k:"spot",la,lo,dur,sp:sp||null,nom:sp?"":String(x[4]||"").slice(0,60),es:x[5]||null})}else P.s.push({k:K2[x[0]],la,lo,dur,nom:String(x[4]||"").slice(0,60),t:x[5],det:+x[6]||0,ouv:x[7]<0?null:x[7],hr:String(x[8]||"").slice(0,40),auto:!!x[9]})}
 return P}catch(e){return null}}

/* --- Spots personnels --- */
/* La voie d'eau la plus proche (400 m au plus) : ce sont ses débits qui comptent pour ce spot. */
function eauDe(X,p){const k=Math.cos(p.la*Math.PI/180),seg=(a,b)=>{const ax=(a[1]-p.lo)*k,ay=a[0]-p.la,dx=(b[1]-a[1])*k,dy=b[0]-a[0],n=dx*dx+dy*dy,u=n?borne(-(ax*dx+ay*dy)/n,0,1):0;return Math.hypot(ax+u*dx,ay+u*dy)*111.2};let m=null,d=.4;
 for(const e of X.eaux)for(const l of e.l)for(let i=1;i<l.length;i++){const x=seg(l[i-1],l[i]);if(x<d){d=x;m={v:e.v,st:e.st}}}
 for(const l of X.lacs){let dans=false,x=9;for(let i=0,j=l.length-1;i<l.length;j=i++){const a=l[i],b=l[j];x=Math.min(x,seg(a,b));if((a[0]>p.la)!==(b[0]>p.la)&&p.lo<(b[1]-a[1])*(p.la-a[0])/(b[0]-a[0])+a[1])dans=!dans}if(dans||x<Math.min(d,.15)){m={v:null,st:-1};d=0}}
 if(m&&m.v&&m.st>=0){const s=spotVoisin(X.spots,m.v,p,3);if(s)m.st=s.st}return m}
const NMAX=60;
/* Envoyés par la Carte ou une vue 3D : #spots=50.36371,4.33310,Nom;… ; rien ne passe par un serveur. */
function lireSpots(h){const m=String(h||"").match(/[#&]spots=([^&]+)/);if(!m)return[];return m[1].split(";").map(x=>{const[a,b,...n]=x.split(","),p=lirePoint(a+", "+b);let nom="";try{nom=decodeURIComponent(n.join(","))}catch(e){}return p&&!p.err?{la:p.la,lo:p.lo,nom:nom.replace(/\s+/g," ").trim().slice(0,40)}:null}).filter(Boolean).slice(0,NMAX)}
const coderSpots=L=>"spots="+L.map(e=>e.la.toFixed(5)+","+e.lo.toFixed(5)+","+encodeURIComponent(e.nom||"")).join(";");
/* Collés à la main : un point seul, ou plusieurs lignes « nom : latitude, longitude ». */
function lireLignes(s){const L=(s||"").split(/\r?\n/).filter(x=>x.trim());if(L.length<2&&!/^[^:]*[^\d\s:][^:]*[:：]\s*-?\d/.test(L[0]||"")){const p=lirePoint(s);return{ok:p&&!p.err?[{...p,nom:""}]:[],non:p&&!p.err?0:1,err:p&&p.err||"non"}}
 const ok=[];let non=0;for(const x of L){const m=x.match(/^(.*?)\s*[:：]\s*(-?\d.*)$/),p=lirePoint(m?m[2]:x);if(p&&!p.err)ok.push({la:p.la,lo:p.lo,nom:m?m[1].trim().slice(0,40):""});else non++}return{ok:ok.slice(0,NMAX),non,err:"non"}}

/* --- Coordonnées ou lien de carte collés --- */
function lirePoint(t){let s=(t||"").trim();if(!s)return null;if(/(maps\.app\.goo\.gl|goo\.gl\/maps|g\.co\/kgs|share\.google)/i.test(s))return{err:"court"};try{s=decodeURIComponent(s)}catch(e){}
 const n="(-?\\d{1,3}\\.\\d+)",m=[...s.matchAll(new RegExp("!3d"+n+"!4d"+n,"g"))].pop()||s.match(new RegExp("[?&](?:q|query|ll|destination|daddr|center|coordinate)=(?:loc:)?\\s*"+n+"\\s*,\\s*"+n))||s.match(new RegExp("@"+n+","+n))||s.match(/(-?\d{1,3}[.,]\d{2,})\s*[°ºNn]?\s*[,;\s]\s*(-?\d{1,3}[.,]\d{2,})/);let a,b;
 if(m){a=parseFloat(m[1].replace(",","."));b=parseFloat(m[2].replace(",","."))}else{const g=[...s.matchAll(/(\d{1,3})\s*[°º]\s*(\d{1,2}(?:[.,]\d+)?)\s*['′’]\s*(?:(\d{1,2}(?:[.,]\d+)?)\s*["″”])?/g)];if(g.length!==2)return null;[a,b]=g.map(x=>+x[1]+parseFloat(x[2].replace(",","."))/60+(x[3]?parseFloat(x[3].replace(",","."))/3600:0))}
 if(a>2&&a<7&&b>49&&b<52)[a,b]=[b,a];return a>49&&a<52&&b>2&&b<7?{la:a,lo:b}:{err:"hors"}}
