/* Le lit creusé : même matière que l'accueil (sable au fond, paroi du côté de la lumière, eau au milieu).
   Un « canal » suit un axe (v : de haut en bas, h : de gauche à droite) ; centre, demi-largeur du sable et demi-largeur de l'eau sont donnés pour chaque pixel de cet axe. */
const BRUIT=(()=>{const T=new Float32Array(65536);let s=7;for(let i=0;i<65536;i++){s=(s*16807)%2147483647;T[i]=s/2147483647}return T})();
const grain=(x,y)=>{const i=Math.floor(x),q=Math.floor(y),a=x-i,b=y-q,u=a*a*(3-2*a),w=b*b*(3-2*b),l=(q&255),m=((q+1)&255),i0=(i&255)<<8,i1=((i+1)&255)<<8;return(BRUIT[i0|l]*(1-u)+BRUIT[i1|l]*u)*(1-w)+(BRUIT[i0|m]*(1-u)+BRUIT[i1|m]*u)*w};
const pente=(a,b,x)=>{x=(x-a)/(b-a);x=x<0?0:x>1?1:x;return x*x*(3-2*x)};
/* courbe monotone par points (px croissants) : pas de rebond inventé entre deux débits */
function lisser(X,Y,n){const m=X.length,d=[],g=[],o=new Float32Array(n);for(let i=0;i<m-1;i++)d[i]=(Y[i+1]-Y[i])/(X[i+1]-X[i]);for(let i=0;i<m;i++)g[i]=!i?d[0]:i===m-1?d[m-2]:d[i-1]*d[i]<=0?0:2*d[i-1]*d[i]/(d[i-1]+d[i]);
 let j=0;for(let x=0;x<n;x++){if(x<=X[0]){o[x]=Y[0];continue}if(x>=X[m-1]){o[x]=Y[m-1];continue}while(X[j+1]<x)j++;const h=X[j+1]-X[j],u=(x-X[j])/h,u2=u*u,u3=u2*u;o[x]=(2*u3-3*u2+1)*Y[j]+(u3-2*u2+u)*h*g[j]+(3*u2-2*u3)*Y[j+1]+(u3-u2)*h*g[j+1]}return o}
function creuser(cv,W,H,m,canaux,o={}){
 cv.width=W;cv.height=H;const c=cv.getContext("2d"),im=c.createImageData(W,H),A=im.data,sable=o.sable||[224,192,138],roche=o.roche||[96,82,62],eau=o.eau||[132,206,234],clair=o.clair||[206,238,248],mur=(o.mur||4)*m,X0=mur*.75,Y0=mur*1.5;
 for(const k of canaux){const v=k.sens==="v",{c:C,s:Ls,e:Le,de,a}=k,n=v?H:W,co=new Float32Array(n);let M=0;for(let i=0;i<n;i++){const p=(C[Math.min(n-1,i+2)]-C[Math.max(0,i-2)])/4;co[i]=1/Math.sqrt(1+p*p);if(Ls[i]>M)M=Ls[i]}
  const T=(x,y)=>{let t=(v?y:x)|0;return t<0?0:t>=n?n-1:t};
  /* distance signée au bord du sable : négative dans le lit ; bouts arrondis */
  const sd=(x,y)=>{const t=T(x,y),q=v?y:x,l=Math.abs((v?x:y)-C[t])*co[t],b=q<de?de-q:q>a?q-a:0;return(b?Math.hypot(b,l):l)-Ls[t]};
  let lo=1e9,hi=-1e9;for(let i=Math.max(0,de|0);i<Math.min(n,a);i++){const r=Ls[i]/co[i]+6*m;if(C[i]-r<lo)lo=C[i]-r;if(C[i]+r>hi)hi=C[i]+r}
  const x0=Math.max(0,Math.floor(v?lo:de-M-6*m)),x1=Math.min(W,Math.ceil(v?hi:a+M+6*m)),y0=Math.max(0,Math.floor(v?de-M-6*m:lo)),y1=Math.min(H,Math.ceil(v?a+M+6*m:hi));
  for(let y=y0;y<y1;y++)for(let x=x0;x<x1;x++){const d0=sd(x,y);if(d0>5*m)continue;
   const rug=(grain(x/(3.4*m),y/(3.4*m))-.5)*2.1*m+(grain(x/(1.2*m),y/(1.2*m))-.5)*.8*m,d=d0+rug,i=(y*W+x)*4;if(d>3.2*m)continue;
   const t=T(x,y),L=Ls[t],dedans=1-pente(-.7*m,.7*m,d);let R=0,G=0,B=0,al=0;
   if(dedans>.01){const paroi=pente(-.9*m,.5*m,sd(x,y-mur)+rug*.6)*(d<0?1:.6),om=pente(-L*.5,L*.1,sd(x-X0,y-Y0)+rug);
    const h=(p,q)=>grain(p/(4.6*m),q/(3.4*m))*.62+grain(p/(2*m)+40,q/(1.6*m))*.38,bo=(h(x+m*.8,y+m*.8)-h(x-m*.8,y-m*.8))*1.25,gr=(grain(x/(.55*m),y/(.55*m))-.5)*.16;let l1=(1-bo*.95+gr)*(1-.5*om);l1=l1<.2?.2:l1>1.16?1.16:l1;R=sable[0]*l1;G=sable[1]*l1;B=sable[2]*l1;
    if(paroi>0){const st=(.42+.55*grain(x/(1.25*m),y/(7*m)+9))*(.62+.5*(1-pente(0,mur,-d0)));R+=(roche[0]*st-R)*paroi;G+=(roche[1]*st-G)*paroi;B+=(roche[2]*st-B)*paroi}
    const l=Math.abs((v?x:y)-C[t])*co[t],E=Le[t],u=v?y:x,z=(v?x:y)-C[t];if(E>.2*m){const bd=l-E+(grain(x/(5*m)+7,y/(5*m))-.5)*Math.min(3*m,E*.5),w=(1-pente(-.9*m,.9*m,bd))*(1-paroi);
     if(w>0){/* filets le long du courant, plus clairs au milieu */const s=(grain(u/(15*m),z/(1.5*m)+31)-.5)*.62+(grain(u/(7*m)+90,z/(.8*m))-.5)*.34,q=Math.min(1,Math.max(0,.30+.42*(1-Math.min(1,l/E))+s*.8)),f=.93+.12*s-.16*om;R+=((eau[0]+(clair[0]-eau[0])*q)*f-R)*w;G+=((eau[1]+(clair[1]-eau[1])*q)*f-G)*w;B+=((eau[2]+(clair[2]-eau[2])*q)*f-B)*w}}
    al=dedans*255}
   if(dedans<1){const bord=(1-pente(-.4*m,3*m,d))*.5*255;if(bord>al){const p=al/bord;R*=p;G*=p;B*=p;al=bord}}
   if(al>=A[i+3]){A[i]=R;A[i+1]=G;A[i+2]=B;A[i+3]=al}}}
 c.putImageData(im,0,0);
 /* lueur de l'eau : une ombre portée claire, dessinée derrière (les filtres de canevas n'existent pas dans tous les Safari) */
 c.globalCompositeOperation="destination-over";for(const k of canaux){const v=k.sens==="v",pas=3;for(const[f,al]of[[7,.55],[17,.4]]){c.save();c.shadowColor="rgba(116,198,230,"+al+")";c.shadowBlur=2*f*m;c.shadowOffsetX=W*3;c.fillStyle="#000";c.beginPath();const P=[],Q=[];for(let t=Math.max(0,k.de|0);t<Math.min(v?H:W,k.a);t+=pas){const e=k.e[t]*1.02;P.push([t,k.c[t]-e]);Q.push([t,k.c[t]+e])}[...P,...Q.reverse()].forEach(([t,z],i)=>{const x=(v?z:t)-W*3,y=v?t:z;i?c.lineTo(x,y):c.moveTo(x,y)});c.fill();c.restore()}}
 c.globalCompositeOperation="source-over"}
