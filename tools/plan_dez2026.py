"""Trainingsplan ab Mo 7.12.2026 bis Ironman Switzerland 4.7.2027 (30 Wochen).

Ausgangslage (Sandro, 30.11.2026): 200 m Kraul am Stück, 10 km locker in 60 min,
längster Lauf 20 km, Velo 50 km in 2 h, Velo ab jetzt auf der Rolle.
Liefert eine Liste von Einheiten im Format der Excel-Datei (Blatt Training).
"""
import datetime as dt
import re

START = dt.date(2026, 12, 7)
TAGE = ['Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa', 'So']

PHASEN = {**{w: '1 Wiedereinstieg' for w in range(1, 5)}, **{w: '2 Grundlage' for w in range(5, 14)},
          **{w: '3 Marathonblock' for w in range(14, 19)}, **{w: '4 Erholung' for w in range(19, 21)},
          **{w: '5 Ironman-Block' for w in range(21, 28)}, **{w: '6 Tapering' for w in range(28, 31)}}

BESONDERES = {
    1: 'Wiedereinstieg, FTP-Test auf der Rolle, Kraulkurs buchen', 2: '10-km-Testlauf am Dienstag',
    3: 'Weihnachten, etwas weniger', 4: 'Neujahrsmarathon Fr 1.1. als Halbmarathon (2 Runden)',
    5: 'Aufbau, dritte Schwimmeinheit kommt dazu', 7: 'Ziel: 500 m Kraul am Stück', 8: 'Entlastung',
    9: 'FTP-Test, Koppelläufe starten', 10: 'Ziel: 800 m Kraul am Stück', 12: 'Entlastung',
    13: 'Halbmarathon-Test So 7.3., Ziel 1:55 h; 1000 m Kraul am Stück', 14: 'Marathonblock',
    16: 'Spitzenwoche Lauf, 1500 m Kraul am Stück', 17: 'Generalprobe Sa: 50 km Velo plus Koppellauf',
    18: 'Zürich Marathon So 11.4. mit 50 km Velo davor', 19: 'Erholung, kein Lauf bis Freitag',
    20: 'Wiedereinstieg, FTP-Test, 2000 m Kraul am Stück', 21: 'Ironman-Block, Velo wenn möglich draussen',
    22: 'Erstes Freiwasser im Neopren, 2500 m am Stück', 24: 'Entlastung',
    25: 'Radstrecke Thun abfahren, 3000 m am Stück', 26: 'Spitzenwoche, 3,8 km am Stück',
    27: 'Grosser Testtag am Samstag', 28: 'Spiezathlon Sa 19.6.', 29: 'Tapering', 30: 'Ironman Switzerland So 4.7.',
}

# Gewicht Soll: von 84 kg linear auf 85 kg bis Woche 12, danach halten
GEWICHT = {w: round(84 + min(w - 1, 11) / 11, 1) for w in range(1, 31)}

# Längstes Stück Kraul am Stück in der Hauptserie (m)
AM_STUECK = [200, 250, 300, 300, 400, 400, 500, 500, 600, 800, 800, 800, 1000, 1000, 1200, 1500, 1500, 1500, 1500,
             2000, 2000, 2500, 2500, 2500, 3000, 3800, 3000, 1500, 2000, 1500]
# Schwimm-Meter Mo / Mi / Do (0 = keine Einheit)
SCHWIMMEN = {1: (700, 800, 0), 2: (800, 900, 0), 3: (700, 800, 0), 4: (800, 800, 0), 5: (1000, 1100, 900),
             6: (1100, 1200, 1000), 7: (1200, 1400, 1000), 8: (1000, 1100, 900), 9: (1300, 1500, 1200),
             10: (1400, 1700, 1300), 11: (1500, 1800, 1400), 12: (1200, 1400, 1200), 13: (1500, 1600, 1200),
             14: (1700, 2000, 1500), 15: (1800, 2200, 1600), 16: (1800, 2400, 1700), 17: (1600, 2000, 1500),
             18: (1400, 1500, 1200), 19: (0, 1800, 1500), 20: (2000, 2200, 1800), 21: (2200, 2500, 2000),
             22: (2400, 2800, 2000), 23: (2500, 3000, 2200), 24: (2000, 2500, 1800), 25: (2500, 3200, 2200),
             26: (2600, 3800, 2400), 27: (2500, 2000, 2000), 28: (2000, 2000, 0), 29: (2000, 2500, 1800)}
# Langer Lauf So (km), lockerer Lauf Do (km)
LANG = {13: 10, 17: 14, 27: 6, 1: 14, 2: 15, 3: 12, 5: 14, 6: 16, 7: 18, 8: 13, 9: 18, 10: 20, 11: 22, 12: 15, 14: 24, 15: 27, 16: 30,
        17: 18, 20: 14, 21: 18, 22: 21, 23: 24, 24: 16, 25: 26, 26: 28, 29: 14}
LOCKER = {1: 7, 2: 8, 3: 6, 5: 7, 6: 8, 7: 8, 8: 6, 9: 8, 10: 9, 11: 9, 12: 7, 13: 6, 14: 10, 15: 10, 16: 11,
          17: 8, 18: 6, 20: 8, 21: 9, 22: 10, 23: 10, 24: 8, 25: 10, 26: 10, 27: 8, 28: 6, 29: 8}
# Langes Velo Sa (min) und Koppellauf (min)
VELO_LANG = {13: (75, 0), 17: (120, 0), 27: (120, 0), 1: (120, 0), 2: (135, 0), 3: (105, 0), 5: (150, 0), 6: (165, 0), 7: (180, 0), 8: (120, 0),
             9: (180, 15), 10: (195, 15), 11: (210, 20), 12: (150, 0), 14: (210, 20), 15: (225, 20), 16: (240, 20),
             20: (180, 15), 21: (240, 20), 22: (270, 30), 23: (300, 30), 24: (180, 15), 25: (330, 30), 26: (360, 40),
             29: (180, 15)}

LAUF_Z2 = '6:00–6:30 pro km'
LANG_Z2 = '6:10–6:40 pro km'
TEMPO = {  # Di-Einheit: (Titel, Inhalt, Intensität, Dauer, km)
    1: ('Lauf locker', f'8 km locker in Z2 ({LAUF_Z2}). Am Ende 6 Steigerungen über 80 m.', 'Grundlage', 50, 8),
    2: ('10-km-Testlauf', '2 km einlaufen, dann 10 km auf flacher Strecke so schnell wie gleichmässig möglich, 1 km auslaufen. '
        'Zeit, Ø Puls und Max Puls eintragen. Aus der Zeit ergeben sich deine Lauftempi; der Max Puls ersetzt die Schätzung in der Anleitung. '
        'Richtwert: 52–56 min.', 'Hart', 75, 13),
    3: ('Lauf Fahrtspiel', f'15 min einlaufen, dann 8× 1 min zügig mit 2 min locker, 10 min auslaufen. Total rund 8 km.', 'Gemischt', 50, 8),
    5: ('Lauf mit Steigerungen', f'8 km locker in Z2 ({LAUF_Z2}), darin 6× 1 min zügig (5:20–5:35 pro km) mit 2 min Trab.', 'Gemischt', 50, 8),
    6: ('Lauf Tempo', '15 min einlaufen, 3×8 min in Z4 (5:15–5:30 pro km) mit 3 min Trabpause, 10 min auslaufen. Total rund 9 km.', 'Hart', 55, 9),
    7: ('Lauf Intervalle', '15 min einlaufen, 5×1000 m in 5:00–5:10 mit 2 min Trabpause, 10 min auslaufen. Total rund 10 km.', 'Hart', 60, 10),
    8: ('Lauf locker', f'7 km locker in Z2 ({LAUF_Z2}). Am Ende 6 Steigerungen über 80 m.', 'Grundlage', 45, 7),
    9: ('Lauf Tempo', '15 min einlaufen, 2×15 min in Z4 (5:10–5:25 pro km) mit 4 min Trabpause, 10 min auslaufen. Total rund 11 km.', 'Hart', 65, 11),
    10: ('Lauf Intervalle', '15 min einlaufen, 6×1000 m in 4:55–5:05 mit 2 min Trabpause, 10 min auslaufen. Total rund 11 km.', 'Hart', 65, 11),
    11: ('Lauf Halbmarathontempo', '2 km einlaufen, 3×3 km im Halbmarathontempo (5:25–5:35 pro km) mit 3 min Trab, 2 km auslaufen. Total rund 13 km.', 'Hart', 75, 13),
    12: ('Lauf locker', f'8 km locker in Z2 ({LAUF_Z2}). Am Ende 6 Steigerungen über 80 m.', 'Grundlage', 50, 8),
    13: ('Lauf mit Halbmarathontempo', f'9 km locker, darin 4×3 min im Halbmarathontempo (5:25–5:35 pro km). Beine frisch halten für Sonntag.', 'Gemischt', 55, 9),
    14: ('Lauf Schwelle', '2 km einlaufen, 5×2 km in 5:05–5:15 pro km mit 2 min Trab, 2 km auslaufen. Total rund 14 km.', 'Hart', 80, 14),
    15: ('Lauf Marathontempo', '3 km einlaufen, 8 km im Marathontempo (5:50–6:05 pro km), 3 km auslaufen. Total 14 km.', 'Gemischt', 85, 14),
    16: ('Lauf Marathontempo', '3 km einlaufen, 10 km im Marathontempo (5:50–6:05 pro km), 3 km auslaufen. Total 16 km.', 'Gemischt', 95, 16),
    17: ('Lauf Intervalle', '15 min einlaufen, 6×800 m in 4:50–5:00 mit 2 min Trab, 10 min auslaufen. Total rund 10 km.', 'Hart', 60, 10),
    18: ('Lauf Marathontempo kurz', '2 km einlaufen, 3×2 km im Marathontempo (5:50–6:05 pro km) mit 2 min Trab, 1 km auslaufen. Total 9 km.', 'Gemischt', 55, 9),
    20: ('Lauf locker', f'8 km locker in Z2 ({LAUF_Z2}). Am Ende 6 Steigerungen über 80 m.', 'Grundlage', 50, 8),
    21: ('Lauf Intervalle', '15 min einlaufen, 5×1000 m in 4:55–5:05 mit 2 min Trab, 10 min auslaufen. Total rund 10 km.', 'Hart', 60, 10),
    22: ('Lauf Schwelle', '15 min einlaufen, 3×10 min in Z4 (5:05–5:20 pro km) mit 3 min Trab, 10 min auslaufen. Total rund 11 km.', 'Hart', 65, 11),
    23: ('Lauf Schwelle', '2 km einlaufen, 2×4 km in 5:05–5:15 pro km mit 3 min Trab, 2 km auslaufen. Total rund 12 km.', 'Hart', 70, 12),
    24: ('Lauf locker', f'8 km locker in Z2 ({LAUF_Z2}). Am Ende 6 Steigerungen über 80 m.', 'Grundlage', 50, 8),
    25: ('Lauf Intervalle', '15 min einlaufen, 6×1000 m in 4:50–5:00 mit 2 min Trab, 10 min auslaufen. Total rund 11 km.', 'Hart', 65, 11),
    26: ('Lauf Schwelle', '2 km einlaufen, 3×3 km in 5:05–5:15 pro km mit 3 min Trab, 2 km auslaufen. Total rund 13 km.', 'Hart', 75, 13),
    27: ('Lauf mit Tempo', '8 km locker, darin 4×4 min zügig (5:15–5:25 pro km) mit 2 min Trab.', 'Gemischt', 50, 8),
    29: ('Lauf mit Ironman-Tempo', '8 km locker, darin 3×5 min im Ironman-Tempo (6:20–6:50 pro km).', 'Grundlage', 50, 8),
}
VELO_Q = {  # Mi auf der Rolle: (Titel, Inhalt, Intensität, Dauer)
    1: ('Velo FTP-Test', 'Rolle. 15 min einfahren, Ramp Test oder 20-min-Test, 10 min ausfahren, danach 20 min locker. FTP in der Anleitung eintragen, daraus ergeben sich deine Leistungszonen.', 'Hart', 75),
    2: ('Velo Sweet Spot', 'Rolle. 15 min einfahren, 3×8 min Sweet Spot (88–93 % FTP) mit 4 min locker, Rest Z2.', 'Gemischt', 70),
    3: ('Velo Grundlage', 'Rolle. 60 min in Z2 (56–75 % FTP), Trittfrequenz 85–95.', 'Grundlage', 60),
    5: ('Velo Sweet Spot', 'Rolle. 15 min einfahren, 3×10 min Sweet Spot (88–93 % FTP) mit 4 min locker, Rest Z2.', 'Gemischt', 75),
    6: ('Velo Sweet Spot', 'Rolle. 15 min einfahren, 3×12 min Sweet Spot (88–93 % FTP) mit 4 min locker, Rest Z2.', 'Gemischt', 80),
    7: ('Velo Schwelle', 'Rolle. 15 min einfahren, 4×8 min an der Schwelle (95–100 % FTP) mit 4 min locker, Rest Z2.', 'Hart', 80),
    8: ('Velo Grundlage', 'Rolle. 60 min in Z2 (56–75 % FTP), Trittfrequenz 85–95.', 'Grundlage', 60),
    9: ('Velo FTP-Test', 'Rolle. Gleicher Test wie in Woche 1, danach 20 min locker. Neue FTP in der Anleitung eintragen.', 'Hart', 75),
    10: ('Velo Schwelle', 'Rolle. 15 min einfahren, 3×12 min an der Schwelle (95–100 % FTP) mit 5 min locker, Rest Z2.', 'Hart', 85),
    11: ('Velo Sweet Spot', 'Rolle. 15 min einfahren, 2×20 min Sweet Spot (88–93 % FTP) mit 5 min locker, Rest Z2.', 'Gemischt', 90),
    12: ('Velo Grundlage', 'Rolle. 75 min in Z2 (56–75 % FTP), Trittfrequenz 85–95.', 'Grundlage', 75),
    13: ('Velo Sweet Spot', 'Rolle. 15 min einfahren, 3×10 min Sweet Spot (88–93 % FTP), Rest Z2.', 'Gemischt', 70),
    14: ('Velo Sweet Spot', 'Rolle. 15 min einfahren, 3×15 min Sweet Spot (88–93 % FTP) mit 5 min locker, Rest Z2.', 'Gemischt', 90),
    15: ('Velo Schwelle', 'Rolle. 15 min einfahren, 4×10 min an der Schwelle (95–100 % FTP) mit 5 min locker, Rest Z2.', 'Hart', 90),
    16: ('Velo Sweet Spot', 'Rolle. 15 min einfahren, 3×15 min Sweet Spot (88–93 % FTP) mit 5 min locker, Rest Z2.', 'Gemischt', 90),
    17: ('Velo Grundlage', 'Rolle. 75 min in Z2, darin 3×5 min Sweet Spot.', 'Grundlage', 75),
    18: ('Velo locker', 'Rolle. 60 min in Z2, darin 3×3 min zügig.', 'Grundlage', 60),
    19: ('Velo locker', 'Rolle. 60 min ganz locker in Z1 bis Z2.', 'Locker', 60),
    20: ('Velo FTP-Test', 'Rolle. Gleicher Test wie in Woche 1 und 9, danach 20 min locker. Neue FTP eintragen, die Ironman-Watt rechnen sich neu.', 'Hart', 75),
    21: ('Velo Ironman-Tempo', '15 min einfahren, 2×30 min im Ironman-Tempo (65–72 % FTP) mit 5 min locker, Rest Z2.', 'Gemischt', 105),
    22: ('Velo Ironman-Tempo', '15 min einfahren, 3×30 min im Ironman-Tempo (65–72 % FTP) mit 5 min locker, Rest Z2.', 'Gemischt', 120),
    23: ('Velo Sweet Spot und Ironman-Tempo', '15 min einfahren, 3×15 min Sweet Spot, dann 30 min Ironman-Tempo, Rest Z2.', 'Gemischt', 120),
    24: ('Velo Grundlage', '75 min in Z2 (56–75 % FTP).', 'Grundlage', 75),
    25: ('Velo Ironman-Tempo', '15 min einfahren, 3×30 min im Ironman-Tempo (65–72 % FTP) mit 5 min locker, Rest Z2.', 'Gemischt', 120),
    26: ('Velo Schwelle', '15 min einfahren, 4×10 min an der Schwelle (95–100 % FTP), danach 30 min Z2.', 'Hart', 105),
    27: ('Velo Ironman-Tempo', '15 min einfahren, 2×45 min im Ironman-Tempo (65–72 % FTP), Rest Z2. Wettkampfverpflegung üben.', 'Gemischt', 135),
    29: ('Velo Ironman-Tempo', '15 min einfahren, 2×20 min im Ironman-Tempo, Rest locker.', 'Gemischt', 75),
}
TECHNIK = ['Wasserlage und Ausatmen (Seitlage mit Flossen, unter Wasser ganz ausatmen)', 'Atmung (3er-Atmung, einarmiges Kraulen)',
           'Armzug (Abschlagschwimmen, Faustschwimmen)', 'Rotation (Seitlage-Wechsel alle 3 Züge, Reissverschluss-Übung)',
           'Beinschlag (mit Brett und Flossen, locker aus der Hüfte)', 'Wasserfassen (Sculling, Catch-up)']


def r5(x):
    return int(5 * round(x / 5))


def schwimm_dauer(m, w):
    tempo = 3.0 - 0.7 * (w - 1) / 29  # min pro 100 m inkl. Pausen
    return max(15, r5(m / 100 * tempo + 5))


def velo_km(minuten, w):
    return r5(minuten / 60 * (25 + 3 * min(w, 26) / 26))


def schwimm_technik(m, w):
    stueck = min(AM_STUECK[w - 1], 200)
    rest = max(m - 200 - 400 - 100, stueck)
    n = max(1, rest // stueck)
    return (f'200 m einschwimmen. 8×50 m Technik: {TECHNIK[w % len(TECHNIK)]}, 20 s Pause. '
            f'{n}×{stueck} m Kraul sauber in Z2, 20 s Pause. 100 m ausschwimmen. Total {200 + 400 + n * stueck + 100} m.')


def schwimm_ausdauer(m, w):
    lang = AM_STUECK[w - 1]
    rest = max(0, m - 300 - lang - 100)
    teil = max(100, lang // 2 // 50 * 50)
    n = rest // teil
    serie = f', danach {n}×{teil} m mit 20 s Pause' if n else ''
    return (f'200 m einschwimmen, 2×50 m Technik. Hauptserie: {lang} m Kraul am Stück, ruhig und gleichmässig{serie}. '
            f'100 m ausschwimmen. Total {300 + lang + n * teil + 100} m.' + (' Ziel der Woche: ' + str(lang) + ' m am Stück.' if w in (7, 10, 13, 16, 20, 22, 25, 26) else ''))


def schwimm_tempo(m, w, see=False):
    n = max(4, (m - 300 - 200) // 100)
    ort = 'Im See im Neopren, wenn das Wasser mindestens 16 °C hat, sonst im Becken. Nie allein, immer mit Schwimmboje. ' if see else ''
    return ort + f'300 m einschwimmen. {n}×100 m zügig mit 15 s Pause, alle gleich schnell. 200 m ausschwimmen. Total {300 + n * 100 + 200} m.'


def kraft(w):
    if w <= 4:
        return ('Kraft Beine und Rumpf', 'Kniebeuge 3×8, rumänisches Kreuzheben 3×8, bulgarische Kniebeuge 2×8 pro Seite, Wadenheben 3×12, Unterarmstütz 3×40 s. Nie bis zum Muskelversagen.', 45)
    if w <= 20:
        if w % 2:
            return ('Kraft Ganzkörper A', 'Kniebeuge 3×6–8, Klimmzüge 3×6–10, Bankdrücken 3×6–8, Wadenheben 3×12, hängendes Beinheben 3×10, Unterarmstütz 3×45 s. 1–2 Wiederholungen in Reserve.', 45)
        return ('Kraft Ganzkörper B', 'Rumänisches Kreuzheben 3×6–8, Rudern 3×8–10, Schulterdrücken 3×8, Ausfallschritte 2×10 pro Seite, Face Pulls 3×15, Seitstütz 3×30 s pro Seite.', 45)
    return ('Kraft Erhalt', 'Kniebeuge 2×6, Kreuzheben 2×6, Klimmzüge 2×8, Wadenheben 2×12, Rumpf 10 min. Leicht, keine Muskelkater-Gefahr.', 30)


def einheit(datum, sport, titel, inhalt, intens, dauer=None, km=None):
    return {'datum': datum, 'sport': sport, 'titel': titel, 'inhalt': inhalt, 'intensitaet': intens, 'dauer': dauer, 'distanz': km}


def ruhe(datum, text='Kein Training. Schlaf und Essen sind heute das Training.'):
    return einheit(datum, 'Ruhe', 'Ruhetag', text, 'Ruhe')


def lauf_locker(d, km, steig=False, titel='Lauf locker'):
    return einheit(d, 'Lauf', titel, f'{km} km locker in Z2 ({LAUF_Z2}).' + (' Am Ende 6 Steigerungen über 80 m.' if steig else ''), 'Grundlage', r5(km * 6.25), km)


def lauf_lang(d, km, w):
    dauer = r5(km * 6.4)
    extra = ' Ab 90 min 40–60 g Kohlenhydrate pro Stunde.' if dauer >= 90 else ''
    if 14 <= w <= 16:
        extra += ' Die letzten 3 km im Marathontempo (5:50–6:05 pro km).'
    if w >= 21:
        extra += ' Wettkampfverpflegung testen.'
    return einheit(d, 'Lauf', 'Langer Lauf', f'{km} km gleichmässig in Z2 ({LANG_Z2}).{extra}', 'Grundlage', dauer, km)


def velo_lang(d, minuten, w):
    ort = 'Rolle' if w < 21 else 'Draussen, wenn das Wetter passt, sonst Rolle'
    if w == 25:
        ort = 'Wenn möglich eine Runde der Radstrecke Thun (rund 90 km) plus Zusatz im Flachen, sonst draussen oder Rolle'
    verpfl = ' Ab Minute 15 essen, 60–90 g Kohlenhydrate pro Stunde.' if minuten >= 150 else ''
    return einheit(d, 'Velo', 'Velo lang', f'{ort}. {minuten // 60}:{minuten % 60:02d} h gleichmässig in Z2 (56–75 % FTP), Trittfrequenz 85–95.{verpfl}', 'Grundlage', minuten, velo_km(minuten, w))


def koppel(d, minuten):
    return einheit(d, 'Lauf', 'Koppellauf', f'Direkt nach dem Velo {minuten} min locker laufen (6:10–6:40 pro km). Ziel: schnell den Rhythmus finden.', 'Grundlage', minuten, round(minuten / 6.4, 1))


def standard_woche(w, tage):
    mo, di, mi, do, fr, sa, so = tage
    out = []
    s_mo, s_mi, s_do = SCHWIMMEN[w]
    if s_mo:
        out.append(einheit(mo, 'Schwimmen', 'Schwimmen Technik', schwimm_technik(s_mo, w), 'Grundlage', schwimm_dauer(s_mo, w), s_mo / 1000))
    if w <= 27:
        t, txt, du = kraft(w)
        out.append(einheit(mo, 'Kraft', t, txt, 'Kraft', du))
    t, txt, i, du, km = TEMPO[w]
    out.append(einheit(di, 'Lauf', t, txt, i, du, km))
    if s_mi:
        out.append(einheit(mi, 'Schwimmen', 'Schwimmen Ausdauer', schwimm_ausdauer(s_mi, w), 'Grundlage', schwimm_dauer(s_mi, w), s_mi / 1000))
    t, txt, i, du = VELO_Q[w]
    out.append(einheit(mi, 'Velo', t, txt, i, du, velo_km(du, w)))
    out.append(lauf_locker(do, LOCKER[w], steig=w % 2 == 0))
    if s_do:
        out.append(einheit(do, 'Schwimmen', 'Freiwasser' if w >= 22 else 'Schwimmen Tempo', schwimm_tempo(s_do, w, see=w >= 22), 'Gemischt', schwimm_dauer(s_do, w), s_do / 1000))
    if w <= 4:
        out.append(einheit(do, 'Kraft', 'Kraft Oberkörper und Rumpf', 'Klimmzüge 3×6–8, Rudern 3×8–10, Liegestütze 3×10–15, Face Pulls 3×15, Seitstütz 3×30 s pro Seite.', 'Kraft', 40))
    out.append(ruhe(fr))
    vl, kl = VELO_LANG[w]
    out.append(velo_lang(sa, vl, w))
    if kl:
        out.append(koppel(sa, kl))
    out.append(lauf_lang(so, LANG[w], w))
    return out


def woche(w):
    tage = [START + dt.timedelta(days=7 * (w - 1) + i) for i in range(7)]
    mo, di, mi, do, fr, sa, so = tage
    if w == 4:  # 28.12.–3.1.
        return [
            einheit(mo, 'Schwimmen', 'Schwimmen Technik', schwimm_technik(800, w), 'Grundlage', schwimm_dauer(800, w), 0.8),
            einheit(mo, 'Kraft', *kraft(w)[:1], kraft(w)[1], 'Kraft', 40),
            lauf_locker(di, 6, steig=True),
            einheit(mi, 'Schwimmen', 'Schwimmen Ausdauer', schwimm_ausdauer(800, w), 'Grundlage', schwimm_dauer(800, w), 0.8),
            einheit(mi, 'Velo', 'Velo locker', 'Rolle. 45 min locker in Z1 bis Z2.', 'Locker', 45, velo_km(45, w)),
            ruhe(do, 'Silvester: 90 min Mittagsschlaf, Hauptmahlzeit gegen 18:30 Uhr, Snack um 22:30 Uhr, kein Alkohol vor dem Start. Start um Mitternacht in Schlieren.'),
            einheit(fr, 'Lauf', 'Neujahrsmarathon (Halbmarathon)', 'Start 00:00 Uhr. Du läufst 2 Runden zu 10,55 km und hörst danach auf; so wirst du im Halbmarathon klassiert. '
                    'Locker in 6:00–6:20 pro km, Ziel 2:07–2:15 h, kein Zeitziel. An jedem Posten trinken. Ein Marathon 3 Wochen nach dem Wiedereinstieg wäre zu viel.', 'Grundlage', 135, 21.1),
            einheit(sa, 'Velo', 'Velo locker', 'Rolle. 45 min ganz locker, nur die Beine bewegen.', 'Locker', 45, velo_km(45, w)),
            einheit(so, 'Schwimmen', 'Schwimmen locker', '600 m ruhig in Abschnitten nach Gefühl, dazwischen Technikübungen.', 'Locker', 30, 0.6),
        ]
    if w == 13:  # 1.3.–7.3.
        out = standard_woche(w, tage)
        out = [e for e in out if not (e['datum'] in (sa, so))]
        out += [einheit(sa, 'Velo', 'Velo locker', 'Rolle. 75 min locker in Z2, darin 3×2 min zügig.', 'Grundlage', 75, velo_km(75, w)),
                einheit(so, 'Lauf', 'Halbmarathon-Test', '3 km einlaufen, 21,1 km auf Zeit, 1 km auslaufen. Ziel 1:55 h (5:27 pro km), die ersten 5 km nicht schneller als 5:30. '
                        'Zeit, Ø Puls und Max Puls eintragen. Daraus wird das Ziel für Zürich bestätigt.', 'Wettkampf', 135, 25)]
        return out
    if w == 17:  # 29.3.–4.4. Generalprobe
        out = standard_woche(w, tage)
        out = [e for e in out if e['datum'] not in (sa, so)]
        out += [einheit(sa, 'Velo', 'Generalprobe Velo', 'Rolle. 50 km wie am Marathontag: locker in Z2 (60–70 % FTP), Verpflegung wie geplant testen.', 'Grundlage', 120, 50),
                einheit(sa, 'Lauf', 'Generalprobe Lauf', 'Direkt nach dem Velo 8 km im Marathontempo (5:50–6:05 pro km). So fühlt sich der Start in Zürich an.', 'Gemischt', 50, 8),
                lauf_locker(so, 14)]
        return out
    if w == 18:  # 5.4.–11.4. Zürich Marathon
        s_mo, s_mi, s_do = SCHWIMMEN[w]
        t, txt, i, du, km = TEMPO[w]
        tv, txv, iv, duv = VELO_Q[w]
        return [
            einheit(mo, 'Schwimmen', 'Schwimmen Technik', schwimm_technik(s_mo, w), 'Grundlage', schwimm_dauer(s_mo, w), s_mo / 1000),
            einheit(di, 'Lauf', t, txt, i, du, km),
            einheit(mi, 'Schwimmen', 'Schwimmen Ausdauer', schwimm_ausdauer(s_mi, w), 'Grundlage', schwimm_dauer(s_mi, w), s_mi / 1000),
            einheit(mi, 'Velo', tv, txv, iv, duv, velo_km(duv, w)),
            lauf_locker(do, 6, steig=True),
            einheit(do, 'Schwimmen', 'Schwimmen locker', schwimm_tempo(s_do, w), 'Grundlage', schwimm_dauer(s_do, w), s_do / 1000),
            ruhe(fr),
            einheit(sa, 'Velo', 'Velo Aktivierung', 'Rolle. 30 min locker, darin 3×1 min zügig.', 'Locker', 30, velo_km(30, w)),
            einheit(sa, 'Lauf', 'Lauf Aktivierung', '15 min locker mit 3 Steigerungen. Startunterlagen holen, früh essen, früh schlafen.', 'Locker', 15, 2.5),
            einheit(so, 'Velo', 'Velo vor dem Marathon', 'Rolle zu Hause. 50 km locker in Z2 (60–70 % FTP), so spät wie möglich, damit die Vorbelastung zählt, aber mit genug Zeit für die Anreise. '
                    'Während der Fahrt 60 g Kohlenhydrate pro Stunde, danach ein kleines Frühstück. Das ist dein Training für den Wechsel im Ironman.', 'Grundlage', 115, 50),
            einheit(so, 'Lauf', 'Zürich Marathon', 'Nach 50 km Velo: Ziel 4:05–4:20 h, Tempo 5:50–6:10 pro km, die ersten 10 km eher langsamer. Ab km 5 alle 25–30 min ein Gel (60 g Kohlenhydrate pro Stunde), an jedem Posten trinken. '
                    'Ab km 30 darfst du schneller werden, wenn es sich gut anfühlt.', 'Wettkampf', 255, 42.2),
        ]
    if w == 19:  # Erholung nach Zürich
        return [
            ruhe(mo, 'Kein Training nach dem Marathon. Viel essen, viel schlafen.'),
            einheit(di, 'Schwimmen', 'Schwimmen locker', '1000 m ganz locker, Kraul und Rücken gemischt.', 'Locker', 30, 1.0),
            einheit(mi, 'Velo', *VELO_Q[19][:1], VELO_Q[19][1], 'Locker', 60, velo_km(60, w)),
            einheit(mi, 'Schwimmen', 'Schwimmen Ausdauer', schwimm_ausdauer(1800, w), 'Grundlage', schwimm_dauer(1800, w), 1.8),
            einheit(do, 'Schwimmen', 'Schwimmen Tempo', schwimm_tempo(1500, w), 'Gemischt', schwimm_dauer(1500, w), 1.5),
            einheit(do, 'Kraft', *kraft(w)[:2], 'Kraft', 45),
            lauf_locker(fr, 5, titel='Lauf locker, erster Lauf nach Zürich'),
            einheit(sa, 'Velo', 'Velo lang', 'Rolle oder draussen. 2 h locker in Z2.', 'Grundlage', 120, velo_km(120, w)),
            lauf_locker(so, 8),
        ]
    if w == 27:  # 7.6.–13.6. Testtag
        out = standard_woche(w, tage)
        out = [e for e in out if e['datum'] not in (sa, so)]
        out += [einheit(sa, 'Schwimmen', 'Testtag Schwimmen', '3000 m am Stück im Neopren im See, sonst im Becken. Ironman-Tempo. Danach wie im Rennen wechseln und aufs Velo.', 'Grundlage', 75, 3.0),
                einheit(sa, 'Velo', 'Testtag Velo', '120 km im Ironman-Tempo (65–72 % FTP), Rennverpflegung genau wie am 4.7.', 'Gemischt', 270, 120),
                einheit(sa, 'Lauf', 'Testtag Lauf', '10 km im Ironman-Tempo (6:20–6:50 pro km), an jedem Kilometer kurz trinken.', 'Gemischt', 65, 10),
                lauf_locker(so, 6, titel='Lauf ganz locker')]
        return out
    if w == 28:  # 14.6.–20.6. Spiezathlon
        return [
            einheit(mo, 'Schwimmen', 'Schwimmen Technik', schwimm_technik(2000, w), 'Grundlage', schwimm_dauer(2000, w), 2.0),
            einheit(di, 'Lauf', 'Lauf mit Wettkampftempo', '10 km locker, darin 3×5 min im 10-km-Tempo (5:00–5:15 pro km).', 'Gemischt', 60, 10),
            einheit(mi, 'Schwimmen', 'Freiwasser', schwimm_tempo(2000, w, see=True), 'Gemischt', schwimm_dauer(2000, w), 2.0),
            einheit(mi, 'Velo', 'Velo Aktivierung', '60 min in Z2, darin 3×3 min im Wettkampftempo.', 'Grundlage', 60, velo_km(60, w)),
            lauf_locker(do, 6, steig=True),
            ruhe(fr),
            einheit(sa, 'Schwimmen', 'Spiezathlon Schwimmen', '1,5 km, Neopren obligatorisch. Zügig, Orientierung alle 6–8 Züge. Wechsel 1 sauber durchziehen.', 'Wettkampf', 40, 1.5),
            einheit(sa, 'Velo', 'Spiezathlon Velo', '40 km kontrolliert hart. Trinken und ein Gel wie im Ironman-Plan.', 'Wettkampf', 85, 40),
            einheit(sa, 'Lauf', 'Spiezathlon Lauf', '10 km in 5:15–5:30 pro km ohne Endspurt. Ein Vollgas-Lauf kostet Erholung, die du für Thun brauchst.', 'Wettkampf', 55, 10),
            einheit(so, 'Velo', 'Velo locker', '90 min ganz locker, Beine lockern.', 'Locker', 90, velo_km(90, w)),
        ]
    if w == 30:  # Ironman-Woche
        return [
            ruhe(mo),
            einheit(di, 'Schwimmen', 'Schwimmen locker', '300 m einschwimmen, 4×100 m zügig mit 30 s Pause, 600 m locker, 200 m ausschwimmen. Total 1500 m.', 'Grundlage', 40, 1.5),
            einheit(di, 'Lauf', 'Lauf Aktivierung', '8 km locker, darin 3×3 min im Ironman-Tempo (6:20–6:50 pro km).', 'Grundlage', 50, 8),
            einheit(mi, 'Velo', 'Velo Aktivierung', '1 h locker, darin 3×3 min im Renntempo. Velo danach nicht mehr verstellen.', 'Grundlage', 60, 25),
            einheit(do, 'Schwimmen', 'Freiwasser', '1500 m locker im Neopren, wenn möglich im Thunersee. Nie allein, immer mit Schwimmboje.', 'Grundlage', 40, 1.5),
            lauf_locker(do, 5),
            ruhe(fr, 'Anreise, Startunterlagen holen. Ab heute 8–10 g Kohlenhydrate pro kg, viel trinken.'),
            einheit(sa, 'Schwimmen', 'Aktivierung Schwimmen', '15 min locker im See, zwei kurze Antritte.', 'Locker', 15, 0.6),
            einheit(sa, 'Velo', 'Aktivierung Velo', '15 min locker, Schaltung und Bremsen prüfen. Danach Velo einchecken.', 'Locker', 15, 6),
            einheit(sa, 'Lauf', 'Aktivierung Lauf', '15 min locker mit 3 Steigerungen. Früh essen, früh schlafen.', 'Locker', 15, 2.5),
            einheit(so, 'Schwimmen', 'Ironman Schwimmen', '3,8 km im Thunersee. Hinten einreihen, ruhiger Rhythmus, alle 6–8 Züge orientieren. Ziel 1:35–1:50 h.', 'Wettkampf', 100, 3.8),
            einheit(so, 'Velo', 'Ironman Velo', '180,2 km, 2 Runden, rund 2200 Höhenmeter. Z2, 65–72 % der FTP, in Anstiegen höchstens 80 %. Essen ab Minute 15, 60–90 g Kohlenhydrate pro Stunde.', 'Wettkampf', 420, 180.2),
            einheit(so, 'Lauf', 'Ironman Marathon', '42,2 km, 3 Runden. 6:20–6:50 pro km, an jedem Posten 20 s gehen. Ziel 4:45–5:15 h.', 'Wettkampf', 300, 42.2),
        ]
    if w == 29:  # Tapering vor Thun
        out = standard_woche(w, tage)
        return [e for e in out if e['sport'] != 'Kraft']
    return standard_woche(w, tage)


def plan():
    rows = []
    for w in range(1, 31):
        for e in woche(w):
            e['woche'] = w
            e['phase'] = PHASEN[w]
            m = re.search(r'Total (\d+) m', e['inhalt'])
            if e['sport'] == 'Schwimmen' and m:  # Distanz und Dauer aus dem tatsächlichen Programm
                e['distanz'] = int(m.group(1)) / 1000
                e['dauer'] = schwimm_dauer(int(m.group(1)), w)
            rows.append(e)
    return rows


if __name__ == '__main__':
    p = plan()
    import collections
    print(len(p), 'Einheiten', collections.Counter(e['sport'] for e in p))
    for w in range(1, 31):
        h = sum(e['dauer'] or 0 for e in p if e['woche'] == w) / 60
        lk = sum(e['distanz'] or 0 for e in p if e['woche'] == w and e['sport'] == 'Lauf')
        sk = sum(e['distanz'] or 0 for e in p if e['woche'] == w and e['sport'] == 'Schwimmen')
        print(w, p and [e['datum'] for e in p if e['woche'] == w][0], f'{h:.1f} h', f'Lauf {lk:.0f} km', f'Schwimmen {sk:.1f} km')
