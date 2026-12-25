const fs=require('fs'),vm=require('vm'),assert=require('assert/strict');
const html=fs.readFileSync('index.html','utf8'),script=html.split('<script>').at(-1).split('</script>')[0];
const els=new Map();
class E {
 constructor(id=''){this.id=id;this.value='';this.textContent='';this.hidden=false;this.disabled=false;this.style={};this.children=[];this.classList={toggle(){},add(){},remove(){}};this.dataset={};this.width=100;this.height=100;this.videoWidth=0;this.color=0}
 setAttribute(){} addEventListener(){} scrollIntoView(){} focus(){} append(...x){this.children.push(...x)} replaceChildren(...x){this.children=x} getContext(){const canvas=this;return {drawImage(img){canvas.color=img.color??0},getImageData(){return {data:new Uint8ClampedArray(16*16*4).fill(canvas.color)}},createImageData(w,h){return {data:new Uint8ClampedArray(w*h*4)}},putImageData(){}}}
 set innerHTML(v){for(const m of v.matchAll(/id="([^"]+)"/g))els.set(m[1],new E(m[1]))}
}
for(const m of html.matchAll(/id="([^"]+)"/g))els.set(m[1],new E(m[1]));
const buttons=['human','livestock','dog'].map(k=>{const e=new E();e.dataset.kind=k;return e});
const document={getElementById(id){assert.ok(els.has(id),'Missing element '+id);return els.get(id)},createElement(){return new E()},querySelectorAll(){return buttons}};
const ctx=vm.createContext({document,window:{addEventListener(){},scrollTo(){}},console,Uint8Array,Uint8ClampedArray,Float32Array,Int32Array,Number,Math,setTimeout,clearTimeout});
vm.runInContext(script,ctx);
const run=x=>vm.runInContext(x,ctx),val=(id,v)=>{els.get(id).value=String(v);},get=id=>els.get(id);
val('species','cattle');
run('setMode("detailed")');assert.equal(get('modelChoice').value,'lorenz');
val('height',175);val('humanSex','male');val('waist',100);val('hip',105);
(async()=>{
 await run('calculateEstimate()');assert.equal(get('result').hidden,false);
 assert.ok(Math.abs(+get('kg').textContent-(-137.432+.60035*175+.785*100+.392*105))<=.5);
 console.log('PASS Lorenz calculator and UI');
 val('waist',140);run('invalidate()');await run('calculateEstimate()');assert.equal(get('result').hidden,true);assert.match(get('measurementMsg').textContent,/validated input ranges/);
 run('kind="livestock";config()');val('modelChoice','sahiwal');run('modelChanged()');val('tapeLength',128);val('tapeGirth',170);await run('calculateEstimate()');assert.ok(Math.abs(+get('kg').textContent-(-418.57+2.107*128+2.788*170))<=.5);
 val('species','buffalo');run('config()');val('modelChoice','murrah');run('modelChanged()');val('tapeGirth',185);await run('calculateEstimate()');assert.ok(Math.abs(+get('kg').textContent-(-443.56+4.82*185))<=.5);
 val('species','chicken');run('config()');assert.equal(get('modelChoice').value,'cobbHeight');val('height',35);await run('calculateEstimate()');assert.ok(Math.abs(+get('kg').textContent-(-187.47+62.151*35)/1000)<=.05);
 val('modelChoice','cobbShank');run('modelChanged()');val('tapeGirth',5);await run('calculateEstimate()');assert.ok(Math.abs(+get('kg').textContent-(-132.1+395.07*5)/1000)<=.05);
 console.log('PASS Sahiwal, Murrah and Cobb study equations');
 run('kind="dog";config();setMode("quick")');val('height',30);
 run(`function mockFrame(width,color){const image=document.createElement('canvas');image.color=color;const mask={w:100,h:100,x0:40,y0:8,x1:40+width-1,y1:91,widths:new Float32Array(100).fill(width),mask:new Uint8Array(10000).fill(1)};return {image,mask,fullFrame:true,points:[],pending:false,showMask:false,note:''}};state.front=mockFrame(20,30);state.side=mockFrame(20,30);refresh()`);
 await run('calculateEstimate()');assert.match(get('estimateMsg').textContent,/too similar/);assert.equal(get('result').hidden,true);
 run('state.side=null;refresh()');assert.equal(get('estimate').disabled,true);console.log('PASS duplicate and single-photo rejection');
 run('kind="human";config()');assert.equal(get('modelChoice').value,'bodym');val('height',175);
 run(`function mockHumanFrame(side,color){const image=document.createElement('canvas');image.color=color;const w=160,h=240,y0=15,y1=224,mask=new Uint8Array(w*h);const H=y1-y0+1;let x0=w,x1=0;for(let y=y0;y<=y1;y++){const t=(y-y0)/H, frac=t<.13?.10:t<.21?.14:t<.35?(side?.145:.21):t<.46?(side?.125:.18):t<.58?(side?.145:.21):t<.78?(side?.10:.13):side?.07:.10;const width=Math.round(frac*H);let x=Math.floor((w-width)/2);for(let j=0;j<width;j++)mask[y*w+x+j]=1;x0=Math.min(x0,x);x1=Math.max(x1,x+width-1)}return {image,mask:{w,h,x0,x1,y0,y1,mask},fullFrame:true,points:[],pending:false,showMask:false,note:''}};state.front=mockHumanFrame(false,10);state.side=mockHumanFrame(true,230);refresh()`);
 await run('calculateEstimate()');assert.equal(get('result').hidden,false);assert.equal(get('guessRange').hidden,true);assert.equal(get('resultBasis').textContent,'Known height · trained BodyM regression');
 let expected=run('predictHumanWeights(humanFeatures(state.front.mask,state.side.mask,175).values)');assert.ok(Math.abs(+get('kg').textContent-expected)<=.5);assert.ok(expected>=32&&expected<=220);
 console.log('PASS trained BodyM camera estimator (synthetic mask, not a physical accuracy test)',get('kg').textContent);
 run('state.side=mockHumanFrame(false,230);invalidate()');await run('calculateEstimate()');assert.equal(get('result').hidden,true);assert.match(get('estimateMsg').textContent,/inconsistent/);console.log('PASS wrong view rejection');
 run('state.side=mockHumanFrame(true,230);refresh()');
 val('height','');run('invalidate()');await run('calculateEstimate()');assert.match(get('estimateMsg').textContent,/known or approximate height/);assert.equal(get('result').hidden,true);console.log('PASS missing calibration cannot produce weight');
})().catch(e=>{console.error(e);process.exitCode=1});
