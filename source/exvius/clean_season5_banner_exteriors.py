"""Inspect/clean existing S5 banner exteriors, never generate or rewrite artwork."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
from urllib.parse import unquote
import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / 'Japan content/Season 5/recovery/generation/exterior-cleanup'
BACKUP = ROOT / 'backup/engine-snapshots/season5-banner-exterior-cleanup'

def load(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def save(p, d):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

def frame_box(a):
    h, w = a.shape[:2]
    gray = cv2.cvtColor(a[:, :, :3], cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 60, 150)
    hs = cv2.HoughLinesP(edges, 1, np.pi / 180, 65, minLineLength=int(w * .60), maxLineGap=20)
    vs = cv2.HoughLinesP(edges, 1, np.pi / 180, 45, minLineLength=int(h * .58), maxLineGap=12)
    top, bottom, left, right = [], [], [], []
    for line in ([] if hs is None else hs[:, 0]):
        x1, y1, x2, y2 = map(int, line)
        if abs(y1-y2) <= 2 and abs(x2-x1) >= w*.60:
            y = min(y1,y2)
            if y < h*.25: top.append(y)
            if y > h*.75: bottom.append(max(y1,y2))
    for line in ([] if vs is None else vs[:, 0]):
        x1, y1, x2, y2 = map(int, line)
        if abs(x1-x2) <= 2 and abs(y2-y1) >= h*.58:
            x = min(x1,x2)
            if x < w*.12: left.append(x)
            if x > w*.88: right.append(max(x1,x2))
    if not all([top,bottom,left,right]): return None
    return [max(0,min(left)-2), max(0,min(top)-2), min(w,max(right)+3), min(h,max(bottom)+3)]

def analyze(e):
    p = ROOT / e['afterPath']
    a = np.array(Image.open(p).convert('RGBA'))
    h,w = a.shape[:2]
    rec = {'job_id':e['id'], 'path':e['afterPath'], 'result_path':e['resultEvidence'],
           'input_dimensions':[w,h], 'before_sha256':sha(p), 'accepted':e['approvalKind']!='none'}
    if rec['accepted']:
        rec['disposition']='protected_accepted_unchanged'
        return rec
    frame=frame_box(a)
    valid=(a[:,:,3]>0) & (np.max(a[:,:,:3],axis=2)>12)
    # Dark art within the complete detected frame always stays.
    if frame:
        l,t,r,b=frame
        valid[t:b,l:r] |= a[t:b,l:r,3]>0
    yy,xx=np.where(valid)
    box=[int(xx.min()),int(yy.min()),int(xx.max())+1,int(yy.max())+1] if len(xx) else [0,0,w,h]
    trim=sum([box[0],box[1],w-box[2],h-box[3]])
    outside=np.zeros((h,w),bool)
    if frame:
        outside[:]=True
        l,t,r,b=frame
        outside[t:b,l:r]=False
    bright=(np.max(a[:,:,:3],axis=2)>12)&(a[:,:,3]>0)
    halo=cv2.dilate(bright.astype('uint8'),np.ones((3,3),np.uint8))>0
    remove=outside & (~halo) & (a[:,:,3]>0) & (np.max(a[:,:,:3],axis=2)<=12)
    hsv=cv2.cvtColor(a[:,:,:3],cv2.COLOR_RGB2HSV)
    green=outside & (a[:,:,3]>0)&(hsv[:,:,0]>35)&(hsv[:,:,0]<90)&(hsv[:,:,1]>120)&(hsv[:,:,2]>90)
    rec.update({'frame_box':frame,'crop_box':box,'trim_pixels':trim,
                'exterior_black_pixels':int(remove.sum()),'exterior_green_pixels':int(green.sum())})
    rec['disposition']='candidate' if trim>=3 or remove.sum()>=100 or green.sum()>=60 else 'no_obvious_exterior_defect'
    return rec

def sheets(records, disposition='candidate'):
    dest=RUN/'review'
    dest.mkdir(parents=True,exist_ok=True)
    selected=[r for r in records if r['disposition']==disposition]
    prefix='candidates' if disposition=='candidate' else 'unflagged'
    for start in range(0,len(selected),10):
        chunks=[]
        for idx,r in enumerate(selected[start:start+10],start+1):
            im=Image.open(ROOT/r['path']).convert('RGBA')
            im.thumbnail((320,175),Image.Resampling.LANCZOS)
            tile=Image.new('RGB',(330,215),(210,210,210))
            draw=ImageDraw.Draw(tile)
            for y in range(36,215,10):
                for x in range(0,330,10):
                    if (x//10+y//10)%2:draw.rectangle((x,y,x+9,y+9),fill=(185,185,185))
            label=f'{idx:03} '+r['job_id'].split('/')[-1]
            draw.text((2,1),label[:50],fill='black')
            draw.text((2,13),label[50:100],fill='black')
            draw.text((2,24),f"crop={r['crop_box']} frame={r['frame_box']}",fill='black')
            tile.paste(im,((330-im.width)//2,38),im)
            chunks.append(tile)
        out=Image.new('RGB',(660,215*((len(chunks)+1)//2)),(210,210,210))
        for i,tile in enumerate(chunks):out.paste(tile,((i%2)*330,(i//2)*215))
        out.save(dest/f'{prefix}-{start//10+1:02}.jpg',quality=94)
    return selected

def scan():
    spec=importlib.util.spec_from_file_location('gallery',ROOT/'source/exvius/build_season5_banner_review.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    entries=module.collect()['entries']
    assert len(entries)==len({e['id'] for e in entries})==936
    records=[analyze(e) for e in entries]
    selected=sheets(records)
    sheets(records,'no_obvious_exterior_defect')
    report={'scope':'User-approved pattern check and code-only exterior cleanup across pending S5 gallery images;12 explicit accepted images protected.','counts':dict(Counter(r['disposition'] for r in records)),'records':records,'activation':False}
    save(RUN/'plan.json',report)
    print(json.dumps({'total':len(records),'counts':report['counts'],'candidate_sheets':(len(selected)+9)//10}))

def render(rec, decision):
    """Remove exterior pixels only; never paint/color-correct the retained artwork."""
    before=Image.open(ROOT/rec['path']).convert('RGBA')
    a=np.array(before)
    h,w=a.shape[:2]
    frame=decision.get('frame_box')
    if frame is None and decision.get('allow_exterior_black'):
        frame=rec.get('frame_box')
    outside=np.ones((h,w),bool)
    if frame:
        l,t,r,b=frame
        outside[t:b,l:r]=False
    elif decision.get('allow_exterior_black'):
        raise ValueError('Black removal requires a reviewed complete frame: '+rec['job_id'])
    protected=Image.new('L',(w,h),0)
    for poly in decision.get('protected_polygons',[]):
        ImageDraw.Draw(protected).polygon([tuple(p) for p in poly],fill=255)
    outside[np.array(protected)>0]=False
    if decision.get('allow_exterior_black'):
        bright=(np.max(a[:,:,:3],axis=2)>12)&(a[:,:,3]>0)
        radius=decision.get('halo_px',1)
        halo=cv2.dilate(bright.astype('uint8'),np.ones((radius*2+1,radius*2+1),np.uint8))>0
        remove=outside & (~halo) & (np.max(a[:,:,:3],axis=2)<=12)
        a[remove,3]=0
    keep_polys=decision.get('exterior_keep_polygons')
    if keep_polys:
        assert frame, 'Object-preserving exterior trim requires complete frame'
        keep=Image.new('L',(w,h),0); draw=ImageDraw.Draw(keep)
        for poly in keep_polys:draw.polygon([tuple(p) for p in poly],fill=255)
        a[outside & (np.array(keep)==0),3]=0
    neon_removed=0; neutral_removed=0
    if decision.get('clear_exterior_neon_green'):
        assert frame and keep_polys, 'Green matte cleanup requires inspected frame and badge envelopes'
        rgb=a[:,:,:3].astype(np.int16)
        neon=outside & (a[:,:,3]>0) & (rgb[:,:,1]>170) & (rgb[:,:,1]>rgb[:,:,0]*1.13) & (rgb[:,:,1]>rgb[:,:,2]*1.25)
        neon_removed=int(neon.sum())
        a[neon,3]=0
        neutral=(np.max(rgb,axis=2)-np.min(rgb,axis=2)<=12)&(np.max(rgb,axis=2)>=40)&(np.max(rgb,axis=2)<=180)
        light=(np.max(rgb,axis=2)>190)&(a[:,:,3]>0)
        outline=cv2.dilate(light.astype('uint8'),np.ones((5,5),np.uint8))>0
        neutral &= outside & (~outline) & (a[:,:,3]>0)
        neutral_removed=int(neutral.sum())
        a[neutral,3]=0
    removal=Image.new('L',(w,h),0); draw=ImageDraw.Draw(removal)
    for box in decision.get('clear_rectangles',[]):
        l,t,r,b=box;draw.rectangle((l,t,r-1,b-1),fill=255)
    for poly in decision.get('clear_polygons',[]):
        draw.polygon([tuple(p) for p in poly],fill=255)
    remove=np.array(removal)>0
    if frame:remove &= outside
    a[remove,3]=0
    assert np.array_equal(a[~outside],np.array(before)[~outside]), 'Protected artwork changed'
    box=decision.get('crop_box') or rec.get('crop_box') or [0,0,w,h]
    l,t,r,b=box
    assert 0<=l<r<=w and 0<=t<b<=h
    # No remaining visible lettering/frame/art may be clipped by proposed crop.
    visible=(a[:,:,3]>0)&(np.max(a[:,:,:3],axis=2)>12)
    clipped=visible.copy();clipped[t:b,l:r]=False
    if clipped.any():raise ValueError('Crop would cut visible content: '+rec['job_id'])
    im=Image.fromarray(a,'RGBA').crop(tuple(box))
    tight=im.getbbox()
    if tight:
        box=[l+tight[0],t+tight[1],l+tight[2],t+tight[3]]
        im=im.crop(tight)
    removed_alpha=int(np.count_nonzero(np.array(before)[:,:,3]!=a[:,:,3]))
    cropped_size=list(im.size)
    if im.width!=640:im=im.resize((640,round(im.height*640/im.width)),Image.Resampling.LANCZOS)
    return im, {'crop_box':box,'pre_resize_dimensions':cropped_size,'alpha_cleared_pixels':removed_alpha,
                'exterior_neon_green_removed_pixels':neon_removed,
                'exterior_neutral_matte_removed_pixels':neutral_removed,
                'exterior_neon_rule':'Outside reviewed frame/object protection only: G>170, G>1.13R, G>1.25B' if decision.get('clear_exterior_neon_green') else None,
                'proportional_resampling':cropped_size[0]!=640,'frame_box':frame}

def reviewed_decisions(pending):
    decisions={}
    for p in sorted(RUN.glob('decisions-*.json')):
        data=load(p)
        for d in data.get('records',data.get('decisions',[])):
            assert d['job_id'] not in decisions, 'Duplicate review decision'
            decisions[d['job_id']]=d
    assert set(decisions)==set(pending), 'Visual review must cover every pending image'
    for override_path in sorted(RUN.glob('parent*overrides.json')):
        for d in load(override_path)['records']:
            assert d['job_id'] in decisions
            decisions[d['job_id']]=d
    manual=[j for j,d in decisions.items() if d['action']=='manual']
    assert not manual, 'Unresolved precise bounds: '+str(manual)
    return decisions

def preview():
    plan=load(RUN/'plan.json')
    pending={r['job_id']:r for r in plan['records'] if not r['accepted']}
    decisions=reviewed_decisions(pending)
    records=[];errors=[];tiles=[]
    for jid in sorted(decisions):
        d=decisions[jid];rec=pending[jid]
        if d['action']!='clean':continue
        try:
            assert sha(ROOT/rec['path'])==rec['before_sha256']
            after,operation=render(rec,d)
        except Exception as error:
            errors.append({'job_id':jid,'error':str(error)})
            continue
        before=Image.open(ROOT/rec['path']).convert('RGBA')
        ims=[before.copy(),after.copy()]
        for im in ims:im.thumbnail((320,175),Image.Resampling.LANCZOS)
        tile=Image.new('RGB',(660,max(im.height for im in ims)+26),(207,207,207))
        draw=ImageDraw.Draw(tile)
        for y in range(24,tile.height,10):
            for x in range(0,660,10):
                if (x//10+y//10)%2:draw.rectangle((x,y,x+9,y+9),fill=(180,180,180))
        draw.text((2,1),str(len(tiles)+1)+' '+jid,fill='black')
        draw.text((2,12),'BEFORE',fill='black');draw.text((334,12),'CODE CLEANUP',fill='black')
        for x,im in zip((4,334),ims):tile.paste(im,(x,25),im)
        tiles.append(tile)
        records.append({'job_id':jid,'output_dimensions':list(after.size),'operation':operation})
    dest=RUN/'review';dest.mkdir(parents=True,exist_ok=True)
    for start in range(0,len(tiles),6):
        chunk=tiles[start:start+6];out=Image.new('RGB',(660,sum(t.height for t in chunk)),(207,207,207));y=0
        for tile in chunk:out.paste(tile,(0,y));y+=tile.height
        out.save(dest/f'cleanup-preview-{start//6+1:02}.jpg',quality=96)
    save(RUN/'preview-index.json',{'counts':dict(Counter(d['action'] for d in decisions.values())),
         'previewed':len(records),'sheet_count':(len(tiles)+5)//6,'errors':errors,'records':records})
    print(json.dumps({'previewed':len(records),'sheets':(len(tiles)+5)//6,'errors':errors}))
    if errors:raise SystemExit(2)

def apply():
    plan=load(RUN/'plan.json'); rows=plan['records']
    pending={r['job_id']:r for r in rows if not r['accepted']}
    decisions=reviewed_decisions(pending)
    # Resolve all safety checks before the first canonical image write.
    for jid,d in decisions.items():
        assert d['action'] in {'clean','leave'}
        rec=pending[jid]
        assert sha(ROOT/rec['path'])==rec['before_sha256'], 'Image changed after review: '+jid
        if d['action']=='clean':render(rec,d)
    results=[]
    for jid,d in decisions.items():
        rec=pending[jid];p=ROOT/rec['path'];before=Image.open(p).convert('RGBA')
        if d['action']=='leave':
            results.append({'job_id':jid,'status':'unchanged_already_clean','sha256':sha(p)})
            continue
        after,operation=render(rec,d)
        if after.size==before.size and np.array_equal(np.array(after),np.array(before)):
            results.append({'job_id':jid,'status':'unchanged_no_pixel_edit_needed','sha256':sha(p)})
            continue
        result_path=(ROOT/'Japan content/Season 5/localization'/unquote(rec['result_path'])).resolve()
        assert result_path.is_relative_to(ROOT/'Japan content/Season 5/recovery/generation')
        prior=load(result_path)
        backup_image=BACKUP/rec['path']; backup_result=BACKUP/result_path.relative_to(ROOT)
        for src,dst in [(p,backup_image),(result_path,backup_result)]:
            dst.parent.mkdir(parents=True,exist_ok=True)
            if dst.exists():raise FileExistsError('Never overwrite cleanup backup: '+str(dst))
            shutil.copy2(src,dst)
        after.save(p,format='PNG',optimize=True)
        saved=Image.open(p).convert('RGBA')
        assert saved.width==640 and saved.size==after.size and np.array_equal(np.array(saved),np.array(after))
        receipt={'job_id':jid,'status':'code_only_exterior_cleaned','input_path':rec['path'],
                 'input_dimensions':rec['input_dimensions'],'output_dimensions':list(saved.size),
                 'before_sha256':rec['before_sha256'],'after_sha256':sha(p),
                 'backup_image':backup_image.relative_to(ROOT).as_posix(),
                 'backup_result':backup_result.relative_to(ROOT).as_posix(),
                 'operation':operation,'review_decision':d,'image_generation_used':False,
                 'exact_saved_transform_proven':True,'interior_pixels_preserved_before_proportional_resize':True,
                 'activation':False,'user_approval_inferred':False}
        receipt_path=RUN/'receipts'/(jid.replace('/','__')+'.json')
        save(receipt_path,receipt)
        current=dict(prior)
        current['output_dimensions']=list(saved.size)
        current['output_sha256']=receipt['after_sha256']
        current['exterior_cleanup_status']='code_only_exterior_cleaned'
        current['exterior_cleanup_receipt']=receipt_path.relative_to(ROOT).as_posix()
        current.setdefault('exterior_cleanup_history',[]).append(receipt)
        for field in ('job_id','original_source','exact_english_text','binding_status_preserved','activation','status','translation_review_status'):
            assert current.get(field)==prior.get(field)
        save(result_path,current)
        results.append({'job_id':jid,'status':receipt['status'],'sha256':receipt['after_sha256'],
                        'output_dimensions':list(saved.size),'receipt':receipt_path.relative_to(ROOT).as_posix()})
        save(RUN/'progress.json',{'processed':len(results),'records':results,'activation':False})
    protected=[r for r in rows if r['accepted']]
    for r in protected:assert sha(ROOT/r['path'])==r['before_sha256']
    assert len(results)==len(pending)==924
    report={'scope':plan['scope'],'gallery_entries':len(rows),'pending_visually_reviewed':len(results),
            'protected_accepted_byte_unchanged':len(protected),'counts':dict(Counter(r['status'] for r in results)),
            'image_generation_used':False,'all_changed_width640':True,'proportional_resize_only':True,
            'all_changed_saved_transforms_proven':True,'review_scope':'Formatting only; not a new semantic/offer audit.',
            'records':results,'activation':False,'user_approval_inferred':False}
    save(RUN/'final-report.json',report)
    print(json.dumps({k:v for k,v in report.items() if k!='records'}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['scan','preview','apply']);args=parser.parse_args()
    {'scan':scan,'preview':preview,'apply':apply}[args.action]()
