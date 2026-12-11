"""전용 효과 ARC를 인식하는 로컬 시험 실행기를 공개판의 동일한 빌드 경로로 만든다."""
from dataclasses import dataclass
import subprocess

from scripts import build_steam_selected_dialogue as release
from scripts import stage_steam_signature_effects as fx
from src.steam_distribution import Package, digest


@dataclass(frozen=True)
class Trial(release.DialogueRelease):
    @property
    def output(self):
        return self.build_dir.parent/'launcher'


def build(game, output, version):
    trial=Trial(version,'2.0.0',game,game.parent/'launcher_build',
                'd2646be145de3f6b28773f1b1d19e214981be7af2b9feaba658585282b5cca21',
                '273ba75498321ef573e212a35d0f202fc93cc4e980bf5542b5c48986654f1a42',
                '', '', '')
    trial.output.mkdir(parents=True,exist_ok=True)
    trial.build_dir.mkdir(parents=True,exist_ok=True)
    proof=fx.read(output/'verification.json')['files']
    rows={p:dict(staged_path=(game/p).relative_to(fx.ROOT).as_posix(),after_sha256=v['sha256'])
          for p,v in proof.items()}
    def inspect(before,after,path):
        info=proof[path]
        if digest(before)!=info['base_sha256'] or digest(after)!=info['sha256']:
            raise ValueError('Trial archive differs from checked artwork')
        return info['changed_resources']
    package=Package(trial.old/'patches.zip',trial.patch_hash)
    patch,evidence=release.build_delta(package,rows,trial,verify_arc=inspect)
    release.build_launcher(patch,evidence,trial)
    report=output/'launcher-verification.json'
    subprocess.run([str(trial.output/'ClicheX4.exe'),'--action','verify','--game-dir',str(game),
                    '--report',str(report)],check=True)
    result=fx.read(report)['result']
    if result['total']!=237 or result['installed']!=result['total']:
        raise ValueError('Trial launcher rejected one or more game files')


if __name__=='__main__':
    build(fx.TRIAL, fx.OUT, '2.0.0-fx-trial')
