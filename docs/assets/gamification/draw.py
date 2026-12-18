"""Draw original geometric enamel medallions. Run with the API Pillow environment."""
from pathlib import Path
from math import cos, sin, pi
from PIL import Image, ImageDraw, ImageColor

out = Path(__file__).resolve().parents[3] / "apps/web/public/gamification"
out.mkdir(exist_ok=True)
names = "first explore record goal ten steady level1 level2 level3 level4".split()
colors = "087970 2656a3 824496 b65321 176688 08734a 087970 2656a3 824496 b65321".split()

def render(i, color):
    im=Image.new("RGBA",(400,400))
    d=ImageDraw.Draw(im)
    milk="#fff9df"
    gold="#ffd578"
    dark="#123a36"
    def ring(r,n=8,cy=185):
        return [(200+r*cos(2*pi*j/n-pi/2),cy+r*sin(2*pi*j/n-pi/2)) for j in range(n)]
    def line(points,w=16,c=milk):
        d.line(points,fill=c,width=w,joint="curve")
        for x,y in (points[0],points[-1]):
            d.ellipse((x-w/2,y-w/2,x+w/2,y+w/2),fill=c)
    n=12 if i<6 else 6
    for r,y,c in [(176,209,dark),(176,197,"#cb893e"),(176,185,gold),(162,185,milk),(153,185,dark),(145,185,color)]:
        d.polygon(ring(r,n,y),c)
    rgb=ImageColor.getrgb(color)
    d.polygon(ring(143,n)[:n//2+1],tuple(int(v*.83) for v in rgb))
    for x,y in [(200,66),(200,304)]:
        d.polygon([(x,y-11),(x+8,y),(x,y+11),(x-8,y)],gold)
    if i==0:
        for sign in [-1,1]:
            d.polygon([(200,142),(200+sign*32,123),(200+sign*83,116),(200+sign*83,226),(200+sign*36,232),(200,251)],milk)
        line([(200,143),(200,249)],8,color)
        line([(235,120),(235,176)],14,gold)
    elif i==1:
        d.ellipse((119,104,281,266),outline=milk,width=12)
        d.polygon([(267,96),(226,205),(133,274),(174,165)],gold)
        d.polygon([(267,96),(226,205),(200,185)],milk)
        d.ellipse((185,170,215,200),dark)
    elif i==2:
        line([(121,237),(172,181),(204,207),(274,128)],22)
        line([(219,128),(274,128),(274,184)],19,gold)
    elif i==3:
        d.rounded_rectangle((120,123,280,252),18,outline=milk,width=12)
        for x in [156,244]:
            line([(x,106),(x,144)],14,gold)
        line([(160,196),(190,223),(240,169)],16)
    elif i==4:
        for k in range(3):
            y=141+43*(2-k)
            d.polygon([(111,y),(200,y-40),(289,y),(200,y+41)],(gold,"#8bdcca",milk)[k])
    elif i==5:
        for x in [164,236]:
            d.ellipse((x-50,135,x+50,235),outline=milk if x==164 else gold,width=17)
    else:
        for k in range(i-5):
            y=196+(i-6)*20-40*k
            line([(137,y+14),(200,y-20),(263,y+14)],19,gold if k==i-6 else milk)
    return im.resize((160,160),Image.Resampling.LANCZOS)

for i,name in enumerate(names):
    path=out/(name+".webp")
    render(i,"#"+colors[i]).save(path,lossless=True)
    with Image.open(path) as img:
        assert img.size==(160,160) and img.mode=="RGBA"
        img.verify()
