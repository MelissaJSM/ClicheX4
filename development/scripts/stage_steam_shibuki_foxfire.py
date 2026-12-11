"""이전 전용 차지 시험 사본 위에 영문 시부키의 두 버스터 ARC만 교체한다."""
import json
import shutil
from zipfile import ZipFile

from PIL import Image

from scripts import stage_steam_signature_effects as previous
from scripts.steam_shibuki_foxfire import GROUPS, draw
from scripts.stage_steam_sarang_arm_projectiles import build, tiles
from scripts.stage_steam_life_badges import QUAD, decode, sprite_entries
from src.steam_arc import SteamArc
from src.steam_distribution import atomic_write, digest, json_bytes
from src.steam_ui import pat_frames


AREA = previous.BASE/'shibuki_foxfire'
TRIAL = AREA/'game'
OUT = previous.OUT.parent/'shibuki_foxfire'


def tile_bands(layer, capacity):
    image, x, y, row = layer
    if len(list(tiles([layer]))) <= capacity:
        return [layer]
    # 빈 가장자리는 각 16px 띠마다 다르다. 도트나 원점을 움직이지 않고 띠만 정렬한다.
    for offset in range(16):
        strips = []
        for top in range(-offset, image.height, 16):
            band = image.crop((0, top, image.width, top+16))
            box = band.getbbox()
            if box:
                strips.append((band.crop(box), x+box[0], y+top+box[1], row))
        if len(list(tiles(strips))) <= capacity:
            return strips
    raise ValueError(f'Artwork exceeds native {capacity}-tile budget')


def stamps(raw, stem):
    source = SteamArc(raw)
    tex, pat = sprite_entries(source, stem)
    banks = pat_frames(pat.payload)
    drawings = {}
    for name, (bank, refs) in GROUPS.items():
        for phase, ref in enumerate(refs):
            points = decode(tex.payload, banks[bank][ref])
            xs, ys = zip(*points)
            bounds = min(xs), min(ys), max(xs), max(ys)
            layer, = draw(name, phase, bounds, stem == 'pl02_eng')
            capacity = len(banks[bank][ref])//4
            if name == 'full_flash':
                # 위아래에서 동시에 펴지는 섬광을 동일한 셀의 반전으로 표시한다.
                im, x, y, row = layer
                assert im.height % 2 == 0
                upper = im.crop((0, 0, im.width, im.height//2))
                pieces = list(tiles(tile_bands((upper,x,y,row), capacity//2)))
                lower = [(cell.transpose(Image.Transpose.FLIP_TOP_BOTTOM), dx,
                          2*y+im.height-dy-16, row) for cell,dx,dy,row in pieces]
                drawings[bank, ref] = pieces + lower
            else:
                drawings[bank, ref] = tile_bands(layer, capacity)
    return drawings


def verify(raw, modified, stem, targets):
    before, after = SteamArc(raw), SteamArc(modified)
    tex, pat = sprite_entries(before, stem)
    new_tex, new_pat = sprite_entries(after, stem)
    old_banks, new_banks = pat_frames(pat.payload), pat_frames(new_pat.payload)
    for b, r in targets:
        record = new_banks[b][r]
        pixels = decode(new_tex.payload, record)
        if decode(tex.payload, old_banks[b][r]) == pixels:
            raise ValueError(f'Unchanged shot {stem}/{b}/{r}')
        mirrored = b''.join(QUAD.pack(flags^64, tile, -x-16, y)
                            for flags,tile,x,y in QUAD.iter_unpack(record))
        if decode(new_tex.payload, mirrored) != {(-x-1,y):ink for (x,y),ink in pixels.items()}:
            raise ValueError(f'Facing-right shot mismatch {stem}/{b}/{r}')
    for ref in range(90, 104):
        if decode(tex.payload, old_banks[1][ref]) != decode(new_tex.payload, new_banks[1][ref]):
            raise ValueError('Held charge changed')
    if after.rebuild({tex.key:tex.payload, pat.key:pat.payload}) != raw:
        raise ValueError('Cannot restore the previous trial byte for byte')
    return [tex.name, pat.name]


def main():
    prior = previous.read(previous.OUT/'verification.json')['files']
    with ZipFile(previous.PACKAGE) as bundle:
        release = json.loads(bundle.read('manifest.json'))['files']
    expected = {r['target']:r['sha256'] for r in release}
    expected.update({p:r['sha256'] for p,r in prior.items()})
    for path, sha in expected.items():
        if digest((previous.TRIAL/path).read_bytes()) != sha:
            raise ValueError('Previous trial identity mismatch: '+path)
    built, reports = {}, {}
    cumulative = {p:dict(r) for p,r in prior.items()}
    for stem in ('pl00_eng','pl02_eng'):
        path = (previous.RELATIVE/(stem+'.arc')).as_posix()
        raw = (previous.TRIAL/path).read_bytes()
        targets = stamps(raw, stem)
        modified, report = build(raw, stem, stamps=targets, empty_fill=(0, 0xcd))
        resources = verify(raw, modified, stem, targets)
        reports[stem] = dict(report, changed_resources=resources, previous_charge_preserved=True,
                             both_facings_verified=True)
        cumulative[path].update(sha256=digest(modified), changed_resources=resources)
        built[path] = modified
    # 파일 사본을 사용해 실제 설치본과 이전 시험 사본 모두 독립적으로 보존한다.
    if not (TRIAL/'RXC1.exe').is_file():
        shutil.copytree(previous.TRIAL, TRIAL, dirs_exist_ok=True)
    for path, sha in expected.items():
        allowed = {sha, digest(built[path])} if path in built else {sha}
        if digest((TRIAL/path).read_bytes()) not in allowed:
            raise ValueError('Trial contains other changes: '+path)
    for path, data in built.items():
        atomic_write(TRIAL/path, data)
    for path, sha in expected.items():
        if digest((TRIAL/path).read_bytes()) != (digest(built[path]) if path in built else sha):
            raise ValueError('Final installed trial checksum: '+path)
    OUT.mkdir(parents=True, exist_ok=True)
    atomic_write(OUT/'verification.json', json_bytes(dict(base='2.0.0',verified_files=len(expected),
                 groups={k:list(refs) for k,(_,refs) in GROUPS.items()},shots=reports,files=cumulative)))
    print(json.dumps(reports, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
