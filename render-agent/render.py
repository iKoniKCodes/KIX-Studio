"""KIX Studio render agent. Run on an owner-controlled PC. No paid API calls."""
import os, sys, time, json, getpass, hashlib, subprocess, tempfile, shutil, urllib.request, urllib.parse
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
BASE="https://kix-studio.02-ikonik.workers.dev"
LOGO_URL="https://raw.githubusercontent.com/iKoniKCodes/kix-beta/kix-development/assets/kix-wordmark-cream.png"
LOGO_SHA="f197be08dd6a366e459fb0374377e0fa7eb6c390"
KEY=os.environ.get("KIX_STUDIO_KEY") or getpass.getpass("Studio owner key (not stored): ")
def request(path, data=None, mime="application/json"):
    headers={"Authorization":"Bearer "+KEY,"Origin":BASE}
    if data is not None:
        headers["Content-Type"]=mime
        if mime=="application/json": data=json.dumps(data).encode()
    with urllib.request.urlopen(urllib.request.Request(BASE+path,data=data,headers=headers),timeout=90) as r:
        return r.read()
def api(path,body=None):
    return json.loads(request("/api/auto/"+path,body))
def logo():
    with urllib.request.urlopen(LOGO_URL,timeout=30) as r: b=r.read(1000000)
    if hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()!=LOGO_SHA:
        raise RuntimeError("Official logo changed; verify before production")
    import io
    return Image.open(io.BytesIO(b)).convert("RGBA")
def font(size):
    for name in ["C:/Windows/Fonts/arialbd.ttf","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf","/System/Library/Fonts/Supplemental/Arial Bold.ttf"]:
        if Path(name).exists(): return ImageFont.truetype(name,size)
    raise RuntimeError("Install Arial or DejaVu Sans Bold")
def wrap(draw,text,f,width):
    lines=[]; line=""
    for word in text.split():
        trial=(line+" "+word).strip()
        if draw.textlength(trial,font=f)>width and line: lines.append(line); line=word
        else: line=trial
    return lines+[line]
def render(job,mark,folder):
    import io
    raw=request("/api/memory/image?id="+job["source_id"])
    source=Image.open(io.BytesIO(raw)); source.load(); source=ImageOps.exif_transpose(source).convert("RGB")
    if min(source.size)<500: raise RuntimeError("Source resolution below 500 pixels")
    w,h=1080,1920
    frame=Image.new("RGB",(w,h),"#101113"); d=ImageDraw.Draw(frame)
    d.rectangle((64,180,1016,188),fill="#FF591E")
    d.text((64,220),"THE KIX EXPERIENCE",font=font(35),fill="#F6F3EB")
    im=ImageOps.contain(source,(952,1050),Image.Resampling.LANCZOS)
    frame.paste(im,((w-im.width)//2,310+(1050-im.height)//2))
    d.rectangle((64,1400,1016,1406),fill="#FF591E")
    y=1450
    for line in wrap(d,job["hook"],font(62),952):
        d.text((64,y),line,font=font(62),fill="#F6F3EB"); y+=76
    if y>1680: raise RuntimeError("Caption overflow")
    d.text((64,1700),"UPCOMING SNEAKER RESTORATION MARKETPLACE",font=font(25),fill="#F6F3EB")
    frame.save(folder/"hero.png")
    end=Image.new("RGB",(w,h),"#101113"); e=ImageDraw.Draw(end)
    m=ImageOps.contain(mark,(680,300),Image.Resampling.LANCZOS)
    end.paste(m,((w-m.width)//2,550),m)
    for y,t,sz,c in [(980,"GET IN BEFORE",85,"#F6F3EB"),(1080,"THE DROP.",105,"#FF591E"),(1280,"JOIN THE WAITLIST",48,"#F6F3EB"),(1380,"COMING TO iOS & ANDROID",32,"#F6F3EB")]:
        f=font(sz); e.text(((w-e.textlength(t,font=f))/2,y),t,font=f,fill=c)
    end.save(folder/"end.png")
    out=folder/"output.mp4"
    # Slow whole-frame motion preserves the source. Silent review cut, no licensed music assumed.
    mode=sum(ord(c) for c in job["template"])%3
    z=["1+0.00008*on","1.025-0.00007*on","1.012"][mode]
    vf="[0:v]scale=2160:3840,zoompan=z='"+z+"':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=300:s=1080x1920:fps=30,setsar=1[a];[1:v]scale=1080:1920,fps=30,trim=duration=5,setsar=1[b];[a][b]concat=n=2:v=1:a=0,format=yuv420p[v]"
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-i",str(folder/"hero.png"),"-loop","1","-framerate","30","-i",str(folder/"end.png"),"-filter_complex",vf,"-map","[v]","-t","15","-c:v","libx264","-preset","fast","-crf","20","-movflags","+faststart",str(out)],check=True,timeout=300)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(out)],timeout=30))
    v=next(s for s in probe["streams"] if s["codec_type"]=="video")
    if (v["width"],v["height"])!=(1080,1920) or not 14.8<=float(probe["format"]["duration"])<=15.2 or out.stat().st_size>50000000: raise RuntimeError("Output failed format QA")
    return out
def main():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"): raise RuntimeError("Install FFmpeg and add it to PATH")
    mark=logo()
    while True:
        job=api("claim",{}).get("job")
        if not job:
            if "--once" in sys.argv: return
            time.sleep(120); continue
        try:
            with tempfile.TemporaryDirectory() as tmp:
                out=render(job,mark,Path(tmp))
                q=urllib.parse.urlencode({"name":job["title"]+" "+job["id"]+".mp4","feature":"Auto production"})
                result=json.loads(request("/api/production/upload?"+q,out.read_bytes(),"video/mp4"))
                api("finish",{"id":job["id"],"lease":job["lease"],"outputId":result["id"]})
                print("Ready for review:",job["title"],flush=True)
        except Exception as e:
            api("finish",{"id":job["id"],"lease":job["lease"],"error":str(e)[:400]})
            print("Failed:",job["title"],type(e).__name__,flush=True)
if __name__=="__main__": main()
