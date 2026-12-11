"""시부키 버스터의 왼쪽 진행 원배율 도트. 같은 좌표를 뒤집는 처리는 게임이 담당한다."""
from math import cos, radians, sin

from PIL import Image, ImageDraw


GROUPS = {
    'basic_flash': (1, range(5)), 'basic': (1, range(5, 10)),
    'first_flash': (3, range(119, 123)), 'first': (3, range(123, 127)),
    'full_flash': (2, (33, 34, 35, 36, 37, 39)), 'full': (2, (38, 40, 41)),
    'stock_flash': (1, range(114, 119)), 'stock': (1, range(119, 123)),
    'plasma': (12, range(15, 19)), 'field': (12, range(19, 24)), 'fade': (12, range(24, 27)),
}

# Common projectile row 0: indigo edge, cobalt, light blue, white, gold.
EDGE, BLUE, ICE, WHITE, GOLD, AMBER = 14, 12, 6, 5, 1, 3


class Cel:
    def __init__(self, bounds):
        self.left, self.top, right, bottom = bounds
        self.image = Image.new('L', (right - self.left + 1, bottom - self.top + 1))
        self.draw = ImageDraw.Draw(self.image)

    def points(self, coords):
        w, h = self.image.size
        return [(round((w - 1) * x / 100), round((h - 1) * y / 100)) for x, y in coords]

    def fill(self, ink, coords):
        self.draw.polygon(self.points(coords), fill=ink)

    def line(self, ink, coords, width=1):
        self.draw.line(self.points(coords), fill=ink, width=width)


def muzzle(c, phase, large, ultimate):
    # 발사점 주변에 위아래로 벌어지는 갈고리. 큰 방출광은 탄두 뒤에 따로 생성된다.
    lift = (0, 5, 9, 6, 3, 0)[phase]
    for sign in (-1, 1):
        def side(points):
            return [(x, 50 + sign*y) for x, y in points]
        c.fill(EDGE, side([(7,0),(24,12),(41,23),(76,48),(96,49),(74,34),(66,21),
                           (92,28),(79,13),(45,5),(26,1)]))
        c.fill(BLUE, side([(11,1),(40,17),(75,43),(88,45),(67,29),(56,17),
                           (76,22),(58,11),(31,4)]))
        c.line(GOLD if ultimate else ICE, side([(21,4),(43,14),(60,25+lift),(79,39+lift)]),
               2 if large else 1)
        if large:
            c.line(ICE,side([(58,10),(78,15+lift),(94,23+lift)]))
    c.fill(WHITE, [(1,50),(23,43),(45,50),(22,55)])


def fox_bolt(c, phase, kind, ultimate):
    # 탄두는 제자리에서 전진 방향을 가리키고 꼬리 끝만 순차적으로 물결친다.
    wind = (0, 5, 8, 3, -3)[phase]
    crown = 7 if kind == 'basic' else 0
    points = [(0,53),(9,35),(22,24),(32,25),(43,31),(55,29),(71,14+crown+wind),
              (93,5+crown+wind),(80,24+wind),(71,38),(83,38),(100,31-wind),
              (91,48),(78,59),(62,63),(73,71),(90,76-wind),(76,86),(57,84),
              (48,78),(38,86),(24,89),(12,80),(5,66)]
    c.fill(EDGE, points)
    c.fill(BLUE, [(3,52),(15,35),(28,29),(44,39),(59,36),(82,17+wind),
                  (64,43),(66,49),(91,40-wind),(78,54),(55,59),(52,67),
                  (69,77),(57,76),(42,67),(31,79),(19,78),(9,66)])
    c.fill(ICE, [(6,54),(17,39),(28,37),(41,45),(58,43),(70,34+wind),
                 (57,53),(45,57),(40,64),(30,72),(17,70)])
    c.fill(GOLD if ultimate else WHITE, [(9,55),(21,45),(31,46),(44,51),
                                         (31,57),(26,65),(17,63)])
    if kind != 'basic':
        c.line(WHITE, [(13,56),(21,50),(29,50)])
        c.line(GOLD if ultimate else ICE, [(57,66),(70,72),(83,75-wind)])
    if kind == 'full' or (ultimate and kind == 'first'):
        c.line(GOLD, [(17,30),(28,21),(43,22),(58,28),(67,23-wind)])
        c.line(ICE, [(40,83),(51,89),(64,93),(79,87-wind)])


def stock(c, phase):
    # 접힌 부적 한 장과 두 리본. 저장된 탄을 연속 발사해도 탄심을 읽을 수 있다.
    wave = (0, 9, 5, -4)[phase]
    c.line(BLUE, [(44,38),(62,19+wave),(75,21+wave),(93,4)], 2)
    c.line(ICE, [(47,36),(64,17+wave),(75,19+wave),(91,5)])
    c.line(BLUE, [(45,60),(58,78-wave),(72,88-wave),(91,73),(98,75)], 2)
    c.line(ICE, [(48,60),(61,77-wave),(72,84-wave),(89,72)])
    c.fill(EDGE, [(0,55),(18,24),(51,16),(62,29),(50,62),(26,87),(9,81)])
    c.fill(GOLD, [(4,55),(20,29),(49,22),(55,29),(45,59),(24,80),(12,76)])
    c.fill(WHITE, [(5,55),(20,30),(43,25),(33,38),(17,60),(12,72)])
    c.line(AMBER, [(21,57),(31,39),(40,41),(34,55),(24,62)], 2)
    c.line(EDGE, [(31,67),(41,54)])


def great_fox(c, phase, ultimate):
    drift = (0, 5, 1, -4)[phase]
    # 세 갈래 후류 사이로 배경이 보인다. 주둥이, 이마, 귀 실루엣은 고정한다.
    for side in (-1, 1):
        def side_points(points):
            return [(x, 52 + side*y) for x, y in points]
        tail = [(31,5),(43,16),(52,20),(65,18+drift),(77,28+drift),
                (88,44),(97,48),(92,32),(79,17+drift),(65,9+drift),(50,11),(40,3)]
        c.fill(EDGE, side_points(tail))
        c.line(GOLD if ultimate else ICE, side_points([(43,12),(54,16),(66,13+drift),
                                                       (79,22+drift),(91,40)]),2)
    c.fill(BLUE,[(37,48),(54,38),(66,41),(78,52-drift),(99,48),(89,57),(75,61),
                 (60,51),(52,49),(38,58)])
    c.line(ICE,[(46,46),(57,43),(67,46),(79,54-drift),(94,51)])
    c.fill(EDGE,[(0,58),(9,51),(17,36),(21,31),(23,5),(35,22),(42,15),(41,37),
                 (50,48),(56,50),(50,58),(55,64),(43,65),(33,78),(22,79),(13,70),(7,69)])
    c.fill(BLUE,[(3,58),(12,52),(20,36),(25,32),(25,13),(35,30),(40,22),(37,39),
                 (47,49),(42,52),(50,60),(40,59),(31,71),(21,74),(14,65),(8,65)])
    c.fill(ICE,[(5,59),(16,51),(22,37),(28,35),(27,23),(33,35),(32,43),(42,48),
                (34,52),(41,56),(29,60),(24,69),(16,63)])
    c.fill(GOLD if ultimate else WHITE,[(5,59),(17,53),(24,48),(34,47),(30,53),
                                        (22,56),(18,61),(11,62)])
    c.line(EDGE,[(17,52),(22,49),(26,48)],2)
    c.line(GOLD,[(19,51),(23,49)])
    if ultimate:
        c.line(WHITE,[(7,59),(13,56)])
        c.line(GOLD,[(27,31),(27,20),(31,30)])


def fire_wheel(c, phase, ultimate, decay):
    # 세 개의 굽은 불꽃이 적중 지점을 돌고, 마지막 세 장에서 중심부터 꺼진다.
    cx = (c.image.width-1)/2
    cy = (c.image.height-1)/2
    for petal in range(3):
        base = -90 + 120*petal + 15*phase
        def orbit(deg, radius):
            angle = radians(base+deg)
            return (round(cx+radius*cx*cos(angle)),round(cy+radius*cy*sin(angle)))
        sweep = 12*phase if decay else 0
        c.draw.polygon([orbit(a,r) for a,r in [(0,.53),(12,.82),(32,.99),(58,.94),
                       (88-sweep,.72),(65-sweep,.73),(48,.72),(65,.50),(39,.62),
                       (21,.62),(6,.41)]], fill=EDGE)
        c.draw.line([orbit(a,r) for a,r in [(5,.56),(18,.76),(34,.87),(51,.85),(69-sweep,.78)]],
                    fill=GOLD if ultimate else ICE,width=2)
        c.draw.line([orbit(8,.58),orbit(19,.74),orbit(33,.84)],fill=WHITE)
    if not decay:
        c.fill(BLUE,[(36,54),(46,43),(50,30),(53,43),(61,39),(60,52),(52,64),(44,65)])
        c.fill(GOLD,[(42,54),(50,45),(53,39),(53,50),(56,48),(53,57),(47,60)])
        c.line(WHITE,[(46,55),(50,50)])


def draw(group, phase, bounds, ultimate):
    # 탄심을 고정하고 불꽃 끝만 움직인다. 원본 탄두의 발사축과 비행 범위 안에서 그린다.
    flight_bounds = {
        'basic': (-8,-4,7,4), 'first': (-12,-8,15,8),
        'full': (-31,-14,27,13), 'stock': (-20,-10,17,10),
        'plasma': (-31,-28,38,28), 'field': (-22,-22,21,21),
    }
    bounds = flight_bounds.get(group, bounds)
    if group == 'fade':
        radius = (20,17,14)[phase]
        bounds = (-radius,-radius,radius,radius)
    c = Cel(bounds)
    if group.endswith('_flash'):
        muzzle(c, phase, group == 'full_flash', ultimate)
    elif group == 'stock':
        stock(c, phase)
    elif group == 'plasma':
        great_fox(c, phase, ultimate)
    elif group in ('field', 'fade'):
        fire_wheel(c, phase, ultimate, group == 'fade')
    else:
        fox_bolt(c, phase, group, ultimate)
    return [(c.image, c.left, c.top, 0)]
