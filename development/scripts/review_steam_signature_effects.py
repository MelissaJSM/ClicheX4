"""공개판과 시험 사본에서 직접 재조립한 효과를 원배율과 확대 배율로 비교한다."""
import json
from bisect import bisect_right
from itertools import accumulate
from math import ceil

from PIL import Image, ImageDraw, ImageFont

from scripts import stage_steam_signature_effects as fx
from scripts.stage_steam_air_melee import colors

NAMES={'shibuki':'텐코 시부키','nana':'하나코 나나','riko':'유즈하 리코','rin':'아오쿠모 린'}
ROWS={95:5,96:5,97:7,101:8,102:8,104:9}
LEFT,TOP=42,47
W,H=164,145
TILE=(W,H)
BG='#233447'
FONT=ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf',18)
OUT=fx.OUT


def paint(g,bank,ref,row):
    cel=g.plane(bank,ref).crop((LEFT,TOP,LEFT+W,TOP+H))
    palette=[]
    rows=(len(g.col.payload)-12)//32
    for i in range(16):
        for rgb in colors(g.col.payload,min(row+i,rows-1)):
            palette.extend(rgb)
    cel.putpalette(palette)
    cel.info['transparency']=0
    return cel.convert('RGBA')


def zero(g,aid):
    body=fx.ACTIONS[aid]
    child=fx.ACTIONS[fx.PAIRS[aid]]
    start=next((i for i,s in enumerate(body['steps']) if s[2]&128),0)
    pairs=list(fx.cues(aid))
    for i,(ref,hold,_,advance) in enumerate(body['steps']):
        if not advance:break
        j=i-start
        effect=Image.new('RGBA',TILE)
        if 0<=j<len(pairs):
            _,r,_,_=pairs[j]
            effect=paint(g,child['display_pat'],r,ROWS.get(aid,3))
        yield paint(g,body['display_pat'],ref,0),effect,hold


def charge(g,actor):
    # Inspection sequence. The game schedules motes from the charge controller.
    for ref in range(90,104):
        body=paint(g,0,0,0)
        if 'ultimate' in actor:
            body.alpha_composite(paint(g,5,0,1))
        effect=paint(g,1,ref,0)
        yield body,effect,4


def cell(body,effect):
    return Image.alpha_composite(body,effect)


def make_strip(frames,path):
    im=Image.new('RGBA',(W*8,H*ceil(len(frames)/8)))
    for i,frame in enumerate(frames):
        im.paste(frame,((i%8)*W,(i//8)*H))
    im.save(path,optimize=True)


def at(frames,tick):
    ends=list(accumulate(row[2] for row in frames))
    index=next((i for i,end in enumerate(ends) if tick<end),len(ends)-1)
    return cell(*frames[index][:2])


def gif(cycles,filename):
    frames=[]
    durations=[]
    for label,left,right,a,b in cycles:
        ticks=max(sum(r[2] for r in a),sum(r[2] for r in b))
        for t in range(0,ticks,2):
            canvas=Image.new('RGB',(2*W*2,38+H*2),BG)
            d=ImageDraw.Draw(canvas)
            for j,(name,seq) in enumerate(((left,a),(right,b))):
                d.text((j*W*2+12,7),NAMES[name]+' · '+label,font=FONT,fill='#dce7f0')
                sprite=at(seq,t).resize((W*2,H*2),Image.Resampling.NEAREST)
                canvas.paste(sprite,(j*W*2,38),sprite)
            frames.append(canvas)
            durations.append(70)
        durations[-1]+=240
    frames[0].save(OUT/filename,save_all=True,append_images=frames[1:],duration=durations,loop=0,disposal=2)


def live_comparison():
    tracks={}
    for name in NAMES:
        path=OUT/'live'/(name+'.webp')
        if not path.is_file():
            return
        poses,durations=[],[]
        with Image.open(path) as clip:
            for i in range(clip.n_frames):
                clip.seek(i)
                poses.append(clip.convert('RGB').crop((237,168,589,364)))
                durations.append(clip.info['duration'])
        tracks[name]=(poses,list(accumulate(durations)))
    cuts={0}
    end=min(ends[-1] for _,ends in tracks.values())
    for _,ends in tracks.values():
        cuts.update(t for t in ends if t<end)
    times=sorted(cuts)+[end]
    frames=[]
    for t in times[:-1]:
        sheet=Image.new('RGB',(704,456),BG)
        draw=ImageDraw.Draw(sheet)
        for i,(name,(poses,ends)) in enumerate(tracks.items()):
            x,y=(i%2)*352,(i//2)*228
            draw.text((x+10,y+2),NAMES[name],fill='#e3eff5',font=FONT)
            sheet.paste(poses[bisect_right(ends,t)],(x,y+32))
        frames.append(sheet)
    frames[0].save(OUT/'live/four-characters.webp',save_all=True,append_images=frames[1:],
                   duration=[b-a for a,b in zip(times,times[1:])],loop=0,lossless=True,method=3)


def main():
    destination=OUT/'frames'
    destination.mkdir(parents=True,exist_ok=True)
    catalog={}
    demo={}
    for actor,stem in fx.STEMS.items():
        archives=[fx.Graphics((root/fx.RELATIVE/(stem+'.arc')).read_bytes(),stem) for root in (fx.SOURCE,fx.TRIAL)]
        for aid in (fx.PAIRS if actor in ('riko','rin') else ['charge']):
            groups=[list(zero(g,aid) if isinstance(aid,int) else charge(g,actor)) for g in archives]
            key=f'{actor}-{aid}'
            label=fx.ACTIONS[aid]['label'] if isinstance(aid,int) else '차지'
            catalog[key]={'label':label,'ticks':[r[2] for r in groups[1]]}
            for suffix,frames in [('before',groups[0]),('after',groups[1])]:
                make_strip([cell(b,e) for b,e,_ in frames],destination/f'{key}-{suffix}.png')
                make_strip([e for _,e,_ in frames],destination/f'{key}-{suffix}-fx.png')
            if aid in (88,89,90,100,'charge'):
                demo[actor,aid]=groups[1]
    gif([('차지','shibuki','nana',demo['shibuki','charge'],demo['nana','charge'])],'charge.gif')
    gif([(label,'riko','rin',demo['riko',aid],demo['rin',aid])
         for aid,label in ((88,'첫 타'),(89,'두 번째 타격'),(90,'마무리'),(100,'공원무'))],'weapon.gif')
    live_comparison()
    template=fx.ROOT/'scripts/review_steam_signature_effects.html'
    clips = {
        'four-characters': '스카이 라군 실플레이 · 네 캐릭터',
        'shibuki_ultimate': '얼티밋 시부키 · 파이널 웨폰',
        'nana_ultimate': '얼티밋 나나 · 정글',
    }
    links = [f'<a href="live/{name}.webp" style="color:#ade7ff">{label}</a>'
             for name, label in clips.items() if (OUT/'live'/f'{name}.webp').is_file()]
    page = template.read_text(encoding='utf-8').replace('__LIVE_LINKS__', ' &nbsp;·&nbsp; '.join(links))
    (OUT/'index.html').write_text(page.replace('__CATALOG__', json.dumps(catalog, ensure_ascii=False)), encoding='utf-8')


if __name__=='__main__':
    main()
