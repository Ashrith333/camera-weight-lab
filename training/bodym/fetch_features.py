"""Extract non-identifying shape features from the BodyM public research dataset.
Data: https://registry.opendata.aws/bodym/ (CC BY-NC 4.0).
No images or individual records are published by this script.
"""
import asyncio, httpx, ssl, urllib.request, json, io, time, random, csv, os
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.ndimage import label
BASE='https://amazon-bodym.s3.us-west-2.amazonaws.com/'
CACHE=Path(os.environ.get('BODYM_CACHE_DIR','.bodym-cache'))
CACHE.mkdir(parents=True,exist_ok=True)
OUT=CACHE/'features.jsonl'
BANDS=[(.21,.28),(.28,.34),(.34,.40),(.40,.46),(.46,.52),(.52,.58),(.58,.65),(.65,.72),(.72,.80)]
def profile(raw):
    im=Image.open(io.BytesIO(raw)).convert('L')
    im.thumbnail((513,513),Image.Resampling.NEAREST)
    binary=np.asarray(im)>127
    labels,n=label(binary)
    if not n: raise ValueError('empty')
    counts=np.bincount(labels.ravel());counts[0]=0
    binary=labels==np.argmax(counts)
    yy,xx=np.where(binary)
    y0,y1,x0,x1=yy.min(),yy.max(),xx.min(),xx.max()
    h=y1-y0+1
    if h<120: raise ValueError('too small')
    mask=binary[y0:y1+1,x0:x1+1]
    rowcounts=mask.sum(axis=1)
    # Longest contiguous foreground run per height; excludes separated arms.
    runs=np.zeros(h)
    for i,row in enumerate(mask):
        bound=np.flatnonzero(np.diff(np.r_[False,row,False]))
        if len(bound): runs[i]=np.max(bound[1::2]-bound[::2])
    bands=[float(np.median(runs[int(a*h):max(int(a*h)+1,int(b*h))]))/h for a,b in BANDS]
    # 72-point profile of contiguous widths + raw count for baseline.
    y=((np.arange(72)+.5)*h/72).astype(int)
    return {'bands':bands,'run':(runs[y]/h).round(5).tolist(),'sum':(rowcounts[y]/h).round(5).tolist(),'bbox':float((x1-x0+1)/h),'occupancy':float(binary.sum()/binary.size)}
async def main():
    proxy=urllib.request.getproxies().get('https')
    params={'verify':ssl.create_default_context(),'trust_env':False,'timeout':30,'limits':httpx.Limits(max_connections=32,max_keepalive_connections=32,keepalive_expiry=90),'follow_redirects':True}
    if proxy:params['proxy']=proxy
    async with httpx.AsyncClient(**params) as client:
        async def get(key):
            for tr in range(2):
                try:
                    r=await client.get(BASE+key);r.raise_for_status();return r.content
                except (httpx.HTTPError, OSError) as e:
                    if tr==1:raise
                    await asyncio.sleep(.4)
        async def metadata(split):
            m,p=await asyncio.gather(get(split+'/hwg_metadata.csv'),get(split+'/subject_to_photo_map.csv'))
            mt={r['subject_id']:r for r in csv.DictReader(io.StringIO(m.decode()))}
            by={}
            for r in csv.DictReader(io.StringIO(p.decode())):
                if r['subject_id'] in mt:by.setdefault(r['subject_id'],[]).append(r['photo_id'])
            rng=random.Random(924)
            subjects=list(by);rng.shuffle(subjects)
            # One randomized photo pair per subject. Disjoint original dataset splits.
            out=[]
            for sid in subjects:
                row=mt[sid]
                try:h=float(row['height_cm']);w=float(row['weight_kg'])
                except:continue
                if not (130<=h<=210 and 32<=w<=220):continue
                out.append((split,sid,rng.choice(by[sid]),h,w))
            print(split,'eligible subjects',len(out),flush=True)
            return out
        sets=await asyncio.gather(*(metadata(s) for s in ['train','testA','testB']))
        # Mix requests across train/test so partial progress has a balanced held-out sample.
        limit=[1400,140,300]
        sets=[s[:l] for s,l in zip(sets,limit)]
        jobs=[item for i in range(max(map(len,sets))) for st in sets for item in st[i:i+1]]
        random.Random(477).shuffle(jobs)
        done=set()
        if OUT.exists():
            for line in OUT.read_text().splitlines():
                try:done.add(json.loads(line)['id'])
                except:pass
        jobs=[j for j in jobs if j[1] not in done]
        print('Downloading',len(jobs),'pairs (only masks, no photos).',flush=True)
        sem=asyncio.Semaphore(16);count=0;failed=0;start=time.time()
        write=OUT.open('a')
        async def work(job):
            nonlocal count,failed
            split,sid,photo,h,w=job
            async with sem:
                try:
                    f,s=await asyncio.gather(get(f'{split}/mask/{photo}.png'),get(f'{split}/mask_left/{photo}.png'))
                    f,s=await asyncio.gather(asyncio.to_thread(profile,f),asyncio.to_thread(profile,s))
                    # Keep only extracted quantitative features and labels locally.
                    write.write(json.dumps({'id':sid,'split':split,'height':h,'weight':w,'front':f,'side':s})+'\n')
                    write.flush();count+=1
                except Exception as e:
                    failed+=1
                    if failed<=8:print('Failed:',split,type(e).__name__,str(e)[:100],flush=True)
                if (count+failed)%50==0:print('completed',count,'failed',failed,'elapsed_s',int(time.time()-start),flush=True)
        await asyncio.gather(*(work(j) for j in jobs))
        write.close();print('Finished',count,'failed',failed,'seconds',int(time.time()-start),flush=True)
if __name__ == "__main__":
    asyncio.run(main())
