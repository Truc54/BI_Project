"""Follow-up fixes to the native V2 report. Run after saving/closing the PBIP in Desktop."""
from pathlib import Path
import json, copy
from apply_wireframes_v2 import read, save, txt, num, color, boolean, field, c, obj, PAGES_DIR, GOLD, INK, WHITE, MUTED

def patch():
    visuals={}
    heatmaps=[]
    for f in PAGES_DIR.glob('*/visuals/*/visual.json'):
        v=read(f); o=v['visual']; pos=v['position']
        title=o.get('visualContainerObjects',{}).get('title',[])
        if title:
            name=title[0]['properties']['text']['expr']['Literal']['Value'].strip("'")
            visuals[name]=(f,v)
        if o['visualType']=='textbox' and pos['width']==6 and pos['height']==6:
            # Native text renders a small gold glyph instead of tiny empty textbox chrome.
            pos['x']-=6;pos['y']-=8;pos['width']=17;pos['height']=20
            o['objects']['general'][0]['properties']['paragraphs']=[{'textRuns':[{'value':'●','textStyle':{'fontFamily':'Segoe UI','fontSize':'7pt','color':GOLD}}]}]
            o['visualContainerObjects']={'background':obj({'show':boolean(False)})}
            save(f,v)
    f,v=visuals['C1. Trips and passengers'];q=v['visual']['query']
    q['queryState']['Category']['projections']=[c('dim_date','year_month','Month')]
    q['sortDefinition']={'sort':[{'field':field('dim_date','year_month'),'direction':'Ascending'}]}
    v['visual']['visualContainerObjects']['subTitle'][0]['properties']['text']=txt('Combo | month, trips and reported passengers')
    save(f,v)
    # Copy the actual native conditional-formatting object if Desktop generated one.
    f,v=visuals['C4. Weekday and month patterns']; o=v['visual'].get('objects',{})
    gradients=[]
    for key,arr in o.items():
        for item in arr:
            if 'backColor' in item.get('properties',{}) and 'FillRule' in json.dumps(item) and key=='values': gradients.append((key,item))
    if gradients:
        targetf,target=visuals['E5b. Hourly intensity / C2. Revenue']; targeto=target['visual'].setdefault('objects',{})
        def recolor(x):
            if isinstance(x,dict):
                for k,y in x.items():
                    if k=='linearGradient2':
                        for edge,c in [('min','#FFF7E4'),('max',GOLD)]:
                            y[edge]['color']={'Literal':{'Value':"'"+c+"'"}}
                    else: recolor(y)
            elif isinstance(x,list):
                for y in x: recolor(y)
        for key,item in gradients:
            recolor(item)
            new=json.loads(json.dumps(item).replace('Pickup Trips','Hourly Revenue'))
            targeto[key]=[i for i in targeto.get(key,[]) if not i.get('selector')] + [new]; o[key]=[i for i in o[key] if not i.get('selector') or 'backColor' in i.get('properties',{})];print('Native heatmap style',key)
        save(f,v);save(targetf,target)
    else:
        # Do not assert heatmap formatting if native configuration could not be observed.
        for title in ['C4. Weekday and month patterns','E5b. Hourly intensity / C2. Revenue']:
            f,v=visuals[title];v['visual']['visualContainerObjects']['subTitle'][0]['properties']['text']=txt('Matrix | '+('weekday x month, pickup trips' if title.startswith('C4') else 'month x hour, hourly revenue'))
            save(f,v)
    f,v=visuals['C7. Directed routes — ranked']; v['visual']['visualContainerObjects']['subTitle'][0]['properties']['text']=txt('Valid O-D routes | Top 10 by trips');save(f,v)
    themefile=next((PAGES_DIR.parent.parent/'StaticResources/RegisteredResources').glob('*.json')); theme=read(themefile);theme['background']=WHITE;save(themefile,theme)
    print('V2 post-render refinements applied.')

if __name__=='__main__': patch()
