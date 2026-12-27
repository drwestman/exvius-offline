"""Compile all bound exploration collection points from retained maps and guides."""
import hashlib,json,re,struct,sys,unicodedata
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/vendor/python'))
from cricodecs import cpk

# These explorations have verified collection tables. Reused story scenes
# elsewhere can have the same base map with no playable gathering route.
INHERITED_STORY = {'1310506','1410105','1510507','1620806','1710306','1810606',
                   '12510701','12510702','12511505'}
VAULT_TIERS = {'7030101':'BGN','7030102':'INT','7030103':'ADV'}
MACALANIA = {'7260101','7260102','7260103','7260104','7260105'}
RESTORED = INHERITED_STORY | VAULT_TIERS.keys() | MACALANIA

def rows(name,folder='mst_decoded'):
 return [json.loads(s) for s in (ROOT/'data'/folder/(name+'.ndjson')).read_text(encoding='utf8').splitlines()]
def norm(s):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',s.split('/')[0].replace('(2)','')).lower())

def restored_inventory():
 # Read typed commands, including the Vault's separate per-tier event file.
 sys.path.insert(0,str(ROOT/'tools/release'))
 from audit_exvius import parser
 from decode_gl9_member import decode
 parse=parser()
 resources={r['Nnb20keZ']:r for r in rows('F_RESOURCE_MAP_MST')}
 versions={r['Nnb20keZ']:r for r in rows('F_RESOURCE_MAP_VERSION_MST_LOCALIZE')}
 dungeons={r['U9iHsau3']:r for r in rows('F_DUNGEON_MST')}
 names={r['key'].rsplit('_',1)[-1]:r['v'][0] for r in rows('F_TEXT_DUNGEON_NAME','text_decoded') if r['v']}
 extensions={}
 for ext in rows('F_MAP_EXT_RESOURCE_MST'):
  if ext['Lxj5u3WB']=='1' and ext['6uIYE15X'] in RESTORED and ext['a3u6d1re']=='0' and not ext['ECcDwp14']:
   extensions.setdefault(ext['6uIYE15X'],[]).extend(ext['Y4PER0gB'].split(','))
 def typed(ids,kind):
  return [r for r in ids if resources.get(r,{}).get('dX0SkK3j')==kind]
 def point_source(rid):
  resource=resources[rid]
  base=resource['dX0SkK3j']=='200'
  name=resource['pJ56sAEo']
  rel=Path('common_lang/sd')/resource['3LHdc6Qa']/('Ver'+versions[rid]['OzT5lSz3']+'_'+name)
  path=next((ROOT/'data'/d/rel for d in ('overlay','client/files','memorial_fill') if (ROOT/'data'/d/rel).is_file()),None)
  if not path:raise ValueError('Missing collection resource '+str(rel))
  member='map.bin' if base else Path(name).stem+'_event.bin'
  a=cpk.load(str(path))
  raw=next(a.file_bytes(i) for i,e in enumerate(a.file_infos()) if e.full_path==member)
  if struct.unpack_from('>I',raw)[0]!=len(raw):raw=decode(raw,member)
  _,rooms=parse(raw,base)
  found=set()
  for room in rooms.values():
   for event in room['events']:
    for page in event['pages']:
     for cmd in page['commands']:
      if cmd['op']==80:
       point,=struct.unpack('>I',bytes.fromhex(cmd['payload_hex']))
       if point>=10000:found.add(point)
  return found,{'path':path.relative_to(ROOT).as_posix(),'member':member,'map_bin_sha256':hashlib.sha256(raw).hexdigest()}
 output={}
 for m in rows('F_MISSION_MST'):
  mid=m['qo3PECw6']
  if mid not in RESTORED:continue
  if m['Y4VoF8yu']!='2':raise ValueError('Expected exploration '+mid)
  did=m['U9iHsau3']
  direct=m['q4f9IdMs'].split(',')
  bases=typed(direct,'200') or typed(dungeons[did]['q4f9IdMs'].split(','),'200')
  scenes=typed(direct+extensions.get(mid,[]),'300')
  if len(bases)!=1 or len(set(scenes))!=1:raise ValueError('Review changed exploration route '+mid)
  points,sources=set(),[]
  for rid in dict.fromkeys(bases+scenes):
   found,source=point_source(rid)
   if found:points.update(found);sources.append(source)
  if not points:raise ValueError('No playable collection points for '+mid)
  output[mid]={'mission':mid,'name':names[did],'points':sorted(points),'sources':sources}
 if output.keys()!=RESTORED:raise ValueError('Missing exploration missions '+str(RESTORED-output.keys()))
 return output

def event_guide(mid,pages):
 title='Orbonne Monastery Vaults' if mid in VAULT_TIERS else 'Macalania Woods'
 section=pages[title]
 if mid in VAULT_TIERS:
  section=section.split('=== Vault Exploration - '+VAULT_TIERS[mid]+' ===',1)[1].split('=== Vault Exploration - ',1)[0]
 start=section.index('Collection Points')
 return {'title':title,'collection_wikitext':section[start:section.index('\n|}',start)+3]}
def inventory():
 paths={}
 for directory in ('memorial_fill','client/files'):
  for path in sorted((ROOT/'data'/directory/'common_lang/sd').glob('map*/**/*.cpk')):
   paths[re.sub(r'^Ver\d+_','',path.name)]=path
 resources={r['Nnb20keZ']:r for r in rows('F_RESOURCE_MAP_MST')}
 dungeons={r['U9iHsau3']:r for r in rows('F_DUNGEON_MST')}
 names={r['key'].rsplit('_',1)[-1]:r['v'][0] for r in rows('F_TEXT_DUNGEON_NAME','text_decoded') if r['v']}
 scanned,output,missing={},[],[]
 for m in rows('F_MISSION_MST'):
  if m['Y4VoF8yu']!='2':continue
  did=m['U9iHsau3'];ids=m['q4f9IdMs'] or dungeons.get(did,{}).get('q4f9IdMs','')
  maps=[resources[r]['pJ56sAEo'] for r in ids.split(',') if r in resources and resources[r]['dX0SkK3j']=='200']
  points,sources=set(),[]
  for name in maps:
   path=paths.get(re.sub(r'^Ver\d+_','',name))
   if not path:missing.append((m['qo3PECw6'],name));continue
   if path not in scanned:
    a=cpk.load(str(path));raw=next(a.file_bytes(i) for i,e in enumerate(a.file_infos()) if e.full_path=='map.bin')
    found={struct.unpack('>I',x[1])[0] for x in re.finditer(rb'\x00\x00\x00\x07\x50\x00\x04(.{4})',raw,re.S)}
    # Small placeholder IDs appear in inactive NPC pages, not real gathering nodes.
    scanned[path]=(sorted(p for p in found if p>=10000),hashlib.sha256(raw).hexdigest())
   points.update(scanned[path][0]);sources.append({'path':path.relative_to(ROOT).as_posix(),'map_bin_sha256':scanned[path][1]})
  output.append({'mission':m['qo3PECw6'],'name':names.get(did,''),'points':sorted(points),'sources':sources})
 if missing:raise ValueError('Unrecovered exploration bindings: '+str(missing))
 return output

def build(*,restored_only=False):
 labels={int(r['key'].rsplit('_',1)[-1]):r['v'][0] for r in rows('F_TEXT_ITEM_NAME','text_decoded') if r['v']}
 names={}
 for iid,label in sorted(labels.items()):names.setdefault(label,iid)
 items={int(r['tL6G9egd']) for r in rows('F_ITEM_MST')}
 guides=json.loads((ROOT/'logs/reference/all-exploration-collection-wiki-20261110.json').read_text())['pages']
 guides+=json.loads((ROOT/'logs/reference/later-field-collection-guides-20261110.json').read_text())['pages']
 for p in json.loads((ROOT/'logs/reference/extra-field-collection-guides-20261110.json').read_text())['pages']:
  s=p.get('wikitext','');n=s.find('Collection Points')
  if n>=0:guides.append({'title':p['title'],'collection_wikitext':s[n:s.index('\n|}',n)+3]})
 by={norm(p['title']):p for p in guides if p.get('collection_wikitext')};missions={}
 event_pages=json.loads((ROOT/'logs/reference/field-scenario-wiki-20261109.json').read_bytes())['pages']
 routes=restored_inventory()
 if not restored_only:
  for m in inventory():routes.setdefault(m['mission'],m)
 for m in routes.values():
  if not m['points']:continue
  mid=m['mission'];g=by.get(norm(m['name']))
  if mid in VAULT_TIERS or mid in MACALANIA:g=event_guide(mid,event_pages)
  if mid=='22010101':g=by['fulanpass']
  if mid.startswith('210101'):g=by[norm('The Sealed Tower - Level '+mid[-1])]
  text=re.split(r'\n\s*\|\}',g['collection_wikitext'].split('Collection Points',1)[1],maxsplit=1)[0] if g else ''
  entries=[(x[1].split('|')[0],float(x[2]) if x[2] else None,1) for x in re.finditer(r'\[\[([^\]]+)\]\](?:\s*\((\d+(?:\.\d+)?)%\))?',text)]
  entries += [(x[1],100,int(x[2])) for x in re.finditer(r'\{\{Currency\|([^|]+)\|(\d+)\}\}',text)]
  draws=3;provenance='Published item membership. Equal item weights are local estimates; original server probabilities were not recovered.'
  if mid in RESTORED:
   draws=1 if mid in MACALANIA else 3
   provenance=('Guide collection pool'+(' ('+VAULT_TIERS[mid]+')' if mid in VAULT_TIERS else '')+
               '. Map command 80 identifies the points. approved_offline_adaptation 2026-12-11: '+
               ('one draw' if draws==1 else 'three draws')+' per active point, equal item weights.')
  elif mid=='8180102':
   entries=[(e+' Megacryst',None,1) for e in ('Fire','Ice','Lightning','Water','Wind','Earth','Light','Dark')];draws=5
   provenance='King Mog Lost Maps: all eight megacrysts, 25-30 per run. Five items per point; equal element weights reconstructed.'
  elif mid=='8180104':
   awakening=set()
   unit_mst={r['3HriTp6B']:r for r in rows('F_UNIT_MST')}
   for r in rows('F_UNIT_CLASS_UP_MST'):
    target=unit_mst.get(r['t74crqAL'],{})
    if not 3<=int(target.get('9fW0TePj','0'))<=6:continue
    for part in r['KCk8u0am'].split(','):
     fields=part.split(':')
     if len(fields)==3 and fields[0]=='20' and 290010000<=int(fields[1])<290070000:awakening.add(int(fields[1]))
   entries=[(labels[i],None,1,i) for i in sorted(awakening)]
   provenance='King Mog Lost Maps: 3-6 star unit awakening materials. IDs from original unit awakening recipes; equal weights reconstructed.'
  elif mid in ('8600101','8600102'):
   entries=[('Dragon Grass',100,100)];draws=1
   provenance='Original Castle Exdeath event currency. Point allocation reconstructed; the reused map carries newer Warlock Castle identities.'
  elif mid=='32830101':
   entries=[(e+' Megacryst',None,1) for e in ('Fire','Ice','Lightning','Water','Wind','Earth','Light','Dark')]
   provenance='Original underwater exploration point identities. Later-tier megacryst membership reconstructed; original pool unverified.'
  elif '{{Currency|' in text:draws=1;provenance='Published event currency and quantity per point.'
  elif entries and all(entry[1] is not None for entry in entries):provenance='Published item percentages used as relative weights.'
  if not entries:raise ValueError('Missing pool: '+mid+' '+m['name'])
  pool=[]
  for entry in entries:
   name,weight,count=entry[:3]
   name=' '.join(name.split())
   iid=entry[3] if len(entry)>3 else names.get(name)
   if iid not in items:raise ValueError('Unresolved collection item: '+name)
   pool.append({'kind':20,'id':iid,'count':count,'weight':round(weight*100) if weight is not None else 100,'name':name})
  missions[mid]={'name':m['name'],'points':m['points'],'draws':draws,'pool':pool,'map_sources':m['sources'],
   'source':'https://exvius.fandom.com/wiki/'+(g['title'] if g else "King Mog's Lost Maps" if mid.startswith('818') else 'Castle Exdeath - Exploration' if mid.startswith('860') else 'Esper of Destruction').replace(' ','_'),'provenance':provenance}
 return {'note':'Original collection identities for every bound exploration. Selection persists per attempt; items are credited only from reported collection results. Unless documented otherwise, three draws per point are reconstructed. Estimates are stated per mission.','missions':missions}
if __name__=='__main__':
 path=ROOT/'source/server/content/field_harvests.json'
 result=json.loads(path.read_bytes())
 result['missions'].update(build(restored_only='--restored-only' in sys.argv)['missions'])
 path.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
 print('Collection definitions:',len(result['missions']))
