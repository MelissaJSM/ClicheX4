"""나나 사랑이의 스톡탄·플라즈마탄·적중 전기장을 Steam 시험 사본에 그린다."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from scripts.revoice_steam_attack_pilot import atomic_write
from scripts.stage_steam_cast_representatives import GAME, RELATIVE, ROOT, serialize_pat
from scripts.stage_steam_life_badges import QUAD, decode, location, require, sha, sprite_entries
from scripts.stage_steam_nana_attack_fx_pilot import WORK, actual_colors
from src.steam_arc import SteamArc
from src.steam_ui import pat_frames


NAME = "nana_arm_projectiles"
TRIAL = WORK / "game"
BUILD = WORK / NAME
OUT = ROOT / "out/steam_cast_repaint/attack_fx_pilot" / NAME
STOCK = range(114, 123)
PLASMA = range(15, 19)
FIELD = range(19, 24)
WARM, COOL = 2, 0
FLIPS = (0, 64, 128, 192)


def patch(size, polygons=(), strokes=()):
    im = Image.new("L", size)
    draw = ImageDraw.Draw(im)
    for ink, points in polygons:
        draw.polygon(points, fill=ink)
    for ink, width, points in strokes:
        draw.line(points, fill=ink, width=width)
    return im


def flip(im, bits):
    if bits & 64:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if bits & 128:
        im = im.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return im


def ignition(phase):
    # 탄두가 총구를 벗어나는 앞부분은 고정하고 약실의 섬광만 펼친다.
    heights = (4, 8, 11, 12, 9)
    widths = (3, 5, 6, 7, 6)
    h, w = heights[phase], widths[phase]
    return patch((16, 26), (
        (7, [(1,13),(6,10),(8,13-h),(10,7),(10+w//2,9),(11,12),(15,13),
             (11,15),(12,18),(9,17),(7,13+h),(6,16)]),
        (5, [(2,13),(7,11),(8,15-h),(9,10),(12,10),(10,13),(13,14),
             (9,15),(7,11+h),(7,15)]),
        (2, [(2,13),(7,12),(8,17-h),(9,12),(12,13),(9,14),(7,9+h),(7,14)]),
    ), ((1,1,[(4,13),(9,13)]),))


STOCK_ROUND = patch((24, 13), (
    (8, [(0,6),(6,2),(11,0),(17,1),(22,4),(23,6),(20,9),(14,12),(7,10)]),
    (6, [(1,6),(7,3),(12,1),(16,2),(21,4),(21,7),(14,10),(8,9)]),
    (4, [(2,6),(8,3),(12,2),(17,3),(20,5),(17,7),(10,8),(5,7)]),
    (2, [(2,6),(8,4),(11,3),(15,3),(12,5),(7,6)]),
), ((1,1,[(3,6),(9,4),(12,3)]),(7,2,[(14,10),(17,7),(18,5)]),
    (2,1,[(13,9),(16,6),(17,4)]),(3,1,[(17,9),(20,6)])))
STOCK_TRAIL = patch((16,9), (
    (6,[(0,2),(4,1),(14,0),(10,2),(3,3)]),
    (5,[(0,6),(4,5),(15,7),(8,7),(3,8)]),
), ((2,1,[(0,2),(6,1)]),(3,1,[(1,6),(6,6)])))


def stock(ref):
    if ref < 119:
        phase = ref - 114
        layers = [(ignition(phase), -7, -13, WARM)]
        if phase >= 2:
            w = (7, 11, 17)[phase - 2]
            streak = patch((w,7), ((6,[(0,3),(w-3,0),(w-1,1),(w-2,5),(w-5,6)]),
                                   (3,[(0,3),(w-4,1),(w-1,2),(w-4,4)])),
                           ((1,1,[(1,3),(w-3,2)]),))
            layers.append((streak, -w-2, -3, WARM))
        return layers
    phase = ref - 119
    # 두 개의 절개선과 단단한 탄두는 비행 중 고정한다. 뒤의 두 줄만 잔광으로 흔들린다.
    return [(STOCK_TRAIL, (5,3,1,3)[phase], (-5,-4,-4,-6)[phase], WARM),
            (STOCK_ROUND, -17, -6, WARM)]


PLASMA_CORE = patch((44,25), (
    (14, [(0,12),(6,6),(13,2),(21,0),(29,2),(35,7),(41,10),(43,12),(35,15),
          (28,21),(19,24),(11,21),(5,17)]),
    (9, [(1,12),(7,7),(15,3),(21,2),(29,4),(34,8),(40,11),(41,12),(32,15),
         (26,20),(18,22),(10,19)]),
    (7, [(2,12),(9,7),(17,4),(24,4),(30,7),(31,10),(37,12),(29,15),
         (24,19),(17,20),(10,17)]),
    (6, [(3,12),(10,8),(18,5),(23,6),(29,10),(31,12),(26,15),(23,18),
         (16,18),(9,15)]),
    (5, [(4,12),(11,9),(19,7),(26,10),(28,12),(22,15),(16,16),(11,14)]),
    (1, [(11,12),(17,10),(22,11),(24,12),(18,14),(15,14)]),
), ((5,1,[(1,12),(7,9),(11,8)]),(11,1,[(18,22),(24,20),(28,17)])))
WAKE = patch((23,15), (
    (13,[(0,6),(5,3),(16,1),(11,4),(21,3),(13,7),(5,9)]),
    (8,[(1,7),(6,4),(16,2),(9,5),(17,4),(8,8)]),
    (9,[(2,10),(8,9),(14,11),(22,10),(15,13),(9,13)]),
), ((6,1,[(3,6),(8,4),(12,3)]),(7,1,[(5,10),(9,10),(13,11)])))


def arc_piece(variant):
    # 원주를 직선으로 긋지 않고, 밝은 안쪽 면과 그늘진 바깥 면을 분리한다.
    points = ([(1,15),(2,11),(5,6),(9,3),(15,1)],
              [(0,15),(2,10),(6,6),(8,4),(15,2)])[variant]
    return patch((16,16), (), ((14,4,points),(8,3,points),(6,1,points),
                              (5,1,[points[1],points[2],points[3]])))


ARCS = [arc_piece(i) for i in range(2)]


def rim(rx, ry, phase):
    layers = []
    for corner, bits in enumerate(FLIPS):
        sign_x = 1 if bits & 64 else -1
        sign_y = 1 if bits & 128 else -1
        offset = (0,1,0,-1)[(phase+corner)%4]
        x = rx-16 if sign_x>0 else -rx
        y = ry-16 if sign_y>0 else -ry
        layers.append((flip(ARCS[(phase+corner)%2], bits), x, y+offset, COOL))
    return layers


def plasma(ref):
    phase = ref-15
    return ([(WAKE, (12,15,14,12)[phase], (-7,-8,-6,-5)[phase], COOL)]
            + rim((23,24,23,22)[phase], (21,22,23,22)[phase], phase)
            + [(PLASMA_CORE, -28, -12, COOL)])


BRANCHES = [
    patch((16,16), (), ((12,3,pts),(7,2,pts),(5,1,pts),
                         (8,1,[(8,9),(9,5),(11,3)])))
    for pts in ([(1,0),(4,6),(9,6),(7,10),(14,15)],
                [(0,1),(5,4),(5,8),(10,7),(14,15)])]
NODE = patch((13,13), (
    (13,[(0,6),(4,4),(6,0),(8,4),(12,6),(8,8),(6,12),(4,8)]),
    (6,[(1,6),(5,5),(6,1),(7,5),(11,6),(7,7),(6,11),(5,7)]),
    (5,[(3,6),(6,3),(9,6),(6,9)]),
), ((1,1,[(5,6),(7,6)]),))


def field(ref):
    phase = ref-19
    layers = rim((18,20,22,21,19)[phase], (19,21,22,20,18)[phase], phase)
    for corner, bits in enumerate(FLIPS):
        x = -2 if bits & 64 else -14
        y = -2 if bits & 128 else -14
        layers.append((flip(BRANCHES[(phase+corner//2)%2], bits), x, y, COOL))
    layers.append((NODE, -6, -6, COOL))
    return layers


def tiles(layers):
    for art, x, y, row in layers:
        for dy in range(0,art.height,16):
            for dx in range(0,art.width,16):
                cell = art.crop((dx,dy,dx+16,dy+16))
                if cell.getbbox():
                    yield cell, x+dx, y+dy, row


def read_tile(tex, tile):
    return b"".join(tex[location(tile,0,y):location(tile,0,y)+16] for y in range(16))


def raster(layers):
    pixels = {}
    for art,x,y,row in layers:
        for (i,value) in enumerate(art.tobytes()):
            if value:
                pixels[(x+i%art.width,y+i//art.width)] = row*16+value
    return pixels


def drawings(stem):
    frames = {(12,ref): plasma(ref) for ref in PLASMA}
    frames.update({(12,ref): field(ref) for ref in FIELD})
    if stem=="pl00":
        frames.update({(1,ref): stock(ref) for ref in STOCK})
    return frames


def build(raw, stem, *, stamps=None, empty_fill=(0,)):
    source = SteamArc(raw)
    tex, pat = sprite_entries(source,stem)
    banks = pat_frames(pat.payload)
    require(serialize_pat(banks)==pat.payload,"원본 PAT 무변경 왕복 실패")
    if stamps is None:
        stamps = drawings(stem)
    users = Counter()
    targets = set()
    for b, bank in enumerate(banks):
        for f, frame in enumerate(bank):
            ids = [(flag&3)*256+n for flag,n,_,_ in QUAD.iter_unpack(frame)]
            if (b,f) in stamps:
                targets.update(ids)
            else:
                users.update(ids)
    data = [read_tile(tex.payload,n) for n in range(1024)]
    # 원래 이 그림들만 참조했던 자리와 아무도 참조하지 않는 빈 칸만 덮어쓴다.
    empty_tiles = {bytes([ink]) * 256 for ink in empty_fill}
    safe = [n for n in range(len(data)) if n not in users and (n in targets or data[n] in empty_tiles)]
    slots = iter(safe)
    existing = {}
    for n, cell in enumerate(data):
        if n not in safe:
            existing.setdefault(cell,n)
    result = bytearray(tex.payload)
    written = set()

    def encode(cell, row, x, y):
        variants = [(flip(cell,bits).tobytes(),bits) for bits in FLIPS]
        for raw_cell,bits in variants:
            if raw_cell in existing:
                n = existing[raw_cell]
                break
        else:
            raw_cell,bits = min(variants)
            n = next(slots,None)
            require(n is not None, f"{stem} 그림용 독립 타일 부족 ({len(safe)})")
            for line in range(16):
                at = location(n,0,line)
                result[at:at+16]=raw_cell[line*16:line*16+16]
            existing[raw_cell]=n
            written.add(n)
        return QUAD.pack(bits|row<<2|n//256,n%256,x,y)

    blank = Image.new("L",(16,16))
    for (bank,ref), layers in stamps.items():
        old = banks[bank][ref]
        cells = [encode(c,row,x,y) for c,x,y,row in tiles(layers)]
        capacity = len(old)//4
        require(len(cells)<=capacity, f"{stem}/{bank}/{ref} 조각 {len(cells)} > {capacity}")
        banks[bank][ref] = b"".join(cells+[encode(blank,0,0,0)]*(capacity-len(cells)))
    rebuilt = source.rebuild({tex.key:bytes(result),pat.key:serialize_pat(banks)})
    arc = SteamArc(rebuilt)
    arc.validate_stream_order()
    ntx,npat = sprite_entries(arc,stem)
    after = pat_frames(npat.payload)
    before = pat_frames(pat.payload)
    for b,bank in enumerate(before):
        for f,record in enumerate(bank):
            if (b,f) in stamps:
                require(decode(ntx.payload,after[b][f])==raster(stamps[b,f]),f"그림 왕복 실패 {stem}/{b}/{f}")
            else:
                require(after[b][f]==record,"다른 자세표 변경")
    require(len(ntx.payload)==len(tex.payload) and len(npat.payload)==len(pat.payload),"엔트리 길이 변경")
    require(not any(users[n] for n in written),"다른 자세 타일 공유")
    changed={a.key for a,b in zip(source.entries,arc.entries,strict=True) if a.payload!=b.payload}
    require(changed=={tex.key,pat.key},"허용되지 않은 ARC 변경")
    return rebuilt,dict(before=sha(raw),after=sha(rebuilt),changed_frames=len(stamps),
                        tiles_written=len(written),safe_slots=len(safe),other_records_identical=True)


def plane(archive, stem, bank, ref):
    tex,pat = sprite_entries(archive,stem)
    colors = actual_colors()
    image = Image.new("RGBA",(96,64))
    for (x,y),value in decode(tex.payload,pat_frames(pat.payload)[bank][ref]).items():
        image.putpixel((48+x,32+y),colors[value])
    return image


def review(path, tracks):
    arc = SteamArc(path.read_bytes())
    rows = [("스톡샷","stock", [114,116,118,119,121]),
            ("플라즈마샷","plasma", [15,16,17,18]),
            ("적중 후 방전","plasma_field", [19,20,21,22,23])]
    images = {n:{r:plane(arc,"pl00",tracks[n]["pat_bank"],r)
                 for r in {s["ref"] for s in tracks[n]["steps"]}} for _,n,_ in rows}
    fonts = Path(os.environ["WINDIR"])/"Fonts"
    title=ImageFont.truetype(str(fonts/"malgunbd.ttf"),21)
    label=ImageFont.truetype(str(fonts/"malgun.ttf"),17)
    def base(size):
        return Image.new("RGB",size,(19,33,52))
    def paste(img,shot,xy,scale):
        big=shot.resize((shot.width*scale,shot.height*scale),Image.Resampling.NEAREST)
        img.paste(big,xy,big)
    sheet=base((960,390))
    draw=ImageDraw.Draw(sheet)
    for i,(caption,n,refs) in enumerate(rows):
        y=i*130
        draw.text((14,y+6),caption,font=title,fill="white")
        for j,ref in enumerate(refs):
            paste(sheet,images[n][ref],(j*190,y+12),2)
    sheet.save(OUT/"frames.png")
    seq={k:[s["ref"] for s in track["steps"] for _ in range(s["ticks"])] for k,track in tracks.items()}
    frames=[]
    for tick in range(120):
        img=base((690,178))
        d=ImageDraw.Draw(img)
        for j,(caption,k,_) in enumerate(rows):
            d.text((j*230+15,8),caption,font=label,fill="white")
            start=sum(s["ticks"] for s in tracks[k]["steps"][:tracks[k]["loop_to"]])
            t=(tick%30 if k=="stock" else tick)
            index=t if t<len(seq[k]) else start+(t-start)%(len(seq[k])-start)
            paste(img,images[k][seq[k][index]],(j*230+19,40),2)
        frames.append(img)
    frames[0].save(OUT/"motion.webp",save_all=True,append_images=frames[1:],
                   duration=[17,16,17]*40,loop=0,lossless=True,method=6)


def stage(apply):
    from scripts.check_steam_force_arm_shots import timeline
    from scripts.install_steam_aiming_laser_playtest import game_closed
    if apply:
        game_closed()
    tracks=timeline()["projectile_tracks"]
    basis=json.loads((WORK/"riko_blade_point/stage.json").read_bytes())
    expected=dict(basis["unchanged_archives"])
    expected["pl01_eng.arc"]=basis["archives"]["pl01_eng.arc"]["after"]
    BUILD.mkdir(parents=True,exist_ok=True)
    OUT.mkdir(parents=True,exist_ok=True)
    names=("pl00.arc","pl02.arc")
    reports={}
    live={n:sha((GAME/RELATIVE/n).read_bytes()) for n in expected}
    staged={}
    for name in names:
        src=TRIAL/RELATIVE/name
        original=BUILD/"input"/name
        require(src.resolve().parent!=(GAME/RELATIVE).resolve(),"실제 설치 경로")
        if not original.exists():
            data=src.read_bytes()
            require(sha(data)==expected[name],f"{name} 시험 입력 해시 불일치")
            atomic_write(original,data)
        data=original.read_bytes()
        require(sha(data)==expected[name],f"{name} 보존 입력 해시 불일치")
        staged[name],reports[name]=build(data,Path(name).stem)
        require(sha(src.read_bytes()) in (expected[name],reports[name]["after"]),f"{name} 시험본 변경 충돌")
        atomic_write(BUILD/"stage"/name,staged[name])
    for name in set(expected)-set(names):
        require(sha((TRIAL/RELATIVE/name).read_bytes())==expected[name],f"{name} 기존 시험본 변경")
    review(BUILD/"stage"/names[0],tracks)
    if apply:
        # 각 기록 파일의 원본 사본을 보유한 채 두 시험 파일을 한 묶음으로 교체한다.
        previous={n:(TRIAL/RELATIVE/n).read_bytes() for n in names}
        try:
            for n in names:
                atomic_write(TRIAL/RELATIVE/n,staged[n])
                require(sha((TRIAL/RELATIVE/n).read_bytes())==reports[n]["after"],"시험 사본 재검증 실패")
        except BaseException:
            for n in names:
                if (TRIAL/RELATIVE/n).read_bytes()!=previous[n]:
                    atomic_write(TRIAL/RELATIVE/n,previous[n])
            raise
    require(all(sha((GAME/RELATIVE/n).read_bytes())==h for n,h in live.items()),"Steam 설치본 해시 변경")
    report=dict(trial_installed=apply,archives=reports,timelines=tracks,
                unmodified_trial_archives={n:v for n,v in expected.items() if n not in names},
                live_archive_hashes=live)
    atomic_write(BUILD/"stage.json",json.dumps(report,ensure_ascii=False,indent=2).encode())
    print(json.dumps(reports,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--apply",action="store_true")
    stage(parser.parse_args().apply)
