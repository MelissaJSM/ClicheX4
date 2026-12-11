"""Steam 2.0.0 시험용 차지/검기. 공개판 입력을 검증하고 독립 PAT만 고쳐 다시 읽는다."""
import json
import shutil
import struct
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw

from scripts import stage_steam_ground_melee as tiles
from scripts import steam_signature_effect_art as art
from scripts.review_steam_air_melee import read_boxes
from scripts.stage_steam_cast_representatives import ROOT, RELATIVE, offsets, pat_frames, serialize_pat, tex_geometry
from src.steam_arc import SteamArc
from src.steam_distribution import atomic_write, digest, json_bytes

SOURCE = ROOT / 'work/trailer_2_0_0/live/game'
BASE = ROOT / 'work/steam_cast_repaint'
OUT = ROOT / 'out/steam_cast_repaint/signature_effects'
TRIAL = BASE / 'signature_effects/game'
PACKAGE = ROOT / 'work/steam_public_2_0_0/patches.zip'
EVIDENCE = ROOT / 'out/steam_cast_repaint'
ACTIONS = json.loads((EVIDENCE/'zero_motion_audit/coverage.json').read_bytes())['actions']
PAIRS = {88:112,89:113,90:114,91:115,92:116,93:117,94:118,95:119,96:120,97:121,
         100:122,101:123,102:124,104:125}
STEMS = {'shibuki':'pl00_eng','nana':'pl00','shibuki_ultimate':'pl02_eng',
         'nana_ultimate':'pl02','riko':'pl01_eng','rin':'pl01'}
QUAD = struct.Struct('<BBbb')


def read(path):
    return json.loads(path.read_bytes())


class Graphics:
    def __init__(self, raw, stem):
        self.arc = SteamArc(raw)
        self.arc.validate_stream_order()
        self.model = stem[:4]
        self.pat = self.entry('X4\\pat\\pl\\'+self.model.upper(),b'PAT\0')
        self.col = self.entry('X4\\col\\pl\\charge'+self.model[2:],b'COL\0')
        self.banks = pat_frames(self.pat.payload)
        if serialize_pat(self.banks)!=self.pat.payload:
            raise ValueError('Unsupported PAT layout')
        self.textures = {}

    def entry(self,name,magic):
        item, = (e for e in self.arc.entries if e.name==name and e.payload[:4]==magic)
        return item

    def texture(self,bank):
        common = bank in (1,6) and (bank==1 or self.model=='pl01')
        common_id = '01' if self.model=='pl01' else '00'
        name = ('X4\\chr\\com\\COM'+common_id+'_000' if common else
                f'X4\\chr\\pl\\{self.model}\\{self.model}_{int(bank==5 and self.model=="pl01"):03}')
        if name not in self.textures:
            tx=self.entry(name,b'TEX\0')
            cf=self.entry(name,b'COF\0')
            w,h,start=tex_geometry(tx.payload)
            bases=offsets(cf.payload)[1]
            if w!=256 or (common and tuple(bases)!=(0,)):
                raise ValueError('Unsupported texture addressing')
            self.textures[name]=(tx,Image.frombytes('L',(w,h),tx.payload[start:]),bases,start)
        return self.textures[name]

    def plane(self,bank,ref,mirror=False):
        _,atlas,bases,_=self.texture(bank)
        base=bases[ref] if len(bases)>1 else 0
        result=Image.new('L',(art.SIDE,art.SIDE))
        for flag,tile,x,y in QUAD.iter_unpack(self.banks[bank][ref]):
            u=tile%16*16
            v=base+(flag&3)*256+tile//16*16
            patch=atlas.crop((u,v,u+16,v+16))
            if bool(flag&64)!=mirror:
                patch=patch.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if flag&128:
                patch=patch.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            row=(flag&60)*4
            if row:
                patch=patch.point([0]+[min(255,i+row) for i in range(1,256)])
            result.paste(patch,(art.CENTER+(-x-16 if mirror else x),art.CENTER+y),patch.point([0]+[255]*255))
        return result


def marks(actor, aid):
    if aid<=94:
        family = 'ground_melee' if aid<=90 else 'air_melee' if aid<=92 else 'ladder/art' if aid==93 else 'wall'
        folder=BASE/family/actor
        if aid<=92 and actor=='riko':
            data=read(folder/'meta.json')['poses']
        else:
            data=read(folder/'anchors.json')
            if aid==93:
                data=data['frames']
        origin=np.array([87,62])
    else:
        family={95:'raijingeki',96:'raijingeki',97:'hyouretsuzan',100:'kuuenbu',
                101:'ryuenjin',102:'ryuenjin',104:'shippuuga'}[aid]
        checks=read(EVIDENCE/family/'steam/verification.json')['characters']
        data=next(c['anchors'] for c in checks if c['character']==actor)
        origin=np.array([87 if family=='ryuenjin' else 143,94])
    return {int(k.rsplit('_',1)[-1]):(np.asarray(v['grip'],float)-origin+art.CENTER,
                                      np.asarray(v['tip'],float)-origin+art.CENTER)
            for k,v in data.items() if isinstance(v,dict) and v.get('tip') and v.get('grip')}


def cues(aid):
    body,child = ACTIONS[aid],ACTIONS[PAIRS[aid]]
    start=next((i for i,s in enumerate(body['steps']) if s[2]&128),0)
    pos=0
    for ref,duration,_,advance in body['steps'][start:]:
        fx,hold,event,inc=child['steps'][pos]
        if not advance or not inc:
            break
        if hold!=duration:
            raise ValueError(f'Body/child timing mismatch {aid}/{ref}')
        yield ref,fx,event,hold
        pos+=inc


def verify_contact(image,old,box,ink):
    x,y,w,h=box
    x+=art.CENTER
    y+=art.CENTER
    bounds=(x,y,x+w,y+h)
    if image.crop(bounds).getbbox() or not old.crop(bounds).getbbox():
        return
    # Keep the original contact region visible even for a backhand crossing the body.
    ys,xs=np.nonzero(np.asarray(old.crop(bounds)))
    targets=np.stack((x+xs,y+ys),axis=1)
    yy,xx=np.nonzero(np.asarray(image))
    source=np.stack((xx,yy),axis=1)
    distances=((source[:,None,:]-targets[None,:,:])**2).sum(axis=2)
    i,j=np.unravel_index(distances.argmin(),distances.shape)
    ImageDraw.Draw(image).line(art.points([source[i],targets[j]]),fill=ink)
    if not image.crop(bounds).getbbox():
        raise ValueError('Visible weapon missed its retail contact box')


def author(actor,g):
    if actor not in ('riko','rin'):
        name=actor.split('_')[0]
        return {(1,i):art.charge(name,'ultimate' in actor,i) for i in range(90,104)}
    boxes=read_boxes()
    result={}
    for aid,fid in PAIRS.items():
        anchors=marks(actor,aid)
        history=[]
        bank=ACTIONS[fid]['display_pat']
        for phase,(body,fx,event,_) in enumerate(cues(aid)):
            pair=anchors[body]
            if not history:
                history.append(anchors.get(body-1,pair))
            history.append(pair)
            key=bank,fx
            if key in result:
                continue
            old=g.plane(*key)
            frame=art.weapon(actor,aid,phase,event,history,old,aid==102)
            if event and old.getbbox():
                verify_contact(frame,old,boxes[event],13 if aid not in (97,101) else 8)
            result[key]=frame
    expected={(ACTIONS[f]['display_pat'],ref) for f in PAIRS.values() for ref in ACTIONS[f]['refs']}
    if set(result)!=expected:
        raise ValueError(f'Unaccounted native children: {expected-set(result)}')
    return result


def pack(g,frames):
    banks=[list(records) for records in g.banks]
    updates={}
    for bank in sorted({b for b,_ in frames}):
        tx,atlas,bases,start=g.texture(bank)
        common=len(bases)==1
        if common:
            bases=[0]*max(map(len,banks))
        authored={r:im for (b,r),im in frames.items() if b==bank}
        claimed,replaceable=set(),set()
        # Non-target common references in other banks also get reserved, including aliases.
        for b in (range(len(banks)) if common else [bank]):
            for ref,record in enumerate(g.banks[b]):
                group=replaceable if b==bank and ref in authored else claimed
                group.update(tiles.tile_address(bases[ref],f,t) for f,t,_,_ in QUAD.iter_unpack(record))
        original=tiles.all_tiles(atlas)
        safe={pos for pos,bits in original.items() if pos not in claimed and
              (pos in replaceable or bits in (bytes(256),bytes([205])*256))}
        pixels=original.copy()
        drawings={}
        for ref,im in authored.items():
            if not im.getbbox():
                drawings[ref]=[]
                continue
            left,top,right,bottom=im.getbbox()
            drawings[ref]=[(x-art.CENTER,y-art.CENTER,part.tobytes())
                           for y in range(top,bottom,16) for x in range(left,right,16)
                           if (part:=im.crop((x,y,x+16,y+16))).getbbox()]
        records=tiles.assign_tiles(drawings,bases,pixels,safe)
        if records is None:
            raise ValueError(f'No available addressable effect cells in {tx.name}')
        final=atlas.copy()
        for pos,bits in pixels.items():
            if bits!=original[pos]:
                if pos not in safe:
                    raise ValueError('Shared tile overwritten')
                final.paste(Image.frombytes('L',(16,16),bits),(pos[0]*16,pos[1]*16))
        for ref,record in records.items():
            banks[bank][ref]=record
        updates[tx.key]=tx.payload[:start]+final.tobytes()
    updates[g.pat.key]=serialize_pat(banks)
    return g.arc.rebuild(updates),updates


def verify(before,after,frames,updates):
    changed={e.key for e in before.arc.entries if e.payload!=after.arc.by_key[e.key].payload}
    if changed!=set(updates) or before.col.payload!=after.col.payload:
        raise ValueError('Unexpected resource or palette change')
    for b,bank in enumerate(before.banks):
        for r,record in enumerate(bank):
            if (b,r) not in frames and record!=after.banks[b][r]:
                raise ValueError('Non-effect PAT changed')
    for key,image in frames.items():
        left=after.plane(*key)
        if left.tobytes()!=image.tobytes() or left.tobytes()==before.plane(*key).tobytes():
            raise ValueError(f'Unchanged or corrupted effect {key}')
        right=after.plane(*key,mirror=True)
        reflected=Image.new('L',left.size)
        reflected.paste(left.transpose(Image.Transpose.FLIP_LEFT_RIGHT),(2*art.CENTER-art.SIDE,0))
        if right.tobytes()!=reflected.tobytes():
            raise ValueError(f'Facing-right registration {key}')
    if after.arc.rebuild({k:before.arc.by_key[k].payload for k in changed})!=before.arc.raw:
        raise ValueError('Lossless restoration failed')
    return sorted(k[0] for k in changed)


def main():
    with ZipFile(PACKAGE) as z:
        release=json.loads(z.read('manifest.json'))
    if release['release']!='2.0.0':
        raise ValueError('Expected public Steam 2.0.0')
    changed={}
    expected={row['target']:row['sha256'] for row in release['files']}
    for path,sha in expected.items():
        if digest((SOURCE/path).read_bytes())!=sha:
            raise ValueError('Trial source differs from release: '+path)
    for actor,stem in STEMS.items():
        relative=(RELATIVE/(stem+'.arc')).as_posix()
        original=Graphics((SOURCE/relative).read_bytes(),stem)
        frames=author(actor,original)
        raw,updates=pack(original,frames)
        members=verify(original,Graphics(raw,stem),frames,updates)
        changed[relative]=(raw,dict(actor=actor,frames=len(frames),sha256=digest(raw),
                                    base_sha256=expected[relative],changed_resources=members))
        print(actor,len(frames),flush=True)
    if not (TRIAL/'RXC1.exe').exists():
        shutil.copytree(SOURCE,TRIAL,dirs_exist_ok=True)
    for path,(raw,_) in changed.items():
        atomic_write(TRIAL/path,raw)
    for path,sha in expected.items():
        wanted=changed[path][1]['sha256'] if path in changed else sha
        if digest((TRIAL/path).read_bytes())!=wanted:
            raise ValueError('Saved trial verification failed: '+path)
    atomic_write(OUT/'verification.json',json_bytes(dict(base='2.0.0',trial=str(TRIAL),
                 verified_release_files=len(expected),files={k:v[1] for k,v in changed.items()})))


if __name__=='__main__':
    main()
