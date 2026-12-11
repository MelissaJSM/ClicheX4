"""시험 ARC에서 총구·비행·적중 도트를 다시 읽어 공개판과 원배율로 비교한다."""
from html import escape
import struct

from PIL import Image, ImageDraw, ImageFont

from scripts.stage_steam_shibuki_foxfire import GROUPS, OUT, TRIAL, previous
from scripts.stage_steam_life_badges import decode, sprite_entries
from src.steam_arc import SteamArc
from src.steam_ui import pat_frames


SWATCHES = [('기본탄', 'basic'), ('1단 차지탄', 'first'), ('일반 풀차지탄', 'full'),
            ('스톡탄', 'stock'), ('플라즈마탄', 'plasma'), ('적중 후 여우불', 'field')]
BG = '#192838'
FONT = ImageFont.truetype('C:/Windows/Fonts/malgunbd.ttf', 17)
SMALL = ImageFont.truetype('C:/Windows/Fonts/malgun.ttf', 13)


def palette():
    arc = SteamArc((TRIAL/previous.RELATIVE/'st00_00.arc').read_bytes())
    entry, = [e for e in arc.entries if e.name.endswith('COL00_0X_topchrno')]
    data = struct.unpack_from('<64H', entry.payload, 12+2*32)
    return [tuple((n >> shift & 31)*255//31 for shift in (0,5,10)) for n in data]


def unpack(game, stem, rgb):
    arc = SteamArc((game/previous.RELATIVE/(stem+'.arc')).read_bytes())
    tex, pat = sprite_entries(arc, stem)
    banks = pat_frames(pat.payload)
    frames = {}
    for name,(bank,refs) in GROUPS.items():
        frames[name] = []
        for ref in refs:
            frame = Image.new('RGBA',(106,84))
            for (x,y), ink in decode(tex.payload, banks[bank][ref]).items():
                frame.putpixel((50+x,42+y),(*rgb[ink],255))
            frames[name].append(frame)
    return frames


def paste(panel, frame, x, y, scale):
    art = frame.resize((frame.width*scale, frame.height*scale), Image.Resampling.NEAREST)
    panel.paste(art,(x,y),art)


def main():
    rgb = palette()
    normal, ultimate = [unpack(TRIAL,name,rgb) for name in ('pl00_eng','pl02_eng')]
    before = unpack(previous.TRIAL,'pl00_eng',rgb)
    board = Image.new('RGB',(720,394),BG)
    pen = ImageDraw.Draw(board)
    for i,(title,key) in enumerate(SWATCHES):
        x,y = 240*(i%3),197*(i//3)
        pen.rectangle((x+4,y+4,x+235,y+192),fill='#2b4055')
        pen.text((x+15,y+11), title, font=FONT, fill='#f0f5fa')
        sample = ultimate[key][0] if key in ('plasma','field') else normal[key][0]
        paste(board, sample, x+14, y+21, 2)
        if key in ('plasma','field'):
            pen.text((x+15,y+166),'얼티밋',font=SMALL,fill='#f6d997')
    board.save(OUT/'shots.png')

    rows = [('기본탄 총구','basic_flash'),SWATCHES[0],('1단 차지 방출광','first_flash'),SWATCHES[1],
            ('풀차지 방출광','full_flash'), SWATCHES[2],('스톡탄 총구','stock_flash'), SWATCHES[3],
            SWATCHES[4], SWATCHES[5], ('적중 불꽃 소멸','fade')]
    folder = OUT/'frames'
    folder.mkdir(exist_ok=True)
    contents = []
    for title,key in rows:
        cells = []
        for label,frames in [('before',before),('normal',normal),('ultimate',ultimate)]:
            if label == 'ultimate' and key in ('full','stock','stock_flash'):
                cells.append('<td>얼티밋의 풀차지는 플라즈마탄</td>')
                continue
            images = frames[key]
            sheet = Image.new('RGBA',(106*len(images),84))
            for i,frame in enumerate(images):
                sheet.paste(frame,(106*i,0))
            target = f'{key}-{label}.png'
            sheet.save(folder/target)
            cells.append(f'<td><canvas width="106" height="84" data-sheet="frames/{target}" data-frames="{len(images)}"></canvas></td>')
        contents.append('<tr><th>'+escape(title)+'</th>'+''.join(cells)+'</tr>')
    recordings = {'normal':'기본형 · 스카이 라군','stock':'포스 · 스톡 암',
                  'plasma':'포스 · 플라즈마 암','plasma_hit':'정글 · 플라즈마 적중',
                  'ultimate':'얼티밋 · 파이널 웨폰'}
    links = [f'<a href="live/{key}.webp">{label}</a>' for key,label in recordings.items()
             if (OUT/'live'/(key+'.webp')).is_file()]
    html = """<!doctype html><html lang="ko"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>시부키 버스터 탄환 비교</title><style>body{color:#e7eef7;background:#192838;font:16px/1.6 system-ui,sans-serif;margin:22px auto;padding:0 14px;max-width:940px}h1{font-size:25px}a{color:#bce8ff}button,select{font:inherit}table{width:100%;border-collapse:collapse;text-align:center}td,th{padding:5px;border-bottom:1px solid #496075}canvas{width:212px;max-width:100%;image-rendering:pixelated;background:#2b4055;vertical-align:middle}th{text-align:left}td{color:#b6c7d8}.scroll{overflow-x:auto}</style>
<h1>시부키 버스터 탄환 비교</h1><p>실제 플레이 &nbsp; LINKS</p>
<p>시험 파일에서 꺼낸 총구와 탄환을 발사 방향이 왼쪽인 상태로 표시합니다. 아래 재생은 도트를 살펴보기 위한 속도입니다.</p>
<p><button id="toggle">일시정지</button> <button id="step">다음 프레임</button> <label>배율 <select id="scale"><option>1</option><option selected>2</option><option>3</option></select></label></p>
<div class="scroll"><table><thead><tr><th>동작</th><th>수정 전</th><th>일반 · 포스</th><th>얼티밋</th></tr></thead><tbody>ROWS</tbody></table></div>
<script>let tick=0,playing=true;const el=id=>document.getElementById(id);
const pictures=[...document.querySelectorAll('canvas')].map(canvas=>{let img=new Image();img.onload=draw;img.src=canvas.dataset.sheet;return {canvas,img,n:Number(canvas.dataset.frames)}});function draw(){for(const {canvas,img,n} of pictures){if(!img.complete||!img.naturalWidth)continue;const ctx=canvas.getContext('2d');ctx.clearRect(0,0,106,84);ctx.drawImage(img,(tick%n)*106,0,106,84,0,0,106,84)}}function pause(value){playing=value;el('toggle').textContent=playing?'일시정지':'재생'}el('toggle').onclick=()=>pause(!playing);el('step').onclick=()=>{pause(false);tick++;draw()};el('scale').onchange=()=>pictures.forEach(p=>p.canvas.style.width=106*Number(el('scale').value)+'px');setInterval(()=>{if(playing){tick++;draw()}},150)</script></html>"""
    (OUT/'index.html').write_text(html.replace('LINKS',' · '.join(links)).replace('ROWS',''.join(contents)),encoding='utf-8')


if __name__ == '__main__':
    main()
