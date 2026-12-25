"""Standalone data plot of the fixed-prefix budget comparison."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
base = Path(__file__).parent/"runs/phase4"
im = Image.new("RGB",(2100,1080),"white")
d = ImageDraw.Draw(im)
ink = "#142c42"
gray = "#465e73"
def label(x,y,s,size=20,color=ink,bold=False,anchor="lm"):
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans"+("-Bold" if bold else "")+".ttf"
    d.text((2*x,2*y),s,font=ImageFont.truetype(font,2*size),fill=color,anchor=anchor)
def line(x,y,a,b,color,width=1):
    d.line((2*x,2*y,2*a,2*b),fill=color,width=width*2)
def px(value):
    return 390+value*30
label(36,46,"Continuing helps most when a restart has little room",30,bold=True)
label(36,89,"Change in solve rate vs restarting at token 256, in percentage points",20,gray)
for v in [-2,0,5,10,15,20]:
    x = px(v)
    line(x,135,x,412,gray if v==0 else "#dfe6ec",2 if v==0 else 1)
    label(x,438,str(v),16,gray,anchor="mm")
for j,(model,name,color) in enumerate([("goedel","Goedel","#1258a5"),("deepseek","DeepSeek","#a04611")]):
    result = json.loads((base/model/"results.json").read_text())["combined"]
    for i,key in enumerate(["256+256","256+1280"]):
        y = 163+j*153+i*67
        r = result[key]["resume"]
        label(35,y,name,18,color,True)
        label(166,y,("256 left","1,280 left")[i],17,gray)
        x = px(r["change_pp"])
        a,b = map(px,r["ci_pp"])
        line(a,y,b,y,color,3)
        for z in (a,b):
            line(z,y-7,z,y+7,color,2)
        d.ellipse((2*x-13,2*y-13,2*x+13,2*y+13),fill=color)
        label(x,y-20,f'{r["change_pp"]:+.2f}',17,color,True,"mm")
line(35,465,1010,465,"#dfe6ec")
label(35,495,"Same 240 theorems and first attempts in both budgets. Bars show paired 95% bootstrap intervals.",17,gray)
im.save(base/"budget.png")
