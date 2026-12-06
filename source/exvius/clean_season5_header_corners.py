"""Clear only edge-connected black above explicitly reviewed banner frame tops."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[2]
RUN=ROOT/'Japan content/Season 5/recovery/generation/header-corner-cleanup'
BACKUP=ROOT/'backup/engine-snapshots/season5-header-corner-cleanup'

def load(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def render(p,band,job=None):
    job=job or {}
    if job.get('perimeter_only'):return render_perimeter(p,job)
    before=Image.open(p).convert('RGBA'); a=np.array(before); old=a.copy()
    assert 0<band<before.height//3
    b=a[:band]
    # The main-frame top row itself, every lower row, and all non-dark RGB stay.
    limit=job.get('dark_rgb_max',35)
    passable=((b[:,:,:3].max(axis=2)<=limit)|(b[:,:,3]==0)).astype('uint8')
    count,labels=cv2.connectedComponents(passable,connectivity=8)
    seeds=set(labels[0,:])|set(labels[:,0])|set(labels[:,-1])|set(labels[b[:,:,3]==0])
    seeds.discard(0)
    remove=np.isin(labels,list(seeds))&(b[:,:,3]>0)&(b[:,:,:3].max(axis=2)<=limit)
    zones=job.get('probe_zones_exclusive')
    if zones:
        allowed=np.zeros(remove.shape,bool)
        for l,t,r,bb in zones:allowed[max(0,t):min(band,bb),max(0,l):min(before.width,r)]=True
        remove &= allowed
    for l,t,r,bb in job.get('protected_boxes_exclusive',[]):
        remove[max(0,t):min(band,bb),max(0,l):min(before.width,r)]=False
    radius=job.get('bright_guard_px',0)
    if radius:
        bright=(b[:,:,:3].max(axis=2)>job.get('bright_guard_rgb_above',32))&(b[:,:,3]>0)
        guard=cv2.dilate(bright.astype('uint8'),np.ones((radius*2+1,radius*2+1),np.uint8))>0
        remove &= ~guard
    b[remove,3]=0
    assert np.array_equal(a[band:],old[band:])
    assert np.array_equal(a[:,:,:3],old[:,:,:3])
    out=Image.fromarray(a)
    return out,{'corner_band_height':band,'alpha_cleared_pixels':int(remove.sum()),
                'dark_rgb_max':limit,'probe_zones_exclusive':zones,
                'protected_boxes_exclusive':job.get('protected_boxes_exclusive',[]),'bright_guard_px':radius,
                'main_frame_and_lower_rows_byte_identical':True,'all_rgb_byte_identical':True,
                'rule':'Alpha-clear only RGBmax<=35 components above reviewed main-frame top, connected to top/left/right or existing transparent exterior; do not seed the artificial bottom edge.'}

def render_perimeter(p,job):
    before=Image.open(p).convert('RGBA');a=np.array(before);old=a.copy()
    limit=job['dark_rgb_max'];radius=job['bright_guard_px']
    passable=((a[:,:,:3].max(axis=2)<=limit)|(a[:,:,3]==0)).astype('uint8')
    count,labels=cv2.connectedComponents(passable,connectivity=8)
    seeds=set(labels[0,:])|set(labels[-1,:])|set(labels[:,0])|set(labels[:,-1])|set(labels[a[:,:,3]==0]);seeds.discard(0)
    remove=np.isin(labels,list(seeds))&(a[:,:,3]>0)&(a[:,:,:3].max(axis=2)<=limit)
    protected=np.zeros(remove.shape,bool)
    for l,t,r,b in job['protected_boxes_exclusive']:protected[t:b,l:r]=True
    bright=(a[:,:,:3].max(axis=2)>32)&(a[:,:,3]>0)
    guard=cv2.dilate(bright.astype('uint8'),np.ones((radius*2+1,radius*2+1),np.uint8))>0
    remove &= (~protected)&(~guard)
    a[remove,3]=0
    assert np.array_equal(a[protected],old[protected]) and np.array_equal(a[:,:,:3],old[:,:,:3])
    return Image.fromarray(a),{'alpha_cleared_pixels':int(remove.sum()),'perimeter_only':True,
          'dark_rgb_max':limit,'bright_guard_px':radius,'protected_boxes_exclusive':job['protected_boxes_exclusive'],
          'protected_interior_and_header_RGBA_byte_identical':True,'all_rgb_byte_identical':True,
          'rule':'Only actual outer-edge-connected dark alpha outside explicitly reviewed native-contained body/header rectangles; protect every colored/bright rim pixel and1px outline. All RGB remains unchanged.'}

def main(apply):
    jobs=load(RUN/'jobs.json')['records']; results=[];tiles=[]
    for job in jobs:
        jid=job['job_id']; rp=ROOT/'Japan content/Season 5/recovery/generation/results'/(jid.replace('/','__')+'.json')
        prior=load(rp);p=ROOT/prior['output_path']
        assert prior.get('user_acceptance') is not True and prior['activation'] is False
        before=Image.open(p).convert('RGBA'); after,op=render(p,job.get('corner_band_height'),job)
        item={'job_id':jid,'operation':op,'input_sha256':sha(p),'output_dimensions':list(after.size),'image_generation_used':False}
        if apply and op['alpha_cleared_pixels']:
            bp=BACKUP/p.relative_to(ROOT);br=BACKUP/rp.relative_to(ROOT)
            for src,dst in [(p,bp),(rp,br)]:
                dst.parent.mkdir(parents=True,exist_ok=True)
                assert not dst.exists(),str(dst)
                shutil.copy2(src,dst)
            after.save(p,format='PNG',optimize=True)
            actual=Image.open(p).convert('RGBA')
            assert actual.width==640 and np.array_equal(np.array(actual),np.array(after))
            expected,_=render(bp,job.get('corner_band_height'),job)
            assert np.array_equal(np.array(actual),np.array(expected))
            item.update({'output_sha256':sha(p),'backup_image':bp.relative_to(ROOT).as_posix(),
                         'backup_result':br.relative_to(ROOT).as_posix(),'saved_transform_recomputed_from_backup':True})
            receipt=RUN/'receipts'/(jid.replace('/','__')+'.json');save(receipt,item)
            current=dict(prior);current['output_sha256']=sha(p)
            current.setdefault('header_corner_cleanup_history',[]).append(item)
            current['header_corner_cleanup_receipt']=receipt.relative_to(ROOT).as_posix()
            for field in ('job_id','original_source','exact_english_text','output_dimensions','status','translation_review_status','binding_status_preserved','activation'):
                assert current.get(field)==prior.get(field)
            save(rp,current);item['status']='corners_alpha_cleaned'
        else:item['status']='preview' if not apply else 'already_no_connected_black_corners'
        tile=Image.new('RGB',(640,2*65+28),(205,205,205));dr=ImageDraw.Draw(tile)
        for y in range(0,tile.height,8):
            for x in range(0,640,8):
                if (x//8+y//8)%2:dr.rectangle((x,y,x+7,y+7),fill=(180,180,180))
        dr.rectangle((0,0,640,25),fill=(205,205,205));dr.text((2,1),jid,fill='black');dr.text((2,13),'BEFORE (above) / CORNERS CLEANED (below)',fill='black')
        for y,im in [(27,before),(92,after)]:crop=im.crop((0,0,640,65));tile.paste(crop,(0,y),crop)
        tiles.append(tile);results.append(item)
    for start in range(0,len(tiles),4):
        chunk=tiles[start:start+4];out=Image.new('RGB',(640,sum(t.height for t in chunk)),(205,205,205));y=0
        for tile in chunk:out.paste(tile,(0,y));y+=tile.height
        name=('saved' if apply else 'preview')+f'-corners-{start//4+1}.png';out.save(RUN/name)
    report={'status':'applied' if apply else 'preview_only','assigned':len(jobs),
            'counts':dict(Counter(r['status'] for r in results)),'records':results,'activation':False,'image_generation_used':False}
    save(RUN/('final-report.json' if apply else 'preview-report.json'),report)
    print(json.dumps({k:v for k,v in report.items() if k!='records'}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['preview','apply']);p.add_argument('--batch',choices=['followup','native-final']);a=p.parse_args()
    if a.batch:RUN=RUN/a.batch;BACKUP=BACKUP/a.batch
    main(a.action=='apply')
