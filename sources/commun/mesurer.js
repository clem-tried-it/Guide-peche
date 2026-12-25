/* Mesurer : un segment de droite et sa longueur, pour savoir si un endroit est à portée de lancer depuis le bord (25/12/2026).
   Le même outil sur la Carte et sur la carte des vues 3D ; la page garde ses gestes et lui passe le doigt quand la mesure est ouverte.
   const M=Mesure({ecran:p=>[x,y], monde:(x,y)=>p, metres:(a,b)=>m, langue:()=>"fr", change:()=>{…}});   change : la page redessine et met à jour son texte
   M.ouvrir(oui) · M.effacer() · M.ouvert · M.d (mètres, ou null) · M.a, M.b · M.texte (« 32 m »)
   Un doigt : M.saisir(x,y), M.tirer(x,y), M.relacher(x,y,{annule,toucher}). Un deuxième doigt arrive : M.lacher(). Dessin : M.tracer(contexte,largeur,hauteur,haut). */
const Mesure=o=>{
let r=null,prise=null;const POL='"Schibsted Grotesk","Helvetica Neue",Helvetica,Arial,sans-serif',NOIR="rgba(5,8,11,.85)";
const d=()=>r&&r.a&&r.b?o.metres(r.a,r.b):null,nb=(v,n)=>{const s=v.toFixed(n);return o.langue()==="fr"?s.replace(".",","):s},ec=m=>m<9.95?nb(m,1)+"\u00a0m":m<999.5?Math.round(m)+"\u00a0m":nb(m/1000,m<9995?2:1)+"\u00a0km";
const M={get ouvert(){return!!r},get d(){return d()},get a(){return r&&r.a||null},get b(){return r&&r.b||null},get texte(){const m=d();return m===null?"":ec(m)},
ouvrir(oui){r=oui?{}:null;prise=null;o.change()},effacer(){if(r){r={};prise=null;o.change()}},
/* un bout déjà posé, sous le doigt ou tout près : on le reprend sans le faire sauter */
saisir(x,y){let k=null,q=34;for(const i of["a","b"])if(r[i]){const p=o.ecran(r[i]),h=Math.hypot(p[0]-x,p[1]-y);if(h<q){q=h;k=i}}const p=k&&o.ecran(r[k]);prise={k,dx:k?p[0]-x:0,dy:k?p[1]-y:0,p:o.monde(x,y),n:performance.now(),avant:{...r}}},
tirer(x,y){if(!prise)return;if(!prise.k){r={a:prise.p};prise.k="b"}r[prise.k]=o.monde(x+prise.dx,y+prise.dy);prise.vif=true;o.change()},
/* un deuxième doigt : on voulait zoomer, le segment d'avant revient */
lacher(){if(prise&&performance.now()-prise.n<400)r=prise.avant;prise=null;o.change()},
/* deux touchers marchent aussi : le départ, puis l'arrivée */
relacher(x,y,{annule,toucher}={}){const p=prise;prise=null;if(p&&!annule&&toucher&&!p.k){const q=o.monde(x,y);r=r.a&&!r.b?{a:r.a,b:q}:{a:q}}o.change()},
tracer(c,W,H,haut){if(!r||!r.a)return;const A=o.ecran(r.a),B=r.b?o.ecran(r.b):null,borne=(v,a,b)=>Math.max(a,Math.min(b,v)),trait=(f,w,k)=>{c.strokeStyle=k;c.lineWidth=w;c.beginPath();f();c.stroke()};c.save();c.lineCap="round";c.setLineDash([]);
 if(B){const l=Math.hypot(B[0]-A[0],B[1]-A[1]),m=d(),u=l?[(B[0]-A[0])/l,(B[1]-A[1])/l]:[1,0],px=l&&m?l/m:0,pas=[10,50,100,500,1e3,5e3,1e4,5e4].find(q=>q*px>=13),corps=()=>{c.moveTo(...A);c.lineTo(...B)};
  /* un cran tous les 10 m, plus long tous les 50 m ; de loin, tous les 50, 100, 500 m… */
  const crans=()=>{if(pas&&px)for(let q=pas*px,i=1;q<l-5&&i<400;q+=pas*px,i++){const h=i%5?4:7,x=A[0]+u[0]*q,y=A[1]+u[1]*q;c.moveTo(x-u[1]*h,y+u[0]*h);c.lineTo(x+u[1]*h,y-u[0]*h)}};
  trait(()=>{corps();crans()},5.5,NOIR);trait(corps,2.4,"#fff");trait(crans,1.8,"#fff")}
 for(const[k,P]of[["a",A],["b",B]]){if(!P)continue;const tenu=prise&&prise.vif&&prise.k===k;
  if(tenu)for(const[w,q]of[[3.4,NOIR],[1.4,"#fff"]])trait(()=>{for(const[a,b]of[[1,0],[-1,0],[0,1],[0,-1]]){c.moveTo(P[0]+a*12,P[1]+b*12);c.lineTo(P[0]+a*46,P[1]+b*46)}},w,q);   /* une croix qui dépasse du doigt */
  c.beginPath();c.arc(P[0],P[1],7,0,7);c.fillStyle="#fff";c.fill();trait(()=>c.arc(P[0],P[1],8,0,7),2,NOIR);c.beginPath();c.arc(P[0],P[1],2,0,7);c.fillStyle="#0b0f14";c.fill()}
 if(B){const s=ec(d());c.font="800 18px "+POL;const w=c.measureText(s).width+22,vif=prise&&prise.vif&&(prise.k==="a"?A:B);let x,y;
  if(vif){x=vif[0];y=vif[1]-74;if(y<(haut||0)+18){y=vif[1]-20;x+=x>W/2?-(w/2+62):w/2+62}}   /* au-dessus du doigt ; à côté, tout en haut de l'écran */
  else{const l=Math.hypot(B[0]-A[0],B[1]-A[1])||1;let nx=-(B[1]-A[1])/l,ny=(B[0]-A[0])/l;if(ny>0){nx=-nx;ny=-ny}const e=20+Math.abs(nx)*w/2;x=(A[0]+B[0])/2+nx*e;y=(A[1]+B[1])/2+ny*e}
  x=borne(x,w/2+6,W-w/2-6);y=borne(y,22,H-22);c.fillStyle="rgba(11,14,17,.92)";c.beginPath();c.roundRect?c.roundRect(x-w/2,y-16,w,32,8):c.rect(x-w/2,y-16,w,32);c.fill();c.fillStyle="#fff";c.textAlign="center";c.textBaseline="middle";c.fillText(s,x,y+1)}
 c.restore()}};
return M};
