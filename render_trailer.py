import math
import os
import subprocess
import wave
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter


ROOT = Path(__file__).resolve().parent
WIDTH, HEIGHT, FPS, DURATION = 1280, 720, 24, 35
FRAME_COUNT = FPS * DURATION
OUTPUT = ROOT / "the_awakening_of_vaelthara.mp4"
AUDIO = ROOT / "trailer_audio.wav"
SILENT = ROOT / "trailer_silent.mp4"
MUSIC = ROOT / "audio" / "epic_games_mixkit.mp3"
INK = (25, 21, 21)
DEEP = (48, 37, 34)
MID = (100, 77, 65)
PARCHMENT = (211, 194, 165)
LIGHT = (236, 221, 193)
RUST = (150, 73, 52)


def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def ease(value):
    value = clamp(value)
    return value * value * (3 - 2 * value)


def hash_noise(seed, index):
    return (math.sin(seed * 127.1 + index * 311.7) * 43758.5453) % 1


def font(size, bold=False):
    candidates = [
        r"C:\Windows\Fonts\georgiab.ttf" if bold else r"C:\Windows\Fonts\georgia.ttf",
        r"C:\Windows\Fonts\cambria.ttc",
    ]
    for candidate in candidates:
        if os.path.exists(candidate):
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


class TrailerPainter:
    def __init__(self):
        rng = np.random.default_rng(20261230)
        self.paper = cv2.resize(
            rng.normal(0, 1.8, (180, 320)).astype(np.float32),
            (WIDTH, HEIGHT),
            interpolation=cv2.INTER_CUBIC,
        )
        self.fiber = rng.normal(0, 1.2, (HEIGHT, WIDTH)).astype(np.float32)
        self.grain = rng.normal(0, 2.2, (180, 320)).astype(np.float32)
        self.title_font = font(76, True)
        self.subtitle_font = font(24)
        self.promo_heading_font = font(34, True)
        self.promo_title_font = font(51, True)
        self.promo_subtitle_font = font(29, True)
        self.promo_body_font = font(31, True)
        self.promo_emphasis_font = font(40, True)
        self.rng = rng

    def background(self, t, ember=0.0, night=0.0):
        y = np.linspace(0, 1, HEIGHT, dtype=np.float32)[:, None, None]
        top = np.array([43, 37, 36], dtype=np.float32)
        horizon = np.array([198, 173, 139], dtype=np.float32)
        floor = np.array([92, 70, 59], dtype=np.float32)
        upper = top * (1 - np.minimum(y * 2.1, 1)) + horizon * np.minimum(y * 2.1, 1)
        lower = horizon * (1 - np.maximum((y - .42) / .58, 0)) + floor * np.maximum((y - .42) / .58, 0)
        rgb = np.repeat(np.where(y < .5, upper, lower), WIDTH, axis=1)
        yy, xx = np.mgrid[0:HEIGHT, 0:WIDTH]
        glow_x = 850 - t * 11
        glow = np.exp(-(((xx - glow_x) / 430) ** 2 + ((yy - 400) / 250) ** 2) * 1.8)
        rgb += glow[..., None] * np.array([40, 26, 13], dtype=np.float32)
        if ember:
            rgb += glow[..., None] * ember * np.array([36, -4, -10], dtype=np.float32)
        rgb *= 1 - night * .69
        rgb = np.clip(rgb, 0, 255).astype(np.uint8)
        im = Image.fromarray(rgb)
        d = ImageDraw.Draw(im, "RGBA")
        sun_alpha = int(145 * (1 - night))
        d.ellipse((glow_x - 52, 347, glow_x + 52, 451), fill=(247, 217, 171, sun_alpha))
        for i in range(13):
            px = ((i * 131 - t * (8 + i % 3 * 3)) % 1510) - 100
            py = 145 + (i * 37) % 300 + math.sin(t * .22 + i) * 8
            col = (244, 224, 188, 19 if not night else 11)
            d.arc((px - 122, py - 22, px + 110, py + 20), 192, 350, fill=col, width=2 + i % 2)
        return im

    @staticmethod
    def ridge(draw, seed, base, height, color, drift=0):
        points = [(0, HEIGHT)]
        for x in range(-20, WIDTH + 31, 16):
            idx = math.floor((x + drift) / 145)
            frac = ((x + drift) % 145) / 145
            a, b = hash_noise(seed, idx), hash_noise(seed, idx + 1)
            peak = (a * (1 - frac) + b * frac) * height
            peak += math.sin((x + drift) * .007 + seed) * height * .07
            points.append((x, int(base - peak)))
        points.extend([(WIDTH, HEIGHT), (0, HEIGHT)])
        draw.polygon(points, fill=color)

    @staticmethod
    def hatching(draw, x, y, count, rise, color, spacing=8, length=34, width=1):
        for i in range(count):
            px = x + i * spacing
            py = y - (i % 3) * 2
            draw.line((px, py, px + length, py - rise), fill=color, width=width)

    def tower(self, draw, x, ground, scale=1.0, lit=False, ruin=False):
        s = scale
        body = (48, 37, 34)
        edge = (28, 24, 23)
        roof = (34, 28, 27)
        draw.rectangle((x - 34*s, ground - 150*s, x + 34*s, ground), fill=body, outline=edge, width=max(1, round(2*s)))
        draw.polygon([(x-50*s,ground-146*s),(x,ground-230*s),(x+50*s,ground-146*s)],fill=roof)
        draw.line((x-49*s,ground-147*s,x,ground-230*s,x+49*s,ground-147*s),fill=(25,22,22),width=max(1,round(2*s)))
        draw.rectangle((x-43*s,ground-153*s,x+43*s,ground-140*s),fill=edge)
        draw.rectangle((x-28*s,ground-125*s,x-20*s,ground-15*s),fill=(34,28,27))
        draw.rectangle((x+19*s,ground-125*s,x+27*s,ground-15*s),fill=(34,28,27))
        for wy in (-110, -75, -40):
            draw.arc((x-10*s,ground+(wy-13*s),x+10*s,ground+(wy+12*s)),180,360,fill=(22,20,19),width=max(2,round(3*s)))
            draw.rectangle((x-10*s,ground+wy,x+10*s,ground+(wy+12*s)),fill=(25,22,22))
            if lit and not ruin:
                draw.rectangle((x-2*s,ground+(wy-2*s),x+3*s,ground+(wy+7*s)),fill=(218,160,98))
        draw.line((x-30*s,ground-24*s,x+29*s,ground-24*s),fill=(86,66,55),width=max(1,round(s)))
        self.hatching(draw,x-25*s,ground-125*s,5,21,(77,59,50),spacing=9*s,length=25*s,width=max(1,round(s)))
        if ruin:
            draw.polygon([(x-48*s,ground-147*s),(x-20*s,ground-157*s),(x-17*s,ground-138*s)],fill=(36,29,28))
            draw.line((x+18*s,ground-100*s,x+6*s,ground-61*s,x+22*s,ground-22*s),fill=(126,74,55),width=max(1,round(3*s)))

    def city(self, t, invaded=False):
        im = self.background(t, ember=.7 if invaded else 0, night=.76 if invaded else 0)
        d = ImageDraw.Draw(im, "RGBA")
        self.ridge(d, 1, 488, 245, (95, 78, 70), int(t * 11))
        self.ridge(d, 8, 553, 190, (65, 51, 47) if invaded else (101, 79, 65), int(t * 18))
        self.ridge(d, 15, 613, 95, (42, 34, 33), int(t * 29))
        # A long ring wall and distant roofline give the settlement depth.
        d.arc((115, 377, 1190, 650), 190, 350, fill=(54, 42, 39), width=18)
        d.arc((123, 382, 1182, 644), 190, 350, fill=(157, 125, 97, 90), width=3)
        for i in range(15):
            x = (i * 103 - int(t * 16)) % 1490 - 100
            ground = 624 + int(math.sin(i * 1.8) * 15)
            self.tower(d, x, ground, .53 + hash_noise(21, i) * .34, lit=not invaded, ruin=invaded and i % 5 == 0)
        # Foreground gatehouse, bridges and banners.
        d.rectangle((427, 480, 856, 652), fill=(49, 37, 34), outline=(28, 24, 23), width=4)
        d.rectangle((444, 495, 839, 638), fill=(72, 54, 46), outline=(33, 27, 26), width=3)
        d.arc((545, 527, 740, 714), 180, 360, fill=(30, 25, 24), width=24)
        d.rectangle((546, 621, 739, 654), fill=(32, 27, 26))
        for y in range(510, 631, 24):
            d.line((446, y, 836, y), fill=(109, 81, 64, 110), width=2)
        for x in range(458, 837, 42):
            d.line((x, 496, x, 637), fill=(34, 28, 27), width=2)
        for i in range(6):
            x = 485 + i * 58
            d.line((x, 450, x, 531), fill=(31, 26, 25), width=4)
            wave = math.sin(t * 4 + i) * 8
            d.polygon([(x,453),(x+37,463+wave),(x+51,478+wave),(x+3,486)],fill=(111,55,43) if invaded else (88,64,49))
            d.line((x+2,457,x+36,467+wave),fill=(204,161,111),width=2)
        # Market awnings.
        for x in (132, 1128):
            d.polygon([(x-84,604),(x,554),(x+84,604)],fill=(117,77,55) if not invaded else (74,48,41))
            d.rectangle((x-67,604,x+67,649),fill=(46,35,32))
            d.line((x-58,602,x-58,649),fill=(155,121,86),width=4)
            d.line((x+58,602,x+58,649),fill=(155,121,86),width=4)
        # Moving townsfolk, small against the monumental architecture.
        for i in range(12):
            x = (i * 121 + int(t * (17 + i % 3 * 4))) % 1420 - 70
            y = 665 + math.sin(i * 2.1) * 6
            self.person(d, x, y, .68 + (i % 4) * .08, t * 2.8 + i, pose="walk")
        # A nearer family gives the opening a human-scale beat before the attack.
        foreground_x = 327 + math.sin(t * .55) * 22
        self.person(d, foreground_x, 705, 1.12, t * 1.8, pose="walk", color=(28,23,22))
        self.person(d, foreground_x + 57, 704, .77, t * 2.2 + 1, pose="walk", color=(37,29,26))
        if invaded:
            veil = Image.new("RGBA",(WIDTH,HEIGHT),(17,13,16,92))
            im = Image.alpha_composite(im.convert("RGBA"),veil).convert("RGB")
            self.smoke(im,t,heavy=True)
            d=ImageDraw.Draw(im,"RGBA")
            for i,x in enumerate((255,945,1100)):
                self.flame(d,x,572+12*(i%2),t*1.5+i,1.0+(i%2)*.25)
        return im

    @staticmethod
    def person(draw, x, ground, size, phase=0, pose="idle", color=(24,21,21), rim=(185,145,105)):
        s=size
        stride=math.sin(phase*5)
        if pose=="kneel":
            draw.ellipse((x-13*s,ground-110*s,x+13*s,ground-82*s),fill=color)
            draw.polygon([(x-13*s,ground-85*s),(x+17*s,ground-84*s),(x+24*s,ground-47*s),(x-20*s,ground-43*s)],fill=color)
            draw.line((x+10*s,ground-48*s,x+48*s,ground-21*s,x+64*s,ground-21*s),fill=color,width=max(2,round(11*s)))
            draw.line((x-9*s,ground-46*s,x-31*s,ground-17*s,x-51*s,ground-16*s),fill=color,width=max(2,round(11*s)))
            draw.line((x+7*s,ground-76*s,x+39*s,ground-92*s),fill=color,width=max(2,round(7*s)))
            return
        head_y=ground-102*s
        draw.ellipse((x-11*s,head_y-13*s,x+12*s,head_y+14*s),fill=color)
        # Hair silhouette and a small lit cheek/eye make close figures readable.
        draw.polygon([(x-12*s,head_y-4*s),(x-17*s,head_y-15*s),(x-5*s,head_y-20*s),
                      (x+4*s,head_y-16*s),(x+15*s,head_y-10*s),(x+11*s,head_y-3*s)],fill=color)
        draw.line((x+5*s,head_y+1*s,x+10*s,head_y+3*s),fill=rim,width=max(1,round(1.3*s)))
        draw.polygon([(x-12*s,ground-88*s),(x-18*s,ground-58*s),(x-13*s,ground-34*s),
                      (x+13*s,ground-34*s),(x+20*s,ground-62*s),(x+12*s,ground-88*s)],fill=color)
        if pose=="walk":
            draw.line((x-9*s,ground-78*s,x-25*s,ground-62*s,x-30*s,ground-48*s*stride),fill=color,width=max(2,round(7*s)))
            draw.line((x+8*s,ground-78*s,x+21*s,ground-64*s,x+28*s,ground-49*s*-stride),fill=color,width=max(2,round(7*s)))
            draw.line((x-8*s,ground-37*s,x-15*s-13*s*stride,ground-18*s,x-24*s-13*s*stride,ground-5*s),fill=color,width=max(2,round(9*s)))
            draw.line((x+7*s,ground-37*s,x+15*s+13*s*stride,ground-19*s,x+26*s+13*s*stride,ground-5*s),fill=color,width=max(2,round(9*s)))
        else:
            draw.line((x-8*s,ground-38*s,x-13*s,ground-7*s,x-24*s,ground),fill=color,width=max(2,round(9*s)))
            draw.line((x+8*s,ground-38*s,x+13*s,ground-8*s,x+25*s,ground),fill=color,width=max(2,round(9*s)))
            draw.line((x-12*s,ground-78*s,x-28*s,ground-60*s,x-25*s,ground-40*s),fill=color,width=max(2,round(7*s)))
            draw.line((x+13*s,ground-78*s,x+26*s,ground-62*s,x+23*s,ground-45*s),fill=color,width=max(2,round(7*s)))

    @staticmethod
    def flame(draw, x, y, t, scale=1):
        flicker=math.sin(t*7)*8
        draw.ellipse((x-29*scale,y-26*scale,x+29*scale,y+22*scale),fill=(156,61,42,90))
        draw.polygon([(x-20*scale,y+20*scale),(x-17*scale,y-4*scale),
                      (x-4*scale,y-32*scale+flicker),(x+2*scale,y-8*scale),
                      (x+17*scale,y-37*scale-flicker),(x+20*scale,y+20*scale)],fill=(174,75,47,225))
        draw.polygon([(x-8*scale,y+16*scale),(x-3*scale,y-5*scale),(x+7*scale,y-20*scale),
                      (x+12*scale,y+15*scale)],fill=(230,166,100,230))

    def smoke(self, im, t, heavy=False):
        layer=Image.new("RGBA",(WIDTH,HEIGHT))
        d=ImageDraw.Draw(layer)
        for i in range(18 if heavy else 12):
            x=((i*103+int(t*(13+i%4*4)))%1530)-130
            y=420-((t*15+i*29)%200)
            rx=72+i%4*18
            alpha=35 if heavy else 24
            d.ellipse((x-rx,y-28-i%3*9,x+rx,y+32+i%3*8),fill=(56,43,41,alpha))
        layer=layer.filter(ImageFilter.GaussianBlur(24 if heavy else 18))
        im.paste(layer,(0,0),layer)

    def rupture(self, im, t):
        layer=Image.new("RGBA",(WIDTH,HEIGHT))
        d=ImageDraw.Draw(layer)
        cx=650+math.sin(t*.8)*22
        progress=ease((t-5)/2.3)
        for i in range(15):
            x=cx+(i-7)*26*progress
            y=85+math.sin(i*1.4+t)*25
            if i%2:
                d.line((x,y,x+math.sin(i+t)*45,y+45+progress*135),fill=(183,73,53,185),width=3)
            else:
                d.line((x,y,x+math.sin(i+t)*29,y+31+progress*105),fill=(238,196,151,145),width=2)
        layer=layer.filter(ImageFilter.GaussianBlur(13))
        im.paste(layer,(0,0),layer)
        d=ImageDraw.Draw(im)
        points=[]
        for i in range(19):
            points.append((cx+(i-9)*24*progress,90+math.sin(i*1.5+t*2)*16))
        d.line(points,fill=(44,29,30),width=21,joint="curve")
        d.line(points,fill=(190,83,60),width=5,joint="curve")
        for i,(x,y,s) in enumerate(((650,168,.9),(360,212,.53),(950,197,.62))):
            self.ship(d,x+math.sin(t+i)*17,y+ease((t-5.3)/3.2)*100,s,t+i)

    @staticmethod
    def ship(draw, x, y, scale, phase):
        s=scale
        body=[(x-120*s,y+7*s),(x-78*s,y-15*s),(x-37*s,y-12*s),
              (x-5*s,y-36*s),(x+32*s,y-15*s),(x+87*s,y-10*s),
              (x+125*s,y+8*s),(x+73*s,y+24*s),(x-75*s,y+22*s)]
        draw.polygon(body,fill=(24,22,25),outline=(39,31,31))
        draw.line(body+[body[0]],fill=(155,87,68),width=max(1,round(2*s)),joint="curve")
        for i in range(5):
            wx=x+(i-2)*25*s
            draw.ellipse((wx-3*s,y+2*s,wx+3*s,y+8*s),fill=(196,119,78))
        draw.ellipse((x-8*s,y+12*s,x+8*s,y+22*s),fill=(223,167,105))
        # A trailing pennant gives the fleet a distinct silhouette.
        draw.line((x+80*s,y+12*s,x+99*s,y+51*s),fill=(25,22,22),width=max(1,round(2*s)))
        draw.polygon([(x+98*s,y+48*s),(x+119*s,y+56*s),(x+101*s,y+61*s)],fill=(118,52,43))

    def invasion(self, t):
        im=self.city(t,invaded=True)
        self.rupture(im,t)
        d=ImageDraw.Draw(im,"RGBA")
        for i,(x,y,s) in enumerate(((650,168,.9),(360,212,.53),(950,197,.62))):
            sy=min(572,y+ease((t-5.5)/2.8)*310)
            width=34*s
            d.polygon([(x-8*s,y+25*s),(x+8*s,y+25*s),(x+width,sy),(x-width,sy)],fill=(175,63,46,22))
        # Falling ash and torn standards.
        for i in range(48):
            x=(i*173+int(t*(18+i%4*7)))%WIDTH
            y=(i*61+int(t*(25+i%5*11)))%HEIGHT
            d.ellipse((x,y,x+2+i%3,y+3+i%3),fill=(214,157,106,120))
        return im

    def battlefield(self,t):
        im=self.background(t,ember=.65,night=.4)
        d=ImageDraw.Draw(im,"RGBA")
        self.ridge(d,4,475,220,(91,65,56),int(t*13))
        self.ridge(d,8,565,165,(54,42,39),int(t*21))
        self.ridge(d,10,625,88,(33,29,28),int(t*31))
        self.city_silhouette(d,t)
        # Fallen standards and an abandoned shield establish the defeat.
        for i,x in enumerate((175,1035,1175)):
            d.line((x-15,610,x+30,430+(i%2)*34),fill=(27,23,23),width=7)
            d.polygon([(x+27,434),(x+90,447),(x+76,485),(x+24,472)],fill=(108,54,44))
            d.line((x+33,441,x+75,451),fill=(189,144,99),width=2)
        d.ellipse((887,634,1008,677),outline=(36,30,29),width=11)
        d.line((896,647,1002,662),fill=(40,33,31),width=7)
        # Jagged masonry and snapped timbers fill the foreground instead of a clean floor.
        for i in range(35):
            x=(i*83+int(t*4))%WIDTH
            y=614+(i*29)%92
            w=8+(i%5)*5
            h=5+(i%4)*4
            color=(55+i%3*5,43+i%3*4,39+i%3*3)
            d.polygon([(x,y),(x+w,y-2),(x+w+5,y+h),(x+3,y+h+3)],fill=color)
        for x,y,lean in ((92,638,1),(390,653,-1),(1162,642,1)):
            d.line((x,y,x+lean*116,y-96),fill=(28,25,24),width=12)
            d.line((x+lean*28,y-20,x+lean*145,y-43),fill=(79,56,47),width=7)
        for x in (302,474,797,1090):
            self.person(d,x,664,.75,pose="kneel")
        # A defender sinks to one knee as the encircling army advances.
        self.person(d,638,662,1.72,pose="kneel",color=(19,18,19),rim=(218,166,115))
        d.line((665,556,724,506),fill=(28,24,24),width=8)
        d.line((724,506,762,472),fill=(184,146,101),width=4)
        # Distant attackers remain a dark, repeated mass in the smoke.
        for i in range(19):
            x=22+i*70+math.sin(t*1.7+i)*8
            y=626+(i%3)*9
            self.person(d,x,y,.64,phase=t+i,pose="idle",color=(27,24,24))
            d.line((x+14,y-78,x+29,y-146-(i%4)*12),fill=(31,27,26),width=3)
            if i%3==0:
                d.polygon([(x+29,y-145),(x+63,y-135),(x+51,y-117),(x+28,y-123)],fill=(118,57,45))
        self.smoke(im,t,heavy=True)
        d=ImageDraw.Draw(im,"RGBA")
        for i,x in enumerate((250,548,1045)):
            self.flame(d,x,559+(i%2)*23,t+i,1.1)
        return im

    def eye(self,t):
        im=self.background(t,night=.58)
        d=ImageDraw.Draw(im,"RGBA")
        # The watcher is suggested by one enormous eye, not a fully revealed face.
        d.polygon([(0,90),(190,34),(450,76),(640,38),(873,75),(1115,30),(1280,90),
                   (1280,665),(1071,620),(857,668),(640,618),(407,672),(180,620),(0,664)],fill=(52,42,40))
        d.polygon([(0,130),(238,74),(504,112),(640,82),(854,109),(1105,71),(1280,124),
                   (1094,243),(850,278),(640,259),(428,280),(185,239)],fill=(28,24,24))
        open_amount=ease((t-13.25)/.8)
        eye_y=366
        half_h=12+open_amount*79
        d.ellipse((214,eye_y-half_h,1066,eye_y+half_h),fill=(216,197,164),outline=(17,17,18),width=13)
        # Narrowed pointed corners keep the eye graphic and readable.
        d.polygon([(214,eye_y),(314,eye_y-half_h),(968,eye_y-half_h),(1066,eye_y),
                   (968,eye_y+half_h),(314,eye_y+half_h)],fill=(218,200,170))
        iris_x=638+math.sin(t*1.2)*20
        d.ellipse((iris_x-71,eye_y-76,iris_x+71,eye_y+76),fill=(103,70,53),outline=(31,25,24),width=7)
        d.ellipse((iris_x-34,eye_y-61,iris_x+34,eye_y+61),fill=(23,21,22))
        d.ellipse((iris_x-13,eye_y-32,iris_x+7,eye_y-12),fill=(253,228,187))
        # A tiny reflected mountain-line is the awakening's first hint.
        d.line((iris_x-22,eye_y+30,iris_x,eye_y+9,iris_x+18,eye_y+29),fill=(190,111,76),width=3)
        d.line((iris_x-130,eye_y-84,iris_x-218,eye_y-141),fill=(32,27,26),width=9)
        d.line((iris_x+128,eye_y-83,iris_x+210,eye_y-146),fill=(32,27,26),width=9)
        # Cracks in ancient stone creep outward as the eye focuses.
        for i in range(9):
            x=90+i*139
            d.line((x,eye_y-140,x+12,eye_y-195,x-4,eye_y-224),fill=(35,29,28),width=2)
        if t<14.15:
            lid=1-open_amount
            d.polygon([(160,eye_y-half_h),(330,eye_y-half_h),(640,eye_y-18-lid*165),
                       (945,eye_y-half_h),(1120,eye_y-half_h),(1120,eye_y-170),
                       (640,eye_y-220),(160,eye_y-160)],fill=(44,35,33))
            d.polygon([(160,eye_y+half_h),(330,eye_y+half_h),(640,eye_y+19+lid*155),
                       (945,eye_y+half_h),(1120,eye_y+half_h),(1120,eye_y+145),
                       (640,eye_y+199),(160,eye_y+145)],fill=(44,35,33))
        return im

    def chain_scene(self,t):
        im=self.background(t,night=.7)
        d=ImageDraw.Draw(im,"RGBA")
        # A cracked masonry wall visibly carries both chain anchors.
        d.rectangle((880,0,WIDTH,HEIGHT),fill=(63,49,44))
        for row,y in enumerate(range(32,720,47)):
            offset=0 if row%2 else 31
            for x in range(887+offset,WIDTH+20,77):
                d.rectangle((x,y,x+72,y+43),outline=(31,27,26),width=2)
                d.line((x+8,y+7,x+24,y+5,x+31,y+12),fill=(113,84,68),width=1)
        d.line((1005,0,988,138,1017,240,987,362,1010,490,977,630),fill=(27,24,24),width=6)
        d.line((1146,45,1128,160,1152,270,1124,412,1144,566),fill=(29,25,25),width=4)
        for ax,ay in ((1000,378),(1000,527)):
            d.ellipse((ax-18,ay-18,ax+18,ay+18),fill=(29,26,26),outline=(183,146,108),width=4)
            d.ellipse((ax-7,ay-7,ax+7,ay+7),fill=(115,86,69))
        ground=680
        # A broad-backed original silhouette strains against both cuffs.
        pull=math.sin((t-16)*4)*9
        hx=589
        d.ellipse((hx-47,ground-367,hx+47,ground-271),fill=(17,17,19))
        d.polygon([(hx-39,ground-283),(hx-84,ground-252),(hx-108,ground-157),
                   (hx-71,ground-132),(hx+72,ground-132),(hx+111,ground-161),
                   (hx+79,ground-252),(hx+38,ground-283)],fill=(19,19,21))
        d.polygon([(hx-60,ground-247),(hx,ground-213),(hx+60,ground-247),
                   (hx+45,ground-143),(hx-44,ground-143)],fill=(41,35,34))
        lower_body=[(hx-71,ground-143),(hx+72,ground-143),(hx+88,ground-108),
                    (hx+61,ground-76),(hx+91,ground-51),(hx+49,ground-32),
                    (hx+18,ground-12),(hx-8,ground-31),(hx-41,ground-10),
                    (hx-79,ground-36),(hx-54,ground-66),(hx-89,ground-98)]
        lower_mist=Image.new("RGBA",(WIDTH,HEIGHT))
        mist_draw=ImageDraw.Draw(lower_mist)
        for i in range(13):
            x=hx+math.sin(t*1.35+i)*73
            y=ground-53+(i%5)*24
            rx=53+(i%3)*19
            mist_draw.ellipse((x-rx,y-30,x+rx,y+36),
                              fill=(182,165,150,62+(i%3)*10))
        lower_mist=lower_mist.filter(ImageFilter.GaussianBlur(27))
        im=Image.alpha_composite(im.convert("RGBA"),lower_mist).convert("RGB")
        d=ImageDraw.Draw(im,"RGBA")
        d.polygon(lower_body,fill=(17,17,19,205))
        for i in range(8):
            x=hx+math.sin(t*1.6+i*.8)*64
            y=ground-117+i*15
            rx=43+(i%3)*17
            d.ellipse((x-rx,y-25,x+rx,y+29),fill=(67,57,53,57))
        wisps=Image.new("RGBA",(WIDTH,HEIGHT))
        wisp_draw=ImageDraw.Draw(wisps)
        for i in range(10):
            x=hx+math.sin(t*1.1+i)*87
            y=ground-102+(i%5)*22
            rx=55+(i%3)*20
            ry=28+(i%4)*8
            wisp_draw.ellipse((x-rx,y-ry,x+rx,y+ry),
                              fill=(193,177,160,82+(i%3)*12))
        wisps=wisps.filter(ImageFilter.GaussianBlur(22))
        im=Image.alpha_composite(im.convert("RGBA"),wisps).convert("RGB")
        d=ImageDraw.Draw(im,"RGBA")
        d.line((hx-75,ground-239,hx-175,ground-220,hx-250,ground-289+pull),fill=(20,19,20),width=25,joint="curve")
        d.line((hx+73,ground-239,hx+171,ground-220,hx+248,ground-393-pull),fill=(20,19,20),width=25,joint="curve")
        wrists=((hx-250,ground-289+pull),(hx+248,ground-393-pull))
        for wx,wy in wrists:
            d.ellipse((wx-15,wy-14,wx+15,wy+14),fill=(135,96,71),outline=(22,21,21),width=4)
            d.arc((wx-24,wy-20,wx+24,wy+22),185,355,fill=(185,148,106),width=5)
        # Chains are composed of clear links between wall plates and wrists.
        starts=[(1000,378), (1000,527)]
        ends=[wrists[1],wrists[0]]
        for chain,(ax,ay),(ex,ey) in zip((0,1),starts,ends):
            bend=math.sin(t*5+chain)*8
            length=math.hypot(ex-ax,ey-ay)
            count=max(22,int(length/9))
            d.line((ax,ay,ex,ey),fill=(43,39,37),width=5)
            for i in range(count):
                q=i/(count-1)
                x=ax+(ex-ax)*q
                y=ay+(ey-ay)*q + math.sin(q*math.pi)*bend
                r=5 if i%2 else 4
                d.rounded_rectangle((x-r,y-r*.65,x+r,y+r*.65),radius=3,
                                    fill=(65,57,52),outline=(202,169,126),width=2)
        d.line((0,ground,WIDTH,ground),fill=(25,23,22),width=6)
        d.ellipse((438,ground-14,770,ground+14),fill=(9,9,10,110))
        return im

    def fighter(self, draw, x, ground, direction, phase, tint):
        s=1.68
        step=math.sin(phase*6)
        color=(21,20,21)
        # Shoulder cloak and armored torso.
        draw.ellipse((x-25*s,ground-180*s,x+25*s,ground-129*s),fill=color)
        draw.polygon([(x-18*s,ground-142*s),(x-57*s,ground-125*s),
                      (x-70*s,ground-76*s),(x-37*s,ground-68*s),
                      (x+42*s,ground-68*s),(x+60*s,ground-118*s),
                      (x+20*s,ground-143*s)],fill=color)
        draw.polygon([(x-34*s,ground-124*s),(x,ground-135*s),(x+36*s,ground-122*s),
                      (x+27*s,ground-76*s),(x-28*s,ground-76*s)],fill=(55,45,41))
        draw.polygon([(x-9*s,ground-113*s),(x,ground-126*s),(x+12*s,ground-113*s),
                      (x,ground-99*s)],fill=tint)
        # Hair, eye glint and scarf make the two original combatants distinct.
        draw.polygon([(x-23*s,ground-159*s),(x-29*s,ground-181*s),(x-9*s,ground-194*s),
                      (x+18*s,ground-183*s),(x+28*s,ground-159*s),(x+14*s,ground-168*s)],fill=(18,18,20))
        eye_x=x+direction*9*s
        draw.ellipse((eye_x-4*s,ground-165*s,eye_x+4*s,ground-161*s),fill=(237,216,180))
        draw.polygon([(x-44*s,ground-126*s),(x-85*s,ground-100*s),(x-119*s,ground-66*s),
                      (x-105*s,ground-51*s),(x-62*s,ground-79*s)],fill=color)
        arm_x=x+direction*(52+18*math.sin(phase*7))*s
        arm_y=ground-101*s
        draw.line((x+31*s,ground-124*s,arm_x,arm_y),fill=color,width=19,joint="curve")
        draw.ellipse((arm_x-9,arm_y-8,arm_x+9,arm_y+8),fill=(123,92,70))
        draw.polygon([(x-23*s,ground-72*s),(x-53*s,ground-28*s),
                      (x-14*s,ground-3*s),(x+4*s,ground-14*s),
                      (x+2*s,ground-70*s)],fill=color)
        draw.polygon([(x+18*s,ground-72*s),(x+44*s,ground-37*s),
                      (x+72*s,ground-7*s),(x+93*s,ground-7*s),
                      (x+85*s,ground-26*s),(x+51*s,ground-83*s)],fill=color)
        grip=(arm_x+direction*3,arm_y)
        tip=(x+direction*(205+48*math.sin(phase*6)),ground-300+45*math.cos(phase*6))
        draw.line((grip,tip),fill=(28,26,26),width=12)
        draw.line((grip,tip),fill=tint,width=4)
        draw.line((grip[0]-10,grip[1]+4,grip[0]+10,grip[1]-4),fill=(177,144,105),width=4)

    def duel(self,t):
        im=self.background(t,ember=.28,night=.3)
        d=ImageDraw.Draw(im,"RGBA")
        self.ridge(d,8,485,185,(80,59,52),int(t*12))
        self.ridge(d,12,575,105,(43,35,33),int(t*20))
        self.smoke(im,t,heavy=True)
        d=ImageDraw.Draw(im,"RGBA")
        phase=(t-18)*5
        # Motion strokes sweep into the clash; they are original choreography.
        for i in range(11):
            yy=155+i*38
            d.line((15,yy+math.sin(phase+i)*14,450+hash_noise(31,i)*160,yy-30),
                   fill=(225,205,172,46),width=2)
        self.fighter(d,440,681,1,phase,(196,147,98))
        self.fighter(d,840,681,-1,phase+1.6,(170,184,177))
        impact=math.exp(-((t-19.05)/.11)**2)
        cx=640+math.sin(phase)*15
        d.ellipse((cx-48*impact,cx*0+430-48*impact,cx+48*impact,430+48*impact),
                  fill=(243,219,179,int(205*impact)))
        for i in range(18):
            angle=i*math.tau/18+phase*.18
            reach=88+hash_noise(43,i)*90
            d.line((cx+math.cos(angle)*12,430+math.sin(angle)*12,
                    cx+math.cos(angle)*reach,430+math.sin(angle)*reach),
                   fill=(235,215,181,int(150*impact)),width=2+(i%3==0))
        if impact>.08:
            flash=Image.new("RGBA",(WIDTH,HEIGHT),(238,217,184,int(42*impact)))
            im=Image.alpha_composite(im.convert("RGBA"),flash).convert("RGB")
        return im

    def soulmates(self,t):
        im=self.background(t,ember=.2,night=.38)
        self.smoke(im,t,heavy=True)
        d=ImageDraw.Draw(im,"RGBA")
        self.ridge(d,7,490,220,(88,67,59),int(t*5))
        self.city_silhouette(d,t)
        ground=686
        approach=ease((t-20)/1.25)
        left=526+44*approach
        right=754-44*approach
        lean=42*approach

        def figure(x,face_in,long_hair):
            head_x=x+(lean if face_in else -lean)
            head_y=ground-230
            cloak=(18,17,19)
            d.polygon([(x-31,ground-178),(x+30,ground-178),
                       (x+48,ground-111),(x+55,ground-16),
                       (x+12,ground-5),(x-48,ground-15),
                       (x-45,ground-103)],fill=cloak)
            d.polygon([(x-29,ground-173),(x-61,ground-139),
                       (x-78,ground-78),(x-51,ground-61),
                       (x-32,ground-117)],fill=(23,20,20))
            d.line((x,ground-174,head_x,head_y+15),
                   fill=(18,17,19),width=19)
            d.ellipse((head_x-19,head_y-22,head_x+18,head_y+22),fill=(16,16,18))
            if long_hair:
                d.polygon([(head_x-18,head_y-13),(head_x-27,head_y-35),
                           (head_x+7,head_y-32),(head_x+20,head_y-9),
                           (head_x+28,head_y+39),(head_x+8,head_y+28),
                           (head_x-2,head_y+47),(head_x-8,head_y+17)],
                          fill=(16,16,18))
            else:
                d.polygon([(head_x-19,head_y-7),(head_x-23,head_y-27),
                           (head_x-7,head_y-38),(head_x+15,head_y-27),
                           (head_x+21,head_y-8),(head_x+5,head_y-16)],
                          fill=(16,16,18))
            d.line((head_x+(-12 if face_in else 12),head_y+5,
                    head_x+(-17 if face_in else 17),head_y+7),
                   fill=(204,161,111),width=2)

        figure(left,True,False)
        figure(right,False,True)
        clasp_y=ground-128+math.sin((t-20)*3)*2
        left_elbow=(left+48,ground-145)
        right_elbow=(right-48,ground-145)
        d.line([(left+22,ground-171),left_elbow,(640-5,clasp_y)],
               fill=(17,17,19),width=17,joint="curve")
        d.line([(right-22,ground-171),right_elbow,(640+5,clasp_y)],
               fill=(17,17,19),width=17,joint="curve")
        d.line((left+29,ground-168,left_elbow[0],left_elbow[1]-3),
               fill=(139,102,75),width=3)
        d.line((right-29,ground-168,right_elbow[0],right_elbow[1]-3),
               fill=(139,102,75),width=3)
        d.ellipse((630,clasp_y-8,650,clasp_y+8),fill=(201,151,101))
        d.line((639,clasp_y-5,644,clasp_y+5),fill=(246,216,169),width=2)
        return im

    def seal_scene(self,t,show_people=True):
        im=self.background(t,ember=.16,night=.48)
        d=ImageDraw.Draw(im,"RGBA")
        d.rectangle((0,0,WIDTH,HEIGHT),fill=(54,43,40))
        for row,y in enumerate(range(-30,HEIGHT+90,83)):
            offset=0 if row%2 else 68
            for x in range(-100+offset,WIDTH+100,136):
                shade=int(hash_noise(91,row*19+x//20)*12)
                color=(59+shade,46+shade//2,42+shade//3)
                d.rectangle((x,y,x+130,y+77),fill=color,
                            outline=(31,27,27),width=4)
                d.line((x+15,y+17,x+52,y+13,x+78,y+18),
                       fill=(105,78,62,90),width=2)
        charge=ease((t-21)/2.1)
        fracture=ease((t-21.65)/2.4)
        center=(640,462)
        seal_x=590+50*charge
        pulse=.65+.35*math.sin(t*8)
        glow=Image.new("RGBA",(WIDTH,HEIGHT))
        gd=ImageDraw.Draw(glow)
        gd.ellipse((center[0]-116,center[1]-116,center[0]+116,center[1]+116),
                   fill=(190,105,66,int((25+95*charge)*pulse)))
        glow=glow.filter(ImageFilter.GaussianBlur(30))
        im=Image.alpha_composite(im.convert("RGBA"),glow).convert("RGB")
        d=ImageDraw.Draw(im,"RGBA")
        d.ellipse((center[0]-126,center[1]-126,center[0]+126,center[1]+126),
                  fill=(41,34,32),outline=(132,96,72,210),width=8)
        d.ellipse((center[0]-103,center[1]-103,center[0]+103,center[1]+103),
                  outline=(193,148,103,170),width=4)
        for i in range(8):
            angle=i*math.tau/8
            x=center[0]+math.cos(angle)*113
            y=center[1]+math.sin(angle)*113
            d.polygon([(x,y-8),(x+6,y),(x,y+8),(x-6,y)],
                      fill=(173,126,87,180))
        d.ellipse((seal_x-39,center[1]-39,seal_x+39,center[1]+39),
                  fill=(31,28,28),outline=(222,174,119,245),width=5)
        d.ellipse((seal_x-27,center[1]-27,seal_x+27,center[1]+27),
                  outline=(160,103,70,230),width=3)
        d.polygon([(seal_x,center[1]-22),(seal_x+18,center[1]),
                   (seal_x,center[1]+22),(seal_x-18,center[1])],
                  outline=(232,183,124,245))
        d.ellipse((seal_x-5,center[1]-5,seal_x+5,center[1]+5),
                  fill=(235,188,128,245))
        if show_people:
            ground=690
            lean=14*charge

            def binder(x,face_right):
                direction=1 if face_right else -1
                head_x=x+direction*lean
                d.polygon([(x-34,ground-183),(x+32,ground-183),
                           (x+49,ground-112),(x+53,ground-15),
                           (x+14,ground-4),(x-47,ground-15),
                           (x-43,ground-106)],fill=(16,16,18))
                d.ellipse((head_x-19,ground-243,head_x+18,ground-205),
                          fill=(15,15,17))
                d.polygon([(head_x-18,ground-230),(head_x-23,ground-253),
                           (head_x+5,ground-261),(head_x+20,ground-236),
                           (head_x+10,ground-243)],fill=(15,15,17))
                shoulder=(x+direction*24,ground-165)
                elbow=(x+direction*77,ground-201)
                hand=(seal_x-direction*19,center[1]+5)
                d.line([shoulder,elbow,hand],fill=(17,17,19),width=20,joint="curve")
                d.line((shoulder[0],shoulder[1]-4,elbow[0],elbow[1]-4),
                       fill=(133,99,73),width=3)
                d.ellipse((hand[0]-7,hand[1]-7,hand[0]+7,hand[1]+7),
                          fill=(192,146,101))
                d.line((x-direction*18,ground-151,
                        x-direction*48,ground-101,x-direction*63,ground-54),
                       fill=(16,16,18),width=14,joint="curve")

            binder(456,True)
            binder(824,False)
        # A branching fracture grows outward from the sealed socket.
        for i in range(12):
            angle=i*math.tau/12+.13*math.sin(i*2)
            reach=(70+370*fracture)*(.82+.18*hash_noise(12,i))
            px=-math.sin(angle)
            py=math.cos(angle)
            if fracture>.005:
                points=[
                    center,
                    (center[0]+math.cos(angle)*reach*.24+px*reach*.08*math.sin(i*2.6),
                     center[1]+math.sin(angle)*reach*.24+py*reach*.08*math.sin(i*2.6)),
                    (center[0]+math.cos(angle)*reach*.48-px*reach*.13*math.cos(i*3.2),
                     center[1]+math.sin(angle)*reach*.48-py*reach*.13*math.cos(i*3.2)),
                    (center[0]+math.cos(angle)*reach*.73+px*reach*.07*math.sin(i*1.7+.8),
                     center[1]+math.sin(angle)*reach*.73+py*reach*.07*math.sin(i*1.7+.8)),
                    (center[0]+math.cos(angle)*reach,
                     center[1]+math.sin(angle)*reach),
                ]
                d.line(points,fill=(18,16,16,245),width=8,joint="curve")
                d.line(points,fill=(174,104,72,int(45+150*fracture)),width=3,joint="curve")
                if i%2==0:
                    branch_angle=angle+(.62 if i%4==0 else -.62)
                    branch_start=points[1]
                    branch_end=(branch_start[0]+math.cos(branch_angle)*reach*.28,
                                branch_start[1]+math.sin(branch_angle)*reach*.28)
                    d.line((branch_start,branch_end),fill=(18,16,16,225),width=4)
        dust_count=int(fracture*35)
        for i in range(dust_count):
            x=(center[0]+i*71+int(t*19))%WIDTH
            y=(center[1]+i*43+int(t*31))%HEIGHT
            d.ellipse((x,y,x+2+i%3,y+3+i%3),fill=(201,155,113,135))
        return im

    def city_silhouette(self,draw,t):
        ground=610
        drift=int(t*7)
        draw.rectangle((0,ground,WIDTH,HEIGHT),fill=(25,23,23))
        # Broken facades, roof gaps and exposed beams make this unmistakably a ruin.
        for i in range(18):
            x=(i*91-drift)%1510-115
            width=38+int(hash_noise(33,i)*54)
            height=54+int(hash_noise(41,i)*136)
            top=ground-height
            dark=(34+i%3*3,29+i%3*3,28+i%2*2)
            points=[(x,ground),(x,top+18),(x+width*.18,top+8),
                    (x+width*.34,top+21),(x+width*.53,top-5 if i%3==0 else top+12),
                    (x+width*.69,top+16),(x+width*.82,top-10 if i%4==0 else top+6),
                    (x+width,top+20),(x+width,ground)]
            draw.polygon(points,fill=dark)
            draw.line(points[1:-1],fill=(90,67,55,125),width=2,joint="curve")
            draw.polygon([(x,ground),(x,top+18),(x+width*.18,top+8),
                          (x+width*.23,ground)],fill=(57,44,39))
            # Hollow windows and cracked stone interrupt the facade.
            for row in range(2):
                wy=top+35+row*42
                if wy<ground-18:
                    wx=x+9+(row%2)*18
                    draw.rectangle((wx,wy,wx+11,wy+22),fill=(20,19,19))
                    draw.line((wx-2,wy+23,wx+5,wy+11,wx+13,wy+25),
                              fill=(116,82,63),width=2)
            crack_x=x+width*(.36+.2*hash_noise(59,i))
            draw.line((crack_x,top+19,crack_x-7,top+46,crack_x+3,top+68,
                       crack_x-5,top+92),fill=(23,21,21),width=2)
            if i%3==0:
                # A collapsed lintel hangs off one surviving wall.
                draw.line((x+width*.55,top+34,x+width+28,top+53),
                          fill=(26,23,23),width=8)
                draw.line((x+width*.62,top+31,x+width+21,top+47),
                          fill=(119,85,66),width=2)
            # Rubble mounds collect where the walls gave way.
            mound=[(x-22,ground),(x-8,ground-14),(x+7,ground-8),
                   (x+width*.42,ground-27),(x+width*.68,ground-11),
                   (x+width+18,ground-19),(x+width+31,ground)]
            draw.polygon(mound,fill=(38,32,31))
            for j in range(4):
                bx=x+int(hash_noise(73,i*5+j)*(width+20))-8
                by=ground-4-int(hash_noise(79,i+j*7)*23)
                size=5+j%3*3
                draw.polygon([(bx,by),(bx+size,by-3),(bx+size+4,by+3),
                              (bx+2,by+6)],fill=(72,54,46))
        # A snapped watchtower and its fallen drum lie across the foreground.
        draw.polygon([(365,ground),(402,ground-76),(425,ground-122),
                      (448,ground-79),(482,ground),(450,ground-23),
                      (427,ground-52),(403,ground-20)],fill=(29,26,26))
        draw.line((398,ground-75,435,ground-78,461,ground-48),
                  fill=(122,86,66),width=4)
        draw.ellipse((824,ground-28,918,ground+3),outline=(35,30,29),width=9)
        draw.line((833,ground-11,902,ground-18),fill=(91,66,54),width=4)

    def awakening(self,t):
        im=self.background(t,ember=.55,night=.35)
        d=ImageDraw.Draw(im,"RGBA")
        self.ridge(d,7,487,235,(83,62,54),int(t*4))
        self.ridge(d,12,575,255,(47,38,36),int(t*7))
        self.smoke(im,t,heavy=True)
        reveal=ease((t-26)/1.0)
        tremor=math.sin(t*23)*(1-ease((t-27.35)/.55))*4
        cx=675+tremor
        mist=Image.new("RGBA",(WIDTH,HEIGHT))
        mist_draw=ImageDraw.Draw(mist)
        for i in range(18):
            side=-1 if i%2==0 else 1
            x=cx+side*(285+(i%5)*48)+math.sin(t*.9+i)*24
            y=365+(i*43)%250+math.cos(t*.7+i)*13
            rx=72+(i%3)*22
            ry=28+(i%4)*12
            mist_draw.ellipse((x-rx,y-ry,x+rx,y+ry),
                              fill=(213,193,166,19+(i%4)*4))
        mist=mist.filter(ImageFilter.GaussianBlur(27))
        im.paste(mist,(0,0),mist)
        d=ImageDraw.Draw(im,"RGBA")
        head=615-reveal*475
        shadow=(16,16,18,int(255*reveal))
        # A connected neck, chest, hips, and thighs give the colossus a readable
        # anatomy while the frame and foreground skyline keep its full scale hidden.
        torso=[(cx-118,head+151),(cx-205,head+171),(cx-286,head+213),
               (cx-315,head+290),(cx-271,head+341),(cx-208,head+302),
               (cx-157,head+255),(cx-151,head+397),(cx-181,head+430),
               (cx-130,head+458),(cx+130,head+458),(cx+181,head+430),
               (cx+151,head+397),(cx+157,head+255),
               (cx+208,head+302),(cx+271,head+341),(cx+315,head+290),
               (cx+286,head+213),(cx+205,head+171),(cx+118,head+151)]
        d.polygon(torso,fill=shadow)
        left_arm=[(cx-139,head+176),(cx-255,head+183),(cx-346,head+249),
                  (cx-404,head+298),(cx-430,head+286),(cx-405,head+333),
                  (cx-361,head+350),(cx-291,head+315),(cx-231,head+263),
                  (cx-161,head+252)]
        right_arm=[(2*cx-x,y) for x,y in reversed(left_arm)]
        d.polygon(left_arm,fill=shadow)
        d.polygon(right_arm,fill=shadow)

        # Lower body: a waist plate, separated legs, and knee guards rise from
        # behind the ridge rather than tapering into one featureless wedge.
        pelvis=[(cx-145,head+430),(cx+145,head+430),(cx+185,head+491),
                (cx+80,head+528),(cx+46,head+482),(cx-46,head+482),
                (cx-80,head+528),(cx-185,head+491)]
        d.polygon(pelvis,fill=shadow)
        left_leg=[(cx-155,head+457),(cx-45,head+457),(cx-75,head+563),
                  (cx-110,head+627),(cx-132,HEIGHT+24),(cx-296,HEIGHT+24),
                  (cx-279,head+610),(cx-238,head+534)]
        right_leg=[(2*cx-x,y) for x,y in reversed(left_leg)]
        d.polygon(left_leg,fill=shadow)
        d.polygon(right_leg,fill=shadow)
        for side in (-1,1):
            knee_x=cx+side*185
            knee_y=head+605
            d.polygon([(knee_x-52,knee_y-22),(knee_x,knee_y-39),
                       (knee_x+51,knee_y-20),(knee_x+36,knee_y+23),
                       (knee_x-32,knee_y+28)],fill=(44,36,34,int(245*reveal)))
            d.line((knee_x-34,knee_y-14,knee_x,knee_y-27,knee_x+34,knee_y-13),
                   fill=(151,104,75,int(160*reveal)),width=3,joint="curve")

        # Carved armor follows the chest and belt; no loose decorative strokes.
        chest=[(cx-113,head+230),(cx-66,head+202),(cx,head+217),
               (cx+66,head+202),(cx+113,head+230),(cx+89,head+350),
               (cx,head+390),(cx-89,head+350)]
        d.polygon(chest,fill=(38,32,31,int(245*reveal)),
                  outline=(128,87,64,int(170*reveal)))
        d.polygon([(cx,head+246),(cx+27,head+277),(cx,head+310),(cx-27,head+277)],
                  fill=(156,91,62,int(205*reveal)),outline=(211,164,119,int(180*reveal)))
        # Horns and a partial face stay above the ridge; the second eye opens later.
        d.polygon([(cx-124,head+71),(cx-236,head+8),(cx-287,head-117),
                   (cx-210,head+16),(cx-129,head+105)],fill=shadow)
        d.polygon([(cx+124,head+71),(cx+236,head+8),(cx+287,head-117),
                   (cx+210,head+16),(cx+129,head+105)],fill=shadow)
        face=[(cx-162,head+89),(cx-145,head+14),(cx-95,head-38),
              (cx-28,head-51),(cx+66,head-34),(cx+143,head+18),
              (cx+169,head+91),(cx+139,head+164),(cx+72,head+202),
              (cx-63,head+202),(cx-137,head+157)]
        d.polygon(face,fill=shadow)
        d.line(face+[face[0]],fill=(132,66,49,int(165*reveal)),width=4,joint="curve")

        for i in range(13):
            px=(i*117+int(t*8))%WIDTH
            py=650-((int(t*33)+i*49)%210)
            d.ellipse((px,py,px+2+i%3,py+2+i%3),fill=(219,174,128,int(155*reveal)))
        first_eye=ease((t-26.65)/.55)
        second_eye=ease((t-26.9)/.5)
        for eye_x,opening in ((cx-67,first_eye),(cx+67,second_eye)):
            if opening>.01:
                d.ellipse((eye_x-21*opening,head+91,eye_x+21*opening,head+103),
                          fill=(204,105,72,int(225*opening)))
                d.ellipse((eye_x-4,head+94,eye_x+5,head+100),
                          fill=(252,221,179,int(235*opening)))
        veil=Image.new("RGBA",(WIDTH,HEIGHT))
        veil_draw=ImageDraw.Draw(veil)
        for i in range(18):
            side=-1 if i%2==0 else 1
            x=cx+side*(210+(i%5)*69)+math.sin(t*1.2+i)*28
            y=370+(i*43)%250+math.cos(t*.8+i)*16
            rx=66+(i%3)*25
            ry=25+(i%4)*11
            veil_draw.ellipse((x-rx,y-ry,x+rx,y+ry),
                              fill=(211,194,169,34+(i%3)*9))
        for i in range(4):
            x=cx+math.sin(t*.7+i)*105
            y=545+i*25
            veil_draw.ellipse((x-210,y-42,x+210,y+46),fill=(208,190,166,21))
        veil=veil.filter(ImageFilter.GaussianBlur(25))
        im.paste(veil,(0,0),veil)
        d=ImageDraw.Draw(im,"RGBA")
        # Foreground towers overlap the rising thighs, preserving the scale cue.
        self.city_silhouette(d,t)
        # Repaint the knees and shins in front of the skyline so the lower body
        # is visible instead of disappearing into the city floor.
        alpha=int(230*reveal)
        leg_color=(47,38,35,int(255*reveal))
        d.polygon(left_leg,fill=leg_color)
        d.polygon(right_leg,fill=leg_color)
        for leg in (left_leg,right_leg):
            d.line(leg+[leg[0]],fill=(128,88,67,alpha),width=4,joint="curve")
        belt_y=head+448
        d.polygon([(cx-164,belt_y-11),(cx+164,belt_y-11),
                   (cx+153,belt_y+20),(cx-153,belt_y+20)],
                  fill=(61,45,38,alpha),outline=(164,117,80,alpha))
        d.polygon([(cx,belt_y-10),(cx+18,belt_y+4),(cx,belt_y+19),
                   (cx-18,belt_y+4)],fill=(204,163,112,alpha))
        for side in (-1,1):
            knee_x=cx+side*183
            knee_y=head+520
            plate=[(knee_x-58,knee_y-20),(knee_x,knee_y-38),
                   (knee_x+57,knee_y-18),(knee_x+39,knee_y+28),
                   (knee_x-39,knee_y+28)]
            d.polygon(plate,fill=(48,39,36,alpha),outline=(151,105,76,alpha))
            d.line((knee_x-34,knee_y-12,knee_x,knee_y-27,knee_x+34,knee_y-12),
                   fill=(193,148,103,alpha),width=4,joint="curve")
            hip_x=cx+side*108
            d.line((hip_x,head+485,knee_x,knee_y+5,knee_x+side*17,HEIGHT),
                   fill=(119,82,62,int(150*reveal)),width=3,joint="curve")
        # A continuous shadow between the thighs keeps the two legs distinct.
        d.polygon([(cx-19,head+492),(cx+19,head+492),
                   (cx+67,HEIGHT),(cx-67,HEIGHT)],
                  fill=(35,30,29,int(245*reveal)))

        # Stone pylons hold each chain; links terminate at a wrist cuff and an anchor ring.
        wrists=((cx-418,head+309),(cx+418,head+309))
        anchors=((52,552),(1228,552))
        for ax,ay in anchors:
            d.polygon([(ax-93,HEIGHT),(ax-72,ay+28),(ax-46,ay-22),
                       (ax+45,ay-22),(ax+73,ay+25),(ax+96,HEIGHT)],
                      fill=(54,43,39,int(255*reveal)))
            d.line((ax-73,ay+25,ax-45,ay-20,ax+45,ay-20,ax+74,ay+25),
                   fill=(129,99,77,int(210*reveal)),width=4,joint="curve")
            d.line((ax-32,ay+12,ax-18,ay-5,ax-5,ay+8),
                   fill=(29,26,25,int(230*reveal)),width=3)
        for (wx,wy),(ax,ay) in zip(wrists,anchors):
            alpha=int(255*reveal)
            d.line((ax,ay,wx,wy),fill=(28,25,25,alpha),width=17)
            d.line((ax,ay,wx,wy),fill=(145,108,76,alpha),width=8)
            links=max(8,int(math.hypot(wx-ax,wy-ay)/26))
            for i in range(links+1):
                q=i/links
                lx=ax+(wx-ax)*q
                ly=ay+(wy-ay)*q
                d.ellipse((lx-12,ly-8,lx+12,ly+8),
                          fill=(76,65,57,alpha),outline=(220,185,139,alpha),width=3)
                d.ellipse((lx-5,ly-3,lx+5,ly+3),fill=(30,27,26,alpha))
            d.ellipse((wx-20,wy-17,wx+20,wy+17),fill=(65,54,48,alpha),
                      outline=(236,199,151,alpha),width=5)
            d.ellipse((ax-25,ay-25,ax+25,ay+25),fill=(35,30,29,alpha),
                      outline=(236,199,151,alpha),width=5)
        # Hold a near-silent final silhouette without revealing the creature's action.
        return im

    def title(self,t):
        im=Image.new("RGB",(WIDTH,HEIGHT),(15,14,14))
        impact=math.exp(-((t-28.03)/.12)**2)
        flare=Image.new("RGBA",(WIDTH,HEIGHT))
        flare_draw=ImageDraw.Draw(flare)
        flare_draw.ellipse((535,262,745,472),
                           fill=(210,120,67,int(145*impact)))
        for i in range(20):
            angle=i*math.tau/20
            inner=82+(i%3)*15
            outer=218+(i%4)*19
            flare_draw.line((640+math.cos(angle)*inner,367+math.sin(angle)*inner,
                             640+math.cos(angle)*outer,367+math.sin(angle)*outer),
                            fill=(231,169,105,int(175*impact)),width=3)
        flare=flare.filter(ImageFilter.GaussianBlur(15))
        im=Image.alpha_composite(im.convert("RGBA"),flare).convert("RGB")
        d=ImageDraw.Draw(im,"RGBA")
        # A hand-painted circular sigil emerges behind the lettering.
        a=int(145*ease((t-28.02)/.35)*(1-ease((t-29.65)/.35)))
        d.ellipse((444,171,836,563),outline=(201,151,98,a),width=3)
        d.ellipse((481,208,799,526),outline=(174,132,91,a//2),width=2)
        for i in range(16):
            angle=i*math.tau/16
            x=640+math.cos(angle)*190
            y=367+math.sin(angle)*190
            d.line((640,367,x,y),fill=(174,132,91,a//3),width=2)
        reveal=ease((t-28.08)/.4)*(1-ease((t-29.35)/.55))
        color=(239,220,183,int(255*reveal))
        title="THE AWAKENING"
        subtitle="OF VÆLTHARA"
        box=d.textbbox((0,0),title,font=self.title_font,stroke_width=1)
        title_pos=((WIDTH-(box[2]-box[0]))/2,276)
        subtitle_box=d.textbbox((0,0),subtitle,font=self.title_font,stroke_width=1)
        subtitle_pos=((WIDTH-(subtitle_box[2]-subtitle_box[0]))/2,370)
        glow_text=Image.new("RGBA",(WIDTH,HEIGHT))
        glow_draw=ImageDraw.Draw(glow_text)
        glow_draw.text(title_pos,title,font=self.title_font,
                       fill=(224,139,78,int(150*impact)))
        glow_draw.text(subtitle_pos,subtitle,font=self.title_font,
                       fill=(224,139,78,int(150*impact)))
        glow_text=glow_text.filter(ImageFilter.GaussianBlur(11))
        im=Image.alpha_composite(im.convert("RGBA"),glow_text).convert("RGB")
        d=ImageDraw.Draw(im,"RGBA")
        d.text(title_pos,title,font=self.title_font,fill=color,
               stroke_width=2,stroke_fill=(96,48,36,int(210*reveal)))
        d.text(subtitle_pos,subtitle,font=self.title_font,fill=color,
               stroke_width=2,stroke_fill=(96,48,36,int(210*reveal)))
        d.line((380,476,900,476),fill=(201,151,98,int(190*reveal)),width=3)
        caption="AN ORIGINAL DARK FANTASY COMIC"
        box=d.textbbox((0,0),caption,font=self.subtitle_font)
        d.text(((WIDTH-(box[2]-box[0]))/2,500),caption,font=self.subtitle_font,
               fill=(194,170,132,int(220*reveal)))
        return im

    def promo(self,t):
        im=Image.new("RGBA",(WIDTH,HEIGHT),(0,0,0,255))
        overlay=Image.new("RGBA",(WIDTH,HEIGHT),(0,0,0,0))
        d=ImageDraw.Draw(overlay)
        fade=int(255*ease((t-30)/.45))
        gold=(211,174,116,fade)
        ivory=(242,231,211,fade)

        def centered(text,y,selected_font,fill):
            box=d.textbbox((0,0),text,font=selected_font)
            x=(WIDTH-(box[2]-box[0]))/2
            d.text((x,y),text,font=selected_font,fill=fill)

        centered("COMING 1 JANUARY 2027",82,self.promo_heading_font,gold)
        d.line((390,145,890,145),fill=(156,116,69,fade),width=2)
        centered("THE AWAKENING OF VÆLTHARA",183,self.promo_title_font,ivory)
        centered("OFFICIAL COMIC RELEASE",287,self.promo_subtitle_font,gold)
        d.line((470,344,810,344),fill=(156,116,69,fade),width=2)
        centered("PRICE: ₹79",376,self.promo_body_font,ivory)
        centered("FIRST 10 BOOKINGS:",447,self.promo_subtitle_font,gold)
        centered("ABSOLUTELY FREE.",487,self.promo_emphasis_font,ivory)
        centered("LIMITED FIRST RELEASE.",574,self.promo_body_font,gold)
        return Image.alpha_composite(im,overlay).convert("RGB")

    def draw(self,t):
        if t<5:
            im=self.city(t)
        elif t<10:
            im=self.invasion(t)
        elif t<14:
            im=self.battlefield(t)
        elif t<16:
            im=self.eye(t)
        elif t<18:
            im=self.chain_scene(t)
        elif t<20:
            im=self.duel(t)
        elif t<21:
            im=self.soulmates(t)
        elif t<24:
            im=self.seal_scene(t)
        elif t<26:
            im=self.seal_scene(t,show_people=False)
        elif t<28:
            im=self.awakening(t)
        elif t<30:
            im=self.title(t)
        else:
            im=self.promo(t)
        return self.finish(im,t)

    def finish(self,im,t):
        if t>=30:
            return np.asarray(im,dtype=np.uint8)
        arr=np.asarray(im,dtype=np.float32)
        if t<28:
            if t<5:
                zoom=1.035+.035*ease(t/5)
                pan=-t*6
            elif 18<=t<20:
                local=t-18
                zoom=1.05+.12*(math.exp(-((local-.52)/.13)**2)+math.exp(-((local-1.42)/.13)**2))
                pan=math.sin(local*7)*8
            elif 20<=t<21:
                local=t-20
                zoom=1.045+.035*ease(local)
                pan=-local*3
            elif 21<=t<28:
                zoom=1.08+ease((t-21)/7)*.09
                pan=math.sin(t*22)*2
            else:
                zoom=1.045
                pan=0
            center=(640,440 if 18<=t<20 else 360)
            mat=cv2.getRotationMatrix2D(center,0,zoom)
            mat[0,2]+=pan
            if 18<=t<20:
                mat[1,2]+=math.sin(t*145)*math.exp(-((t-19.05)/.08)**2)*7
            arr=cv2.warpAffine(arr,mat,(WIDTH,HEIGHT),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
        yy,xx=np.ogrid[:HEIGHT,:WIDTH]
        radius=np.sqrt(((xx-WIDTH/2)/(WIDTH*.72))**2+((yy-HEIGHT/2)/(HEIGHT*.75))**2)
        vignette=np.clip(1-np.maximum(radius-.36,0)*.62,.65,1)
        arr*=vignette[...,None]
        lum=arr[...,0]*.2126+arr[...,1]*.7152+arr[...,2]*.0722
        small=cv2.resize(np.uint8(np.clip(lum,0,255)),(WIDTH//2,HEIGHT//2),interpolation=cv2.INTER_AREA)
        edges=cv2.Canny(cv2.GaussianBlur(small,(5,5),1.0),65,145)
        edges=cv2.resize(edges,(WIDTH,HEIGHT),interpolation=cv2.INTER_NEAREST).astype(np.float32)/255
        grain=np.roll(self.grain,int(t*2),axis=1)
        grain=np.repeat(np.repeat(grain,4,axis=0),4,axis=1)[:HEIGHT,:WIDTH]
        lum=(lum+self.paper+self.fiber+grain)*(1-edges*.14)
        lum=np.clip(lum,0,255)
        lum=255*np.power(lum/255,.92)
        lum=np.clip((lum-106)*1.13+116,0,255)
        # Restricted ink/ivory/rust palette, warmed like old lithographic paper.
        ramp=np.clip((lum-75)/115,0,1)
        rust=RUST[0]*(1-ramp*ramp*(3-2*ramp))
        out=np.stack((lum*1.0+rust*.16,lum*.94+rust*.08,lum*.83+rust*.035),axis=-1)
        return np.uint8(np.clip(out,0,255))


def make_soundtrack():
    import imageio_ffmpeg

    rate=48000
    decoded=subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-i",str(MUSIC),
         "-t",str(DURATION),"-f","f32le","-acodec","pcm_f32le",
         "-ar",str(rate),"-ac","2","-"],
        check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
    )
    samples=np.frombuffer(decoded.stdout,dtype="<f4").reshape(-1,2)
    expected=rate*DURATION
    if samples.shape[0]<expected:
        raise ValueError(f"Music track is shorter than {DURATION} seconds: {MUSIC}")
    samples=samples[:expected].copy()
    fade_in=np.minimum(1,np.arange(expected,dtype=np.float32)/(rate*.8))
    fade_out=np.minimum(1,np.arange(expected-1,-1,-1,dtype=np.float32)/(rate*1.2))
    samples*=np.minimum(fade_in,fade_out)[:,None]
    return samples


def write_audio():
    music=make_soundtrack()
    with wave.open(str(AUDIO),"wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(48000)
        wav.writeframes(np.int16(np.clip(music*32767,-32768,32767)).tobytes())


def render():
    painter=TrailerPainter()
    writer=cv2.VideoWriter(str(SILENT),cv2.VideoWriter_fourcc(*"mp4v"),FPS,(WIDTH,HEIGHT))
    if not writer.isOpened():
        raise RuntimeError("OpenCV could not open the video encoder.")
    try:
        for index in range(FRAME_COUNT):
            frame=painter.draw(index/FPS)
            writer.write(cv2.cvtColor(frame,cv2.COLOR_RGB2BGR))
            if index%(FPS*5)==0:
                print(f"Rendered {index}/{FRAME_COUNT} frames ({index/FPS:.1f}s)",flush=True)
    finally:
        writer.release()
    write_audio()
    import imageio_ffmpeg
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    command=[ffmpeg,"-y","-i",str(SILENT),"-i",str(AUDIO),
             "-map","0:v:0","-map","1:a:0","-c:v","libx264","-preset","medium",
             "-crf","19","-pix_fmt","yuv420p","-r",str(FPS),"-c:a","aac",
             "-b:a","192k","-t",str(DURATION),"-movflags","+faststart",str(OUTPUT)]
    subprocess.run(command,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
    SILENT.unlink(missing_ok=True)
    AUDIO.unlink(missing_ok=True)
    print(f"Created {OUTPUT} ({WIDTH}x{HEIGHT}, {FPS}fps, {DURATION}s)",flush=True)


if __name__=="__main__":
    render()
