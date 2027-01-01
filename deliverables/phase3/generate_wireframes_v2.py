"""Editable Draw.io + matching self-contained approval preview; not measured data."""
from pathlib import Path
import base64
import html
import struct
import xml.etree.ElementTree as ET
from urllib.parse import quote
from generate_wireframes import PAGES

OUT = Path(__file__).parent
BG, INK, MUTED = '#F3F5F8', '#203047', '#65748A'
NAVY, FILTER, FILTER_BORDER = '#182638', '#26374B', '#40536A'
GOLD, WHITE, BORDER, GRID = '#E9AC32', '#FFFFFF', '#DEE5ED', '#E9EDF2'
TEAL, BLUE = '#238D87', '#527FAF'
SAMPLES = [
    ['16.26M', '23.80M', '1.46', '$335.54M', '$20.64', '+8.2%'],
    ['16.26M', '16.26M', '+24.8K', '$335.54M', '$13.58'],
    ['16.26M', '23.80M', '16.26M', '16.26M', '$20.64'],
    ['$335.54M', '16.26M', '$20.64', '23.49%', '13.57'],
]
TITLES = ['Overview & Growth', 'Spatial & Routes', 'Payment, Time & Segments', 'Fare & Revenue Drivers']


class Scene:
    def __init__(self, doc, index, title):
        page = ET.SubElement(doc, 'diagram', id=f'v2p{index}', name=f'{index}. {title}')
        model = ET.SubElement(page, 'mxGraphModel', page='1', pageScale='1', pageWidth='1280', pageHeight='720', grid='1', gridSize='10', background=BG)
        self.root = ET.SubElement(model, 'root')
        ET.SubElement(self.root, 'mxCell', id='0')
        ET.SubElement(self.root, 'mxCell', id='1', parent='0')
        self.count = 1
        self.svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" role="img" aria-label="'+html.escape(title)+' wireframe">']

    def vertex(self, value, x, y, w, h, style):
        self.count += 1
        c = ET.SubElement(self.root, 'mxCell', id=str(self.count), value=value, style=style, vertex='1', parent='1')
        ET.SubElement(c, 'mxGeometry', {'as':'geometry', 'x':str(x), 'y':str(y), 'width':str(w), 'height':str(h)})

    def rect(self, x, y, w, h, fill=WHITE, stroke='none', r=0):
        self.vertex('', x,y,w,h, f'rounded={int(r>0)};absoluteArcSize=1;arcSize={r*2};fillColor={fill};strokeColor={stroke};html=0;')
        self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>')

    def label(self, value, x,y,w,h, size=12, color=INK, bold=False, align='left'):
        self.vertex(value,x,y,w,h, f'text;html=0;whiteSpace=wrap;fillColor=none;strokeColor=none;rounded=0;fontFamily=Segoe UI;fontSize={size};fontColor={color};fontStyle={int(bold)};align={align};verticalAlign=middle;spacing=0;spacingLeft=0;spacingRight=0;')
        tx,anchor = (x,'start') if align=='left' else ((x+w,'end') if align=='right' else (x+w/2,'middle'))
        self.svg.append(f'<text x="{tx}" y="{y+h/2}" dominant-baseline="central" text-anchor="{anchor}" font-size="{size}" font-weight="{600 if bold else 400}" fill="{color}">{html.escape(value)}</text>')

    def line(self, x1,y1,x2,y2,color=GRID,width=1):
        self.count += 1
        c = ET.SubElement(self.root,'mxCell', id=str(self.count), style=f'edgeStyle=none;endArrow=none;startArrow=none;strokeColor={color};strokeWidth={width};', edge='1', parent='1')
        g = ET.SubElement(c,'mxGeometry', {'as':'geometry','relative':'1'})
        ET.SubElement(g,'mxPoint',{'as':'sourcePoint','x':str(x1),'y':str(y1)})
        ET.SubElement(g,'mxPoint',{'as':'targetPoint','x':str(x2),'y':str(y2)})
        self.svg.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" stroke-linecap="round"/>')

    def image(self, x,y,w,h,svg):
        # SVG geometry only, encoded for Draw.io; chart text and other shapes remain editable.
        uri = 'data:image/svg+xml;base64,'+base64.b64encode(svg.encode('utf-8')).decode('ascii')
        drawio_uri='data:image/svg+xml,'+quote(svg,safe='')
        self.vertex('',x,y,w,h,f'shape=image;image={drawio_uri};imageAspect=0;aspect=fixed;strokeColor=none;fillColor=none;')
        self.svg.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="{uri}"/>')

    def legend(self, x,y, items):
        for name,color in items:
            self.rect(x,y+6,8,8,color,r=3)
            self.label(name,x+13,y,110,20,10,MUTED)
            x += 19+len(name)*5.8

    def panel(self, n, title, subtitle):
        x,y = 24+(n%2)*622,196+(n//2)*248
        self.rect(x,y,610,236,WHITE,BORDER,12)
        self.label(title,x+18,y+11,574,22,14,INK,True)
        self.label(subtitle,x+18,y+33,574,19,10.5,MUTED)
        self.line(x+18,y+57,x+592,y+57)
        return x+18,y+65,574,154

    def chart(self,x,y,w,h,kind,labels,series):
        # Lines / columns deliberately unscaled mock values. Actual chart axes are set in Power BI.
        ph=104; l=x+35; r=x+w-20; top=y+6; bottom=top+ph
        for i in range(4):
            yy=top+i*ph/3
            self.line(l,yy,r,yy)
            self.label(['High','','','Low'][i],x,yy-6,30,12,9,MUTED,False,'right')
        slot=(r-l)/len(labels)
        vals=[[.44,.61,.52,.76,.72,.83,.68,.90], [.52,.46,.64,.59,.73,.68,.85,.81], [.30,.36,.33,.41,.39,.45,.41,.49], [.18,.20,.18,.24,.22,.29,.25,.31], [.08,.13,.11,.16,.14,.20,.17,.22]]
        for si,(name,color) in enumerate(series):
            points=[]
            for j,label in enumerate(labels):
                cx=l+(j+.5)*slot; v=vals[si%5][j%8]; yy=bottom-v*ph
                if kind=='combo' and si==0:
                    self.rect(cx-slot*.22,yy,slot*.44,bottom-yy,color,r=2)
                elif kind=='cluster':
                    self.rect(cx+(si-.9)*slot*.25,yy,slot*.22,bottom-yy,color,r=2)
                else:
                    points.append((cx,yy))
                if si==0: self.label(label,cx-slot/2,bottom+4,slot,16,9,MUTED,align='center')
            for a,b in zip(points,points[1:]): self.line(*a,*b,color,2)
        self.legend(x+35,y+133,series)

    def matrix(self,x,y,w,h,columns,rows):
        widths=[w*.28]+[w*.72/(len(columns)-1)]*(len(columns)-1)
        self.rect(x,y,w,26,'#F0F3F7',r=5)
        for i,row in enumerate([columns]+rows):
            yy=y+i*26; xx=x
            if i and i%2==0: self.rect(x,yy,w,26,'#F8FAFC',r=3)
            for j,(value,cw) in enumerate(zip(row,widths)):
                self.label(value,xx+8,yy+2,cw-16,22,10.5,INK if i==0 else MUTED,i==0, 'left' if j==0 else 'right')
                xx+=cw
        self.line(x,y+26,x+w,y+26,BORDER)

    def bars(self,x,y,w,h,labels,stack=False):
        for i,name in enumerate(labels):
            yy=y+5+i*26
            self.label(name,x,yy,134,19,10,MUTED)
            if stack:
                sx=x+142
                for f,c in zip([.62-i*.05,.28+i*.04,.10+i*.01],[GOLD,NAVY,'#B7C4D4']):
                    bw=(w-150)*f; self.rect(sx,yy+3,bw,15,c,r=2); sx+=bw
            else: self.rect(x+142,yy+3,(w-165)*(1-i*.13),15,GOLD,r=3)
        if stack: self.legend(x+142,y+133,[('Card',GOLD),('Cash',NAVY),('Other','#B7C4D4')])

    def heat(self,x,y,w,h,cols,rows):
        colors=['#F8F0D9','#F4D990','#E9AC32','#C78B20','#F1E3B8']
        step=(w-45)/len(cols); rh=min(22,104/len(rows))
        for j,col in enumerate(cols): self.label(col,x+45+j*step,y,step,17,9,MUTED,align='center')
        for i,row in enumerate(rows):
            yy=y+19+i*rh; self.label(row,x,yy,40,rh,9,MUTED)
            for j in range(len(cols)): self.rect(x+45+j*step,yy,step-3,rh-3,colors[(i*3+j*7+i*j)%5],r=2)
        self.legend(x+45,y+129,[('Low',colors[0]),('Medium',colors[2]),('High',colors[3])])

    def close(self): return ''.join(self.svg)+'</svg>'


def map_svg():
    """Read real taxi-zone polygon geometry, but use a neutral schematic fill."""
    raw=(OUT.parents[1]/'data/reference/taxi_zones/taxi_zones.shp').read_bytes()
    xmin,ymin,xmax,ymax=struct.unpack_from('<4d',raw,36)
    scale=min(320/(xmax-xmin),144/(ymax-ymin)); ox=(380-(xmax-xmin)*scale)/2; oy=2
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 380 150">']; offset=100
    while offset+8<len(raw):
        _,length=struct.unpack_from('>2i',raw,offset); buf=raw[offset+8:offset+8+length*2]; offset+=8+length*2
        if len(buf)<44 or struct.unpack_from('<i',buf)[0]!=5: continue
        parts,points=struct.unpack_from('<2i',buf,36); starts=list(struct.unpack_from(f'<{parts}i',buf,44))+[points]
        xy=list(struct.iter_unpack('<2d',buf[44+4*parts:44+4*parts+16*points]))
        d=[]
        for a,b in zip(starts,starts[1:]):
            coords=[(round(ox+(px-xmin)*scale,1),round(oy+(ymax-py)*scale,1)) for px,py in xy[a:b]]
            if coords: d.append('M'+' L'.join(f'{xx},{yy}' for xx,yy in coords)+'Z')
        out.append(f'<path d="{" ".join(d)}" fill="#E4EAF0" stroke="#91A3B6" stroke-width=".45" fill-rule="evenodd"/>')
    return ''.join(out)+'</svg>'


def build():
    doc=ET.Element('mxfile',host='app.diagrams.net',type='device')
    svgs=[]
    months=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug']
    for i,(_,owner,filters,kpis,panels) in enumerate(PAGES):
        s=Scene(doc,i+1,TITLES[i]); s.rect(0,0,1280,720,BG); s.rect(0,0,1280,82,NAVY)
        s.rect(24,18,5,45,GOLD,r=2)
        s.label('NYC YELLOW TAXI  /  ANALYTICS',40,13,590,19,10,'#E4B957',True)
        s.label(TITLES[i],40,31,620,38,23,WHITE,True)
        fw=132; gap=10; start=1256-(len(filters)*fw+(len(filters)-1)*gap)
        for j,f in enumerate(filters):
            x=start+j*(fw+gap)
            s.rect(x,19,fw,44,FILTER,FILTER_BORDER,9)
            s.label(f,x+12,23,fw-30,15,10,'#BAC8D9')
            s.label('All',x+12,38,fw-30,19,13,WHITE,True)
            s.line(x+fw-20,40,x+fw-15,45,'#B7C7DA',1.4); s.line(x+fw-15,45,x+fw-10,40,'#B7C7DA',1.4)
        kw=(1232-(len(kpis)-1)*12)/len(kpis)
        for j,k in enumerate(kpis):
            x=round(24+j*(kw+12),2); w=round(kw,2)
            s.rect(x,98,w,82,WHITE,BORDER,11)
            s.rect(x+14,114,6,6,GOLD,r=3)
            # Remove the oversized callout and use a restrained, consistent unit scale.
            s.label(k,x+26,107,w-36,20,11,MUTED)
            s.label(SAMPLES[i][j],x+14,131,w-28,32,21,INK,True)
        for n,(title,sub,kind) in enumerate(panels):
            x,y,w,h=s.panel(n,title,sub)
            if i==0 and n==0: s.chart(x,y,w,h,'combo',months,[('Trips',GOLD),('Passengers',NAVY)])
            elif i==0 and n==1: s.matrix(x,y,w,h,['Component','Revenue','Share'],[[a,'—','—'] for a in ['Base fare','Tip','Surcharges','Tolls']]); s.label('+ 4 other components · scroll',x,y+132,w,16,10,MUTED)
            elif i==0 and n==2: s.chart(x,y,w,h,'line',months,[('Revenue MoM',GOLD),('Trips MoM',NAVY),('Revenue YoY',TEAL),('Trips YoY',BLUE)])
            elif i==0 and n==3: s.matrix(x,y,w,h,['Month','Revenue','Trips','MoM %','YoY %'],[[a,'—','—','—','—'] for a in ['2022-01','2022-02','2022-03','2022-04']])
            elif i==1 and n==0:
                s.image(x+10,y,380,150,map_svg()); s.label('Map layer',x+403,y+18,165,20,11,INK,True)
                for k,a in enumerate(['Pickup trips','Dropoff trips','Net mobility flow']):
                    s.rect(x+403,y+45+k*27,10,10,GOLD if k==0 else '#D6E1ED',r=3); s.label(a,x+421,y+39+k*27,145,22,11,MUTED)
                s.label('Neutral zone geometry',x+403,y+126,165,17,9,MUTED)
            elif i==1 and n==1: s.matrix(x,y,w,h,['Borough / zone','Pickup','Dropoff','Revenue','Vendor'],[[a,'—','—','—','—'] for a in ['Manhattan','Queens','Brooklyn','Bronx']])
            elif i==1 and n==2: s.bars(x,y,w,h,['Zone A → Zone B','Zone C → Zone D','Zone E → Zone F','Zone G → Zone H','Zone I → Zone J']); s.label('Top 10 · scroll for remaining routes',x,y+137,w,15,10,MUTED)
            elif i==1 and n==3: s.heat(x,y,w,h,[f'{v:02d}' for v in range(0,24,2)],['Jan','Feb','Mar','Apr','May'])
            elif i==2 and n==0: s.bars(x,y,w,h,['Manhattan','Queens','Brooklyn','Bronx','Staten Island'],True)
            elif i==2 and n==1: s.chart(x,y,w,h,'cluster',['00:00','03:00','06:00','09:00','12:00','15:00','18:00','21:00'],[('Pickup',GOLD),('Dropoff',NAVY)])
            elif i==2 and n==2: s.heat(x,y,w,h,['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],['Mon','Tue','Wed','Thu','Fri','Sat','Sun'])
            elif i==2 and n==3: s.matrix(x,y,w,h,['Passenger / rate','Trips','Passengers','$/trip','Avg miles'],[[a,'—','—','—','—'] for a in ['1 passenger','2 passengers','3 passengers','4+ passengers']])
            elif i==3 and n==0: s.chart(x,y,w,h,'combo',['Standard','JFK','Newark','Nassau','Negotiated','Group'],[('Tip ratio %',GOLD),('Speed mph',NAVY)])
            elif i==3 and n==1: s.matrix(x,y,w,h,['Month','Revenue','Daily avg','Trips','$/trip','Miles'],[[a,'—','—','—','—','—'] for a in ['2022-05','2022-06','2023-05','2023-06']])
            elif i==3 and n==2: s.chart(x,y,w,h,'combo',months,[('Trips',GOLD),('Revenue / trip',NAVY)])
            else: s.chart(x,y,w,h,'line',months,[('Base fare',NAVY),('Tip',TEAL),('Surcharges',BLUE),('Tolls','#B7758A'),('Airport fee',GOLD)])
        s.label('DESIGN PREVIEW  ·  Illustrative values and chart shapes only',24,690,1000,20,10,MUTED)
        s.label(f'{i+1} / 4',1150,690,106,20,10,MUTED,align='right')
        svgs.append(s.close())
    ET.indent(doc,space='  ')
    ET.ElementTree(doc).write(OUT/'dashboard_wireframes.drawio',encoding='utf-8',xml_declaration=True)
    cards=''.join(f'<section id="p{i+1}"><h2>{i+1}. {title}</h2>{svg}</section>' for i,(title,svg) in enumerate(zip(TITLES,svgs)))
    nav=''.join(f'<a href="#p{i+1}">{i+1}. {title}</a>' for i,title in enumerate(TITLES))
    (OUT/'dashboard_wireframes_preview.html').write_text('''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>NYC Yellow Taxi | Wireframe V2</title><style>*{box-sizing:border-box}body{margin:0;background:#e9edf3;color:#203047;font:15px "Segoe UI",Arial,sans-serif}header{max-width:1340px;margin:0 auto;padding:25px 30px 12px}h1{font-size:25px;font-weight:600;margin:0 0 7px}p{margin:0;color:#65748a}nav{display:flex;flex-wrap:wrap;gap:10px;margin-top:18px}a{color:#203047;text-decoration:none;font-size:13px;background:white;padding:9px 14px;border:1px solid #dee5ed;border-radius:8px}a:hover{border-color:#e9ac32}main{max-width:1340px;margin:0 auto;padding:0 30px 30px}section{margin:0 0 26px;scroll-margin-top:14px}h2{font-size:14px;font-weight:600;margin:18px 0 9px}svg{display:block;width:100%;height:auto;background:#f3f5f8;border-radius:12px;box-shadow:0 8px 24px #20304719;overflow:hidden;font-family:"Segoe UI",Arial,sans-serif}@media print{header,section h2{display:none}main{padding:0}section{break-after:page;margin:0}svg{border-radius:0;box-shadow:none}}@page{size:landscape;margin:8mm}</style></head><body><header><h1>NYC Yellow Taxi — Wireframe V2</h1><p>Design review · 4 pages · Mock figures, not analytical results</p><nav>'''+nav+'</nav></header><main>'+cards+'</main></body></html>',encoding='utf-8')


if __name__=='__main__': build()
