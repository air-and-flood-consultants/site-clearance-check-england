// tool.py in the browser: the same steps, the same words
const S=DATA.settings,FIRST=2018,$=i=>document.getElementById(i),pct=v=>v==null?'not known':even(v*100)+'%';
const day=d=>new Date(d+'T12:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'});
const both=a=>a.length<2?a.join(''):a.slice(0,-1).join(', ')+' and '+a[a.length-1];
function frame(polys,corner){const[x,y]=corner,p=polys.flat(2),xs=p.map(v=>v[0]),ys=p.map(v=>v[1]),x0=Math.min(...xs),x1=Math.max(...xs),y0=Math.min(...ys),y1=Math.max(...ys);
const l=x+Math.floor((x0-x-320)/20)*20,r=x+Math.ceil((x1-x+320)/20)*20,t=y-Math.floor((y-y1-320)/20)*20,b=y-Math.ceil((y-y0+320)/20)*20;
return{b:[Math.max(l,x),Math.max(b,y-109800),Math.min(r,x+109800),Math.min(t,y)],whole:x0>x&&x1<x+109800&&y1<y&&y0>y-109800}}
const toGrid=(ll,epsg)=>ll.map(rings=>rings.map(r=>r.map(([a,b])=>utm(a,b,epsg))));
function tileFor(found,ll){let best=null;const seen={};for(const i of found)seen[i.tile]=i;
for(const v of Object.values(seen)){const polys=toGrid(ll,v.epsg),{b,whole}=frame(polys,v.corner),[x,y]=v.corner;
const pieces=(Math.ceil((b[2]-x)/10240)-Math.floor((b[0]-x)/10240))*(Math.ceil((y-b[1])/10240)-Math.floor((y-b[3])/10240)),key=[whole?0:1,-(b[2]-b[0])*(b[3]-b[1]),pieces,v.tile];
const less=(p,q)=>{for(let i=0;i<4;i++){if(p[i]<q[i])return true;if(p[i]>q[i])return false}return false};if(!best||less(key,best.key))best={key,v,polys,b}}return best}
function maskOf(polys,b,w,h){const inside=new Uint8Array(w*h),around=new Uint8Array(w*h);let n=0;for(let i=0;i<h;i++)for(let j=0;j<w;j++){const x=b[0]+(j+.5)*10,y=b[3]-(i+.5)*10,k=i*w+j;
if(insideOf(polys,x,y)){inside[k]=1;n++}else{const d=distanceTo(polys,x,y);if(d>=20&&d<=300)around[k]=1}}return{inside,around,n}}
async function clearest(groups,b,m,w,h,look,step){return(await pool(groups,6,async g=>{let best=null;for(const v of[...g].sort((p,q)=>p.cloud-q.cloud||(p.date<q.date?-1:1)).slice(0,look)){const c=await clearView(v,b,w,h);let s=0;
for(let i=0;i<c.length;i++)if(m.inside[i]&&c[i])s++;s/=m.n;if(s>=.8&&(!best||Math.round(s*10)>Math.round(best.s*10))){const g=await greenness(v,b,c);if(g)best={v,g,s}}if(best&&Math.round(best.s*10)>=10)break}return best},step)).filter(Boolean).sort((p,q)=>p.v.date<q.v.date?-1:1)}
const stackOf=got=>({g:got.map(x=>x.g),d:got.map(x=>x.v.date)});

// the seasons and the verdict
// on the second look only the seasons in "only" are judged again, the others keep their first figures
// only a season in "called" can make it a loss. At a loss, every season that took S.step of the site or more is a step of it, and those from S.least_step up to that are kept apart as small
function judge(stack,dates,m,now,first,only,called){const last=+now.slice(5,7)>=10?+now.slice(0,4):+now.slice(0,4)-1,years=[];for(let y=FIRST;y<=last;y++)years.push(y);
const peak=seasons(stack,dates,years),f=falls(peak,m.around,S.green_from),N=m.inside.length,rows=[],steps=[];let loss=false;
years.forEach((y,i)=>{let known=0,green=0,next=0,once=0,last2=0;const gone=new Uint8Array(N);
for(let p=0;p<N;p++){if(!m.inside[p])continue;if(!isNaN(peak[i][p])){known++;if(peak[i][p]>=S.green_from)green++}if(i+1<years.length&&!isNaN(peak[i+1][p]))next++;
if(f[i]&&f[i].before[p]>=S.green_from&&f[i].fall[p]>=S.drop){once++;if(f[i].still&&f[i].still[p]>=S.drop*.5){last2++;gone[p]=1}}}
const r={season:y,images:dates.filter(d=>+d.slice(0,4)===y).length,seen:known>=.8*m.n,green_share:known?round(green/known,3):null,fell_share:i>=2?round(once/m.n,3):null,lost_share:i>=2&&i+1<years.length&&next>=.8*m.n?round(last2/m.n,3):null};
if(only&&!only.includes(y)){rows.push(first[i]);return}rows.push(r);if(r.lost_share==null||r.lost_share<S.least_step||last2<S.least_lost)return;
const mid=q=>{const l=[];for(let p=0;p<N;p++)if(gone[p])l.push(q[p]);return even(median(l))};steps.push({season:y,share_of_site:r.lost_share,hectares:round(last2/100,2),gone,greenness_before:mid(f[i].before),greenness_after:mid(peak[i])});
if(r.lost_share>=S.share&&(!called||called.includes(y)))loss=true});
const out={seasons:rows,warnings:[]},unseen=rows.filter(r=>!r.seen).map(r=>r.season),st=rows.slice(0,2).map(r=>r.green_share).filter(v=>v!=null),top=Math.max(0,...st),end=rows[rows.length-1];
let few=[];if(loss){few=steps.filter(v=>v.share_of_site<S.step);steps.splice(0,steps.length,...steps.filter(v=>v.share_of_site>=S.step));let n=0;for(let p=0;p<N;p++)if(steps.some(v=>v.gone[p]))n++;const big=steps.reduce((p,q)=>q.share_of_site>p.share_of_site?q:p);
out.answer='lasting loss';out.loss={share_of_site:round(n/m.n,3),hectares:round(n/100,2),first_season:steps[0].season,largest_season:big.season,greenness_before:big.greenness_before,greenness_after:big.greenness_after,steps,small:few}}
else if(end.fell_share!=null&&end.fell_share>=S.share)out.answer='fall in the latest season only';
else if(unseen.length>1){out.answer='cannot tell';out.why=`In ${unseen.length} of ${rows.length} seasons there were too few clear views of the site (${unseen.join(', ')}).`}
else if(!st.length||top<S.least_green){out.answer='cannot tell';out.why=`In 2018 and 2019 no more than ${pct(top)} of the site was green, so there was little to lose. Anything removed before 2018 cannot be seen.`}
else out.answer='no lasting loss seen';
if(unseen.length&&out.answer!=='cannot tell')out.warnings.push(`Too few clear views in ${unseen.join(', ')}. A change in that season could be missed or dated a year out.`);
if(st.length&&top>=S.least_green&&top<.5&&out.answer==='no lasting loss seen')out.warnings.push(`Only ${pct(top)} of the site was green in 2018 or 2019. The answer is about that part.`);
if(loss&&out.loss.greenness_after>=S.green_from)out.warnings.push(`The ground that changed was still fairly green afterwards (${out.loss.greenness_after} on a scale from 0 to 100, against ${out.loss.greenness_before} before). Grass where trees stood looks like this, and so does a poorer crop.`);
const early=loss?few.filter(v=>v.season<steps[0].season):[];if(early.length)out.warnings.push(`Before ${steps[0].season} a smaller part of the site also looked gone: ${listed(early.map(v=>`${pct(v.share_of_site)} in ${v.season}`))}. That is under ${pct(S.step)} of the site, too little to count, so it is not in the figures. Look at the pictures of those years if it matters what went first.`);
const ends=rows.slice(-2).map(r=>r.green_share).filter(v=>v!=null);
if(out.answer==='no lasting loss seen'&&st.length&&ends.length===2&&Math.min(...st)-Math.max(...ends)>=S.share)out.warnings.push(`The green share of the site went down in smaller steps, from ${pct(Math.min(...st))} or more in ${rows.slice(0,2).filter(r=>r.green_share!=null).map(r=>r.season).join(' and ')} to ${pct(Math.max(...ends))} or less in the last two seasons. Look at the seasons one by one, and check a smaller outline around the part that changed.`);
if(st.length===2&&st[0]-st[1]>=S.share)out.warnings.push(`The green share of the site was ${pct(st[0])} in 2018 and ${pct(st[1])} in 2019. The tool cannot tell a loss in 2019 from a passing change, so look at pictures of those two years.`);
if(loss&&(end.fell_share||0)>=S.share)out.warnings.push(`In ${end.season}, the latest season, ${pct(end.fell_share)} of the site was much less green than before. It takes another season to know whether that lasts, so it is not counted here.`);
const back=rows.filter(r=>r.lost_share!=null&&r.lost_share<S.share&&S.share<=r.fell_share).map(r=>r.season);
if(back.length)out.warnings.push(`In ${back.join(' and ')} much of the site was less green, and it had come back a season later. This is common on farmland. It can also be ground that was cleared and then grew weeds, so look at a picture of that season.`);return out}

const DAY=864e5,num=d=>Date.parse(d+'T00:00:00Z')/DAY,mean=v=>v.reduce((a,b)=>a+b,0)/v.length;
function when(stack,dates,gone,around,year){const mid=(g,w,least)=>{const v=[];let n=0;for(let p=0;p<w.length;p++)if(w[p]){n++;if(g[p]!==NO)v.push(g[p])}return v.length>=Math.max(5,least*n)?median(v):NaN};
const v=stack.map(g=>mid(g,gone,.6)-mid(g,around,.3)),t=dates.map(num),a=num(`${year-1}-04-01`),z=num(`${year}-09-30`),use=[],fall=[];
v.forEach((q,i)=>{if(isNaN(q)||t[i]<a||t[i]>z)return;const past=[];for(const back of[365,730]){let k=-1,g0=1e9;v.forEach((r,j)=>{const g=Math.abs(t[j]-(t[i]-back));if(!isNaN(r)&&g<=40&&t[j]<a&&g<g0){g0=g;k=j}});if(k>=0)past.push(v[k])}if(past.length){use.push(i);fall.push(mean(past)-q)}});
if(use.length<5)return null;let low=Infinity,at=0;for(let k=1;k<fall.length;k++){const p=fall.slice(0,k),q=fall.slice(k),b=mean(p),c=mean(q);if(c<=b)continue;const s=p.reduce((x,y)=>x+(y-b)**2,0)+q.reduce((x,y)=>x+(y-c)**2,0);if(s<low){low=s;at=k}}
return at?[dates[use[at-1]],dates[use[at]],use.length]:null}

const shift=(d,n)=>new Date((num(d)+n)*DAY).toISOString().slice(0,10),listed=v=>v.length<2?String(v[0]):v.slice(0,-1).join(', ')+' and '+v[v.length-1],LAWDAY='2020-01-30';
// whether a step of the loss looks to be before or after a day
function side(v,d){if(!v.between)return d>`${v.season}-09-30`?'before':d<`${v.season-2}-04-01`?'after':'not dated';const[a,b]=v.between,k=S.margin_days;return shift(b,k)<=d?'before':shift(a,-k)>=d?'after':a<d&&d<b?'between the images':'too close'}
function timing(steps,d,name){const s=steps.map(v=>side(v,d));if(steps.length===1||(new Set(s).size===1&&(s[0]==='before'||s[0]==='after'))){const it=steps.length===1?'it':'every step',big=name[0].toUpperCase()+name.slice(1);
return{before:` So ${it} looks to be before ${name}.`,after:` So ${it} looks to be after ${name}.`,'between the images':` ${big} lies between those two images, so this cannot say which side of it the loss was.`,'too close':` ${big} is less than ${S.margin_days} days from those images, too close to say which side of it the loss was.`,'not dated':` This cannot say which side of ${name} it was.`}[s[0]]}
const k=s.map(v=>v==='before'||v==='after'?v:''),parts=[...new Set(k)].map(q=>{const y=listed(steps.filter((v,i)=>k[i]===q).map(v=>v.season));return q?`the loss of ${y} looks to be ${q} it`:`for the loss of ${y} this cannot say`});return` Set against ${name}: ${parts.join('; ')}.`}
function words(o,applied){const a=o.answer;let t;if(a==='lasting loss'){const q=o.loss,s=q.steps,many=s.length>1,dated=s.filter(v=>v.between);t=`A lasting ${q.greenness_after<S.green_from?'loss of':'fall in'} green cover on ${pct(q.share_of_site)} of the site (${q.hectares} hectares), first seen in the growing season of ${q.first_season}.`;
if(many)t+=` It went in ${s.length} steps: ${listed(s.map(v=>`${pct(v.share_of_site)} in ${v.season}`))}. The largest was in ${q.largest_season}.`;
if(dated.length)t+=` The greenness fell most between the images of ${dated.map(v=>`${day(v.between[0])} and ${day(v.between[1])}`+(many?` for the loss of ${v.season}`:'')).join('; of ')}.`;
if(dated.length<s.length)t+=' There were too few clear images to narrow the dates down'+(many?` for ${listed(s.filter(v=>!v.between).map(v=>v.season))}.`:'.');
t+=timing(s,LAWDAY,'30 January 2020');if(applied)t+=timing(s,applied,`the application of ${day(applied)}`)}
else if(a==='fall in the latest season only'){const r=o.seasons[o.seasons.length-1];t=`${pct(r.fell_share)} of the site was much less green in ${r.season} than in the seasons before. It takes another season to know whether that lasts.`}
else if(a==='cannot tell')t='Cannot tell. '+o.why;
else{const r=o.seasons.filter(v=>v.lost_share!=null);const w=r.length?` from ${r[0].season} to ${r[r.length-1].season}`:'';
t=o.warnings.some(v=>v.includes('in smaller steps'))?`Green cover on this site went down in smaller steps${w}. In no single season was ${pct(S.share)} of the site or more lost for good, which is what we call a sudden loss.`:`No sudden lasting loss of green cover on ${pct(S.share)} of the site or more seen${w}.`;
const top=r.reduce((p,q)=>!p||q.lost_share>p.lost_share?q:p,null);if(top&&top.lost_share>=.1)t+=` The most in one season was ${pct(top.lost_share)}, in ${top.season}. `+(top.lost_share>=S.share?'That is only a few squares of 10 metres, too few to call a loss.':'That is too small a share for us to call a loss, but look at the pictures of that season.');t+=' Small losses, single trees and hedges can be missed.'}o.says=t;return o}

const near=(d,y)=>`${y-2}-06-01`<=d&&d<=`${y}-09-30`;  // whether an image helps to date a loss first seen in that season
const inEngland=(x,y)=>insideOf(DATA.england,x,y);
function flat(ll){const k=Math.cos(ll[0][0][0][1]*Math.PI/180)*111320;return ll.map(rs=>rs.map(r=>r.map(([a,b])=>[a*k,b*111200])))}
async function check(ll,applied,say){const now=new Date().toISOString().slice(0,10),size=areaOf(toGrid(ll,ll[0][0][0][0]<0?32630:32631))/1e4,site={hectares:round(size,2)},checked=now;
if(applied&&applied>now)throw new CannotAnswer('That application date is in the future.');if(applied&&+applied.slice(0,4)<2019)throw new CannotAnswer('The images start in 2018, so nothing can be said for an application before 2019.');
const pts=ll.flat(2);if(!pts.some(p=>inEngland(p[0],p[1])))throw new CannotAnswer('That site is not in England. The rule on earlier clearance is in English planning law, and the method was only tested in England.');
const dry=pts.filter(p=>inEngland(p[0],p[1])).length;if(dry<pts.length/2)throw new CannotAnswer(DATA.edge);const edge=dry<pts.length?[DATA.part]:[];
if(size>100)throw new CannotAnswer(`That outline is ${Math.round(size).toLocaleString('en-GB')} hectares. The tool takes up to 100. Check the outline, or split the site.`);
if(size<S.least_hectares)return{checked,site,warnings:edge,answer:'cannot tell',says:`Cannot tell. The site is ${size.toFixed(2)} hectares, and under ${S.least_hectares} hectares the squares of 10 metres are too coarse.`};
say('Looking for images');const r=ll[0][0],cx=mean(r.slice(1).map(p=>p[0])),cy=mean(r.slice(1).map(p=>p[1]));let found=await search(cx,cy,FIRST+'-04-01',now,80);if(!found.length)throw new CannotAnswer('The image search found nothing here.');
const{v,polys,b}=tileFor(found,ll);found=found.filter(i=>i.tile===v.tile);const w=Math.round((b[2]-b[0])/10),h=Math.round((b[3]-b[1])/10),m=maskOf(polys,b,w,h);
if(m.n<S.least_pixels)return{checked,site,warnings:edge,answer:'cannot tell',says:`Cannot tell. Only ${m.n} squares of 10 metres have their middle inside the site, and at least ${S.least_pixels} are needed. It is too small or too narrow.`};
let deep=0;for(let i=0;i<h;i++)for(let j=0;j<w;j++)if(m.inside[i*w+j])deep=Math.max(deep,distanceTo(polys,b[0]+(j+.5)*10,b[3]-(i+.5)*10));
if(deep<5)return{checked,site,warnings:edge,answer:'cannot tell',says:'Cannot tell. The site is about 10 metres wide or less, so every square of 10 metres is mixed with the land next to it.'};
const groups={};for(const i of found)for(const[p,q]of PARTS)if(p<=i.date.slice(5)&&i.date.slice(5)<=q)(groups[i.date.slice(0,4)+p]=groups[i.date.slice(0,4)+p]||[]).push(i);
const list=Object.keys(groups).sort().map(k=>groups[k]);let k=0;const step=(text,n)=>()=>say(`${text}: ${++k} of ${n}`);
const got=await clearest(list,b,m,w,h,6,step('Reading clear images',list.length));if(!got.length)return{checked,site,warnings:edge,answer:'cannot tell',says:'Cannot tell. There was no clear view of the site.'};
const st=stackOf(got);let out=judge(st.g,st.d,m,now),more=[];
if(out.loss){// three images a year can miss the weeks in which a crop is green, so a suspected loss is judged again with one image for every month
const first=out.seasons,called=first.filter(r=>(r.lost_share||0)>=S.share).map(r=>r.season),small=first.filter(r=>(r.lost_share||0)>=S.least_step&&r.lost_share<S.share).map(r=>r.season),have=new Set(got.map(g=>g.v.date)),done=new Set();
const again=async list=>{const years=new Set(list.flatMap(y=>[y-2,y-1,y,y+1])),mm={};for(const i of found){const mo=i.date.slice(5,7),key=i.date.slice(0,7);if(!done.has(key)&&(list.some(y=>near(i.date,y))||(years.has(+i.date.slice(0,4))&&mo>='04'&&mo<='09')))(mm[key]=mm[key]||[]).push(i)}
Object.keys(mm).forEach(q=>done.add(q));const l2=Object.keys(mm).sort().map(q=>mm[q]);k=0;more=[...more,...await clearest(l2,b,m,w,h,4,step('Taking a second look, month by month',l2.length))].sort((p,q)=>p.v.date<q.v.date?-1:1);
const all=stackOf([...got,...more.filter(g=>!have.has(g.v.date))].sort((p,q)=>p.v.date<q.v.date?-1:1));return judge(all.g,all.d,m,now,first,list,called)};
out=await again(called);if(out.loss&&small.length)out=await again([...called,...small].sort());  // where a loss stands, its smaller steps are looked at twice as well
const gone=out.seasons.filter(r=>called.includes(r.season)&&!((r.lost_share||0)>=S.share)).map(r=>r.season);
if(gone.length)out.warnings.push(`For ${gone.join(' and ')} three images a year suggested a loss, and a second look with an image for every month did not bear it out. So it is not called one. This is common on farmland.`)}
out.checked=checked;out.site={...site,pixels:m.n};out.warnings.unshift(...edge);
if(size<S.small_hectares)out.warnings.push(`This is a small site, only ${m.n} squares of 10 metres. The edges are blurred, so the share and the dates are rough.`);
for(const v of out.loss?[...out.loss.steps,...out.loss.small]:[]){const y=v.season,s2=stackOf(more.filter(g=>near(g.v.date,y))),t=s2.g.length?when(s2.g,s2.d,v.gone,m.around,y):null;delete v.gone;v.between=t?t.slice(0,2):null;v.images_used=t?t[2]:null}
say('Reading two pictures');const lost=out.loss?out.loss.steps.map(v=>v.season):[],y=out.loss&&Math.min(...lost),z=Math.max(...lost),vis=got.map(g=>g.v).filter(q=>q.files.visual),first=vis.filter(q=>!y||+q.date.slice(0,4)<y),lasts=vis.filter(q=>!y||+q.date.slice(0,4)>=z);
if(first.length&&lasts.length){const a=y?first[first.length-1]:first[0],mo=q=>+q.date.slice(5,7),c=y?lasts.filter(q=>q.date.slice(0,4)===lasts[0].date.slice(0,4)).reduce((p,q)=>Math.abs(mo(q)-mo(a))<Math.abs(mo(p)-mo(a))?q:p):lasts[lasts.length-1];
out.pictures=await Promise.all([a,c].map(async q=>{const d=await read(q,'visual',b,10),e=document.createElement('canvas');e.width=w;e.height=h;const x=e.getContext('2d'),im=x.createImageData(w,h);for(let p=0;p<w*h;p++){for(let z=0;z<3;z++)im.data[p*4+z]=255*(d[z][p]/255)**.65;im.data[p*4+3]=255}x.putImageData(im,0,0);return{date:q.date,src:e.toDataURL(),b,polys}}))}
return words(out,applied)}

// ---------- the page ----------
const esc=t=>String(t).replace(/[<&]/g,c=>c==='<'?'&lt;':'&amp;');let shape=null,layer=null,pins=[],busy=false,answer=null;
const latlngs=ll=>ll.map(rs=>rs.map(r=>r.map(([a,b])=>[b,a])));
function put(ll,fit=true){answer=null;offer(null);shape=ll;pins.forEach(p=>p.remove());pins=[];if(layer)layer.remove();layer=ll?L.polygon(latlngs(ll),{color:'#d6277f',weight:3,fillOpacity:.08}).addTo(map):null;if(ll&&fit)map.fitBounds(layer.getBounds(),{padding:[60,60],maxZoom:17,animate:false})}
const status=t=>{$('status').textContent=t};
function chart(o){const W=760,H=230,n=o.seasons.length,bw=(W-50)/n;let s='';o.seasons.forEach((r,i)=>{const x=46+i*bw,g=r.green_share||0,hit=o.loss&&o.loss.steps.some(v=>v.season===r.season);s+=`<rect x="${x+6}" y="${20+160*(1-g)}" width="${bw-12}" height="${Math.max(1,160*g)}" fill="${hit?'#f47230':'#00865f'}"/><text x="${x+bw/2}" y="${14+160*(1-g)}" text-anchor="middle">${r.green_share==null?'no view':pct(g)}</text><text x="${x+bw/2}" y="198" text-anchor="middle">${r.season}</text>`+(hit?`<text x="${x+bw/2}" y="216" text-anchor="middle" font-weight="600">loss</text>`:'')});
return`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Share of the site that was green in each growing season"><line x1="46" x2="${W-4}" y1="180" y2="180" stroke="#999"/><text x="40" y="24" text-anchor="end">all</text><text x="40" y="184" text-anchor="end">none</text>${s}</svg>`}
function figure(p){const w=(p.b[2]-p.b[0])/10,h=(p.b[3]-p.b[1])/10,d=p.polys.map(rs=>rs.map(r=>'M'+r.map(([x,y])=>`${((x-p.b[0])/10).toFixed(1)},${((p.b[3]-y)/10).toFixed(1)}`).join('L')+'Z').join('')).join('');
return`<figure><svg viewBox="0 0 ${w} ${h}" role="img" aria-label="Satellite picture of ${day(p.date)}"><image href="${p.src}" width="${w}" height="${h}" style="image-rendering:pixelated"/><path d="${d}" fill="none" stroke="#ff3cc8" stroke-width="2" vector-effect="non-scaling-stroke"/></svg><figcaption>${day(p.date)}</figcaption></figure>`}
function show(o,about){answer=o;offer(o);$('about').textContent=about||'';$('answer').innerHTML=`<p class="say">${esc(o.says)}</p><p class="lede">Checked on ${day(o.checked)}.</p>${o.warnings.map(w=>`<p class="lede">Note: ${esc(w)}</p>`).join('')}`+(o.pictures?`<div class="two">${o.pictures.map(figure).join('')}</div>`:'')+(o.seasons?`<p class="lede" style="margin:14px 0 4px">Share of the site that was green at its greenest, April to September</p><div class="bars">${chart(o)}</div>
<div class="wrap" style="margin-top:12px"><table><thead><tr><th>Season</th><th>Images</th><th>Green</th><th>Fell this season</th><th>Still gone a season later</th></tr></thead><tbody>${o.seasons.map((r,i)=>`<tr><td>${r.season}</td><td>${r.images}</td><td>${pct(r.green_share)}</td><td>${i<2?'first seasons':pct(r.fell_share)}</td><td>${i<2?'first seasons':i===o.seasons.length-1?'needs another season':pct(r.lost_share)}</td></tr>`).join('')}</tbody></table></div>`:'')+
`<p class="lede" style="margin-top:14px"><b>How good is this?</b> ${esc(DATA.how_good)}</p><p class="lede">${esc(DATA.note)}</p><p class="lede">${esc(DATA.law)}</p><p><button id="print">Print this page as a note</button> <button id="save">Save the seasons as a spreadsheet</button></p>`;
$('print').onclick=()=>print();$('save').onclick=()=>{const q=v=>`"${String(v??'').replace(/"/g,'""')}"`,t='\ufeffseason,images_used,share_green,share_fell_this_season,share_still_gone_a_season_later,answer,notes,checked_on,how_good,caution\n'+(o.seasons||[{season:''}]).map(r=>[r.season,r.images,r.green_share,r.fell_share,r.lost_share,o.says,o.warnings.join(' '),o.checked,DATA.how_good,DATA.note].map(q).join()).join('\n'),a=document.createElement('a');a.href=URL.createObjectURL(new Blob([t],{type:'text/csv'}));a.download='green-cover.csv';a.click()}}
async function go(){if(busy)return;if(!shape){status('Draw the site first, or open a file with its outline.');return}busy=true;$('go').disabled=true;$('example').value='';$('about').textContent='';$('answer').innerHTML='';const t0=Date.now();
try{const o=await check(shape,$('applied').value,status);show(o);status(`Done in ${Math.round((Date.now()-t0)/1000)} seconds.`)}catch(e){status(e instanceof CannotAnswer?e.message:'Something went wrong while reading the images. Try again, or use the command line tool.');if(!(e instanceof CannotAnswer))console.error(e)}busy=false;$('go').disabled=false}
$('go').onclick=go;

// drawing
let drawing=false,pen=[];const redraw=()=>{if(layer)layer.remove();layer=L.polygon(pen,{color:'#d6277f',weight:3,fillOpacity:.08,interactive:false}).addTo(map)};
function finish(){drawing=false;map.getContainer().style.cursor='';map.doubleClickZoom.enable();$('draw').textContent='Draw a site';if(pen.length>2){const r=pen.map(p=>[p.lng,p.lat]);r.push(r[0]);put([[r]],false);const a=areaOf(toGrid(shape,r[0][0]<0?32630:32631))/1e4;status(`Outline of ${a.toFixed(2)} hectares. Press "Check this site".`)}else{put(null);status('An outline needs at least three corners.')}}
$('draw').onclick=()=>{if(drawing){finish();return}put(null);$('example').value='';$('about').textContent='';$('answer').innerHTML='';pen=[];drawing=true;map.doubleClickZoom.disable();map.getContainer().style.cursor='crosshair';$('draw').textContent='Finish the outline';status('Tap the corners of the site one after another. Then press "Finish the outline".')};
map.on('click',e=>{if(!drawing)return;pen.push(e.latlng);pins.push(L.circleMarker(e.latlng,{radius:4,color:'#d6277f',fillOpacity:1}).addTo(map));redraw()});

// a file or a place
function ringsOf(g){const t=g.type;if(t==='FeatureCollection')return g.features.flatMap(ringsOf);if(t==='Feature')return ringsOf(g.geometry);if(t==='GeometryCollection')return g.geometries.flatMap(ringsOf);if(t==='Polygon')return[g.coordinates];if(t==='MultiPolygon')return g.coordinates;return[]}
$('file').onchange=async e=>{const f=e.target.files[0];if(!f)return;try{const t=await f.text();let ll;if(t.trim().startsWith('{'))ll=ringsOf(JSON.parse(t));else{const x=new DOMParser().parseFromString(t,'text/xml');ll=[...x.getElementsByTagNameNS('*','Polygon')].map(p=>[...p.getElementsByTagNameNS('*','coordinates')].map(c=>c.textContent.trim().split(/\s+/).map(q=>q.split(',').slice(0,2).map(Number))))}
ll=ll.map(rs=>rs.map(r=>r.map(p=>p.slice(0,2).map(Number)))).filter(rs=>rs.length&&rs[0].length>3);if(!ll.length)throw new CannotAnswer('That file holds no closed outline.');
if(ll.flat(2).some(p=>!(Math.abs(p[0])<=180&&Math.abs(p[1])<=90)))throw new CannotAnswer('That file is not in longitude and latitude. The command line tool reads British National Grid, this page does not.');$('example').value='';$('about').textContent='';$('answer').innerHTML='';put(ll);status(`Read ${f.name}. Press "Check this site".`)}catch(q){status(q instanceof CannotAnswer?q.message:'That file could not be read. Save the outline as GeoJSON or KML and try again.')}e.target.value=''};
$('find').onchange=async()=>{const q=$('find').value.trim(),m=q.match(/^(-?\d+(?:\.\d+)?)[\s,]+(-?\d+(?:\.\d+)?)$/);if(!q)return;if(m){const a=+m[1],b=+m[2];if(a>=49&&a<=56&&b>=-7&&b<=2.5){map.setView([a,b],16);status('');return}status('Write latitude first, then longitude, such as 51.20, -0.10.');return}
const c=q.toUpperCase().replace(/\s/g,'');if(!/^[A-Z]{1,2}[0-9][A-Z0-9]?[0-9][A-Z]{2}$/.test(c)){status('Write a full postcode, or latitude and longitude.');return}
try{const r=await fetch('https://api.postcodes.io/postcodes/'+c),d=await r.json();if(!r.ok||!d.result||d.result.longitude==null){status('That postcode is not known.');return}if(d.result.country!=='England'){status('That postcode is not in England.');return}map.setView([d.result.latitude,d.result.longitude],16);status('This is the middle of the postcode. Now draw the site.')}catch(e){status('The postcode service did not answer. Move the map by hand, or use latitude and longitude.')}};

// what lies under the outline: the plain map, one of the two satellite pictures, or England with the areas of the test
map.createPane('photo').style.zIndex=300;let photo=null,spots=null,turn=0;
const backs=()=>[...document.querySelectorAll('input[name=back]')],back=()=>(backs().find(b=>b.checked)||{}).value;
// a picture lies on the satellite grid, which is turned a little against the map, so it is drawn again on longitude and latitude
async function onMap(p,ll){const im=new Image();im.src=p.src;await im.decode();const w=im.width,h=im.height,c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d');x.drawImage(im,0,0);const a=x.getImageData(0,0,w,h).data;
const pts=ll.flat(2),lon=(Math.min(...pts.map(q=>q[0]))+Math.max(...pts.map(q=>q[0])))/2,lat=(Math.min(...pts.map(q=>q[1]))+Math.max(...pts.map(q=>q[1])))/2,near=e=>Math.hypot(...utm(lon,lat,e).map((v,i)=>v-(i?(p.b[1]+p.b[3])/2:(p.b[0]+p.b[2])/2))),epsg=near(32630)<near(32631)?32630:32631;
const[e0,n0]=utm(lon,lat,epsg),kx=111320*Math.cos(lat*Math.PI/180),ky=111200,W=lon+(p.b[0]-e0)/kx,E=lon+(p.b[2]-e0)/kx,B=lat+(p.b[1]-n0)/ky,T=lat+(p.b[3]-n0)/ky,q=[[W,T],[E,T],[W,B]].map(v=>utm(...v,epsg)),k=4,o=document.createElement('canvas');o.width=w*k;o.height=h*k;
const y=o.getContext('2d'),d=y.createImageData(w*k,h*k);for(let i=0;i<h*k;i++)for(let j=0;j<w*k;j++){const u=(j+.5)/(w*k),v=(i+.5)/(h*k),X=q[0][0]+u*(q[1][0]-q[0][0])+v*(q[2][0]-q[0][0]),Y=q[0][1]+u*(q[1][1]-q[0][1])+v*(q[2][1]-q[0][1]),s=Math.floor((X-p.b[0])/10),r=Math.floor((p.b[3]-Y)/10);
if(s<0||r<0||s>=w||r>=h)continue;const m=(r*w+s)*4,z=(i*w*k+j)*4;d.data[z]=a[m];d.data[z+1]=a[m+1];d.data[z+2]=a[m+2];d.data[z+3]=255}y.putImageData(d,0,0);return L.imageOverlay(o.toDataURL(),[[B,W],[T,E]],{pane:'photo'})}
async function under(){const mine=++turn,v=back(),pic=answer&&answer.pictures&&{before:answer.pictures[0],after:answer.pictures[1]}[v];if(photo)photo.remove();if(spots)spots.remove();photo=spots=null;$('key').innerHTML='';
if(v==='tested'){if(layer)layer.remove();spots=L.layerGroup(DATA.tested.map(t=>L.circleMarker([t.lat,t.lon],{radius:8,color:'#fff',weight:1.5,fillColor:t.false_flagged?'#f47230':'#257de0',fillOpacity:1}).bindTooltip(tip({'Test area in':t.council,'Sites with no known loss':t.quiet,'of them called a loss':t.false_flagged,'Sites cleared for building':t.built,'of them found':t.built_found,'Patches of felled trees':t.trees,'and found':t.trees_found})))).addTo(map);
map.setView([52.9,-1.8],6.25,{animate:false});$('key').innerHTML='<div class="legend"><span><i style="background:#257de0;border-radius:50%"></i>Test area where no site was called a loss without a known one</span><span><i style="background:#f47230;border-radius:50%"></i>Test area where one or two were</span></div>';return}
if(layer&&!map.hasLayer(layer)){layer.addTo(map);map.fitBounds(layer.getBounds(),{padding:[60,60],maxZoom:17,animate:false})}
if(layer)layer.setStyle({fillOpacity:pic?0:.08});if(pic){const p=await onMap(pic,shape);if(mine===turn)photo=p.addTo(map)}}
function offer(o){const p=o&&o.pictures;for(const[i,k]of['before','after'].entries()){const b=backs().find(q=>q.value===k);b.disabled=!p;$('d-'+k).textContent=p?day(p[i].date):''}const want=p?'after':'plain';backs().forEach(b=>b.checked=b.value===want);under()}
backs().forEach(b=>b.onchange=under);

// examples worked out beforehand
DATA.examples.forEach((x,i)=>$('example').add(new Option(x.name,x.name)));
$('example').onchange=()=>{const x=DATA.examples.find(v=>v.name===$('example').value);if(!x||busy)return;if(drawing)finish();put(x.ll);$('applied').value='';show(x.answer,x.about);status('')};
$('example').value=DATA.examples[0].name;$('example').onchange();
