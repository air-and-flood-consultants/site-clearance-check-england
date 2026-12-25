// The same steps as src/site_clearance (images.py, model.py, tool.py), in the browser. scripts/check_page.py compares the two.
const SEARCH='https://earth-search.aws.element84.com/v1/search',NO=255,CLEAR=new Set([2,4,5,6,7]);
const PARTS=[['04-01','05-31'],['06-01','07-15'],['07-16','09-30']];
class CannotAnswer extends Error{}

// longitude and latitude to the satellite grid (UTM, WGS84), Krueger's series
function utm(lon,lat,epsg){const f=1/298.257223563,a=6378137,n=f/(2-f),r=Math.PI/180,A=a/(1+n)*(1+n*n/4+n**4/64);
const al=[n/2-2/3*n*n+5/16*n**3,13/48*n*n-3/5*n**3,61/240*n**3],e=2*Math.sqrt(n)/(1+n);
const l=(lon-((epsg%100)*6-183))*r,p=lat*r,t=Math.sinh(Math.atanh(Math.sin(p))-e*Math.atanh(e*Math.sin(p)));
const x=Math.atan2(t,Math.cos(l)),y=Math.atanh(Math.sin(l)/Math.sqrt(1+t*t));let E=y,N=x;
al.forEach((c,i)=>{const k=2*(i+1);E+=c*Math.cos(k*x)*Math.sinh(k*y);N+=c*Math.sin(k*x)*Math.cosh(k*y)});return[500000+.9996*A*E,.9996*A*N]}

const median=v=>{if(!v.length)return NaN;const s=Float64Array.from(v).sort(),k=s.length>>1;return s.length%2?s[k]:(s[k-1]+s[k])/2};
// an exact half goes to the even number, as in Python
const even=v=>{const f=Math.floor(v);return v-f===.5?f+f%2:Math.round(v)},round=(v,d)=>{const k=10**d;return even(v*k)/k};

// polygons: [[outer ring, hole, ...], ...] with points as [x, y]
function insideOf(polys,x,y){let any=false;for(const rings of polys){let c=false;for(const r of rings)for(let i=0,j=r.length-1;i<r.length;j=i++){const[a,b]=r[i],[p,q]=r[j];if((b>y)!==(q>y)&&x<(p-a)*(y-b)/(q-b)+a)c=!c}if(c)any=true}return any}
function distanceTo(polys,x,y){let m=Infinity;for(const rings of polys)for(const r of rings)for(let i=1;i<r.length;i++){const[a,b]=r[i-1],[p,q]=r[i],u=p-a,v=q-b,l=u*u+v*v,t=l?Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/l)):0;m=Math.min(m,Math.hypot(x-a-t*u,y-b-t*v))}return m}
const ringArea=r=>{let s=0;for(let i=1;i<r.length;i++)s+=r[i-1][0]*r[i][1]-r[i][0]*r[i-1][1];return Math.abs(s)/2};
const areaOf=polys=>polys.reduce((s,rings)=>s+rings.reduce((t,r,i)=>t+(i?-1:1)*ringArea(r),0),0);

async function pool(jobs,n,f,step){const out=Array(jobs.length);let k=0;await Promise.all(Array.from({length:Math.min(n,jobs.length)},async()=>{while(k<jobs.length){const i=k++;out[i]=await f(jobs[i],i);step&&step()}}));return out}
async function search(lon,lat,start,end,cloud,tile){let body={collections:['sentinel-2-l2a'],intersects:{type:'Point',coordinates:[lon,lat]},datetime:`${start}T00:00:00Z/${end}T23:59:59Z`,limit:250,query:{'eo:cloud_cover':{lt:cloud}},
fields:{include:['id','properties.datetime','properties.eo:cloud_cover','properties.grid:code','properties.s2:processing_baseline','properties.earthsearch:boa_offset_applied','properties.proj:epsg','assets.red.href','assets.nir.href','assets.scl.href','assets.visual.href','assets.red.proj:transform'],exclude:['links','geometry','bbox']}};
if(tile)body.query['grid:code']={eq:'MGRS-'+tile};const best={};
while(body){let page;try{const r=await fetch(SEARCH,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});if(!r.ok)throw 0;page=await r.json()}catch(e){throw new CannotAnswer('The satellite image search did not answer. Check the internet connection, or try again later.')}
for(const f of page.features){const p=f.properties,a={};for(const[k,v]of Object.entries(f.assets))if(/^https:.*\.tif$/.test(v.href))a[k]=v;if(!a.red||!a.nir||!a.scl)continue;const base=String(p['s2:processing_baseline']||'00.00');
const o={id:f.id,date:p.datetime.slice(0,10),cloud:round(p['eo:cloud_cover'],1),tile:p['grid:code'].slice(5),epsg:p['proj:epsg'],baseline:base,shift:base>='04.00'&&!p['earthsearch:boa_offset_applied']?1000:0,corner:[a.red['proj:transform'][2],a.red['proj:transform'][5]],files:{red:a.red.href,nir:a.nir.href,scl:a.scl.href,visual:a.visual&&a.visual.href}};
const k=o.tile+o.date,b=best[k];if(!b||o.baseline>b.baseline||(o.baseline===b.baseline&&o.id>b.id))best[k]=o}
body=((page.links||[]).find(l=>l.rel==='next')||{}).body}
return Object.values(best).sort((a,b)=>a.date<b.date?-1:a.date>b.date?1:a.tile<b.tile?-1:1)}

async function read(im,name,b,m){for(let t=0;;t++){try{const f=await GeoTIFF.fromUrl(im.files[name]),g=await f.getImage(0),[x,y]=im.corner;
return await g.readRasters({window:[Math.round((b[0]-x)/m),Math.round((y-b[3])/m),Math.round((b[2]-x)/m),Math.round((y-b[1])/m)]})}catch(e){if(t>2)throw new CannotAnswer(`The satellite image of ${im.date} could not be read. Check the internet connection, or try again later.`);await new Promise(r=>setTimeout(r,1500*(t+1)))}}}
async function clearView(im,b,w,h){const s=(await read(im,'scl',b,20))[0],o=new Uint8Array(w*h);for(let i=0;i<h;i++)for(let j=0;j<w;j++)o[i*w+j]=CLEAR.has(s[(i>>1)*(w>>1)+(j>>1)])?1:0;return o}
const HAZE=.09;
function darkest(R){const s=Float64Array.from(R.filter(v=>v>0)).sort();if(!s.length)return 0;const k=(s.length-1)*.1,i=Math.floor(k);return s[i]+(k-i)*((s[i+1]??s[i])-s[i])}
function greenOf(R,N,clear,shift){const o=new Uint8Array(R.length);for(let i=0;i<R.length;i++){if(!clear[i]||!R[i]||!N[i]){o[i]=NO;continue}const a=Math.max(N[i]-shift,1),c=Math.max(R[i]-shift,1);o[i]=even(Math.max(0,(a-c)/(a+c))*100)}return o}
// null where a veil of cloud lies over the ground. The archive's label for the brightness shift is wrong for many images, so the numbers decide
async function greenness(im,b,clear){const R=(await read(im,'red',b,10))[0],dark=darkest(R),shift=dark>1000?im.shift:0;if(!dark||(dark-shift)/1e4>HAZE)return null;return greenOf(R,(await read(im,'nir',b,10))[0],clear,shift)}

// the greenest value of each growing season
function seasons(stack,dates,years,least=2){return years.map(y=>{const k=dates.map((d,i)=>i).filter(i=>+dates[i].slice(0,4)===y&&+dates[i].slice(5,7)>=4&&+dates[i].slice(5,7)<=9),n=stack.length?stack[0].length:0,o=new Float32Array(n).fill(NaN);
for(let p=0;p<n;p++){let top=0,c=0;for(const i of k){const v=stack[i][p];if(v!==NO){c++;if(v>top)top=v}}if(c>=least)o[p]=top}return o})}
function falls(peak,around,from){const n=peak.length,m=peak[0].length,out=[];for(let i=0;i<n;i++){const before=new Float32Array(m).fill(NaN);if(i<2){out.push(null);continue}
for(let p=0;p<m;p++){const a=peak[i-1][p],b=peak[i-2][p];before[p]=isNaN(a)?b:isNaN(b)?a:Math.min(a,b)}
const less=q=>{const d=new Float32Array(m),v=[];for(let p=0;p<m;p++){d[p]=before[p]-q[p];if(around[p]&&before[p]>=from&&!isNaN(d[p]))v.push(d[p])}const land=v.length>=30?Math.max(median(v),0):0;for(let p=0;p<m;p++)d[p]-=land;d.land=land;return d};
out.push({before,fall:less(peak[i]),still:i+1<n?less(peak[i+1]):null})}return out}
