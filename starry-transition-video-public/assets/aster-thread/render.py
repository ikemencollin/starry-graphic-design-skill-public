"""TIDEGLASS concert opener. 360 frames at 30 Hz, GLSL 330 and stereo audio."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys, subprocess, argparse, shutil, json
import moderngl as gl
from PIL import Image, ImageDraw, ImageFont
BASE=Path(__file__).resolve().parent
W,H=1920,1080
ROMAN="BodoniModa-VariableFont_opsz,wght.ttf"
ITALIC="BodoniModa-Italic-VariableFont_opsz,wght.ttf"
SANS="Inter-Medium.ttf"
def letter_masks(cfg,args):
    # Each separate mask is positioned by the bounds of the visible glyphs.
    S=3
    def textmask(text,fontfile,sz,spacing=0,weight=520):
        face=ImageFont.truetype(str(fontfile),sz*S)
        if Path(fontfile).name in (ROMAN,ITALIC):
            face.set_variation_by_axes([weight,22])
        strings=list(text) if spacing else [text]
        step=[face.getlength(s)+spacing*S for s in strings]
        m=Image.new("L",(int(sum(step))+sz*3*S,sz*4*S))
        pen=ImageDraw.Draw(m)
        x=sz*S
        for txt,delta in zip(strings,step):
            pen.text((x,sz*S*2),txt,255,font=face,anchor="ls")
            x+=delta
        bounds=m.getbbox()
        if not bounds: raise ValueError("Missing lettering")
        return (m.crop(bounds),sz*S*2-bounds[1])
    def line(canvas,chunks,x,y,w,h,gap=0):
        base=max(b for _,b in chunks)
        below=max(a.height-b for a,b in chunks)
        m=Image.new("L",(sum(a.width for a,b in chunks)+(len(chunks)-1)*gap*S,base+below))
        px=0
        for a,b in chunks:
            m.paste(a,(px,base-b))
            px+=a.width+gap*S
        sc=min(w/m.width,h/m.height,1/S)
        m=m.resize((round(m.width*sc),round(m.height*sc)),Image.Resampling.LANCZOS)
        canvas.paste(m,(x-m.width//2,y-m.height//2))
    subtitle,second,band=[Image.new("L",(W,H)) for _ in range(3)]
    line(subtitle,[textmask(cfg['event'],args.sans,40,9)],960,835,745,35)
    line(second,[textmask('NEXT ARTIST',args.roman,176,10,585)],960,527,1180,160)
    line(second,[textmask(cfg['act'],args.sans,56,10)],960,693,105,48)
    head,_,last=cfg['artist'].strip().partition(' ')
    parts=[textmask(head,args.italic,162,0,605)]
    if last: parts.append(textmask(last,args.roman,162,0,605))
    line(band,parts,960,876,798,92,33)
    return Image.merge("RGB",[subtitle,second,band])

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config",type=Path,default=BASE/'show.json')
    ap.add_argument("--out",type=Path,default=Path("TS01-Aster Thread.mp4"))
    ap.add_argument("--roman",default=ROMAN)
    ap.add_argument("--italic",default=ITALIC)
    ap.add_argument("--sans",default=SANS)
    ap.add_argument("--egl",action="store_true")
    ap.add_argument("--frames",type=int,nargs='+',help="Write proof frames to the output directory instead of a video.")
    ap.add_argument("--force",action="store_true")
    ap.add_argument("--no-watermark",action="store_true",
                    help="Skip the default B+D source mark on the public MP4. Proof frames are always clean.")
    args=ap.parse_args()
    cfg=json.loads(args.config.read_text('utf-8-sig'))
    root=args.config.resolve().parent/'assets'
    if not args.frames and args.out.exists() and not args.force:ap.error("Please choose a new path or use --force.")
    if not args.frames and args.out.suffix.lower()!='.mp4':ap.error("Output must be MP4")
    if args.frames and any(i<0 or i>=360 for i in args.frames):ap.error("Frames must be between 0 and 359")
    if not args.frames and not shutil.which("ffmpeg"):ap.error("FFmpeg is required on PATH")
    if not 1.0<=cfg['crop_zoom']<=3.0 or not all(0<=z<=1 for z in cfg['crop_focus']):ap.error('Invalid crop parameters')
    ctx=gl.create_standalone_context(require=330,**({'backend':'egl'} if args.egl else {}))
    program=ctx.program(vertex_shader="""#version 330
    void main(){vec2 p=vec2(gl_VertexID==1 ? 3.0 : -1.0,gl_VertexID==2 ? 3.0 : -1.0); gl_Position=vec4(p,0.,1.);}
    """,fragment_shader=(BASE/'glass.frag').read_text('utf8'))
    canvas=ctx.simple_framebuffer((W,H),components=4)
    canvas.use()
    vao=ctx.vertex_array(program,[])
    textures=[]
    def attach(name,im):
        tex=ctx.texture(im.size,len(im.getbands()),im.tobytes())
        tex.repeat_x=tex.repeat_y=False
        tex.build_mipmaps()
        tex.filter=(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR)
        textures.append(tex)
        program[name].value=len(textures)-1
    attach('ink',letter_masks(cfg,args))
    for name,slot in [('portrait','photo'),('badge','title'),('border','frame'),('plaque','plate')]:
        with Image.open(root/cfg[slot]) as im:
            attach(name,im.convert('RGB' if name=='portrait' else 'RGBA'))
    for j,tex in enumerate(textures):tex.use(location=j)
    program['focus'].value=tuple(cfg['crop_focus'])
    program['cropZoom'].value=cfg['crop_zoom']
    def render(i):
        program['frame'].value=float(i)
        vao.render(vertices=3)
        return canvas.read(components=3,alignment=1)
    if args.frames:
        args.out.mkdir(parents=True,exist_ok=True)
        for i in args.frames:
            dest=args.out/f'f{i:03}.png'
            if not args.force and dest.exists():ap.error("Frame exists")
            Image.frombytes("RGB",(W,H),render(i)).save(dest)
        return
    cmd=['ffmpeg','-hide_banner','-v','error','-y' if args.force else '-n','-f','rawvideo','-pix_fmt','rgb24',
         '-s','1920x1080','-framerate','30','-i','pipe:0','-i',str(root/cfg['music']),
         '-map','0:v','-map','1:a:0','-map_metadata','-1','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
         '-af','atrim=duration=12,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.004,afade=t=out:st=11.84:d=0.16',
         '-c:v','libx264','-crf','15','-threads','6','-preset','medium','-colorspace','bt709','-color_trc','bt709','-color_primaries','bt709',
         '-c:a','aac','-ar','48000','-ac','2','-b:a','320k','-movflags','+faststart',str(args.out)]
    # Embed B before encoding so neither video nor audio needs a second encode.
    if not args.no_watermark:
        scripts=BASE.parent.parent/'scripts'
        if not (scripts/'origin_mark.py').is_file():
            ap.error("Keep the public skill folder together, or use --no-watermark for a clean export.")
        sys.path.insert(0,str(scripts))
        import numpy as np
        from origin_mark import mark_frame, finish_marked
        print("Public export: B + D source mark enabled. Use --no-watermark to opt out.",flush=True)
    with TemporaryDirectory(dir=args.out.parent) as stage:
        tmp=Path(stage)/"render.mp4"
        cmd[-1]=str(tmp)
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
            for i in range(360):
                pixels=render(i)
                if not args.no_watermark:
                    rgb=np.frombuffer(pixels,dtype=np.uint8).reshape(H,W,3)
                    pixels=mark_frame(rgb[:,:,::-1])[:,:,::-1].tobytes()
                p.stdin.write(pixels)
                if i%60==59: print(i+1,flush=True)
            p.stdin.close()
            if p.wait():sys.exit('FFmpeg failed')
        if not args.no_watermark:
            print(json.dumps(finish_marked(tmp,args.out,overwrite=args.force),ensure_ascii=False))
        elif args.force:
            tmp.replace(args.out)
        else:
            import os
            if os.name=="nt": tmp.rename(args.out)
            else: os.link(tmp,args.out)
if __name__=='__main__':main()
