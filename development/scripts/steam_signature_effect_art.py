"""클리셰X4의 차지 입자와 독립 무기 궤적. 좌표와 선폭의 단위는 게임 픽셀이다."""
import math

import numpy as np
from PIL import Image, ImageDraw


CENTER = 128
SIDE = 272


def points(coords):
    return [tuple(pair) for pair in np.rint(coords).astype(int).tolist()]


def unit(vector):
    return vector / max(.001, np.linalg.norm(vector))


def diamond(draw, at, length, width, direction, color):
    normal = np.array([-direction[1], direction[0]])
    draw.polygon(points([at - direction*length, at + normal*width,
                         at + direction*length, at - normal*width]), fill=color)


def charge(actor, ultimate, ref):
    image = Image.new("L", (SIDE, SIDE))
    d = ImageDraw.Draw(image)
    # Same moving emitter as the retail cel. All marks are relative to it.
    origin = np.array([CENTER, CENTER], float)
    if actor == "shibuki":
        edge, mid, light = (2, 8, 9) if ultimate else (3, 5, 8)
    else:
        edge, mid, light = (5, 8, 13) if ultimate else (6, 9, 15)
    phase = ref - 90
    if phase < 10:
        radius = (41,41,40,39,37,32,26,20,14,8)[phase]
        for i in range(4):
            theta = math.radians(-90 + i*90 + phase*(8 if actor == "shibuki" else 5))
            radial = np.array([math.cos(theta), math.sin(theta)])
            tangent = np.array([-radial[1], radial[0]])
            pos = origin + radius*radial
            if actor == "shibuki":
                # 여우불의 안쪽 불씨와 뒤로 휘는 두 혀.
                def flame(x,y):
                    return pos + x*radial + y*tangent
                d.polygon(points([flame(-4,0),flame(-2,-2),flame(2,-3),flame(6,-5),
                                  flame(4,-1),flame(7,0),flame(3,2),flame(-1,3)]),fill=edge)
                d.polygon(points([flame(-3,0),flame(0,-2),flame(4,-3),
                                  flame(2,0),flame(4,1),flame(0,2)]),fill=mid)
                d.line(points([flame(-2,0),flame(1,-1)]),fill=light)
            else:
                # 사랑이의 하트 모양 탄심. 밝은 두 엽 사이에 홈을 남긴다.
                x,y = points([pos])[0]
                d.polygon([(x-4,y-1),(x-3,y-3),(x-1,y-3),(x,y-1),(x+2,y-3),
                           (x+4,y-2),(x+4,y),(x,y+4)],fill=edge)
                d.polygon([(x-3,y-1),(x-2,y-2),(x,y),(x+2,y-2),(x+3,y-1),
                           (x,y+2)], fill=mid)
                d.point((x-2,y-2),fill=light)
                d.line(points([pos+5*radial,pos+7*radial]),fill=mid)
        return image
    phase -= 10
    radius = (16,15,13,10)[phase]
    x,y = origin.astype(int)
    if actor == "shibuki":
        for sign in (-1,1):
            # 양옆에서 감기는 꼬리 모양 불꽃. 머리와 얼굴 앞은 열어 둔다.
            def fox(s,h):
                return (x+sign*round(s*radius),y+round(h*radius))
            d.polygon([fox(.52,-.82),fox(.92,-.52),fox(1.08,-.07),fox(.98,.42),
                       fox(.63,.86),fox(.14,1),fox(.49,.68),fox(.63,.39),
                       fox(.62,.58),fox(.41,.63),fox(.73,.15),fox(.83,-.22)],fill=edge)
            d.line([fox(.55,.81),fox(.86,.42),fox(.93,-.01),fox(.78,-.41)],fill=mid,width=2)
            d.line([fox(.75,.51),fox(.91,.13)],fill=light)
    else:
        for quadrant in range(4):
            angle = 12 + quadrant*90 + 6*phase
            box=(x-radius,y-radius,x+radius,y+radius)
            d.arc(box,angle,angle+54,fill=edge,width=3)
            d.arc(box,angle+4,angle+43,fill=mid,width=2)
            d.arc(box,angle+7,angle+21,fill=light)
            theta=math.radians(quadrant*90)
            axis=np.array([math.cos(theta),math.sin(theta)])
            d.line(points([origin+axis*(radius-3),origin+axis*(radius+2)]),fill=mid,width=2)
            d.point(points([origin+axis*(radius-3)])[0],fill=light)
    return image


def trajectory(before, now):
    g0, tip0 = before
    g1, tip1 = now
    a, b = tip0-g0, tip1-g1
    theta = math.atan2(a[1], a[0])
    turn = math.atan2(a[0]*b[1]-a[1]*b[0], a@b)
    u = np.linspace(0,1,48)
    angles = theta + u*turn
    axes = np.stack((np.cos(angles),np.sin(angles)),axis=1)
    radius = (1-u)*np.linalg.norm(a) + u*np.linalg.norm(b)
    return (1-u[:,None])*g0 + u[:,None]*g1 + axes*radius[:,None]


def weapon(actor, aid, phase, event, history, old, detached=False):
    """Paint from the measured blade/bristle end; preserve the reach of elemental children."""
    image = Image.new("L", (SIDE,SIDE))
    d = ImageDraw.Draw(image)
    grip, tip = history[-1]
    axis = unit(tip-grip)
    extent = np.array(np.nonzero(np.asarray(old))).T[:,::-1]
    if not len(extent):
        return image
    # Each technique keeps its native element's colour row.
    dark, body, rim, white = (15,14,13,1)
    if aid in (95,96):
        dark,body,rim,white = 6,5,3,1
    elif aid == 97:
        dark,body,rim,white = 13,10,8,6
    elif aid in (101,102):
        dark,body,rim,white = 12,10,8,6
    elif aid == 104 and actor == "rin":
        dark,body,rim,white = 15,14,13,12
    is_foil = actor == "riko"
    line = trajectory(history[-2],history[-1])
    if len(history)>2:
        prior = trajectory(history[-3],history[-2])
        line = np.concatenate((prior[25:-1],line))
    travel = np.linalg.norm(np.diff(line,axis=0),axis=1).sum()
    # Existing special effects have real extension beyond the physical weapon.
    # Use the released front, including its changing direction, as a second anchor.
    far = extent[np.argmax((extent-tip)@axis)]
    if detached:
        vector = extent - extent.mean(axis=0)
        _,_,axes = np.linalg.svd(vector,full_matrices=False)
        direction = axes[0] if len(axes) else axis
        if (direction@axis)<0:
            direction = -direction
        pos = vector@direction
        start, end = extent[pos.argmin()],extent[pos.argmax()]
        line = np.linspace(start,end,60)
        tip,axis = end,unit(end-start)
    elif aid in (95,96,97,101,104) and event and ((far-tip)@axis)>5:
        line=np.concatenate((line,np.linspace(tip,far,35)[1:]))
    elif travel < 12 or (is_foil and aid==88):
        # In the thrust the glint travels along the metal, not across the wrist.
        strength = min(1.,len(extent)/65)
        span = (11+18*strength if event else min(10,2+len(extent)**.5))
        end = tip + axis*(min(13,max(2,(far-tip)@axis)) if event else 0)
        line = np.linspace(tip-axis*span,end,40)
    u=np.linspace(0,1,len(line))
    tangents=np.gradient(line,axis=0)
    lengths=np.linalg.norm(tangents,axis=1)
    good=np.flatnonzero(lengths>.001)
    if len(good):
        for k in np.flatnonzero(lengths<=.001):
            tangents[k]=tangents[good[np.abs(good-k).argmin()]]
    else:
        tangents[:]=axis
    normals=np.stack((-tangents[:,1],tangents[:,0]),axis=1)
    normals/=np.maximum(.001,np.linalg.norm(normals,axis=1)[:,None])
    strength = min(1.,len(extent)/(80 if is_foil else 110))
    if not event:
        strength *= .60
    width=(.45+(3.8 if is_foil else 6.4)*strength)*np.sin(np.pi*u)**.72
    width=width[:,None]
    def band(center, half, ink):
        d.polygon(points(center+normals*half)+points(center-normals*half)[::-1],fill=ink)
    if is_foil:
        band(line,width,dark)
        band(line-.20*normals*width,width*.64,body)
        split=line-.43*normals*width
        d.line(points(split[len(line)//6:]),fill=rim)
        middle=(.55+min(phase,5)*.043)
        a,b=int((middle-.12)*len(line)),int(middle*len(line))
        d.line(points(split[a:b+1]),fill=white)
        if event and strength>.38:
            mark=line[int(.80*(len(line)-1))]
            diamond(d,mark,4.8,1.25,axis,white)
            diamond(d,mark,3.5,.75,np.array([-axis[1],axis[0]]),rim)
    else:
        # A connected water lip with air between the rolling lip and the two bristle wakes.
        band(line-.58*normals*width,width*.49,dark)
        band(line-.71*normals*width,width*.28,body)
        d.line(points((line-.86*normals*width)[len(line)//5:]),fill=rim)
        for offset,ink in ((.21,body),(.80,dark)):
            track=line+normals*width*(offset+.12*np.sin(2*np.pi*u+offset))[:,None]
            d.line(points(track[len(line)//10:]),fill=ink,width=2 if strength>.52 else 1)
        if event and strength>.38:
            for k,side in ((.36,1),(.68,-1)):
                i=round(k*(len(line)-1))
                pos=line[i]+side*normals[i]*(float(width[i,0])+3+min(phase,4)*.5)
                diameter=2.5 if k<.5 else 1.7
                diamond(d,pos,diameter,1.2,unit(tangents[i]),rim)
                d.point(points([pos])[0],fill=white)
    if not detached:
        d.point(points([tip])[0],fill=rim)
    return image
