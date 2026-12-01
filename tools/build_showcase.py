"""Render the Steam cover and the four editable character cards."""
from html import escape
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


if __name__ == "__main__":
    write_boards()
