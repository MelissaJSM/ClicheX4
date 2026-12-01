"""Render editable Steam showcase HTML and the existing PS1 asset index."""
from html import escape
import json
from pathlib import Path

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets/showcase"
RIGHTS = "스텔라이브 관련 콘텐츠의 권리는 스텔라이브 및 각 권리자에게 있으며 요청 시 삭제될 수 있습니다. 원작 게임의 저작권·소유권은 CAPCOM에 있습니다."
CHARS = [
    ("shibuki", "텐코 시부키", "TENKO SHIBUKI", "엑스", "English (US) edition", "#d7b5fe", "#483953",
     "시부키 버스터", "사격할 때 버스터를 펼칩니다. 포스아머 파츠는 한복으로, 얼티밋아머는 수영복으로 표현했습니다."),
    ("riko", "유즈하 리코", "YUZUHA RIKO", "제로", "English (US) edition", "#9de5cb", "#25423f",
     "레이피어", "가느다란 칼날로 찌르고, 낙봉파를 쓰면 민트색 검광 아홉 갈래가 퍼집니다."),
    ("nana", "하나코 나나", "HANAKO NANA", "엑스", "Japanese edition", "#ffadcc", "#542d49",
     "사랑이", "전용 권총으로 사격합니다. 일반형과 얼티밋아머는 탄환과 차지 단계별 발사음이 다릅니다."),
    ("rin", "아오쿠모 린", "AOKUMO RIN", "제로", "Japanese edition", "#9fbfff", "#293f62",
     "대걸레", "대걸레를 휘두르면 푸른 잔상이 남습니다. 강화형 아카쿠모 린은 붉은 의상을 입습니다."),
]


def document(title, layout, content, color_style=""):
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <title>{escape(title)}</title>
  <link rel="stylesheet" href="showcase.css">
</head>
<body class="{layout}" style="{color_style}">
{content}
</body>
</html>
"""


def write_boards():
    OUT.mkdir(exist_ok=True)
    hero = """
<header><span class="english">Mega Man X Legacy Collection</span><strong class="english">Steam 2.0.0</strong></header>
<img class="brand" src="../steam/logo.png" alt="ClichéX4">
<section class="intro"><h1>스텔라이브 팬 모드</h1><p>록맨 X4 · 메가맨 X4</p></section>
<img class="cast" src="../steam/collection.png" alt="나나, 린, 시부키, 리코의 컬렉션 선택 배너">
<div class="editions">
  <section class="edition" style="--tone:#f2b3d5"><span class="english">Japanese edition</span><b>하나코 나나 · 아오쿠모 린</b></section>
  <section class="edition" style="--tone:#b1dbf4"><span class="english">English (US) edition</span><b>텐코 시부키 · 유즈하 리코</b></section>
</div>"""
    (OUT / "hero.html").write_text(document("ClichéX4 · Steam 2.0.0", "hero", hero + f'<small class="rights">{RIGHTS}</small>'), "utf8")

    for key, name, roman, role, edition, accent, halo, weapon, description in CHARS:
        folder = ROOT / "assets/steam" / key

        def specimen(filename, caption, css_class, zoom=None):
            style = ""
            if zoom:
                with Image.open(folder / f"{filename}.png") as im:
                    style = f' style="width:{im.width * zoom}px"'
            return (f'<figure><div class="stage"><img class="{css_class}" src="../steam/{key}/{filename}.png"'
                    f'{style} alt=""></div><figcaption>{caption}</figcaption></figure>')

        portraits = specimen("selection", "캐릭터 선택", "selection") + specimen("dialogue", "대화 초상", "dialogue")
        field = (specimen("idle", "필드 대기", "pose", 3) + specimen("attack", "기본 공격", "pose", 3)
                 + specimen("hunter-base", "헌터베이스", "hq"))
        content = f"""
<header><span class="english">ClichéX4 · Steam 2.0.0</span><strong>{edition} · {role}</strong></header>
<div class="name"><h1>{name}</h1><p class="roman english">{roman}</p></div>
<div class="entry"><h2>{weapon}</h2><p>{description}</p></div>
<img class="main-art" src="../steam/{key}/portrait.png" alt="{name} 캐릭터 선택 원화">
<p class="art-caption">캐릭터 선택 원화</p>
<div class="specimens">
  <div class="group portraits">{portraits}</div>
  <div class="group field">{field}</div>
</div>
<footer>Steam판 기본형 · 인게임 도트 확대<small>{RIGHTS}</small></footer>"""
        (OUT / f"{key}.html").write_text(document(name, "profile", content, f"--accent:{accent}; --halo:{halo}"), "utf8")


write_boards()

# Asset gallery uses relative files and renders frame origins consistently.
cards=[]
for key,ko,*_ in CHARS:
    m=json.loads((ROOT/'assets/characters'/key/'sprites/manifest.json').read_text('utf8'))
    groups={}
    for row in m['frames']:groups.setdefault(row['form'],[]).append(row)
    sections=[]
    for form,rows in groups.items():
        bounds=[Image.open(ROOT/'assets/characters'/key/'sprites'/r['file']).getbbox()for r in rows];bounds=[b for b in bounds if b]
        x=min(b[0]for b in bounds)-5;y=min(b[1]for b in bounds)-5;w=max(b[2]for b in bounds)-x+5;h=max(b[3]for b in bounds)-y+5
        ims=''.join(f'<figure><a href="characters/{key}/sprites/{r["file"]}"><svg width="260" height="240" viewBox="{x} {y} {w} {h}" style="image-rendering:pixelated"><image href="characters/{key}/sprites/{r["file"]}" width="384" height="384"/></svg></a><figcaption>{escape(r["file"])} · {escape(r["group"])}</figcaption></figure>'for r in rows)
        sections.append(f'<details><summary>{form} · {len(rows)}장</summary><div class="grid">{ims}</div></details>')
    art=[]
    for p in sorted((ROOT/'assets/characters'/key/'illustrations').rglob('*.png')):
        rel=p.relative_to(ROOT/'assets').as_posix();art.append(f'<figure><img class="art" loading="lazy" src="{rel}"><figcaption>{escape(p.relative_to(ROOT/"assets/characters"/key/"illustrations").as_posix())}</figcaption></figure>')
    sections.append('<details><summary>일러스트</summary><div class="grid">'+''.join(art)+'</div></details>')
    ui=[]
    for p in sorted((ROOT/'assets/characters'/key/'ui').rglob('*.png')):
        rel=p.relative_to(ROOT/'assets').as_posix();ui.append(f'<figure><img class="art" loading="lazy" src="{rel}"><figcaption>{escape(p.relative_to(ROOT/"assets/characters"/key/"ui").as_posix())}</figcaption></figure>')
    sections.append('<details><summary>HUD · 선택/저장 스프라이트</summary><div class="grid">'+''.join(ui)+'</div></details>')
    cards.append(f'<section id="{key}"><h2>{ko}</h2>'+''.join(sections)+'</section>')
(ROOT/'assets/index.html').write_text('<!doctype html><html lang="ko"><meta charset="utf-8"><title>ClichéX4 PS1 자산</title><style>body{background:#101b2a;color:#e9f1ff;font:16px "Malgun Gothic",sans-serif;margin:40px}a{color:#a9d1ff}summary{padding:20px;cursor:pointer;background:#1e2e46;margin:8px 0}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:10px}figure{margin:0;background:#23364d;padding:10px}img{display:block;width:260px;height:240px;object-fit:cover;object-position:41% 41%;image-rendering:pixelated}.art{object-fit:contain;object-position:center}figcaption{font-size:12px;overflow-wrap:anywhere}</style><h1>ClichéX4 · PS1 적용 자산 모음</h1><p>2026년 11월 10일 배포한 PS1 패치의 BIN에서 복원한 정적 자료입니다. 실제 플레이 캡처가 아닙니다. PNG의 원점은 고정되어 있습니다.</p><nav>'+ ' · '.join(f'<a href="#{key}">{ko}</a>'for key,ko,*_ in CHARS)+'</nav>'+''.join(cards)+'<p>'+RIGHTS+'</p></html>','utf8')
print('Prepared five HTML boards and asset gallery')
