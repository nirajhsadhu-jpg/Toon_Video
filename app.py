import asyncio
import math
import os
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 720, 1280, 24
DURATION = 30
OUT = Path("output")
FRAMES = OUT / "frames"
OUT.mkdir(exist_ok=True)
FRAMES.mkdir(exist_ok=True)

# Original Hindi comedy story: six scenes, roughly five seconds each.
SCRIPT_SCENES = [
    {
        "narration": "अमेरिका में सब कुछ बड़ा होता है! यहाँ की सड़कें, इमारतें और गाड़ियाँ भी।",
        "caption": "अमेरिका में सब कुछ बड़ा?!",
        "bubble": "इतनी बड़ी सड़क!",
        "place": "CITY",
        "kind": "city",
    },
    {
        "narration": "एक दिन चिंटू अमेरिका पहुँचा और बोला, भाई, ये बर्गर है या पूरा तकिया?",
        "caption": "ये बर्गर है या तकिया?",
        "bubble": "इतना बड़ा बर्गर?!",
        "place": "BURGER SHOP",
        "kind": "burger",
    },
    {
        "narration": "दुकानदार हँसकर बोला, सर, ये तो हमारा छोटा वाला बर्गर है!",
        "caption": "ये तो छोटा वाला है!",
        "bubble": "छोटा?! सच में?",
        "place": "FAST FOOD",
        "kind": "shop",
    },
    {
        "narration": "फिर चिंटू ने कार देखी। उसमें बैठने से पहले ही उसे पार्किंग ढूँढनी पड़ गई।",
        "caption": "पहले पार्किंग ढूँढो!",
        "bubble": "कार कहाँ खत्म होती है?",
        "place": "PARKING",
        "kind": "car",
    },
    {
        "narration": "लेकिन सबसे बड़ी चीज़ थी लोगों की मदद। रास्ता भूलने पर एक अजनबी ने उसे सही रास्ता बताया।",
        "caption": "सबसे बड़ी चीज़: मदद!",
        "bubble": "मैं रास्ता बता देता हूँ!",
        "place": "DOWNTOWN",
        "kind": "help",
    },
    {
        "narration": "चिंटू बोला, वाह! अमेरिका में चीज़ें ही नहीं, दिल भी बड़े हो सकते हैं।",
        "caption": "बड़ा देश, बड़ा दिल ❤️",
        "bubble": "थैंक यू, दोस्त!",
        "place": "THE END",
        "kind": "end",
    },
]

# Locate a Devanagari-capable font installed by setup.sh.
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansDevanagariUI-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansDevanagari-Regular.ttf",
]
BOLD_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansDevanagariUI-Bold.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansDevanagari-Bold.ttf",
]
LATIN = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def find_font(candidates, fallback=LATIN):
    for p in candidates:
        if Path(p).exists():
            return p
    return fallback

DEV = find_font(FONT_CANDIDATES)
DEV_BOLD = find_font(BOLD_CANDIDATES, DEV)

def font(size, bold=False):
    return ImageFont.truetype(DEV_BOLD if bold else DEV, size)

def rounded(draw, box, radius, fill, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

def centered(draw, xy, text, fnt, fill, anchor="mm", stroke_width=0, stroke_fill="#111111"):
    draw.text(xy, text, font=fnt, fill=fill, anchor=anchor,
              stroke_width=stroke_width, stroke_fill=stroke_fill)

def line(draw, pts, fill="#101018", width=9):
    draw.line(pts, fill=fill, width=width, joint="curve")

def character(draw, x, y, scale=1.0, dress=False, pose=0, expression="happy", color="#F5A06B"):
    # Original simple stick-figure character with large comic eyes.
    s = scale
    head_r = int(78*s)
    cx, cy = int(x), int(y)
    # torso / outfit
    if dress:
        draw.polygon([(cx-28*s,cy+head_r+8*s),(cx+28*s,cy+head_r+8*s),
                      (cx+70*s,cy+head_r+220*s),(cx-70*s,cy+head_r+220*s)],
                     fill="#FFE51B", outline="#111018")
        line(draw, [(cx,cy+head_r+25*s),(cx,cy+head_r+205*s)], width=max(3,int(5*s)))
    else:
        rounded(draw, (cx-43*s,cy+head_r+5*s,cx+43*s,cy+head_r+205*s),
                int(22*s), "#68C8C5", "#111018", max(2,int(5*s)))
    # head
    draw.ellipse((cx-head_r,cy-head_r,cx+head_r,cy+head_r), fill=color, outline="#111018", width=max(3,int(6*s)))
    # hair
    if dress:
        draw.ellipse((cx+25*s,cy-head_r-24*s,cx+105*s,cy-5*s), fill="#57301E", outline="#111018", width=max(2,int(4*s)))
        draw.arc((cx-55*s,cy-head_r-8*s,cx+60*s,cy+20*s), 185, 350, fill="#57301E", width=max(5,int(13*s)))
    else:
        draw.arc((cx-70*s,cy-head_r-30*s,cx+65*s,cy+30*s), 185, 355, fill="#63351F", width=max(6,int(15*s)))
        draw.arc((cx-70*s,cy-15*s,cx+70*s,cy+85*s), 5, 175, fill="#63351F", width=max(3,int(7*s)))
    # eyes and expression
    eye_y = cy-12*s
    for ex in (-29, 29):
        draw.ellipse((cx+(ex-19)*s,eye_y-24*s,cx+(ex+19)*s,eye_y+27*s), fill="white", outline="#111018", width=max(2,int(4*s)))
        draw.ellipse((cx+(ex-4)*s,eye_y+2*s,cx+(ex+9)*s,eye_y+18*s), fill="#301A12")
        draw.ellipse((cx+(ex-1)*s,eye_y+3*s,cx+(ex+3)*s,eye_y+8*s), fill="white")
    if expression == "surprised":
        draw.ellipse((cx-17*s,cy+38*s,cx+17*s,cy+68*s), fill="#5B1720", outline="#111018", width=max(2,int(3*s)))
        line(draw,[(cx-44*s,cy-48*s),(cx-15*s,cy-58*s)],width=max(2,int(5*s)))
        line(draw,[(cx+15*s,cy-58*s),(cx+44*s,cy-48*s)],width=max(2,int(5*s)))
    elif expression == "sad":
        draw.arc((cx-25*s,cy+35*s,cx+25*s,cy+78*s), 190, 350, fill="#111018", width=max(3,int(5*s)))
        draw.arc((cx-60*s,cy+15*s,cx-25*s,cy+55*s), 190, 300, fill="#31AEE8", width=max(3,int(5*s)))
    else:
        draw.arc((cx-32*s,cy+22*s,cx+32*s,cy+70*s), 5, 175, fill="#111018", width=max(3,int(5*s)))
    # limbs; poses vary slightly frame-to-frame
    hip_y = cy+head_r+(215 if not dress else 220)*s
    wiggle = math.sin(pose*2*math.pi)*10*s
    line(draw,[(cx-22*s,hip_y),(cx-65*s,hip_y+105*s),(cx-105*s,hip_y+145*s+wiggle)],width=max(3,int(7*s)))
    line(draw,[(cx+22*s,hip_y),(cx+70*s,hip_y+100*s),(cx+110*s,hip_y+140*s-wiggle)],width=max(3,int(7*s)))
    arm_y = cy+head_r+55*s
    line(draw,[(cx-35*s,arm_y),(cx-100*s,arm_y+45*s),(cx-125*s,arm_y+5*s+wiggle)],width=max(3,int(7*s)))
    line(draw,[(cx+35*s,arm_y),(cx+100*s,arm_y+35*s),(cx+125*s,arm_y-5*s-wiggle)],width=max(3,int(7*s)))

def draw_scene(scene, t, idx):
    im = Image.new("RGB", (W,H), "#A8DDF0")
    d = ImageDraw.Draw(im)
    # colourful city backdrop
    d.rectangle((0,0,W,790), fill="#A8DDF0")
    d.rectangle((0,790,W,H), fill="#6E5A83")
    # distant buildings
    buildings = [(0,250,150,790,"#F5B99B"),(160,150,320,790,"#D5C9E7"),
                 (330,310,500,790,"#F4C6A9"),(515,205,720,790,"#B9A6D2")]
    for x1,y1,x2,y2,c in buildings:
        d.rectangle((x1,y1,x2,y2),fill=c,outline="#594C6D",width=5)
        for wx in range(x1+22,x2-15,55):
            for wy in range(y1+55,y2-70,90):
                d.rectangle((wx,wy,wx+30,wy+48),fill="#62577D",outline="#FBE7D6",width=3)
    # ground / road
    d.polygon([(0,800),(720,730),(720,1280),(0,1280)],fill="#82708F")
    d.polygon([(0,930),(720,850),(720,1050),(0,1130)],fill="#A9B9D0")
    d.line([(0,1030),(720,950)],fill="#F7E9D2",width=13)
    # scene-specific prop
    kind = scene["kind"]
    if kind == "city":
        # oversized road sign
        rounded(d,(70,250,650,440),18,"#EAF2F7","#566A7D",8)
        centered(d,(360,345),"WELCOME TO AMERICA",font(35,True),"#60758A")
        d.rectangle((325,440,390,810),fill="#66788A")
    elif kind in ("burger","shop"):
        rounded(d,(130,570,590,830),28,"#F4F0E9","#17151B",8)
        d.rectangle((150,650,570,820),fill="#E44D3C")
        centered(d,(360,710),"BURGER",font(44,True),"white")
        # giant burger
        d.ellipse((230,390,510,590),fill="#D99545",outline="#17151B",width=8)
        d.rectangle((245,485,495,535),fill="#69A844",outline="#17151B",width=5)
        d.rectangle((245,520,495,560),fill="#8B3F26",outline="#17151B",width=5)
        d.arc((230,360,510,535),180,360,fill="#17151B",width=7)
        for sx in (300,365,430):
            d.ellipse((sx,420,sx+10,430),fill="#FFF2C2")
    elif kind == "car":
        d.rounded_rectangle((115,650,620,870),radius=65,fill="#E84C4C",outline="#17151B",width=9)
        d.polygon([(220,650),(300,535),(485,535),(550,650)],fill="#B9E4F1",outline="#17151B")
        for wx in (235,505):
            d.ellipse((wx-45,820,wx+45,910),fill="#252638",outline="#111018",width=8)
            d.ellipse((wx-20,845,wx+20,885),fill="#BFC9D6")
    elif kind == "help":
        d.rectangle((60,620,660,820),fill="#D5E6F0",outline="#66788A",width=7)
        centered(d,(360,700),"CITY MAP",font(48,True),"#43566E")
        line(d,[(160,760),(270,710),(350,750),(490,660),(580,700)],fill="#E35C52",width=10)
    else:
        d.ellipse((230,300,490,560),fill="#F6D76C",outline="#17151B",width=8)
        centered(d,(360,430),"USA",font(90,True),"#344E75")
    # recurring characters: Chintu and helpful local
    bob = math.sin(t*5)*7
    character(d, 245, 590+bob, 0.72, dress=False, pose=t, expression="surprised" if idx in (1,2,3) else "happy")
    if idx >= 4:
        character(d, 505, 600-bob, 0.62, dress=True, pose=t+0.2, expression="happy", color="#B96F4B")
    # yellow headline banner
    rounded(d,(28,35,692,135),12,"#FFE51B","#111018",7)
    centered(d,(360,85),"AMERICA: 30 सेकंड में मज़ेदार कहानी",font(27,True),"#111018")
    # speech bubble
    rounded(d,(60,190,660,300),35,"#FFFFFF","#111018",6)
    centered(d,(360,245),scene["bubble"],font(34,True),"#111018")
    # bottom subtitle panel
    rounded(d,(25,1080,695,1225),22,"#151522","#FFFFFF",4)
    centered(d,(360,1150),scene["caption"],font(42,True),"#FFFFFF")
    centered(d,(360,1250),f"SCENE {idx+1}/6  •  {scene['place']}",font(20,True),"#FDEB83")
    return im

async def make_voice():
    text = " ".join(s["narration"] for s in SCRIPT_SCENES)
    try:
        import edge_tts
        communicate = edge_tts.Communicate(text, "hi-IN-SwaraNeural", rate="+8%", volume="+0%")
        await communicate.save(str(OUT / "hindi_voice.mp3"))
        print("Hindi narration generated.")
        return True
    except Exception as e:
        print("Hindi voice generation unavailable:", e)
        return False

def make_music(path, seconds=30):
    sr = 44100
    n = int(sr*seconds)
    t = np.arange(n)/sr
    # Original, gentle upbeat plucked-note pattern (not a commercial song).
    notes = [261.63,329.63,392.00,329.63,293.66,349.23,440.00,349.23]
    beat = 0.375
    phase = np.zeros(n)
    for i, start in enumerate(np.arange(0, seconds, beat)):
        f = notes[i % len(notes)]
        a = int(start*sr); b = min(n, int((start+beat)*sr))
        tt = np.arange(b-a)/sr
        env = np.exp(-tt*4.5)
        tone = (np.sin(2*np.pi*f*tt)+0.35*np.sin(2*np.pi*2*f*tt))*env
        phase[a:b] += tone*0.12
    # soft pulse underneath
    phase += 0.025*np.sin(2*np.pi*110*t)*(0.5+0.5*np.sin(2*np.pi*2*t))
    phase = np.clip(phase,-0.8,0.8)
    audio = (phase*32767).astype(np.int16)
    with wave.open(str(path),"wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(audio.tobytes())

def main():
    print("Creating 30-second Hindi cartoon frames...")
    for frame in range(FPS*DURATION):
        sec = frame/FPS
        idx = min(5, int(sec/5))
        local_t = sec - idx*5
        img = draw_scene(SCRIPT_SCENES[idx], local_t, idx)
        # brief fade between scenes
        fade = min(1.0, local_t/0.22, (5-local_t)/0.22)
        if fade < 1:
            overlay = Image.new("RGB",(W,H),"black")
            img = Image.blend(overlay,img,max(0,fade))
        img.save(FRAMES/f"frame_{frame:04d}.jpg",quality=88)
        if frame % 120 == 0:
            print(f"Rendered {frame}/{FPS*DURATION} frames")
    print("Frames complete.")

    voice_ok = asyncio.run(make_voice())
    music_path = OUT/"original_music.wav"
    make_music(music_path)

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("FFmpeg missing. Run ./setup.sh first.")
    video = OUT/"silent_video.mp4"
    subprocess.run([
        ffmpeg,"-y","-framerate",str(FPS),"-i",str(FRAMES/"frame_%04d.jpg"),
        "-c:v","libx264","-pix_fmt","yuv420p","-preset","veryfast","-crf","20",
        "-t",str(DURATION),str(video)
    ],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

    if voice_ok:
        subprocess.run([
            ffmpeg,"-y","-i",str(video),"-i",str(OUT/"hindi_voice.mp3"),"-i",str(music_path),
            "-filter_complex","[1:a]volume=1.0,apad,atrim=0:30[v];[2:a]volume=0.13,atrim=0:30[m];[v][m]amix=inputs=2:duration=longest[a]",
            "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","160k","-t","30",
            str(OUT/"america_hindi_short.mp4")
        ],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    else:
        subprocess.run([
            ffmpeg,"-y","-i",str(video),"-i",str(music_path),"-map","0:v","-map","1:a",
            "-c:v","copy","-c:a","aac","-t","30",str(OUT/"america_hindi_short.mp4")
        ],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    print("\\nDONE: output/america_hindi_short.mp4")
    print("Upload this MP4 as a YouTube Short. The generated narration is Hindi.")

if __name__ == "__main__":
    main()
