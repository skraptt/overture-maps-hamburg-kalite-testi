"""Berliner Mietspiegeltabelle 2026 (Stichtag 01.09.2025).

Ortsübliche Vergleichsmieten, Nettokaltmiete EUR/m² monatlich, for flats fully equipped by
the landlord (Sammelheizung, Bad and WC in the flat). Three Wohnlagen; each table row has
untere Spanne, Mittelwert, obere Spanne. Transcribed exactly from the official table
(Senatsverwaltung für Stadtentwicklung, Bauen und Wohnen). Values are only looked up,
never altered.

Notes from the table:
* 1973-1990 "Ost" includes Wendewohnungen; the West/Ost assignment follows the district
  boundaries of 31.12.2000 (West-Staaken: 02.10.1990).
* 1991-2001 excludes Wendewohnungen.
* For flats completed up to 1949 without Sammelheizung and/or without Bad (with WC in the
  flat) the table allows a deduction of 0,33 EUR/m²; this is outside the qualified Mietspiegel
  and not applied here.
"""
from __future__ import annotations

import re

SOURCE = "Berliner Mietspiegeltabelle 2026 (Stichtag 01.09.2025), Senatsverwaltung für Stadtentwicklung, Bauen und Wohnen"

LAGEN = {"einfach": (1, 67), "mittel": (68, 129), "gut": (130, 189)}

AGES = [  # id, label in the table, Turkish label
    ("1918", "bis 1918", "1918 ve öncesi (Altbau)"),
    ("1949", "1919 bis 1949", "1919 – 1949"),
    ("1964", "1950 bis 1964", "1950 – 1964"),
    ("1972", "1965 bis 1972", "1965 – 1972"),
    ("1985W", "1973 bis 1985 West", "1973 – 1985, Batı Berlin"),
    ("1990W", "1986 bis 1990 West", "1986 – 1990, Batı Berlin"),
    ("1990O", "1973 bis 1990 Ost", "1973 – 1990, Doğu Berlin"),
    ("2001", "1991 bis 2001", "1991 – 2001"),
    ("2009", "2002 bis 2009", "2002 – 2009"),
    ("2015", "2010 bis 2015", "2010 – 2015"),
    ("2019", "2016 bis 2019", "2016 – 2019"),
    ("2024", "2020 bis 2024", "2020 – 2024"),
]

# Zeile | Bezugsfertigkeit (block start only) | Wohnfläche | untere Spanne | Mittelwert | obere Spanne
_RAW = """
1|bis 1918|bis unter 35|6,53|9,58|13,43
2||35 bis unter 40|7,06|10,04|14,21
3||40 bis unter 45|7,01|9,27|12,25
4||45 bis unter 50|6,80|8,01|10,75
5||50 bis unter 55|6,13|8,01|11,33
6||55 bis unter 60|6,45|8,42|11,93
7||60 bis unter 65|5,91|8,27|11,85
8||65 bis unter 70|5,91|8,14|12,21
9||70 bis unter 75|6,24|8,46|11,65
10||75 bis unter 85|5,91|7,56|10,76
11||85 bis unter 120|5,52|7,19|10,99
12||ab 120|5,38|6,48|11,24
13|1919 bis 1949|bis unter 40|7,25|8,58|10,43
14||40 bis unter 50|6,57|7,82|10,01
15||50 bis unter 60|6,29|7,60|9,63
16||ab 60|5,78|6,99|9,12
17|1950 bis 1964|bis unter 35|6,64|8,07|10,23
18||35 bis unter 40|6,61|7,72|9,97
19||40 bis unter 55|6,23|7,32|9,53
20||55 bis unter 60|6,01|6,99|8,89
21||ab 60|5,77|6,63|8,00
22|1965 bis 1972|bis unter 35|6,64|8,07|10,23
23||35 bis unter 40|6,61|7,72|9,97
24||40 bis unter 55|6,23|7,32|9,53
25||55 bis unter 60|6,01|6,99|8,89
26||60 bis unter 85|5,54|6,35|7,55
27||ab 85|5,45|6,05|6,97
28|1973 bis 1985 West|bis unter 35|6,64|8,07|10,23
29||35 bis unter 40|6,61|7,72|9,97
30||40 bis unter 55|6,23|7,32|9,53
31||55 bis unter 60|6,01|6,99|8,89
32||60 bis unter 70|6,19|7,03|9,30
33||70 bis unter 90|6,18|7,26|8,43
34||ab 90|5,72|6,86|8,76
35|1986 bis 1990 West|bis unter 55|7,05|9,07|10,93
36||55 bis unter 60|7,37|9,36|11,36
37||60 bis unter 65|6,69|9,16|11,94
38||65 bis unter 70|5,62|8,90|10,93
39||70 bis unter 75|6,59|8,92|10,19
40||75 bis unter 85|7,10|8,63|10,04
41||85 bis unter 95|5,72|8,47|9,86
42||ab 95|6,60|8,75|10,81
43|1973 bis 1990 Ost|bis unter 40|6,82|7,78|9,01
44||40 bis unter 60|6,07|6,67|7,60
45||60 bis unter 100|5,20|5,77|6,36
46||ab 100|5,11|5,60|6,00
47|1991 bis 2001|bis unter 55|7,05|9,07|10,93
48||55 bis unter 60|7,37|9,36|11,36
49||60 bis unter 65|6,69|9,16|11,94
50||65 bis unter 70|5,62|8,90|10,93
51||70 bis unter 75|6,59|8,92|10,19
52||75 bis unter 85|7,10|8,63|10,04
53||85 bis unter 95|5,72|8,47|9,86
54||ab 95|6,60|8,75|10,81
55|2002 bis 2009|bis unter 55|7,05|9,07|10,93
56||55 bis unter 60|7,37|9,36|11,36
57||60 bis unter 65|6,69|9,16|11,94
58||65 bis unter 70|5,62|8,90|10,93
59||70 bis unter 75|6,59|8,92|10,19
60||75 bis unter 85|7,10|8,63|10,04
61||85 bis unter 95|5,72|8,47|9,86
62||ab 95|6,60|8,75|10,81
63|2010 bis 2015|alle|7,50|10,38|15,91
64|2016 bis 2019|alle|9,79|12,77|18,19
65|2020 bis 2024|bis unter 60|9,99|15,25|22,70
66||60 bis unter 80|9,37|15,17|18,39
67||ab 80|9,11|14,11|19,28
68|bis 1918|bis unter 35|8,07|11,05|14,35
69||35 bis unter 40|8,44|11,06|15,13
70||40 bis unter 65|6,46|8,49|12,59
71||65 bis unter 70|6,45|9,00|11,70
72||70 bis unter 80|6,09|7,90|11,70
73||80 bis unter 90|6,66|8,27|11,73
74||90 bis unter 100|5,95|7,65|11,52
75||100 bis unter 105|5,95|7,87|12,63
76||105 bis unter 120|5,48|7,29|11,43
77||ab 120|5,75|7,56|11,21
78|1919 bis 1949|bis unter 40|7,74|8,83|10,51
79||40 bis unter 45|7,03|8,28|10,38
80||45 bis unter 60|6,32|7,73|9,80
81||ab 60|5,90|7,30|9,55
82|1950 bis 1964|bis unter 35|6,55|8,54|10,62
83||35 bis unter 40|6,60|7,78|10,49
84||40 bis unter 45|6,70|7,72|10,01
85||ab 45|5,90|7,08|9,25
86|1965 bis 1972|bis unter 35|6,80|8,10|13,01
87||35 bis unter 40|6,60|7,78|10,49
88||40 bis unter 45|6,70|7,72|10,01
89||ab 45|5,77|6,65|8,74
90|1973 bis 1985 West|bis unter 35|6,80|8,10|13,01
91||35 bis unter 40|6,60|7,78|10,49
92||40 bis unter 45|6,70|7,72|10,01
93||45 bis unter 70|7,18|8,21|9,76
94||70 bis unter 85|6,65|8,09|10,30
95||ab 85|6,79|8,35|10,70
96|1986 bis 1990 West|bis unter 50|8,04|10,03|12,25
97||50 bis unter 55|7,98|9,61|10,76
98||55 bis unter 60|8,87|9,97|11,49
99||60 bis unter 65|7,93|9,56|12,17
100||65 bis unter 70|7,79|9,80|11,36
101||70 bis unter 105|7,18|9,22|11,31
102||ab 105|7,87|9,80|11,58
103|1973 bis 1990 Ost|bis unter 40|6,63|7,64|9,84
104||40 bis unter 60|5,92|6,51|7,71
105||ab 60|5,30|5,89|6,63
106|1991 bis 2001|bis unter 50|8,04|10,03|12,25
107||50 bis unter 55|7,98|9,61|10,76
108||55 bis unter 60|8,87|9,97|11,49
109||60 bis unter 65|7,93|9,56|12,17
110||65 bis unter 70|7,79|9,80|11,36
111||70 bis unter 75|8,05|9,54|10,70
112||75 bis unter 105|7,91|9,38|10,92
113||ab 105|7,87|9,80|11,58
114|2002 bis 2009|bis unter 50|8,04|10,03|12,25
115||50 bis unter 55|7,98|9,61|10,76
116||55 bis unter 60|8,87|9,97|11,49
117||60 bis unter 65|7,93|9,56|12,17
118||65 bis unter 70|7,79|9,80|11,36
119||ab 70|6,89|10,61|15,04
120|2010 bis 2015|bis unter 70|9,19|12,60|17,60
121||70 bis unter 95|8,78|11,39|15,64
122||ab 95|9,88|12,54|18,79
123|2016 bis 2019|bis unter 70|10,08|13,48|18,64
124||70 bis unter 95|10,24|14,42|17,68
125||ab 95|9,24|13,18|20,88
126|2020 bis 2024|bis unter 50|12,52|19,04|26,81
127||50 bis unter 65|10,78|19,92|24,04
128||65 bis unter 95|12,48|17,33|22,40
129||ab 95|11,79|15,15|21,02
130|bis 1918|bis unter 35|7,62|11,75|16,43
131||35 bis unter 40|8,57|11,67|14,92
132||40 bis unter 45|7,20|9,54|14,40
133||45 bis unter 50|6,70|9,64|13,32
134||50 bis unter 60|6,89|9,03|13,16
135||60 bis unter 70|7,09|9,46|13,54
136||70 bis unter 80|6,25|8,97|13,66
137||80 bis unter 90|6,75|8,80|12,17
138||90 bis unter 110|6,60|8,45|12,99
139||ab 110|6,30|8,84|13,24
140|1919 bis 1949|bis unter 35|7,19|9,47|14,79
141||35 bis unter 40|7,40|9,07|11,42
142||40 bis unter 45|6,80|8,54|11,10
143||45 bis unter 65|6,84|8,82|11,74
144||ab 65|6,37|8,11|11,93
145|1950 bis 1964|bis unter 35|7,19|9,47|14,79
146||35 bis unter 40|7,40|9,07|11,42
147||40 bis unter 45|6,80|8,54|11,10
148||45 bis unter 90|6,07|7,56|10,92
149||ab 90|7,49|10,00|12,78
150|1965 bis 1972|bis unter 35|7,19|9,47|14,79
151||35 bis unter 40|7,40|9,07|11,42
152||40 bis unter 45|6,80|8,54|11,10
153||45 bis unter 90|6,07|7,56|10,92
154||ab 90|7,49|10,00|12,78
155|1973 bis 1985 West|bis unter 50|6,96|9,06|11,98
156||50 bis unter 85|7,12|9,42|12,41
157||ab 85|7,98|10,39|13,80
158|1986 bis 1990 West|bis unter 50|8,33|11,13|14,96
159||50 bis unter 60|8,26|10,34|14,45
160||60 bis unter 65|8,74|10,57|12,75
161||65 bis unter 75|7,52|11,06|13,21
162||75 bis unter 105|8,40|10,63|13,96
163||105 bis unter 125|8,82|12,15|16,10
164||ab 125|8,07|12,90|16,77
165|1973 bis 1990 Ost|bis unter 40|7,03|7,79|9,20
166||40 bis unter 60|6,30|7,07|9,28
167||60 bis unter 85|5,51|6,18|7,23
168||ab 85|5,26|6,31|9,65
169|1991 bis 2001|bis unter 50|8,33|11,13|14,96
170||50 bis unter 60|8,26|10,34|14,45
171||60 bis unter 65|8,74|10,57|12,75
172||65 bis unter 75|7,52|11,06|13,21
173||75 bis unter 105|8,40|10,63|13,96
174||105 bis unter 125|8,82|12,15|16,10
175||ab 125|8,07|12,90|16,77
176|2002 bis 2009|bis unter 75|8,62|10,91|13,92
177||75 bis unter 105|7,88|11,85|16,83
178||105 bis unter 125|8,82|12,15|16,10
179||ab 125|8,07|12,90|16,77
180|2010 bis 2015|bis unter 60|8,99|15,34|19,32
181||60 bis unter 85|9,99|15,37|17,65
182||85 bis unter 110|8,89|13,69|19,16
183||ab 110|11,26|15,15|17,82
184|2016 bis 2019|bis unter 60|12,06|17,23|26,05
185||60 bis unter 85|12,45|18,94|23,43
186||ab 85|10,91|17,47|21,00
187|2020 bis 2024|bis unter 60|11,31|22,59|27,84
188||60 bis unter 85|11,25|19,54|26,69
189||ab 85|10,28|18,42|23,49
"""


def _f(s: str) -> float:
    return float(s.replace(",", "."))


def _parse():
    """-> {lage: {age_id: [(lower, upper, row, low, median, high), ...]}}"""
    label_to_id = {lbl.lower(): i for i, lbl, _ in AGES}
    table: dict = {l: {} for l in LAGEN}
    age = None
    for line in _RAW.strip().splitlines():
        row, period, size, lo, med, hi = line.split("|")
        row = int(row)
        lage = next(l for l, (a, b) in LAGEN.items() if a <= row <= b)
        if period:
            age = label_to_id[period.lower()]
        if size == "alle":
            lower, upper = 0.0, float("inf")
        elif m := re.fullmatch(r"bis unter (\d+)", size):
            lower, upper = 0.0, float(m[1])
        elif m := re.fullmatch(r"(\d+) bis unter (\d+)", size):
            lower, upper = float(m[1]), float(m[2])
        elif m := re.fullmatch(r"ab (\d+)", size):
            lower, upper = float(m[1]), float("inf")
        else:
            raise ValueError(line)
        table[lage].setdefault(age, []).append((lower, upper, row, _f(lo), _f(med), _f(hi)))
    for lage in table:
        for rows in table[lage].values():  # classes must be contiguous
            assert rows[0][0] == 0 and rows[-1][1] == float("inf")
            assert all(a[1] == b[0] for a, b in zip(rows, rows[1:]))
    return table


TABLE = _parse()


def lookup(age_id: str, flat_m2: float, lage: str) -> dict | None:
    for lower, upper, row, lo, med, hi in TABLE[lage][age_id]:
        if lower <= flat_m2 < upper:
            return {"row": row, "low": lo, "median": med, "high": hi,
                    "size_label": f"{lower:g}–{upper:g} m²" if upper != float("inf") else f"{lower:g} m² ve üstü"}
    return None
