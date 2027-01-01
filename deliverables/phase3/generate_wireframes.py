"""Generate editable 16:9 Draw.io layouts; shapes are illustrative, not data."""
from pathlib import Path
import xml.etree.ElementTree as ET
import json

OUT = Path(__file__).parent
PAGES = [
    ("1. Overview", "Dung", ["Year", "Month", "Borough"],
     ["Total Trips", "Reported Passengers", "Avg Passengers per Trip", "Total Revenue", "Revenue per Trip", "Revenue YoY %"],
     [("C1. Trips and passengers", "Combo | year > quarter > month > day", "combo"),
      ("C8. Revenue breakdown", "Matrix | total and eight revenue components", "matrix"),
      ("E4. Growth trends", "Line | revenue and trips MoM / YoY", "line"),
      ("E4. Monthly comparison", "Matrix | revenue, trips, MoM, YoY", "matrix")]),
    ("2. Spatial & Routes", "Truc", ["Year", "Month", "Borough", "Vendor"],
     ["Pickup Trips", "Dropoff Trips", "Net Mobility Flow", "Total Revenue", "Avg Base Fare per Trip"],
     [("E5a. NYC taxi zone map", "Shape Map | pickup, dropoff, net flow", "map"),
      ("C6. Borough operations / C2. Providers", "Matrix | borough > zone, vendor, hourly revenue", "matrix"),
      ("C7. Top 10 directed routes", "Bar | origin > destination, Route Trips", "bars"),
      ("E5b. Hourly intensity / C2. Revenue", "Heatmap | month x hour, borough and vendor", "heat")]),
    ("3. Payment, Time & Segments", "Loc", ["Year", "Month", "Borough", "Payment"],
     ["Total Trips", "Reported Passengers", "Pickup Trips", "Dropoff Trips", "Revenue per Trip"],
     [("C3. Payment mix", "100% stacked bar | borough, month, method", "stack"),
      ("C4. Pickup vs dropoff", "Clustered columns | daypart > hour", "combo"),
      ("C4. Weekday and month patterns", "Heatmap | weekday x month", "heat"),
      ("C5. Passenger, rate and distance", "Matrix | passenger group x rate x distance", "matrix")]),
    ("4. Fare & Revenue Drivers", "Phuc", ["Year", "Month", "Borough", "Rate"],
     ["Total Revenue", "Total Trips", "Revenue per Trip", "Weighted Tip Ratio %", "Avg Speed (mph)"],
     [("E1. Tip ratio and speed by rate", "Combo | tip (%) and speed (mph), separate axes", "combo"),
      ("E2. May vs June | 2022 and 2023", "Matrix | total and daily revenue, trips, $/trip, miles", "matrix"),
      ("E3. Trip volume vs revenue per trip", "Combo | month, trips and $/trip", "combo"),
      ("E3. Revenue per trip components", "Line | fare, tips, surcharges, tolls, airport fees", "line")])
]
F = "#F7B731"
N = "#1E293B"
B = "#F8FAFC"
S = "#E2E8F0"

def build():
    doc = ET.Element("mxfile", host="app.diagrams.net", type="device")
    for index, (title, owner, filters, kpis, panels) in enumerate(PAGES, 1):
        page = ET.SubElement(doc, "diagram", id=f"p{index}", name=title)
        model = ET.SubElement(page, "mxGraphModel", page="1", pageScale="1", pageWidth="1280", pageHeight="720", grid="1", gridSize="10")
        root = ET.SubElement(model, "root")
        ET.SubElement(root, "mxCell", id="0")
        ET.SubElement(root, "mxCell", id="1", parent="0")
        count = 1
        def rect(label, x, y, w, h, fill="#FFFFFF", stroke=S, size=12, bold=False, color=N, align="center", extra=""):
            nonlocal count
            count += 1
            style = f"rounded=1;arcSize=8;whiteSpace=wrap;html=0;fillColor={fill};strokeColor={stroke};fontFamily=Segoe UI;fontSize={size};fontColor={color};align={align};verticalAlign=middle;fontStyle={int(bold)};{extra}"
            c = ET.SubElement(root, "mxCell", id=str(count), value=label, style=style, vertex="1", parent="1")
            ET.SubElement(c, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h), attrib={"as":"geometry"})
        def label(value, x, y, w, h, size=12, bold=False, color=N):
            rect(value, x, y, w, h, "none", "none", size, bold, color, "left", "spacingLeft=0;")
        def line(x1, y1, x2, y2):
            nonlocal count
            count += 1
            c = ET.SubElement(root, "mxCell", id=str(count), style=f"endArrow=none;strokeColor={N};strokeWidth=2;", edge="1", parent="1")
            g = ET.SubElement(c, "mxGeometry", relative="1", attrib={"as":"geometry"})
            ET.SubElement(g, "mxPoint", x=str(x1), y=str(y1), attrib={"as":"sourcePoint"})
            ET.SubElement(g, "mxPoint", x=str(x2), y=str(y2), attrib={"as":"targetPoint"})
        rect("", 0, 0, 1280, 720, B, "none", extra="rounded=0;")
        rect("", 0, 0, 1280, 72, N, "none", extra="rounded=0;")
        label("NYC YELLOW TAXI  |  " + title, 24, 8, 680, 54, 22, True, "#FFFFFF")
        for j, f in enumerate(filters):
            rect(f + "  ▾", 730 + j*130, 19, 120, 34)
        kw = (1232 - (len(kpis)-1)*12) / len(kpis)
        for j, k in enumerate(kpis):
            x = 24 + j*(kw+12)
            rect("", x, 88, kw, 88)
            rect("", x, 88, 5, 88, F, "none", extra="rounded=0;")
            label(k, x+14, 96, kw-24, 27, 12, True)
            label("—", x+14, 123, kw-24, 43, 28, True)
        for n, (heading, sub, kind) in enumerate(panels):
            x, y = 24 + (n%2)*622, 192 + (n//2)*248
            rect("", x, y, 610, 236)
            label(heading, x+14, y+8, 582, 30, 16, True)
            label(sub, x+14, y+39, 582, 25, 12, color="#64748B")
            gx, gy, gw, gh = x+25, y+74, 560, 140
            if kind == "matrix":
                for r in range(5):
                    for c in range(4):
                        val = ["Dimension", "Measure 1", "Measure 2", "Measure 3"][c] if r==0 else ("Category "+str(r) if c==0 else "—")
                        rect(val,gx+c*140,gy+r*27,140,27,S if r==0 else "#FFFFFF",S,10,r==0,extra="rounded=0;")
            elif kind == "heat":
                for r in range(4):
                    for c in range(12):
                        rect("",gx+20+c*43,gy+r*31,40,28,["#FDE68A",F,"#FCD34D","#F1F5F9"][(r*3+c*7)%4],"none",extra="rounded=0;")
            elif kind == "map":
                rect("Shape Map\n[NYC Taxi Zones TopoJSON]\nGeometry added in Power BI",gx,gy,440,gh,"#F1F5F9","#CBD5E1",15,extra="dashed=1;")
                rect("Legend\nPickup\nDropoff\nNet flow",gx+450,gy,110,gh)
            elif kind in ("bars","stack"):
                for r in range(5):
                    label(("Route " if kind=="bars" else "Group ")+str(r+1),gx,gy+r*27,100,22,10)
                    if kind=="bars":
                        rect("",gx+100,gy+r*27,450*(1-r*.14),18,F,"none",extra="rounded=0;")
                    else:
                        pos=gx+100
                        for fraction,color in zip([.65-r*.05,.25+r*.05,.1],[F,N,"#94A3B8"]):
                            width=450*fraction
                            rect("",pos,gy+r*27,width,18,color,"none",extra="rounded=0;")
                            pos+=width
            else:
                rect("",gx,gy+gh-2,gw,2,"#CBD5E1","none",extra="rounded=0;")
                heights=[50,62,45,77,70,98,79,105]
                path=[65,74,71,93,82,108,100,120]
                for j,h in enumerate(heights):
                    if kind=="combo":
                        rect("",gx+18+j*65,gy+gh-h,31,h,F,"none",extra="rounded=0;")
                    if j:
                        line(gx+35+(j-1)*65,gy+gh-path[j-1],gx+35+j*65,gy+gh-path[j])
                    rect("",gx+31+j*65,gy+gh-path[j]-4,8,8,N,"none")
        label("WIREFRAME | illustrative shapes only, no measured data  |  "+owner,24,694,1230,20,10,color="#64748B")
    ET.ElementTree(doc).write(OUT/"dashboard_wireframes_legacy.drawio",encoding="utf-8",xml_declaration=True)
    theme={"name":"NYC Yellow Taxi","dataColors":[F,N,"#3B82F6","#10B981","#EF4444","#94A3B8","#A855F7","#0EA5E9"],"background":B,"foreground":N,"tableAccent":F,"good":"#10B981","bad":"#EF4444","neutral":"#94A3B8","textClasses":{"title":{"fontFace":"Segoe UI","fontSize":12,"color":N},"label":{"fontFace":"Segoe UI","fontSize":10,"color":N},"callout":{"fontFace":"Segoe UI","fontSize":24,"color":N},"header":{"fontFace":"Segoe UI","fontSize":16,"color":N}}}
    (OUT/"nyc_yellow_taxi_theme.json").write_text(json.dumps(theme,indent=2),encoding="utf-8")

if __name__ == "__main__":
    build()
