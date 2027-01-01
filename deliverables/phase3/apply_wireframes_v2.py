"""Build V2 native report on a separate PBIP, preserving the model/cache and source report."""
from pathlib import Path
import copy, json, shutil, uuid, re
from generate_wireframes import PAGES
from generate_wireframes_v2 import TITLES, BG, INK, MUTED, NAVY, FILTER, FILTER_BORDER, GOLD, WHITE, BORDER, TEAL, BLUE

ROOT=Path(__file__).resolve().parents[2]
POWER=ROOT/'powerbi'
SRC='Phuc_Fare_Layout'; DST='Phuc_Dashboard_V2'
SOURCE=POWER/(SRC+'.Report')
REPORT=POWER/(DST+'.Report')
MODEL=POWER/(DST+'.SemanticModel')
PAGES_DIR=REPORT/'definition/pages'
PAGE4='e10f07e5c9d62eaddc71'

def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def named(): return uuid.uuid4().hex[:20]
def lit(v): return {'expr':{'Literal':{'Value':v}}}
def txt(v): return lit("'"+v.replace("'","''")+"'")
def num(v): return lit(str(v)+'D')
def boolean(v): return lit('true' if v else 'false')
def color(v): return {'solid':{'color':txt(v)}}
def obj(props,selector=None):
    res={'properties':props}
    if selector: res['selector']=selector
    return [res]
def field(table,col,kind='Column'):
    return {kind:{'Expression':{'SourceRef':{'Entity':table}},'Property':col}}
def project(table,col,label=None,kind='Column'):
    p={'field':field(table,col,kind),'queryRef':table+'.'+col,'nativeQueryRef':col}
    if kind=='Column': p['active']=True
    if label: p['displayName']=label
    return p
def m(col,label=None): return project('_Measures',col,label,'Measure')
def c(table,col,label=None): return project(table,col,label)
def role(ps): return {'projections':ps}
def position(v,x,y,w,h,z): v['position']={'x':round(x,2),'y':y,'width':round(w,2),'height':h,'z':z,'tabOrder':z}
def clone(v,keep=False):
    v=copy.deepcopy(v)
    if not keep: v['name']=named()
    return v
def container(v,bg=WHITE,border=True,radius=12,title=None,sub=None,stroke=BORDER):
    o={'background':obj({'show':boolean(True),'color':color(bg),'transparency':num(0)}),
       'border':obj({'show':boolean(border),'color':color(stroke),'radius':num(radius)})}
    if title:
        o['title']=obj({'show':boolean(True),'text':txt(title),'fontColor':color(INK),'fontSize':num(11),'fontFamily':txt('Segoe UI Semibold'),'alignment':txt('left')})
    if sub:
        o['subTitle']=obj({'show':boolean(True),'text':txt(sub),'fontColor':color(MUTED),'fontSize':num(9),'fontFamily':txt('Segoe UI')})
    v['visual']['visualContainerObjects']=o
    return o

def visual(vtype,query,sort=None):
    v={'$schema':TEMPLATES['cardVisual']['$schema'],'name':named(), 'visual':{'visualType':vtype,'query':{'queryState':{k:role(v) for k,v in query.items()}},'drillFilterOtherVisuals':True}}
    if sort: v['visual']['query']['sortDefinition']={'sort':[{'field':sort[0]['field'],'direction':sort[1]}]}
    return v

def textbox(text,size,fg,bg=None,bold=False,radius=0):
    v=clone(TEMPLATES['textbox']); v.pop('filterConfig',None)
    v['visual']['objects']={'general':obj({'paragraphs':[{'textRuns':[{'value':text,'textStyle':{'fontFamily':'Segoe UI','fontWeight':'bold' if bold else 'normal','fontSize':str(size)+'pt','color':fg}}]}]})}
    if bg: container(v,bg,False,radius)
    else: v['visual']['visualContainerObjects']={'background':obj({'show':boolean(False)})}
    return v

def build_card(measure):
    v=visual('cardVisual',{'Data':[m(measure)]})
    container(v,WHITE,True,11)
    sel={'id':'default'}
    v['visual']['objects']={
        'value':obj({'fontSize':num(17),'fontFamily':txt('Segoe UI Semibold'),'fontColor':color(INK)},sel),
        'label':obj({'fontSize':num(9),'fontFamily':txt('Segoe UI'),'fontColor':color(MUTED),'position':txt('aboveValue')},sel),
        'padding':obj({'paddingIndividual':boolean(True),'topMargin':num(10),'leftMargin':num(20),'rightMargin':num(12),'bottomMargin':num(10)},sel),
        'borderCustom':obj({'show':boolean(False)},sel), 'outline':obj({'show':boolean(False)},sel),
        'shapeCustomRectangle':obj({'tileShape':txt('rectangleRoundedByPixel'),'rectangleRoundedCurve':num(11)},sel),
        'spacing':obj({'verticalSpacing':num(4)},sel)}
    return v

def slicer(table,col,label):
    v=visual('slicer',{'Values':[c(table,col,label)]})
    container(v,FILTER,True,9,stroke=FILTER_BORDER)
    v['visual']['objects']={
      'data':obj({'mode':txt('Dropdown')}),
      'header':obj({'show':boolean(True),'text':txt(label),'fontColor':color('#BAC8D9'),'textSize':num(9),'background':color(FILTER)}),
      'items':obj({'fontColor':color(WHITE),'background':color(FILTER),'textSize':num(10),'padding':num(2),'accessibilityContrastProperties':boolean(False)}),
      'dropdown':obj({'borderColor':color(FILTER),'borderRadius':num(9),'accentBarShow':boolean(False),'backgroundColor':color(FILTER),'fontColor':color(WHITE)}),
      'general':obj({'outlineColor':color(FILTER)})}
    return v

def page_filter():
    return {'filters':[{'name':named(),'field':field('dim_date','year'),'type':'Categorical', 'filter':{'Version':2,'From':[{'Name':'d','Entity':'dim_date','Type':0}], 'Where':[{'Condition':{'In':{'Expressions':[{'Column':{'Expression':{'SourceRef':{'Source':'d'}},'Property':'year'}}],'Values':[[{'Literal':{'Value':'2022L'}}],[{'Literal':{'Value':'2023L'}}]]}}}]}}]}

def bool_filter(table,column,value):
    return {'name':named(),'field':field(table,column),'type':'Categorical','filter':{'Version':2,'From':[{'Name':'t','Entity':table,'Type':0}],'Where':[{'Condition':{'In':{'Expressions':[{'Column':{'Expression':{'SourceRef':{'Source':'t'}},'Property':column}}],'Values':[[{'Literal':{'Value':'true' if value else 'false'}}]]}}}]}}

def matrix(rows,values,cols=None):
    v=visual('pivotTable',{'Rows':rows,'Values':values,**({'Columns':cols} if cols else {})})
    v['visual']['objects']={'subTotals':obj({'rowSubtotals':boolean(False),'columnSubtotals':boolean(False)}),
      'grid':obj({'rowPadding':num(4),'gridHorizontal':boolean(False)}),
      'columnHeaders':obj({'fontColor':color(INK),'backColor':color('#F0F3F7'),'fontSize':num(9)}),
      'rowHeaders':obj({'fontColor':color(INK),'fontSize':num(9)}),
      'values':obj({'fontSize':num(9),'fontColorPrimary':color(INK),'backColorPrimary':color(WHITE),'backColorSecondary':color('#F8FAFC')})}
    return v

def heat(rows,cols,measure):
    v=matrix(rows,[m(measure)],cols)
    # Native conditional background gradient based on the same measure (not synthetic colors).
    v['visual']['objects']['values'].append({'properties':{'backColorPrimary':{'solid':{'color':{'expr':{'FillRule':{'Input':field('_Measures',measure,'Measure'),'FillRule':{'linearGradient2':{'min':{'color':{'Literal':{'Value':"'#FFF7E4'"}}},'max':{'color':{'Literal':{'Value':"'#E9AC32'"}}}}}}}}}},'backColorSecondary':{'solid':{'color':{'expr':{'FillRule':{'Input':field('_Measures',measure,'Measure'),'FillRule':{'linearGradient2':{'min':{'color':{'Literal':{'Value':"'#FFF7E4'"}}},'max':{'color':{'Literal':{'Value':"'#E9AC32'"}}}}}}}}}}},'selector':{'metadata':'_Measures.'+measure}})
    return v

def new_charts(index):
    month=c('dim_date','year_month','Month'); borough=c('dim_taxi_zone','borough','Borough'); hour=c('dim_time','hour_24','Hour')
    if index==0:
        a=visual('lineClusteredColumnComboChart',{'Category':[c('dim_date','year'),c('dim_date','quarter'),month,c('dim_date','full_date','Day')],'Y':[m('Total Trips','Trips')],'Y2':[m('Reported Passengers','Passengers')],'Tooltips':[m('Avg Passengers per Trip')]},(c('dim_date','year'),'Ascending'))
        b=matrix([], [m(x,y) for x,y in [('Total Revenue','Revenue'),('Base Fare','Base fare'),('Recorded Tips','Tips'),('Tolls Amount','Tolls'),('Airport Fee','Airport fee'),('Congestion Surcharge','Congestion'),('Improvement Surcharge','Improvement'),('MTA Tax','MTA tax'),('Extra Surcharge','Extra')]])
        b['visual']['query']['queryState'].pop('Rows');b['visual']['objects']['values'][0]['properties']['showOnRows']=boolean(True)
        z=visual('lineChart',{'Category':[month],'Y':[m('Revenue MoM %','Revenue MoM'),m('Trips MoM %','Trips MoM'),m('Revenue YoY %','Revenue YoY'),m('Trips YoY %','Trips YoY')]},(month,'Ascending'))
        q=matrix([month],[m('Total Revenue','Revenue'),m('Total Trips','Trips'),m('Revenue MoM %','Rev MoM'),m('Revenue YoY %','Rev YoY'),m('Trips MoM %','Trips MoM'),m('Trips YoY %','Trips YoY')])
        return [a,b,z,q]
    if index==1:
        a=matrix([borough,c('dim_taxi_zone','zone_name','Zone')],[m('Pickup Trips','Pickups'),m('Dropoff Trips','Dropoffs'),m('Net Mobility Flow','Net flow')])
        b=matrix([borough,c('dim_taxi_zone','zone_name','Zone'),c('dim_vendor','vendor_short_name','Vendor')],[m('Pickup Trips','Pickups'),m('Dropoff Trips','Dropoffs'),m('Hourly Revenue','Hourly rev'),m('Total Revenue','Revenue'),m('Avg Base Fare per Trip','Base fare'),m('Avg Distance (Miles)','Miles'),m('Avg Duration (Min)','Min')])
        route=c('agg_route_monthly','route_label','Route')
        z=visual('barChart',{'Category':[route],'Y':[m('Route Trips','Trips')],'Tooltips':[m('Route Revenue'),m('Route Avg Distance'),m('Route Avg Duration (Min)')]},(m('Route Trips'),'Descending'))
        z['filterConfig']={'filters':[bool_filter('agg_route_monthly','is_valid_route_zones',True)]}
        q=heat([month],[hour],'Hourly Revenue')
        return [a,b,z,q]
    if index==2:
        a=visual('hundredPercentStackedBarChart',{'Category':[borough],'Series':[c('dim_payment_type','payment_description','Payment')],'Y':[m('Total Trips','Trips')],'Tooltips':[m('Payment Share %')]})
        b=visual('clusteredColumnChart',{'Category':[c('dim_time','time_of_day_bucket','Daypart'),hour],'Y':[m('Pickup Trips','Pickup'),m('Dropoff Trips','Dropoff')]})
        z=heat([c('dim_date','day_name','Weekday')],[c('dim_date','month_name','Month')],'Pickup Trips')
        q=matrix([c('dim_passenger_group','passenger_group_name','Passengers'),c('dim_rate_code','rate_description','Rate'),c('dim_distance_range','distance_range_name','Distance')],[m('Total Trips','Trips'),m('Reported Passengers','Passengers'),m('Revenue per Trip','$/trip'),m('Avg Distance (Miles)','Miles')])
        return [a,b,z,q]

def build():
    target_pbip=POWER/(DST+'.pbip')
    assert not any(p.exists() for p in (REPORT,MODEL,target_pbip)), 'Refusing to overwrite existing V2 project.'
    # The cached Import model is necessary for offline preview. Copy it, never refresh or mutate it.
    shutil.copytree(SOURCE,REPORT)
    shutil.copytree(POWER/(SRC+'.SemanticModel'),MODEL)
    p=read(POWER/(SRC+'.pbip'));p['artifacts'][0]['report']['path']=DST+'.Report';save(target_pbip,p)
    p=read(REPORT/'definition.pbir');p['datasetReference']['byPath']['path']='../'+DST+'.SemanticModel';save(REPORT/'definition.pbir',p)
    # New project metadata display names (do not publish).
    for d in (REPORT,MODEL):
        platform=d/'.platform'
        if platform.exists():
            p=read(platform);p.get('metadata',{})['displayName']=DST;save(platform,p)
    source4=PAGES_DIR/PAGE4
    old={p.parent.name:read(p) for p in source4.glob('visuals/*/visual.json')}
    global TEMPLATES
    TEMPLATES={v['visual']['visualType']:v for v in old.values()}
    TEMPLATES['textbox']=old['aee134998a33c418a5a4']
    # Customize locally registered theme, including native card and slicer defaults.
    themefile=next((REPORT/'StaticResources/RegisteredResources').glob('*.json'))
    theme=read(themefile); theme.update({'name':'NYC Yellow Taxi V2','dataColors':[GOLD,NAVY,TEAL,BLUE,'#B7758A','#B7C4D4','#EBD18A'],'background':BG,'foreground':INK,'tableAccent':GOLD})
    theme['textClasses']['callout'].update({'fontSize':17,'fontFace':'Segoe UI Semibold','color':INK})
    theme['textClasses']['label'].update({'fontSize':9,'fontFace':'Segoe UI','color':MUTED})
    theme['visualStyles']={'cardVisual':{'*':{'value':[{'$id':'default','fontSize':17,'fontFamily':'Segoe UI Semibold','fontColor':{'solid':{'color':INK}}}],'label':[{'$id':'default','fontSize':9,'fontColor':{'solid':{'color':MUTED}}}],'borderCustom':[{'$id':'default','show':False}],'outline':[{'$id':'default','show':False}]}},'slicer':{'*':{'dropdown':[{'borderColor':{'solid':{'color':FILTER}},'borderRadius':9,'accentBarShow':False}],'items':[{'fontColor':{'solid':{'color':WHITE}},'background':{'solid':{'color':FILTER}},'textSize':10,'padding':2,'accessibilityContrastProperties':False}]}}}
    save(themefile,theme)
    pages=read(PAGES_DIR/'pages.json')
    page_order=pages['pageOrder'];pages['activePageName']=PAGE4;save(PAGES_DIR/'pages.json',pages)
    for index,pid in enumerate(page_order):
        pagefolder=PAGES_DIR/pid; page=read(pagefolder/'page.json')
        if pid==PAGE4: assert index==3
        if (pagefolder/'visuals').exists():
            target=(pagefolder/'visuals').resolve()
            assert target.is_relative_to(REPORT.resolve()) and target.parent.parent==PAGES_DIR.resolve()
            shutil.rmtree(target) # only copied V2 report, verified within report directory
        page['width']=1280;page['height']=720;page['displayName']=TITLES[index];page['objects']={'background':obj({'color':color(BG),'transparency':num(0)})};page['filterConfig']=page_filter();page['visualInteractions']=[]
        _,owner,filters,kpis,panel_specs=PAGES[index]
        written=[]
        def put(v,x,y,w,h,z):
            position(v,x,y,w,h,z);save(pagefolder/'visuals'/v['name']/'visual.json',v);written.append(v);return v['name']
        put(textbox(' ',8,NAVY,NAVY),0,0,1280,82,0)
        put(textbox(' ',8,GOLD,GOLD,False,2),24,18,5,45,1)
        put(textbox('NYC YELLOW TAXI  /  ANALYTICS',8,'#E4B957',bold=True),36,9,620,22,2)
        put(textbox(TITLES[index],17,WHITE,bold=True),36,29,620,39,3)
        start=1256-(len(filters)*132+(len(filters)-1)*10)
        fields={'Year':('dim_date','year'),'Month':('dim_date','month_name'),'Borough':('dim_taxi_zone','borough'),'Rate':('dim_rate_code','rate_description'),'Vendor':('dim_vendor','vendor_short_name'),'Payment':('dim_payment_type','payment_description')}
        sl={f:put(slicer(*fields[f],f),start+j*142,15,132,52,50+j) for j,f in enumerate(filters)}
        kw=(1232-(len(kpis)-1)*12)/len(kpis)
        for j,k in enumerate(kpis):
            x=24+j*(kw+12);put(build_card(k),x,98,kw,82,10+j*2)
            put(textbox(' ',6,GOLD,GOLD,False,3),x+12,114,6,6,11+j*2)
        if index==3:
            charts=[old[x] for x in ('63318b63b60bd5cb4408','31673489d1a04d25d809','34cac8ff4400940012c6','898ce19c90105ec0e3ca')]
        else: charts=new_charts(index)
        chartids=[]
        for j,(v,(title,sub,kind)) in enumerate(zip(charts,panel_specs)):
            if index==1 and j==0: title='E5a. NYC taxi zone flows';sub='Live zone matrix | Shape Map awaits TopoJSON'
            if index==1 and j==2: title='C7. Directed routes — ranked';sub='Valid O-D routes | trips descending; Top 10 pending'
            if index==1 and j==1: sub='Borough > zone > vendor | operations and hourly revenue'
            if index==1 and j==3: sub='Month x hour | hourly revenue, borough and vendor'
            container(v,title=title,sub=sub)
            chartids.append(put(v,24+(j%2)*622,196+(j//2)*248,610,236,30+j))
        if index==1: page['visualInteractions'].append({'source':sl['Vendor'],'target':chartids[2],'type':'NoFilter'})
        if index==2:
            for j in (1,2): page['visualInteractions'].append({'source':sl['Payment'],'target':chartids[j],'type':'NoFilter'})
        if index==3: page['visualInteractions'].append({'source':sl['Month'],'target':chartids[1],'type':'NoFilter'})
        put(textbox('DATA COVERAGE: Jan-May 2022 + June spillover | Refresh full 2022-2023 before final analysis.',8,MUTED),24,690,1120,24,60)
        put(textbox(f'{index+1} / 4',8,MUTED),1196,690,60,24,61)
        save(pagefolder/'page.json',page)
        print(page['displayName'],len(written),'visuals')
    print('Created',target_pbip)

if __name__=='__main__': build()
