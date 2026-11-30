"""Schreibt den Plan aus plan_dez2026.py in die Excel-Datei, ohne Formeln, Formate und Diagramme anzutasten.

Aufruf: python3 tools/plan_in_excel.py <alte.xlsx> <neue.xlsx>
Bearbeitet direkt das XML im xlsx (Blätter Training, Wochen, Trainingszustand, Anleitung, Dashboard, Diagramme).
"""
import sys, re, math, zipfile, datetime as dt
from lxml import etree
sys.path.insert(0, __file__.rsplit('/', 1)[0])
import plan_dez2026 as P

NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
N = {'m': NS}
ERSTE, LETZTE = 5, 395  # Zeilen für geplante Einheiten im Blatt Training
WOCHEN_LETZTE = 43


def serial(d):
    return (d - dt.date(1899, 12, 30)).days


def zelle(row, ref):
    c = row.find(f'm:c[@r="{ref}"]', N)
    if c is None:  # Zelle an der richtigen Stelle einfügen
        c = etree.SubElement(row, f'{{{NS}}}c', r=ref)
        def key(x):
            col = re.match(r'[A-Z]+', x.get('r')).group()
            return sum((ord(ch) - 64) * 26 ** i for i, ch in enumerate(reversed(col)))
        cells = sorted(row.findall('m:c', N), key=key)
        for x in cells: row.remove(x)
        for x in cells: row.append(x)
    return c


def leeren(c):
    for k in list(c): c.remove(k)
    c.attrib.pop('t', None)


def setzen(c, wert):
    leeren(c)
    if wert is None or wert == '':
        return
    if isinstance(wert, (int, float)):
        etree.SubElement(c, f'{{{NS}}}v').text = repr(wert) if isinstance(wert, float) else str(wert)
    else:
        c.set('t', 'inlineStr')
        etree.SubElement(etree.SubElement(c, f'{{{NS}}}is'), f'{{{NS}}}t').text = str(wert)


def zeilen(root):
    return {int(r.get('r')): r for r in root.iter(f'{{{NS}}}row')}


def training(root, plan):
    rows = zeilen(root)
    # Stil der Spalte D je Sportart aus der alten Datei übernehmen
    ss = {}
    for r in range(ERSTE, LETZTE + 1):
        d = rows[r].find(f'm:c[@r="D{r}"]', N)
        ss.setdefault(sportname_alt.get(r), d.get('s'))
    if len(plan) > LETZTE - ERSTE + 1:
        raise SystemExit(f'Plan hat {len(plan)} Einheiten, Platz für {LETZTE - ERSTE + 1}')
    for i in range(LETZTE - ERSTE + 1):
        r = ERSTE + i
        row = rows[r]
        e = plan[i] if i < len(plan) else None
        werte = dict(A=e['woche'], B=serial(e['datum']), C=P.TAGE[e['datum'].weekday()], D=e['sport'], E=e['titel'], F=e['inhalt'],
                     G=e['intensitaet'], H=e['dauer'], I=e['distanz'], W=e['phase']) if e else dict.fromkeys('ABCDEFGHIW')
        for col, wert in werte.items():
            c = zelle(row, f'{col}{r}')
            setzen(c, wert)
            if col == 'D' and e and ss.get(e['sport']):
                c.set('s', ss[e['sport']])
        if e:
            zeilen_text = max(math.ceil(len(e['inhalt']) / 62), 1)
            row.set('ht', str(max(28.5, 14.25 * zeilen_text))); row.set('customHeight', '1')
        else:
            row.attrib.pop('ht', None); row.attrib.pop('customHeight', None)


def wochen(root):
    rows = zeilen(root)
    for w in range(1, WOCHEN_LETZTE - 4 + 1):
        r = 4 + w
        row = rows[r]
        if w <= 30:
            von = P.START + dt.timedelta(days=7 * (w - 1))
            werte = dict(A=w, B=serial(von), C=serial(von + dt.timedelta(days=6)), D=P.PHASEN[w], E=P.BESONDERES.get(w, ''), AD=P.GEWICHT[w])
        else:
            werte = dict.fromkeys(['A', 'B', 'C', 'D', 'E', 'AD'])
        for col, wert in werte.items():
            setzen(zelle(row, f'{col}{r}'), wert)
    setzen(zelle(rows[46], 'A46'), 'Gewicht Soll: von 84 kg linear auf 85 kg bis Woche 12, danach halten. Plan neu ab 7.12.2026.')


def zustand(root):
    rows = zeilen(root)
    for r in range(5, 278):
        setzen(zelle(rows[r], f'A{r}'), serial(P.START + dt.timedelta(days=r - 5)))


def anleitung(root):
    rows = zeilen(root)
    setzen(zelle(rows[15], 'B15'), 55)
    setzen(zelle(rows[15], 'C15'), 'Annahme nach der stressigen Zeit im November mit wenig Training. Höher = du startest fitter, tiefer = du startest bei null.')
    setzen(zelle(rows[16], 'C16'), 'Aus dem FTP-Test auf der Rolle in Woche 1 (Mi 9.12.). Daraus rechnen sich die Leistungszonen weiter unten.')
    setzen(zelle(rows[17], 'B17'), serial(P.START))
    setzen(zelle(rows[17], 'C17'), 'Montag der Woche 1. Plan neu aufgebaut ab 7.12.2026 nach deinem Stand vom 30.11.2026.')


def dashboard(root):
    for f in root.iter(f'{{{NS}}}f'):
        if f.text and 'MIN(39,' in f.text:
            f.text = f.text.replace('MIN(39,', 'MIN(30,')


sportname_alt = {}

def main(src, dst):
    plan = P.plan()
    zin = zipfile.ZipFile(src)
    # Sportart der alten Zeilen (für die Stilzuordnung) aus den gecachten Werten lesen
    import openpyxl
    alt = openpyxl.load_workbook(src, data_only=True)['Training']
    for r in range(ERSTE, LETZTE + 1):
        sportname_alt[r] = alt.cell(r, 4).value
    mapping = {'xl/worksheets/sheet1.xml': dashboard, 'xl/worksheets/sheet2.xml': lambda root: training(root, plan),
               'xl/worksheets/sheet3.xml': wochen, 'xl/worksheets/sheet4.xml': zustand, 'xl/worksheets/sheet5.xml': anleitung}
    zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename.startswith('xl/worksheets/sheet'):
            root = etree.fromstring(data)
            if item.filename in mapping:
                mapping[item.filename](root)
            for c in root.iter(f'{{{NS}}}c'):  # alte Ergebnisse der Formeln entfernen, damit neu gerechnet wird
                if c.find('m:f', N) is not None:
                    v = c.find('m:v', N)
                    if v is not None: c.remove(v)
                    c.attrib.pop('t', None)
            data = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
        elif item.filename == 'xl/calcChain.xml':
            continue  # wird beim Öffnen neu aufgebaut
        elif item.filename in ('xl/_rels/workbook.xml.rels', '[Content_Types].xml'):
            s = data.decode('utf-8')
            s = re.sub(r'<Relationship [^>]*calcChain[^>]*/>', '', s)
            s = re.sub(r'<Override [^>]*calcChain[^>]*/>', '', s)
            data = s.encode('utf-8')
        elif item.filename.startswith('xl/charts/chart'):
            s = data.decode('utf-8')
            s = re.sub(r'(Wochen!\$[A-Z]+\$5:\$[A-Z]+\$)43', r'\g<1>34', s)
            s = re.sub(r'(Trainingszustand!\$[A-Z]+\$5:\$[A-Z]+\$)277', r'\g<1>214', s)
            s = re.sub(r'<c:(numCache|strCache)>.*?</c:\1>', '', s, flags=re.S)  # Excel rechnet die Diagrammwerte neu
            data = s.encode('utf-8')
        elif item.filename == 'xl/styles.xml':
            data = data.replace(b'&quot; von 39&quot;', b'&quot; von 30&quot;')
        elif item.filename == 'xl/workbook.xml':
            s = data.decode('utf-8')
            s = re.sub(r'<calcPr ([^/]*)/>', lambda m: '<calcPr ' + m.group(1).replace(' fullCalcOnLoad="1"', '') + ' fullCalcOnLoad="1"/>', s)
            data = s.encode('utf-8')
        zout.writestr(item, data)
    zout.close()
    print(f'{len(plan)} Einheiten geschrieben nach {dst}')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
