from pathlib import Path
import json, copy, uuid, xml.etree.ElementTree as ET
root=Path('powerbi/Phuc_Fare_Layout.Report/definition/pages/e10f07e5c9d62eaddc71')
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def lit(value): return {'expr':{'Literal':{'Value':value}}}
def txt(s): return lit("'"+s.replace("'","''")+"'")
def num(n):return lit(str(n)+'D')
def color(c):return {'solid':{'color':txt(c)}}
def obj(props):return [{'properties':props}]
def pos(v,x,y,w,h,z):
    v['position']={'x':x,'y':y,'width':w,'height':h,'z':z,'tabOrder':z}
def clone(v,name=None):
    v=copy.deepcopy(v);v['name']=name or uuid.uuid4().hex[:20]; return v
def write(v):save(root/'visuals'/v['name']/'visual.json',v)
def container(v,bg='#FFFFFF',border=True,title=None,subtitle=None):
    c={'background':obj({'show':lit('true'),'color':color(bg),'transparency':num(0)}),
       'border':obj({'show':lit('true' if border else 'false'),'color':color('#E2E8F0'),'radius':num(8)})}
    if title:
        c['title']=obj({'show':lit('true'),'text':txt(title),'fontColor':color('#1E293B'),'fontSize':num(12),'fontFamily':txt('Segoe UI Semibold'),'alignment':txt('left')})
    if subtitle:
        c['subTitle']=obj({'show':lit('true'),'text':txt(subtitle),'fontColor':color('#64748B'),'fontSize':num(9),'fontFamily':txt('Segoe UI')})
    v['visual']['visualContainerObjects']=c
    return c
vis={p.parent.name:load(p) for p in root.glob('visuals/*/visual.json')}
assert len(vis)==7, 'Run only against the original seven-visual PBIP (including the native Year dropdown). Layout has already been applied.'
card=vis['501dd5ded5596b6a97d3']; note=vis['aee134998a33c418a5a4']; year=vis['e7d5f72c17153d260c70']
page=load(root/'page.json');page['height']=720;page['width']=1280
page['objects']={'background':obj({'color':color('#F8FAFC'),'transparency':num(0)})}
# Layout from the user's Draw.io source.
wire=ET.parse('deliverables/phase3/dashboard_wireframes_legacy.drawio')
cells={c.get('id'):c for c in wire.findall(".//diagram[@id='p4']//mxCell")}
def rect(k):
    g=cells[str(k)].find('mxGeometry');return tuple(round(float(g.get(v)),2) for v in ('x','y','width','height'))
def textbox(template,text,size,fg,bg=None,bold=True):
    v=clone(template);v['visual']['objects']['general'][0]['properties']['paragraphs']=[{'textRuns':[{'value':text,'textStyle':{'fontFamily':'Segoe UI','fontWeight':'bold' if bold else 'normal','fontSize':str(size)+'pt','color':fg}}]}]
    if bg:container(v,bg,False)
    else:v['visual']['visualContainerObjects']={'background':obj({'show':lit('false')})}
    return v
# Header full width and its left title. Slicers layer on top.
header=textbox(note,' ',10,'#FFFFFF','#1E293B');pos(header,*rect(3),0);write(header)
header_title=textbox(note,cells['4'].get('value'),18,'#FFFFFF',None);pos(header_title,24,18,680,42,1);write(header_title)
# Separate five KPI containers, preserving original measure definitions and projections.
projs=copy.deepcopy(card['visual']['query']['queryState']['Data']['projections'])
for i,projection in enumerate(projs):
    v=clone(card,card['name'] if i==0 else None)
    v['visual']['query']['queryState']['Data']['projections']=[projection]
    x,y,w,h=rect(9+4*i)
    pos(v,x+5,y,w-5,h,10+i*2)
    container(v)
    write(v)
    accent=textbox(note,' ',10,'#F7B731','#F7B731')
    pos(accent,x,y,5,h,11+i*2);write(accent)
# Four existing real visuals. Preserve query, sorting and identifiers.
specs=[
('63318b63b60bd5cb4408',29,30,31),
('31673489d1a04d25d809',56,57,58),
('34cac8ff4400940012c6',79,80,81),
('898ce19c90105ec0e3ca',106,107,108)]
for i,(name,frame,title,subtitle) in enumerate(specs):
    v=vis[name];pos(v,*rect(frame),30+i)
    container(v,title=cells[str(title)].get('value'),subtitle=cells[str(subtitle)].get('value'))
    if frame==56:
        v['filterConfig']['filters'][0]['filter']['Where'][0]['Condition']['Or']['Right']['Contains']['Right']['Literal']['Value']="'-06'"
        # Short labels keep the 6-column matrix readable on a 610 px panel.
        for p,label in zip(v['visual']['query']['queryState']['Values']['projections'],['Revenue ($)','Daily avg ($)','$/trip','Trips','Avg miles']):
            p['displayName']=label
        v['visual']['query']['queryState']['Rows']['projections'][0]['displayName']='Month'
    write(v)
# Slicers: build from a native dropdown sample to retain correct structure.
slicers=[]
for i,(table,col,label) in enumerate([('dim_date','year','Year'),('dim_date','month_name','Month'),('dim_taxi_zone','borough','Borough'),('dim_rate_code','rate_description','Rate')]):
    v=clone(year,year['name'] if i==0 else None)
    projection=v['visual']['query']['queryState']['Values']['projections'][0]
    projection['field']['Column']['Expression']['SourceRef']['Entity']=table
    projection['field']['Column']['Property']=col
    projection['queryRef']=table+'.'+col;projection['nativeQueryRef']=col;projection['displayName']=label
    x,_,w,_=rect(5+i)
    pos(v,x,8,w,56,50+i)
    container(v,border=False)
    v['visual']['objects']['header']=obj({'show':lit('true'),'text':txt(label),'fontColor':color('#1E293B'),'textSize':num(10)})
    write(v);slicers.append(v['name'])
# Month slicer must not mask May-versus-June comparison.
page['visualInteractions']=[{'source':slicers[1],'target':specs[1][0],'type':'NoFilter'}]
# Filter study years; no filters outside the intended period.
page['filterConfig']={'filters':[{'name':uuid.uuid4().hex[:20],'field':{'Column':{'Expression':{'SourceRef':{'Entity':'dim_date'}},'Property':'year'}},'type':'Categorical','filter':{'Version':2,'From':[{'Name':'d','Entity':'dim_date','Type':0}],'Where':[{'Condition':{'In':{'Expressions':[{'Column':{'Expression':{'SourceRef':{'Source':'d'}},'Property':'year'}}],'Values':[[{'Literal':{'Value':'2022L'}}],[{'Literal':{'Value':'2023L'}}]]}}}]}}]}
# Keep actual coverage warning, not the wireframe placeholder.
note['visual']['objects']['general'][0]['properties']['paragraphs']=[{'textRuns':[{'value':'DATA COVERAGE: Jan-May 2022 + 22 June trips | Refresh 2022-2023 before final analysis.','textStyle':{'fontSize':'10pt','fontWeight':'bold','color':'#64748B'}}]}]
note['visual']['visualContainerObjects']={'background':obj({'show':lit('false')})}
pos(note,24,692,1230,24,60);write(note)
save(root/'page.json',page)
print('Created',len(list(root.glob('visuals/*/visual.json'))),'visuals; slicers',slicers)
