"""승인된 전투 그래픽 6개를 Steam 2.1.0으로 묶고 최종 배포 ZIP으로 설치·복원을 검사한다."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from scripts import build_steam_selected_dialogue as recipe
from scripts.seal_steam_zero_title_release import audit, seal
from src.steam_distribution import Package, atomic_write, digest, json_bytes


VERSION = '2.1.0'
PREVIOUS = '2.0.0'
WORK = recipe.ROOT/'work/steam_public_2_1_0'
HANDOFF = recipe.ROOT/'out/github_publish_20261211/steam_v2.1.0'
TRIAL = recipe.ROOT/'work/steam_cast_repaint/shibuki_foxfire/game'
CHECK = recipe.ROOT/'out/steam_cast_repaint/shibuki_foxfire/verification.json'
BASE_ZIP = recipe.ROOT/'out/github_publish_20261201/steam_v2.0.0/ClicheX4_Steam_v2.0.0.zip'
BASE_HASH = '66ff23492720ad1d38a5433f6ace734e0bb2fd8db27fcae04750db5b2a23ea1c'
CHANGES = """- 텐코 시부키의 차지에는 여우불이 모입니다. 기본탄부터 풀차지까지 푸른 불꼬리가 자라고, 스톡 암은 금빛 부적을 연사합니다. 플라즈마탄은 여우 형상으로 날아가 적중 지점에 회전하는 불꽃을 남깁니다. 얼티밋 버스터에는 금빛 탄심이 들어갑니다.
- 하나코 나나는 사랑이를 차지할 때 분홍 하트와 조준선이 나타납니다.
- 유즈하 리코의 레이피어에는 칼끝을 따라가는 민트색 검광이, 아오쿠모 린의 대걸레에는 솔 끝에서 갈라지는 푸른 물결과 물방울이 생깁니다. 두 캐릭터의 기본 공격과 기술 14개 동작에 독립 이펙트를 적용했습니다."""
URL = 'https://github.com/MelissaJSM/ClicheX4'
FILES = tuple('nativeDX10/X4/romPC/'+stem+'.arc' for stem in
              ('pl00','pl00_eng','pl01','pl01_eng','pl02','pl02_eng'))
RELEASE = recipe.DialogueRelease(VERSION, PREVIOUS, WORK/'stage', WORK,
    'd2646be145de3f6b28773f1b1d19e214981be7af2b9feaba658585282b5cca21',
    '273ba75498321ef573e212a35d0f202fc93cc4e980bf5542b5c48986654f1a42',
    '2026-12-11', CHANGES, '', managed_archive_paths=FILES)
ZIP = HANDOFF/(RELEASE.output.name+'.zip')


def require(value, message):
    if not value:
        raise ValueError(message)


def build():
    approved = json.loads(CHECK.read_bytes())['files']
    require(set(approved)==set(FILES),'시험 사본의 여섯 파일 확인 필요')
    rows = [dict(path=p, before_sha256=r['base_sha256'], after_sha256=r['sha256'],
                 staged_path=(TRIAL/p).relative_to(recipe.ROOT).as_posix()) for p,r in approved.items()]
    atomic_write(RELEASE.stage/'stage.json',json_bytes(dict(files=rows)))
    guide = (RELEASE.old/'README_KO.txt').read_text('utf8')
    intro, rest = guide.split('1.0.3에서 달라진 점',1)
    install = rest.split('\n설치와 실행\n',1)[1].replace('기존 공개판 1.0.3 등','기존 공개판 2.0.0 또는 1.0.3 등')
    guide = intro.replace('2.0.0 / 2026-12-01','2.1.0 / 2026-12-11')+'2.0.0에서 달라진 점\n\n'+CHANGES+'\n\n설치와 실행\n'+install

    def verify(before, after, target):
        members = recipe.verify_arc_delta(before,after,target)
        require(set(members)==set(approved[target]['changed_resources']),target)
        return members

    recipe.build(RELEASE,verify_arc=verify,readme_text=guide)
    files, report = audit(RELEASE.output,VERSION,RELEASE.old,WORK)
    rights = guide.split('\n권리 안내\n',1)[1].strip()
    notes = (f'# ClichéX4 Steam {VERSION}\n\n'
             f'**[Windows용 Steam 패치 다운로드]({URL}/releases/download/v{VERSION}/{ZIP.name})**\n\n'
             '## 전투 이펙트\n\n'+CHANGES+'\n\n'
             f'![시부키의 여우불 버스터 탄환과 적중 이펙트]({URL}/raw/refs/tags/v{VERSION}/assets/steam/combat-effects/shibuki-shots.png)\n\n'
             '## 설치와 업데이트\n\n'
             'Windows x64용 Mega Man X Legacy Collection 1의 Steam 빌드 **21253628**을 지원합니다.\n\n'
             '1. 게임을 종료하고 패치 ZIP 전체를 새 폴더에 풉니다.\n'
             '2. 새 폴더의 **ClicheX4.exe → 패치 설치**를 누릅니다. 2.0.0 사용자도 같은 ZIP으로 업데이트합니다. 기존 원본 백업을 보관하세요.\n'
             '3. 플레이할 때마다 같은 실행기의 **모드 실행**을 누릅니다. 원본으로 돌아갈 때는 게임을 종료하고 **원본 복원**을 선택하세요.\n\n'
             '영문판은 시부키·리코, 일본판은 나나·린입니다. 일부 제작 과정에 AI를 사용했습니다.\n\n## 권리 안내\n\n'+rights+'\n')
    seal(files,report,handoff=HANDOFF,package_name=RELEASE.output.name,release_notes=notes,proof=WORK)


def test():
    require(digest(BASE_ZIP.read_bytes())==BASE_HASH,'공개 2.0.0 ZIP 해시 불일치')
    require(digest(ZIP.read_bytes())==json.loads((WORK/'distribution_seal.json').read_bytes())['sha256'],'배포 ZIP 해시 불일치')
    with TemporaryDirectory(dir=WORK,prefix='delivery-') as tmp:
        scratch = Path(tmp)
        for package in (BASE_ZIP, ZIP):
            with ZipFile(package) as bundle:
                require(bundle.testzip() is None, package.name)
                bundle.extractall(scratch)
        old, new = scratch/BASE_ZIP.stem, scratch/ZIP.stem
        pkg = Package(new/'patches.zip')
        expected = {r['target']:digest((TRIAL/r['target']).read_bytes()) for r in pkg.rows}
        fixture = scratch/'게임 사본'
        originals = {r['source']:r['source_sha256'] for r in pkg.rows}
        for name,sha in {**originals,'RXC1.exe':pkg.manifest['exe_sha256']}.items():
            dest = fixture/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(recipe.releases.ORIGINAL/name,dest)
            require(digest(dest.read_bytes())==sha,name)
        protected = {'savedata.dat':b'test save sentinel','config.ini':b'test config sentinel'}
        for name,raw in protected.items():
            (fixture/name).write_bytes(raw)

        def run(folder, action):
            report = scratch/'result.json'
            subprocess.run([str(folder/'ClicheX4.exe'),'--action',action,'--game-dir',str(fixture),
                            '--report',str(report)],check=True,timeout=180)
            value = json.loads(report.read_bytes())
            require(value['ok'],str(value))
            return value['result']

        def state(folder, label):
            data = run(folder,'verify')
            require(data[label]==data['total']==237 and not data['conflicts'],label)
            return {r['target']:r['sha256'] for r in data['files']}

        stock = state(new,'original')
        run(new,'install')
        require(state(new,'installed')==expected,'신규 설치가 시험본과 다름')
        run(new,'restore')
        require(state(new,'original')==stock,'신규 설치 뒤 순정 복원 실패')
        run(old,'install')
        prior = state(old,'installed')
        update = run(new,'install')
        require(state(new,'installed')==expected,'업데이트가 시험본과 다름')
        changed = sorted(p for p in expected if expected[p]!=prior[p])
        require(set(changed)==set(FILES) and update['changed']==6,'업데이트 대상 불일치')
        require(run(new,'install')['changed']==0,'재설치 실패')
        run(new,'restore')
        require(state(new,'original')==stock and run(new,'restore')['changed']==0,'업데이트 후 복원 실패')
        for name,raw in protected.items():
            require((fixture/name).read_bytes()==raw,name)
        for name,sha in originals.items():
            require(digest((fixture/'.clichex4/original'/name).read_bytes())==sha,name)
        require(digest((fixture/'RXC1.exe').read_bytes())==pkg.manifest['exe_sha256'],'실행 파일 변경')
        atomic_write(WORK/'delivery_test.json',json_bytes(dict(release=VERSION,from_release=PREVIOUS,
            identical_to_trial=len(expected),changed=changed,original_backups=len(originals),
            clean_install=True,upgrade=True,repeat_install=True,restore=True,repeat_restore=True,
            original_exe_save_and_config_preserved=True,zip_sha256=digest(ZIP.read_bytes()))))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage',choices=['build','test'])
    {'build':build,'test':test}[parser.parse_args().stage]()
