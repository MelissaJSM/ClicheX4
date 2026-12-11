# 개발과 재현

## 공개 자료의 두 층

`platforms/steam/`에는 Steam 실행기 소스가, `tools/`에는 Steam 소개판을 만드는 도구가 있습니다. `development/`는 실제 제작에 사용한 라이브러리·스크립트·검증·번역과 MIPS/x86 보정의 개발 이력을 보존합니다. 후자는 작업 당시의 상대 경로와 과거 해시를 사용하는 연구 코드도 포함합니다. 폴더 전체의 스크립트를 일괄 실행하지 마세요.

`development/work`는 실행 캐시가 아니라 **선택한 소스 파일만** 보존한 경로입니다. 원본 ARC/EXE, ROM, 모델, 저장 파일, 생성 중간 그림은 없습니다. 원래 개인 절대 경로가 있던 이력 소스는 `<LOCAL_PATH>`로 치환했으며 목록은 `docs/source-inventory.json`에 기록했습니다. 이력 파일의 `work/…` 또는 `out/…` 링크는 그 당시 로컬 입력·검증 결과를 뜻하며 모든 파일이 공개 자료에 포함됐다는 뜻은 아닙니다.

전체 제작 과정을 신규 원본에서 한 명령으로 재실행하는 빌드는 아직 제공하지 않습니다. 일부 생성 원화, 수동 선택 기록, 임시 입력이 공개 묶음 밖에 있기 때문입니다. 현재 패치의 적용·검증은 [Steam 설치 안내](INSTALL_STEAM.md)를 참고하세요.

## Steam 실행기

`platforms/steam`은 Steam 2.1.0 설치기의 소스입니다. [Steam 2.1.0 릴리스](https://github.com/MelissaJSM/ClicheX4/releases/tag/v2.1.0)의 배포 ZIP 안에서 `patches.zip`을 꺼내 이 폴더에 놓습니다. 실행기는 `release_config.py`에 기록된 해시로 이 패치를 확인합니다.

```powershell
cd platforms/steam
python main.py
python -m PyInstaller --noconfirm ClicheX4.spec
```

PyInstaller 빌드 결과의 실행 파일과 `_internal` 폴더 옆에 해당 `patches.zip`을 둡니다. `runtime_specs/`는 빌드 설정에 포함됩니다. 검증 환경은 Python 3.13.14, PyInstaller 6.22.3입니다. 실행기 로직은 Python 표준 라이브러리와 Tkinter를 사용합니다.

## README 소개 이미지

`assets/showcase`에서 대표 이미지와 캐릭터별 HTML을 열어 볼 수 있습니다. 저장소 루트에서 `python -m pip install -r requirements-assets.txt`로 Pillow를 설치하세요. `tools/build_showcase.py`로 소개판 HTML을 만들고, `tools/render_showcase.py --browser`에 설치된 Chrome 또는 Edge 실행 파일 경로를 넘기면 README용 PNG를 출력합니다. 소개판에 배치한 현재 그림은 [Steam 자산](../assets/steam)에 있습니다.

## 코드 위치

- `development/src/steam_*`: MT ARC, TEX/COF/PAT, UI·대화·오디오 및 실행 보정
- `platforms/steam/scripts/steam_*`: 배포 실행기의 엄격한 해시/명령 바이트 검사와 보정

이전 코드는 실제 생성/검증의 이력이지만 그 안의 ‘현재’, ‘완료’, 날짜별 대상은 당시 시점을 가리킵니다. 공개 묶음의 현재 기준은 루트 `release-manifest.json`입니다.
