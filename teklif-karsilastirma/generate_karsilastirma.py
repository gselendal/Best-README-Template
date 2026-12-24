#!/usr/bin/env python3
"""Rönesans iskele teklifleri: 24.11.2026 TL vs 24.12.2026 USD birim fiyat karşılaştırması."""

from __future__ import annotations

from collections import defaultdict
from copy import copy
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import DataPoint
from openpyxl.formatting.rule import ColorScaleRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.drawing.line import LineProperties
from openpyxl.chart.legend import Legend
from openpyxl.worksheet.page import PageMargins
from pathlib import Path

OUT = Path(__file__).with_name(
    "Ronesans_Iskele_Birim_Fiyat_Karsilastirma_2026-11-24_vs_2026-12-24.xlsx"
)

# TCMB gösterge kurları (kaynak: tcmb.gov.tr günlük XML)
FX = {
    "2026-11-24": {"alis": 50.5376, "satis": 50.6286, "bulten": "2026/221"},
    "2026-12-24": {"alis": 51.4146, "satis": 51.5072, "bulten": "2026/243"},
}
for d, v in FX.items():
    v["orta"] = round((v["alis"] + v["satis"]) / 2, 4)

KUR_KASIM = FX["2026-11-24"]["orta"]
KUR_ARALIK = FX["2026-12-24"]["orta"]

# Aralık 2026 teklifi (USD) — PDF satırları, tekrarlayan kalemler ayrı tutuldu
ARALIK_SATIRLAR = [
    (10.40, "2020348304204", "Flanşlı İskele Dikme Elemanı 200 (4F) 48*3.2 F=10 CB DG", 3012, 18.12, 54590.24, 31324.80),
    (12.82, "2020348325251", "Flanşlı İskele Dikme Elemanı 250 (5F) 48*3.2 F=10 DG", 410, 21.11, 8654.87, 5256.20),
    (13.80, "2020348326300", "Flanşlı İskele Dikme Elemanı 300 (6F) (48*3.2) DG", 29365, 27.18, 798287.39, 405237.00),
    (7.94, "2020348323150", "Flanşlı İskele Dikme Elemanı 150 (3F) 48*3.2 F=10 DG", 57, 13.41, 764.49, 452.58),
    (10.40, "2020348304204", "Flanşlı İskele Dikme Elemanı 200 (4F) 48*3.2 F=10 CB DG", 1215, 18.12, 22020.96, 12636.00),
    (12.82, "2020348325251", "Flanşlı İskele Dikme Elemanı 250 (5F) 48*3.2 F=10 DG", 17, 21.11, 358.86, 217.94),
    (5.49, "2020348322100", "Flanşlı İskele Dikme Elemanı 100 (2F) 48*3.2 F=10 DG", 786, 9.53, 7488.17, 4315.14),
    (7.94, "2020348323150", "Flanşlı İskele Dikme Elemanı 150 (3F) 48*3.2 F=10 DG", 1939, 13.41, 26006.10, 15395.66),
    (10.40, "2020348304204", "Flanşlı İskele Dikme Elemanı 200 (4F) 48*3.2 F=10 CB DG", 332, 18.12, 6017.25, 3452.80),
    (1.70, "2021330000025", "Flanşlı İskele Başlangıç Ayak 25 DG", 10023, 5.25, 52648.31, 17039.10),
    (3.40, "2027138401075", "Alt Ayar Mili 38/75 (38*4) EG", 4592, 7.94, 36456.78, 15612.80),
    (3.40, "2027138401075", "Alt Ayar Mili 38/75 (38*4) EG", 5777, 7.94, 45864.72, 19641.80),
    (6.47, "2021348322150", "Flanşlı İskele Yatay Bağlantı 150 (Döküm) 3.20 DG", 35403, 10.29, 364171.97, 229057.41),
    (3.14, "2021348302070", "Flanşlı İskele Yatay Bağlantı 70 (Döküm) 3.00 DG", 28703, 6.12, 175580.38, 90127.42),
    (4.64, "2021348302104", "Flanşlı İskele Yatay Bağlantı 104 (Döküm) (48*3.0) DG", 18983, 7.74, 146924.74, 88081.12),
    (5.66, "2021348303135", "Flanşlı İskele Yatay Bağlantı 135 (Döküm) (48*3.0) DG", 15491, 9.05, 140231.92, 87679.06),
    (5.51, "2021348302132", "Flanşlı İskele Yatay Bağlantı 132 UU Döküm (48*3.0) DG", 1986, 8.92, 17712.94, 10942.86),
    (3.14, "2021348302070", "Flanşlı İskele Yatay Bağlantı 70 (Döküm) 3.00 DG", 1921, 6.12, 11751.03, 6031.94),
    (6.91, "2021340252236", "Flanşlı İskele Çaprazı 236 (132*200) DG", 241, 14.09, 3396.10, 1665.31),
    (5.72, "2021340252215", "Flanşlı İskele Çaprazı 215 (70*200) DG", 12424, 13.30, 165219.48, 71065.28),
    (4.26, "2021340252141", "Flanşlı İskele Çaprazı 140 (104*100) DG", 754, 11.79, 8888.64, 3212.04),
    (6.91, "2021340252236", "Flanşlı İskele Çaprazı 236 (132*200) DG", 960, 14.09, 13528.04, 6633.60),
    (5.72, "2021340252215", "Flanşlı İskele Çaprazı 215 (70*200) DG", 8, 13.30, 106.39, 45.76),
    (2.96, "2021340252080", "Flanşlı İskele Çaprazı 80 (70*50) DG", 128, 10.08, 1290.41, 378.88),
    (5.74, "2021340252210", "Flanşlı İskele Çaprazı 210 (150*150) DG", 480, 13.60, 6529.50, 2755.20),
    (5.72, "2021340252215", "Flanşlı İskele Çaprazı 215 (70*200) DG", 16, 13.30, 212.77, 91.52),
    (6.49, "2021340252250", "Flanşlı İskele Çaprazı 250 (150*200) DG", 5346, 14.32, 76539.60, 34695.54),
    (5.72, "2021340252215", "Flanşlı İskele Çaprazı 215 (70*200) DG", 480, 13.30, 6383.24, 2745.60),
    (4.91, "ÖZEL", "Flanşlı İskele Yatay Çaprazı (70*104)", 1105, 8.37, 9252.04, 5425.55),
    (5.73, "ÖZEL", "Flanşlı İskele Yatay Çaprazı (70*140)", 40, 9.41, 376.26, 229.20),
    (5.59, "ÖZEL", "Flanşlı İskele Yatay Çaprazı (109*109)", 132, 9.20, 1214.38, 737.88),
    (5.47, "ÖZEL", "Flanşlı İskele Yatay Çaprazı (109*140)", 8, 9.10, 72.77, 43.76),
    (4.91, "ÖZEL", "Flanşlı İskele Yatay Çaprazı (70.8*109)", 200, 8.37, 1674.58, 982.00),
    (6.17, "ÖZEL", "Flanşlı İskele Yatay Çaprazı (109*136)", 280, 9.92, 2778.56, 1727.60),
    (5.59, "2018305488150", "Bağlantı Borusu D=48*3.20 mm L=150 cm DG", 1843, 8.17, 15059.31, 10302.37),
    (3.63, "2018305488100", "Bağlantı Borusu D=48*3.20 mm L=100 cm DG", 1063, 5.52, 5864.48, 3858.69),
    (7.46, "ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=200 cm DG", 6571, 10.91, 71672.55, 49019.66),
    (11.18, "ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=300 cm DG", 1642, 16.37, 26873.35, 18357.56),
    (9.31, "ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=250 cm DG", 2, 13.67, 27.33, 18.62),
    (13.04, "ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=350 cm DG", 216, 19.07, 4119.91, 2816.64),
    (14.91, "ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=400 cm DG", 117, 21.80, 2550.03, 1744.47),
    (18.63, "2018305488500", "Bağlantı Borusu D=48*3.20 mm L=500 cm DG", 145, 27.24, 3949.17, 2701.35),
]

# Kasım 2026 revize teklif (TL)
KASIM_SATIRLAR = [
    (1, "2020348305251", 10.67, "Flanşlı İskele Dikme Elemanı 225 (5F) CB DG", 45, 1095.96, 49318.28, 480.15),
    (2, "2020348302101", 4.57, "Flanşlı İskele Dikme Elemanı 100 (2F) CB DG", 107, 497.73, 53257.34, 488.99),
    (3, "2020348303151", 5.57, "Flanşlı İskele Dikme Elemanı 150 (3F) CB DG", 1422, 709.23, 1008531.85, 7920.54),
    (4, "2020348304201", 8.42, "Flanşlı İskele Dikme Elemanı 200 (4F) CB DG", 4575, 901.63, 4124969.37, 38521.50),
    (5, "2020348305251", 10.67, "Flanşlı İskele Dikme Elemanı 250 (5F) CB DG", 1750, 1095.96, 1917933.15, 18672.50),
    (6, "2020348304200", 9.00, "Flanşlı İskele Dikme Elemanı 200 (4F) DG", 8687, 931.66, 8093355.61, 78183.00),
    (7, "2020348305250", 11.20, "Flanşlı İskele Dikme Elemanı 250 (5F) DG", 441, 1126.25, 496677.00, 4939.20),
    (8, "2020348306300", 13.00, "Flanşlı İskele Dikme Elemanı 300 (6F) DG", 64300, 1265.60, 81378125.01, 835900.00),
    (9, "2021330000025", 1.70, "Flanşlı İskele Başlangıç Ayak 25 DG", 14640, 272.12, 3983797.27, 24888.00),
    (10, "2027138405075", 6.40, "Ayarlı Dört Yollu Başlık 38/75 (38*4) EG", 2894, 688.15, 1991498.14, 18521.60),
    (11, "2027138421075", 7.86, "Tekerlek Frenli Fiber + Alt Ayar Mili 38/75 EG", 10836, 1928.95, 20902148.79, 85170.96),
    (12, "2027138401075", 3.40, "Alt Ayar Mili 38/75 (38*4) EG", 2297, 411.29, 944728.08, 7809.80),
    (13, "2021348302104", 4.64, "Flanşlı İskele Yatay Bağlantı 109 (Döküm) (48*3.0) DG", 173000, 400.96, 69365837.80, 802720.00),
    (14, "2021348303135", 5.66, "Flanşlı İskele Yatay Bağlantı 140 (Döküm) (48*3.0) DG", 76961, 468.96, 36091719.07, 435599.26),
    (15, "2021348302150", 5.96, "Flanşlı İskele Yatay Bağlantı 157 (Döküm) 3.00 DG", 37111, 502.66, 18654287.63, 221181.56),
    (16, "2021348302250", 9.35, "Flanşlı İskele Yatay Bağlantı 257 (Döküm) (48*3.0) DG", 106, 728.31, 77200.83, 991.10),
    (17, "2021348302070", 3.14, "Flanşlı İskele Yatay Bağlantı 70 (Döküm) 3.00 DG", 18699, 316.90, 5925657.00, 58714.86),
    (18, "2018305483150", 4.85, "Bağlantı Borusu D=48*3.00 mm L=140 cm DG", 1986, 410.29, 814838.12, 9632.10),
    (19, "2018305483075", 2.62, "Bağlantı Borusu D=48*3.00 mm L=75 cm DG", 1921, 213.39, 409927.38, 5033.02),
    (20, "2021340252224", 7.83, "Flanşlı İskele Çaprazı 224 (109*200) (48*2.5) DG", 35343, 730.10, 25803765.26, 276735.69),
    (21, "2021340302236", 8.27, "Flanşlı İskele Çaprazı 236 (132*200) (48*2.5) DG", 241, 766.03, 184612.96, 1993.07),
    (22, "2021348302240", 8.50, "Flanşlı İskele Çaprazı 240 (140*200) 48x2.5 DG", 13779, 774.88, 10677043.27, 117121.50),
    (23, "2021348302251", 8.50, "Flanşlı İskele Çaprazı 250 (157*200) 48x2.5 DG", 5048, 771.40, 3894013.07, 42908.00),
    (24, "2021348302215", 7.46, "Flanşlı İskele Çaprazı 215 (70*200) 48x2.5 DG", 12326, 711.67, 8772000.66, 91951.96),
    (25, "2021340252141", 5.33, "Flanşlı İskele Çaprazı 140 (104*100) 48x2.5 DG", 754, 569.65, 429517.61, 4018.82),
    (26, "2021348302240", 6.13, "Flanşlı İskele Çaprazı 167 (140*100) 48x2.5 DG", 960, 630.04, 604839.31, 5884.80),
    (27, "2021340252215", 4.71, "Flanşlı İskele Çaprazı 119 (70*100) DG 48x2.5 DG", 8, 521.03, 4168.26, 37.68),
    (28, "2021340252080", 3.57, "Flanşlı İskele Çaprazı 80 (70*50) DG 48x2.5 DG", 128, 449.85, 57580.40, 456.96),
    (29, "2021340252215", 6.13, "Flanşlı İskele Çaprazı 167 (140*150) 48x2.5 DG", 480, 619.45, 297335.88, 2942.40),
    (30, "2021340252215", 6.07, "Flanşlı İskele Çaprazı 165 (70*150) 48x2.5 DG", 16, 625.24, 10003.82, 97.12),
    (31, "2021348302215", 7.46, "Flanşlı İskele Çaprazı 215 (70*200) 48x2.5 DG", 480, 706.63, 339184.54, 3580.80),
    (32, "2021348302132", 4.69, "Flanşlı İskele Yatay Bağlantı 132 Döküm (48*2.5) DG 73x109", 1105, 462.04, 510555.64, 5182.45),
    (33, "2021348302150", 5.54, "Flanşlı İskele Yatay Bağlantı 157 Döküm (48*2.5) DG 73x140", 40, 481.54, 19261.67, 221.60),
    (34, "2021348252154", 5.19, "Flanşlı İskele Yatay Bağlantı 145 Döküm (48*2.5) DG 109x109", 2725, 454.84, 1239445.81, 14142.75),
    (35, "2021348252164", 5.89, "Flanşlı İskele Yatay Bağlantı 169 Döküm (48*2.5) DG 109x140", 2176, 496.52, 1080429.26, 12816.64),
    (36, "2021348302132", 4.69, "Flanşlı İskele Yatay Bağlantı 132 Döküm (48*2.5) DG 73x109", 200, 462.04, 92408.26, 938.00),
    (37, "2021348252164", 5.89, "Flanşlı İskele Yatay Bağlantı 169 Döküm (48*2.5) DG 109x140", 280, 496.52, 139025.82, 1649.20),
    (38, "4020200104848", 1.10, "İskele Kelepçesi 48*48 Döküm Sabit", 3079, 178.19, 548657.48, 3386.90),
    (39, "2018305483101", 3.40, "Bağlantı Borusu D=48*3.00 mm L=100 cm DG", 1063, 273.96, 291217.25, 3614.20),
    (40, "2018305483150", 4.85, "Bağlantı Borusu D=48*3.00 mm L=150 cm DG", 1879, 410.29, 770936.98, 9113.15),
    (41, "2018305483200", 6.99, "Bağlantı Borusu D=48*3.00 mm L=200 cm DG", 5746, 539.96, 3102632.28, 40164.54),
    (42, "2018305483250", 8.74, "Bağlantı Borusu D=48*3.00 mm L=250 cm DG", 199, 675.37, 134398.31, 1739.26),
    (43, "2018305483300", 10.48, "Bağlantı Borusu D=48*3.00 mm L=300 cm DG", 4902, 809.41, 3967746.45, 51372.96),
    (44, "2018305483350", 12.23, "Bağlantı Borusu D=48*3.00 mm L=350 cm DG", 309, 943.64, 291584.00, 3779.07),
    (45, "2018305483400", 13.98, "Bağlantı Borusu D=48*3.00 mm L=400 cm DG", 117, 1078.47, 126181.01, 1635.66),
    (46, "2018305483500", 17.47, "Bağlantı Borusu D=48*3.00 mm L=500 cm DG", 145, 1459.06, 211564.16, 2533.15),
    (47, "2028370224150", 4.24, "PFY Tekmelik Sac Yüzeyli L:150 DG", 2, 417.61, 835.21, 8.48),
    (48, "2028300552520", 36.37, "Merdiven (2.50*2.00) Gen: 55 cm. DG", 41, 4245.06, 174047.46, 1491.17),
    (49, "2028301002520", 5.34, "Merdiven Korkuluğu 250*200 cm DG", 82, 694.20, 56924.40, 437.88),
]

# Eşleştirme: Aralık anahtarı -> Kasım anahtarları + meta
# Anahtar = (kod, malzeme adı) çünkü Kasım listesinde aynı kod farklı ürüne yazılmış.
ESLESMELER = [
    {
        "grup": "Aksesuar",
        "tip": "Kod eşleşmesi",
        "guven": "Yüksek",
        "aralik": ("2021330000025", "Flanşlı İskele Başlangıç Ayak 25 DG"),
        "kasim": [("2021330000025", "Flanşlı İskele Başlangıç Ayak 25 DG")],
        "not": "Aynı kod, aynı birim ağırlık (1,70 kg).",
    },
    {
        "grup": "Aksesuar",
        "tip": "Kod eşleşmesi",
        "guven": "Yüksek",
        "aralik": ("2027138401075", "Alt Ayar Mili 38/75 (38*4) EG"),
        "kasim": [("2027138401075", "Alt Ayar Mili 38/75 (38*4) EG")],
        "not": "Aynı kod, aynı birim ağırlık (3,40 kg).",
    },
    {
        "grup": "Yatay bağlantı",
        "tip": "Kod eşleşmesi",
        "guven": "Yüksek",
        "aralik": ("2021348302070", "Flanşlı İskele Yatay Bağlantı 70 (Döküm) 3.00 DG"),
        "kasim": [("2021348302070", "Flanşlı İskele Yatay Bağlantı 70 (Döküm) 3.00 DG")],
        "not": "Aynı kod, aynı birim ağırlık (3,14 kg).",
    },
    {
        "grup": "Yatay bağlantı",
        "tip": "Kod eşleşmesi",
        "guven": "Yüksek",
        "aralik": ("2021348302104", "Flanşlı İskele Yatay Bağlantı 104 (Döküm) (48*3.0) DG"),
        "kasim": [("2021348302104", "Flanşlı İskele Yatay Bağlantı 109 (Döküm) (48*3.0) DG")],
        "not": "Aynı kod ve 4,64 kg; Kasım adı 109, Aralık adı 104.",
    },
    {
        "grup": "Yatay bağlantı",
        "tip": "Kod eşleşmesi",
        "guven": "Yüksek",
        "aralik": ("2021348303135", "Flanşlı İskele Yatay Bağlantı 135 (Döküm) (48*3.0) DG"),
        "kasim": [("2021348303135", "Flanşlı İskele Yatay Bağlantı 140 (Döküm) (48*3.0) DG")],
        "not": "Aynı kod ve 5,66 kg; Kasım adı 140, Aralık adı 135.",
    },
    {
        "grup": "Çapraz",
        "tip": "Kod eşleşmesi",
        "guven": "Orta",
        "aralik": ("2021340252141", "Flanşlı İskele Çaprazı 140 (104*100) DG"),
        "kasim": [("2021340252141", "Flanşlı İskele Çaprazı 140 (104*100) 48x2.5 DG")],
        "not": "Aynı kod ve 754 adet; birim ağırlık 5,33 kg → 4,26 kg. Kasım 48x2.5.",
    },
    {
        "grup": "Çapraz",
        "tip": "Kod eşleşmesi",
        "guven": "Orta",
        "aralik": ("2021340252080", "Flanşlı İskele Çaprazı 80 (70*50) DG"),
        "kasim": [("2021340252080", "Flanşlı İskele Çaprazı 80 (70*50) DG 48x2.5 DG")],
        "not": "Aynı kod ve 128 adet; birim ağırlık 3,57 kg → 2,96 kg. Kasım 48x2.5.",
    },
    {
        "grup": "Yatay bağlantı",
        "tip": "Kod eşleşmesi",
        "guven": "Orta",
        "aralik": ("2021348302132", "Flanşlı İskele Yatay Bağlantı 132 UU Döküm (48*3.0) DG"),
        "kasim": [
            ("2021348302132", "Flanşlı İskele Yatay Bağlantı 132 Döküm (48*2.5) DG 73x109"),
        ],
        "not": "Aynı kod; Aralık 48*3.0 / 5,51 kg, Kasım 48*2.5 / 4,69 kg. Kasım kalemi yatay çapraz gibi 73x109 diye geçiyor.",
    },
    {
        "grup": "Dikme",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2020348322100", "Flanşlı İskele Dikme Elemanı 100 (2F) 48*3.2 F=10 DG"),
        "kasim": [("2020348302101", "Flanşlı İskele Dikme Elemanı 100 (2F) CB DG")],
        "not": "Aynı boy 100 (2F); kod, CB ibaresi ve ağırlık farklı (4,57 kg → 5,49 kg). Aralık 48*3.2.",
    },
    {
        "grup": "Dikme",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2020348323150", "Flanşlı İskele Dikme Elemanı 150 (3F) 48*3.2 F=10 DG"),
        "kasim": [("2020348303151", "Flanşlı İskele Dikme Elemanı 150 (3F) CB DG")],
        "not": "Aynı boy 150 (3F); kod ve ağırlık farklı (5,57 kg → 7,94 kg). Aralık 48*3.2.",
    },
    {
        "grup": "Dikme",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2020348304204", "Flanşlı İskele Dikme Elemanı 200 (4F) 48*3.2 F=10 CB DG"),
        "kasim": [("2020348304201", "Flanşlı İskele Dikme Elemanı 200 (4F) CB DG")],
        "not": "Her iki teklifte 200 (4F) CB; kod ve ağırlık farklı (8,42 kg → 10,40 kg). Aralık 48*3.2.",
    },
    {
        "grup": "Dikme",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2020348325251", "Flanşlı İskele Dikme Elemanı 250 (5F) 48*3.2 F=10 DG"),
        "kasim": [("2020348305251", "Flanşlı İskele Dikme Elemanı 250 (5F) CB DG")],
        "not": "Aynı boy 250 (5F); kod ve ağırlık farklı (10,67 kg → 12,82 kg). Aralık 48*3.2. Kasımda ayrıca CB'siz 250 var.",
    },
    {
        "grup": "Dikme",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2020348326300", "Flanşlı İskele Dikme Elemanı 300 (6F) (48*3.2) DG"),
        "kasim": [("2020348306300", "Flanşlı İskele Dikme Elemanı 300 (6F) DG")],
        "not": "Aynı boy 300 (6F); kod ve ağırlık farklı (13,00 kg → 13,80 kg). Aralık 48*3.2.",
    },
    {
        "grup": "Çapraz",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2021340252236", "Flanşlı İskele Çaprazı 236 (132*200) DG"),
        "kasim": [("2021340302236", "Flanşlı İskele Çaprazı 236 (132*200) (48*2.5) DG")],
        "not": "Aynı ölçü 236 (132*200) ve 241 adetlik satır; kod ve ağırlık farklı (8,27 kg → 6,91 kg).",
    },
    {
        "grup": "Çapraz",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2021340252215", "Flanşlı İskele Çaprazı 215 (70*200) DG"),
        "kasim": [("2021348302215", "Flanşlı İskele Çaprazı 215 (70*200) 48x2.5 DG")],
        "not": "Aynı ölçü 215 (70*200); kod ve ağırlık farklı (7,46 kg → 5,72 kg). Kasımda iki birim fiyat var, ağırlıklı ortalama kullanıldı.",
    },
    {
        "grup": "Çapraz",
        "tip": "İşlevsel eşleşme",
        "guven": "Düşük",
        "aralik": ("2021340252250", "Flanşlı İskele Çaprazı 250 (150*200) DG"),
        "kasim": [("2021348302251", "Flanşlı İskele Çaprazı 250 (157*200) 48x2.5 DG")],
        "not": "Boy 250 ortak; göz ölçüsü 150*200 vs 157*200, ağırlık 8,50 kg → 6,49 kg.",
    },
    {
        "grup": "Boru",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2018305488100", "Bağlantı Borusu D=48*3.20 mm L=100 cm DG"),
        "kasim": [("2018305483101", "Bağlantı Borusu D=48*3.00 mm L=100 cm DG")],
        "not": "Aynı boy 100 cm ve 1.063 adet; et kalınlığı 3.00 → 3.20, ağırlık 3,40 kg → 3,63 kg.",
    },
    {
        "grup": "Boru",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2018305488150", "Bağlantı Borusu D=48*3.20 mm L=150 cm DG"),
        "kasim": [("2018305483150", "Bağlantı Borusu D=48*3.00 mm L=150 cm DG")],
        "not": "Aynı boy 150 cm; et kalınlığı 3.00 → 3.20, ağırlık 4,85 kg → 5,59 kg.",
    },
    {
        "grup": "Boru",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=200 cm DG"),
        "kasim": [("2018305483200", "Bağlantı Borusu D=48*3.00 mm L=200 cm DG")],
        "not": "Aynı boy 200 cm; et kalınlığı 3.00 → 3.20, ağırlık 6,99 kg → 7,46 kg.",
    },
    {
        "grup": "Boru",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=250 cm DG"),
        "kasim": [("2018305483250", "Bağlantı Borusu D=48*3.00 mm L=250 cm DG")],
        "not": "Aynı boy 250 cm; et kalınlığı 3.00 → 3.20, ağırlık 8,74 kg → 9,31 kg.",
    },
    {
        "grup": "Boru",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=300 cm DG"),
        "kasim": [("2018305483300", "Bağlantı Borusu D=48*3.00 mm L=300 cm DG")],
        "not": "Aynı boy 300 cm; et kalınlığı 3.00 → 3.20, ağırlık 10,48 kg → 11,18 kg.",
    },
    {
        "grup": "Boru",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=350 cm DG"),
        "kasim": [("2018305483350", "Bağlantı Borusu D=48*3.00 mm L=350 cm DG")],
        "not": "Aynı boy 350 cm; et kalınlığı 3.00 → 3.20, ağırlık 12,23 kg → 13,04 kg.",
    },
    {
        "grup": "Boru",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("ÖZEL", "Bağlantı Borusu D=48*3.20 mm L=400 cm DG"),
        "kasim": [("2018305483400", "Bağlantı Borusu D=48*3.00 mm L=400 cm DG")],
        "not": "Aynı boy 400 cm ve 117 adet; et kalınlığı 3.00 → 3.20, ağırlık 13,98 kg → 14,91 kg.",
    },
    {
        "grup": "Boru",
        "tip": "İşlevsel eşleşme",
        "guven": "Orta",
        "aralik": ("2018305488500", "Bağlantı Borusu D=48*3.20 mm L=500 cm DG"),
        "kasim": [("2018305483500", "Bağlantı Borusu D=48*3.00 mm L=500 cm DG")],
        "not": "Aynı boy 500 cm ve 145 adet; et kalınlığı 3.00 → 3.20, ağırlık 17,47 kg → 18,63 kg.",
    },
    {
        "grup": "Yatay bağlantı",
        "tip": "İşlevsel eşleşme",
        "guven": "Düşük",
        "aralik": ("2021348322150", "Flanşlı İskele Yatay Bağlantı 150 (Döküm) 3.20 DG"),
        "kasim": [("2021348302150", "Flanşlı İskele Yatay Bağlantı 157 (Döküm) 3.00 DG")],
        "not": "Ana yatay kalem; ölçü 157 vs 150, et 3.00 vs 3.20, ağırlık 5,96 kg → 6,47 kg. Kasım 157 kodu ayrıca 73x140 satırında da kullanılmış.",
    },
    {
        "grup": "Çapraz",
        "tip": "Miktar örtüşmesi",
        "guven": "Düşük",
        "aralik": ("2021340252210", "Flanşlı İskele Çaprazı 210 (150*150) DG"),
        "kasim": [("2021340252215", "Flanşlı İskele Çaprazı 167 (140*150) 48x2.5 DG")],
        "not": "Her iki satır 480 adet; ürün tanımı ve kod farklı. Birim fiyat karşılaştırması ihtiyatlı okunmalı.",
    },
    {
        "grup": "Yatay çapraz",
        "tip": "Miktar örtüşmesi",
        "guven": "Düşük",
        "aralik": ("ÖZEL", "Flanşlı İskele Yatay Çaprazı (70*104)"),
        "kasim": [("2021348302132", "Flanşlı İskele Yatay Bağlantı 132 Döküm (48*2.5) DG 73x109")],
        "not": "Her iki satır 1.105 adet. Aralık yatay çapraz, Kasım 132 yatay / 73x109. Kasım 132 fiyatı bu eşleşmede bir kez kullanıldı.",
    },
    {
        "grup": "Yatay çapraz",
        "tip": "Miktar örtüşmesi",
        "guven": "Düşük",
        "aralik": ("ÖZEL", "Flanşlı İskele Yatay Çaprazı (70*140)"),
        "kasim": [("2021348302150", "Flanşlı İskele Yatay Bağlantı 157 Döküm (48*2.5) DG 73x140")],
        "not": "Her iki satır 40 adet; ürün tanımı farklı.",
    },
    {
        "grup": "Yatay çapraz",
        "tip": "Miktar örtüşmesi",
        "guven": "Düşük",
        "aralik": ("ÖZEL", "Flanşlı İskele Yatay Çaprazı (109*109)"),
        "kasim": [("2021348252154", "Flanşlı İskele Yatay Bağlantı 145 Döküm (48*2.5) DG 109x109")],
        "not": "Göz ölçüsü 109*109 ortak; miktar 2.725 → 132. Ürün tanımı farklı.",
    },
    {
        "grup": "Yatay çapraz",
        "tip": "Miktar örtüşmesi",
        "guven": "Düşük",
        "aralik": ("ÖZEL", "Flanşlı İskele Yatay Çaprazı (109*140)"),
        "kasim": [("2021348252164", "Flanşlı İskele Yatay Bağlantı 169 Döküm (48*2.5) DG 109x140")],
        "not": "Göz ölçüsü 109*140 ortak; miktar farklı. Kasım 169 fiyatı bu eşleşmede bir kez kullanıldı.",
    },
    {
        "grup": "Yatay çapraz",
        "tip": "Miktar örtüşmesi",
        "guven": "Düşük",
        "aralik": ("ÖZEL", "Flanşlı İskele Yatay Çaprazı (70.8*109)"),
        "kasim": [("2021348302132", "Flanşlı İskele Yatay Bağlantı 132 Döküm (48*2.5) DG 73x109")],
        "not": "Her iki satır 200 adet. Kasım 132 kalemi 1.105 adetlik satırla aynı birim fiyata sahip.",
    },
    {
        "grup": "Yatay çapraz",
        "tip": "Miktar örtüşmesi",
        "guven": "Düşük",
        "aralik": ("ÖZEL", "Flanşlı İskele Yatay Çaprazı (109*136)"),
        "kasim": [("2021348252164", "Flanşlı İskele Yatay Bağlantı 169 Döküm (48*2.5) DG 109x140")],
        "not": "Her iki satır 280 adet; Aralık 109*136, Kasım 109x140.",
    },
]


def agrega_aralik():
    grouped = {}
    for kg, kod, ad, miktar, birim, toplam, agirlik in ARALIK_SATIRLAR:
        key = (kod, ad)
        g = grouped.setdefault(
            key,
            {"kg": kg, "kod": kod, "ad": ad, "miktar": 0, "teklif_birim": birim, "toplam": 0.0, "agirlik": 0.0, "satir": 0},
        )
        g["miktar"] += miktar
        g["toplam"] += toplam
        g["agirlik"] += agirlik
        g["satir"] += 1
    for g in grouped.values():
        g["birim"] = g["toplam"] / g["miktar"]
        g["usd_kg"] = g["birim"] / g["kg"]
    return grouped


def agrega_kasim():
    grouped = {}
    fiyatlar = defaultdict(set)
    for sno, kod, kg, ad, miktar, birim, toplam, agirlik in KASIM_SATIRLAR:
        key = (kod, ad)
        g = grouped.setdefault(
            key,
            {"sno": [], "kg": kg, "kod": kod, "ad": ad, "miktar": 0, "toplam": 0.0, "agirlik": 0.0, "satir": 0},
        )
        g["sno"].append(sno)
        g["miktar"] += miktar
        g["toplam"] += toplam
        g["agirlik"] += agirlik
        g["satir"] += 1
        fiyatlar[key].add(round(toplam / miktar, 4))
    for key, g in grouped.items():
        g["birim"] = g["toplam"] / g["miktar"]
        g["tl_kg"] = g["birim"] / g["kg"]
        g["fiyat_cesidi"] = len(fiyatlar[key])
        g["teklif_birimler"] = sorted(fiyatlar[key])
    return grouped


# Styles
NAVY = "1F4E79"
NAVY2 = "2E75B6"
TEAL = "0D7377"
GOLD = "B8860B"
RED = "C0392B"
GREEN = "1E7A46"
GRAY = "F4F6F8"
WHITE = "FFFFFF"
AMBER = "FFF3CD"
LIGHT_RED = "F8D7DA"
LIGHT_GREEN = "D4EDDA"
LIGHT_BLUE = "D6EAF8"
ORANGE = "FDEBD0"

thin = Border(
    left=Side(style="thin", color="D0D7DE"),
    right=Side(style="thin", color="D0D7DE"),
    top=Side(style="thin", color="D0D7DE"),
    bottom=Side(style="thin", color="D0D7DE"),
)
thick_bottom = Border(bottom=Side(style="medium", color=NAVY))

fill_navy = PatternFill("solid", fgColor=NAVY)
fill_navy2 = PatternFill("solid", fgColor=NAVY2)
fill_teal = PatternFill("solid", fgColor=TEAL)
fill_gray = PatternFill("solid", fgColor=GRAY)
fill_white = PatternFill("solid", fgColor=WHITE)
fill_amber = PatternFill("solid", fgColor=AMBER)
fill_green = PatternFill("solid", fgColor=LIGHT_GREEN)
fill_red = PatternFill("solid", fgColor=LIGHT_RED)
fill_blue = PatternFill("solid", fgColor=LIGHT_BLUE)
fill_orange = PatternFill("solid", fgColor=ORANGE)
fill_gold = PatternFill("solid", fgColor="F4E4C1")

font_white_b = Font(name="Calibri", size=11, bold=True, color=WHITE)
font_white_title = Font(name="Calibri", size=18, bold=True, color=WHITE)
font_white_sub = Font(name="Calibri", size=12, color="D6EAF8")
font_header = Font(name="Calibri", size=10, bold=True, color=WHITE)
font_title = Font(name="Calibri", size=16, bold=True, color=NAVY)
font_section = Font(name="Calibri", size=13, bold=True, color=NAVY)
font_label = Font(name="Calibri", size=10, bold=True, color="334155")
font_body = Font(name="Calibri", size=10, color="1F2933")
font_small = Font(name="Calibri", size=9, italic=True, color="52606D")
font_kpi = Font(name="Calibri", size=16, bold=True, color=NAVY)

center = Alignment(horizontal="center", vertical="center", wrap_text=True)
left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)
right_align = Alignment(horizontal="right", vertical="center")


def apply_header_row(ws, row, start_col, end_col, fill=fill_navy):
    for col in range(start_col, end_col + 1):
        cell = ws.cell(row, col)
        cell.fill = fill
        cell.font = font_header
        cell.alignment = center
        cell.border = thin


def set_widths(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w


def page_setup(ws, landscape=True, fit_width=1):
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = fit_width
    ws.page_setup.fitToHeight = 0
    ws.page_setup.horizontalCentered = True
    ws.page_margins = PageMargins(left=0.4, right=0.4, top=0.6, bottom=0.5, header=0.2, footer=0.2)
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.oddFooter.left.text = "Rönesans iskele teklif karşılaştırması"
    ws.oddFooter.right.text = "Sayfa &P / &N"
    ws.print_title_rows = "1:4"
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 110
    ws.oddHeader.right.text = "Portisan  |  Birim fiyat karşılaştırması"


def paint_row(ws, row, start, end, fill, font=None):
    for col in range(start, end + 1):
        cell = ws.cell(row, col)
        cell.fill = fill
        cell.border = thin
        cell.font = font or font_body
        cell.alignment = left_align if col in (3, 4, 5, 6) else center


def build_karsilastirma(aralik, kasim):
    rows = []
    used_aralik = set()
    used_kasim = set()
    for es in ESLESMELER:
        a = aralik[es["aralik"]]
        kasim_items = [kasim[k] for k in es["kasim"]]
        k_miktar = sum(x["miktar"] for x in kasim_items)
        k_toplam = sum(x["toplam"] for x in kasim_items)
        k_agirlik = sum(x["agirlik"] for x in kasim_items)
        k_birim = k_toplam / k_miktar
        k_kg = kasim_items[0]["kg"]
        k_kod = " / ".join(dict.fromkeys(x["kod"] for x in kasim_items))
        k_ad = " | ".join(dict.fromkeys(x["ad"] for x in kasim_items))
        nov_usd = k_birim / KUR_KASIM
        dec_tl = a["birim"] * KUR_ARALIK
        usd_fark = a["birim"] - nov_usd
        usd_pct = a["birim"] / nov_usd - 1
        tl_pct = dec_tl / k_birim - 1
        nov_usd_kg = (k_birim / k_kg) / KUR_KASIM
        dec_usd_kg = a["birim"] / a["kg"]
        kg_pct = a["kg"] / k_kg - 1
        usdkg_pct = dec_usd_kg / nov_usd_kg - 1
        rows.append(
            {
                **es,
                "a": a,
                "k_kod": k_kod,
                "k_ad": k_ad,
                "k_kg": k_kg,
                "k_miktar": k_miktar,
                "k_birim_tl": k_birim,
                "k_birim_usd": nov_usd,
                "k_usd_kg": nov_usd_kg,
                "a_birim_usd": a["birim"],
                "a_birim_tl": dec_tl,
                "a_usd_kg": dec_usd_kg,
        "usd_fark": usd_fark,
        "usd_pct": usd_pct,
        "tl_pct": tl_pct,
        "kg_pct": kg_pct,
        "usdkg_pct": usdkg_pct,
        "ortuk_kur": k_birim / a["birim"],
                "k_fiyat_cesidi": max(x["fiyat_cesidi"] for x in kasim_items),
            }
        )
        used_aralik.add(es["aralik"])
        used_kasim.update(es["kasim"])
    return rows, used_aralik, used_kasim


def write_kapak(wb, kars, aralik, kasim):
    ws = wb.active
    ws.title = "01_Ozet"
    set_widths(ws, [28, 22, 22, 22, 22, 22, 22, 22, 18])
    ws.merge_cells("A1:I1")
    ws.merge_cells("A2:I2")
    ws.merge_cells("A3:I3")
    ws["A1"] = "RÖNESANS İSKELE TEKLİFİ  ·  BİRİM FİYAT KARŞILAŞTIRMA RAPORU"
    ws["A2"] = "Portisan İskele ve Kalıp San. A.Ş.   |   Müşteri: Rönesans   |   Yetkili: Cevdet Bey"
    ws["A3"] = "Karşılaştırılan teklifler: 24.11.2026 Revize İskele Teklifi (TL)   vs   24.12.2026 Fiyat Teklifi (USD)"
    for r, fill, font, h in (
        (1, fill_navy, font_white_title, 28),
        (2, fill_navy, font_white_sub, 20),
        (3, fill_navy2, font_white_sub, 20),
    ):
        ws.row_dimensions[r].height = h
        for c in range(1, 10):
            ws.cell(r, c).fill = fill
            ws.cell(r, c).font = font
            ws.cell(r, c).alignment = Alignment(horizontal="left", vertical="center")

    # KPI cards
    yuksek = [x for x in kars if x["guven"] == "Yüksek"]
    orta = [x for x in kars if x["guven"] == "Orta"]
    dusuk = [x for x in kars if x["guven"] == "Düşük"]
    avg_yuksek = sum(x["usd_pct"] for x in yuksek) / len(yuksek)
    avg_orta = sum(x["usd_pct"] for x in orta) / len(orta)
    avg_yuksek_kg = sum(x["usdkg_pct"] for x in yuksek) / len(yuksek)

    aralik_satir_toplam = sum(x[5] for x in ARALIK_SATIRLAR)
    aralik_satir_kg = sum(x[6] for x in ARALIK_SATIRLAR)
    kasim_toplam = sum(x[6] for x in KASIM_SATIRLAR)
    kasim_kg = sum(x[7] for x in KASIM_SATIRLAR)

    kpis = [
        (5, "A", "B", "Yüksek güven eşleşme", f"{len(yuksek)} kalem", fill_green),
        (5, "C", "D", "Yüksek güven ort. USD değişim", f"{avg_yuksek:+.2%}", fill_green if avg_yuksek < 0 else fill_red),
        (5, "E", "F", "TCMB orta kur değişimi", f"{KUR_ARALIK / KUR_KASIM - 1:+.2%}", fill_blue),
        (5, "G", "H", "Orta güven ort. USD değişim", f"{avg_orta:+.2%}", fill_amber),
    ]
    ws.row_dimensions[5].height = 18
    ws.row_dimensions[6].height = 26
    for row, c1, c2, label, value, fill in kpis:
        ws.merge_cells(f"{c1}{row}:{c2}{row}")
        ws.merge_cells(f"{c1}{row+1}:{c2}{row+1}")
        ws[f"{c1}{row}"] = label
        ws[f"{c1}{row+1}"] = value
        ws[f"{c1}{row}"].font = font_label
        ws[f"{c1}{row+1}"].font = font_kpi
        ws[f"{c1}{row}"].fill = fill
        ws[f"{c1}{row+1}"].fill = fill
        ws[f"{c2}{row}"].fill = fill
        ws[f"{c2}{row+1}"].fill = fill
        ws[f"{c1}{row}"].alignment = center
        ws[f"{c1}{row+1}"].alignment = center

    ws["A8"] = "1. Teklif kimliği ve kapsam"
    ws["A8"].font = font_section
    ws.merge_cells("A8:I8")

    headers = ["Alan", "24.11.2026 Revize teklif", "24.12.2026 Fiyat teklifi", "Not"]
    for i, h in enumerate(headers, 1):
        ws.cell(9, i, h)
    apply_header_row(ws, 9, 1, 4)
    meta = [
        ("Belge", "Rönesans Revize İskele Teklifi", "Fiyat Teklifi Çalışması", "Aynı müşteri / aynı satış temsilcisi"),
        ("Tarih", "24.11.2026", "24.12.2026", "30 gün ara"),
        ("Teklif no", "PDF'de yok", "20220390638", ""),
        ("Para birimi", "TL", "USD", "Doğrudan TL-USD karşılaştırması kur gerektirir"),
        ("PDF genel toplam", "320.115.724,23 TL", "2.197.625,30 USD", "Aralık dipnotu satır toplamıyla uyuşmuyor"),
        ("Satır toplamları toplamı", f"{kasim_toplam:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", "."), f"{aralik_satir_toplam:,.2f} USD".replace(",", "X").replace(".", ",").replace("X", "."), "Karşılaştırmada satır toplamları esas alındı"),
        ("PDF toplam ağırlık", "3.357.324,00 kg", "1.171.215,91 kg", "Kapsam ve metraj farklı"),
        ("Satır ağırlık toplamı", f"{kasim_kg:,.2f} kg".replace(",", "X").replace(".", ",").replace("X", "."), f"{aralik_satir_kg:,.2f} kg".replace(",", "X").replace(".", ",").replace("X", "."), ""),
        ("Satır sayısı", "49", "42", "Aralıkta aynı ürün birden fazla satırda"),
        ("Tekil ürün", str(len(kasim)), str(len(aralik)), "Kod + ürün adı ile tekilleştirildi"),
        ("Teslim", "Antalya fabrika, kamyon üzeri", "Antalya fabrika, kamyon/tır üzeri", "Nakliye ve KDV hariç"),
        ("Geçerlilik", "1 gün", "1 gün", "Her iki teklif de kısa süreli"),
    ]
    for i, rec in enumerate(meta):
        r = 10 + i
        for c, val in enumerate(rec, 1):
            ws.cell(r, c, val)
            ws.cell(r, c).font = font_body
            ws.cell(r, c).alignment = left_align
            ws.cell(r, c).border = thin
            ws.cell(r, c).fill = fill_gray if i % 2 else fill_white
        ws.row_dimensions[r].height = 20
    ws.merge_cells("D9:I9")
    for r in range(10, 22):
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=9)

    ws["A23"] = "2. Kur varsayımları (TCMB)"
    ws["A23"].font = font_section
    kur_headers = ["Tarih", "Bülten", "Döviz alış", "Döviz satış", "Orta kur (kullanılan)", "Kaynak"]
    for i, h in enumerate(kur_headers, 1):
        ws.cell(24, i, h)
    apply_header_row(ws, 24, 1, 6, fill_teal)
    kur_rows = [
        ("24.11.2026", FX["2026-11-24"]["bulten"], FX["2026-11-24"]["alis"], FX["2026-11-24"]["satis"], KUR_KASIM, "tcmb.gov.tr/kurlar/202611/24112026.xml"),
        ("24.12.2026", FX["2026-12-24"]["bulten"], FX["2026-12-24"]["alis"], FX["2026-12-24"]["satis"], KUR_ARALIK, "tcmb.gov.tr/kurlar/202612/24122026.xml"),
    ]
    for i, rec in enumerate(kur_rows):
        r = 25 + i
        for c, val in enumerate(rec, 1):
            ws.cell(r, c, val)
            ws.cell(r, c).font = font_body
            ws.cell(r, c).border = thin
            ws.cell(r, c).alignment = center if c < 6 else left_align
            if c in (3, 4, 5):
                ws.cell(r, c).number_format = '#,##0.0000'
        ws.merge_cells(start_row=r, start_column=6, end_row=r, end_column=9)
    ws["A27"] = (
        f"Kasım TL fiyatları USD'ye {KUR_KASIM:.4f} orta kur ile, Aralık USD fiyatları TL'ye {KUR_ARALIK:.4f} orta kur ile çevrildi. "
        f"USD/TRY orta kur 30 günde {KUR_ARALIK / KUR_KASIM - 1:+.2%} değişti. Birim fiyat karşılaştırmasının ana göstergesi USD değişimidir; TL değişimi kur etkisini de içerir."
    )
    ws["A27"].font = font_small
    ws.merge_cells("A27:I27")
    ws.row_dimensions[27].height = 32

    ws["A29"] = "3. Ana bulgular"
    ws["A29"].font = font_section
    findings = [
        "İki liste birebir aynı ürün kartelası değildir. Ortak kod sayısı sınırlıdır; dikme, çapraz ve borularda kod, et kalınlığı ve birim ağırlık değişmiştir.",
        f"Aynı kod ve aynı ağırlıktaki 5 kalemde (başlangıç ayağı, alt ayar mili, yatay 70 / 104-109 / 135-140) Aralık USD birim fiyatları ortalama {avg_yuksek:+.2%}".replace(".", ",")
        + " değişmiştir. Aynı kalemlerin TL karşılığı (Aralık USD × 24.12 orta kur) yaklaşık %-0,66 değişmiştir; USD düşüşünün büyük kısmı kur çevriminden gelir.",
        f"Aynı kodlu kalemlerde USD/kg de ortalama {avg_yuksek_kg:+.2%}".replace(".", ",")
        + " değişmiştir; ağırlık sabit olduğu için birim fiyat hareketiyle aynı yöndedir.",
        "Yüksek güven kalemlerde Kasım TL / Aralık USD oranı her kalemde 51,805 TL/USD civarındadır. Aralık USD listesi, Kasım TL fiyatlarının sabit bir kurla çevrilmiş hali gibi durmaktadır. Bu örtük kur, 24.12.2026 TCMB orta kurunun (51,4609) yaklaşık %0,67 üzerindedir.",
        "Dikmelerde Aralık teklifi 48*3.2 boru ve daha yüksek birim ağırlık kullanır. Bu grupta adet fiyatı artsa bile kg fiyatı ayrıca okunmalıdır.",
        "Bağlantı borularında Kasım 48*3.00, Aralık 48*3.20'dir. 100 / 400 / 500 cm kalemlerinde miktarlar birebir aynıdır.",
        "Kasım listesinde bazı kodlar birden fazla ürüne yazılmıştır (ör. 2021340252215 çapraz 119 / 167 / 165). Eşleştirme kod + ürün adı ile yapılmıştır.",
        "Kasım çapraz 215 (70*200) iki farklı birim fiyatla geçmektedir (711,67 TL ve 706,63 TL). Karşılaştırmada ağırlıklı ortalama kullanılmıştır.",
        "Aralık PDF dipnotundaki 2.197.625,30 USD / 1.171.215,91 kg, satır toplamları olan "
        + f"{aralik_satir_toplam:,.2f} USD / {aralik_satir_kg:,.2f} kg".replace(",", "X").replace(".", ",").replace("X", ".")
        + " ile uyuşmamaktadır. Birim fiyatlar satır tutarı / miktar üzerinden hesaplanmıştır.",
        "Teklif genel toplamları metraj ve ürün kapsamı değiştiği için birbirinin yerine okunamaz. Karar için 02_Birim_Fiyat sayfasındaki kalem bazlı değişim kullanılmalıdır.",
    ]
    for i, text in enumerate(findings):
        r = 30 + i
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=9)
        ws.cell(r, 1, f"{i+1}. {text}")
        ws.cell(r, 1).font = font_body
        ws.cell(r, 1).alignment = left_align
        ws.row_dimensions[r].height = 36
        fill = fill_gray if i % 2 else fill_white
        for c in range(1, 10):
            ws.cell(r, c).fill = fill
            ws.cell(r, c).border = thin

    ws["A40"] = "4. Eşleşme özeti"
    ws["A40"].font = font_section
    sum_headers = ["Güven", "Kalem sayısı", "Ortalama USD birim fiyat değişimi", "Ortalama USD/kg değişimi", "Yorum"]
    for i, h in enumerate(sum_headers, 1):
        ws.cell(41, i, h)
    apply_header_row(ws, 41, 1, 5, fill_teal)
    ws.merge_cells("E41:I41")
    yorum = {
        "Yüksek": "Aynı kod ve aynı/çok yakın ağırlık. Birim fiyat karşılaştırması doğrudan kullanılabilir.",
        "Orta": "Aynı işlev/ölçü, farklı kod veya kesit. Adet fiyatı ile kg fiyatı birlikte okunmalı.",
        "Düşük": "Ölçü veya ürün tanımı değişmiş olabilir. Yalnızca yön göstergesi olarak kullanın.",
    }
    fills = {"Yüksek": fill_green, "Orta": fill_amber, "Düşük": fill_orange}
    for i, seviye in enumerate(("Yüksek", "Orta", "Düşük")):
        grup = [x for x in kars if x["guven"] == seviye]
        r = 42 + i
        vals = [
            seviye,
            len(grup),
            sum(x["usd_pct"] for x in grup) / len(grup),
            sum(x["usdkg_pct"] for x in grup) / len(grup),
            yorum[seviye],
        ]
        for c, val in enumerate(vals, 1):
            ws.cell(r, c, val)
            ws.cell(r, c).font = font_body
            ws.cell(r, c).fill = fills[seviye]
            ws.cell(r, c).border = thin
            ws.cell(r, c).alignment = center if c < 5 else left_align
        ws.cell(r, 3).number_format = '+0.00%;-0.00%;0.00%'
        ws.cell(r, 4).number_format = '+0.00%;-0.00%;0.00%'
        ws.merge_cells(start_row=r, start_column=5, end_row=r, end_column=9)
        ws.row_dimensions[r].height = 22

    ws["A46"] = "5. Sayfa rehberi"
    ws["A46"].font = font_section
    rehber = [
        ("01_Ozet", "Yönetici özeti, kur, kapsam ve ana bulgular"),
        ("02_Birim_Fiyat", "Eşleşen kalemlerin birim fiyat karşılaştırması (ana rapor)"),
        ("03_Yuksek_Guven", "Aynı kodlu kalemler — en güvenilir karşılaştırma"),
        ("04_Aralik_Detay", "24.12.2026 teklifinin satır satır dökümü (USD)"),
        ("05_Kasim_Detay", "24.11.2026 teklifinin satır satır dökümü (TL)"),
        ("06_Sadece_Bir_Teklif", "Yalnızca bir listede kalan kalemler"),
        ("07_Metodoloji", "Eşleştirme kuralları, hesaplar ve kaynak uyarıları"),
    ]
    for i, h in enumerate(["Sayfa", "İçerik"], 1):
        ws.cell(47, i, h)
    apply_header_row(ws, 47, 1, 2)
    ws.merge_cells("B47:I47")
    for i, (ad, icerik) in enumerate(rehber):
        r = 48 + i
        ws.cell(r, 1, ad).font = Font(name="Calibri", size=10, bold=True, color=NAVY)
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=9)
        ws.cell(r, 2, icerik).font = font_body
        for c in range(1, 10):
            ws.cell(r, c).border = thin
            ws.cell(r, c).fill = fill_white if i % 2 == 0 else fill_gray
            ws.cell(r, c).alignment = left_align

    ws.row_dimensions[56].height = 8
    ws.merge_cells("A57:I57")
    ws["A57"] = (
        "Kaynak: yüklenen PDF teklifler. Fiyatlar KDV ve nakliye hariç indirimli birim fiyatlardır. "
        "Bu dosya teklif satırlarından üretilmiş bir çalışma raporudur; sipariş onayı yerine geçmez."
    )
    ws["A57"].font = font_small
    ws.freeze_panes = "A5"
    ws.print_area = "A1:I58"
    page_setup(ws, landscape=True)
    ws.page_setup.fitToHeight = 1
    return {
        "avg_yuksek": avg_yuksek,
        "avg_orta": avg_orta,
        "aralik_satir_toplam": aralik_satir_toplam,
        "aralik_satir_kg": aralik_satir_kg,
        "kasim_toplam": kasim_toplam,
        "kasim_kg": kasim_kg,
        "yuksek": yuksek,
    }


def write_birim_fiyat(wb, kars, sheet_name, title, subset=None):
    ws = wb.create_sheet(sheet_name)
    data = subset if subset is not None else kars
    headers = [
        "No",
        "Güven",
        "Eşleşme tipi",
        "Grup",
        "Aralık kod",
        "Aralık ürün",
        "Kasım kod",
        "Kasım ürün",
        "Kasım kg",
        "Aralık kg",
        "Kg değişim",
        "Kasım miktar",
        "Aralık miktar",
        "Kasım birim TL",
        "Kasım birim USD",
        "Aralık birim USD",
        "Aralık birim TL",
        "USD fark",
        "USD değişim",
        "TL değişim",
        "Kasım USD/kg",
        "Aralık USD/kg",
        "USD/kg değişim",
        "Örtük kur TL/USD",
        "Karşılaştırma notu",
    ]
    widths = [5, 11, 18, 14, 16, 42, 16, 46, 11, 11, 11, 12, 12, 14, 14, 15, 14, 12, 12, 12, 13, 13, 13, 16, 55]
    set_widths(ws, widths)
    ws.merge_cells("A1:Y1")
    ws.merge_cells("A2:Y2")
    ws["A1"] = title
    ws["A2"] = (
        f"Kasım TL → USD: TCMB 24.11.2026 orta kur {KUR_KASIM:.4f}   |   "
        f"Aralık USD → TL: TCMB 24.12.2026 orta kur {KUR_ARALIK:.4f}   |   "
        "Birim fiyat = satır tutarı / miktar   |   Yeşil: USD fiyat düşüşü   Kırmızı: USD fiyat artışı"
    )
    ws["A1"].font = font_white_title
    ws["A2"].font = font_white_sub
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 20
    for c in range(1, 26):
        ws.cell(1, c).fill = fill_navy
        ws.cell(2, c).fill = fill_navy2
        ws.cell(1, c).font = font_white_title
        ws.cell(2, c).font = font_white_sub

    for c, h in enumerate(headers, 1):
        ws.cell(4, c, h)
    apply_header_row(ws, 4, 1, 25)
    ws.row_dimensions[4].height = 32
    ws.freeze_panes = "I5"
    ws.auto_filter.ref = f"A4:Y{4+len(data)}"

    for i, row in enumerate(data, 1):
        r = 4 + i
        values = [
            i,
            row["guven"],
            row["tip"],
            row["grup"],
            row["a"]["kod"],
            row["a"]["ad"],
            row["k_kod"],
            row["k_ad"],
            row["k_kg"],
            row["a"]["kg"],
            row["kg_pct"],
            row["k_miktar"],
            row["a"]["miktar"],
            row["k_birim_tl"],
            row["k_birim_usd"],
            row["a_birim_usd"],
            row["a_birim_tl"],
            row["usd_fark"],
            row["usd_pct"],
            row["tl_pct"],
            row["k_usd_kg"],
            row["a_usd_kg"],
            row["usdkg_pct"],
            row["ortuk_kur"],
            row["not"],
        ]
        fill = {"Yüksek": fill_green, "Orta": fill_amber, "Düşük": fill_orange}[row["guven"]]
        for c, val in enumerate(values, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill
            cell.alignment = left_align if c in (6, 8, 25) else center
        for c in (9, 10, 14, 15, 16, 17, 18, 21, 22, 24):
            ws.cell(r, c).number_format = '#,##0.00'
        for c in (11, 19, 20, 23):
            ws.cell(r, c).number_format = '+0.00%;-0.00%;0.00%'
        for c in (12, 13):
            ws.cell(r, c).number_format = '#,##0'
        # highlight price change independently
        pct_cell = ws.cell(r, 19)
        if row["usd_pct"] < -0.0005:
            pct_cell.font = Font(name="Calibri", size=10, bold=True, color=GREEN)
        elif row["usd_pct"] > 0.0005:
            pct_cell.font = Font(name="Calibri", size=10, bold=True, color=RED)
        ws.row_dimensions[r].height = 36

    last = 4 + len(data)
    # summary row
    sum_row = last + 1
    ws.cell(sum_row, 1, "")
    ws.merge_cells(start_row=sum_row, start_column=1, end_row=sum_row, end_column=17)
    ws.cell(sum_row, 1, "ORTALAMA (basit, miktar ağırlıksız)")
    ws.cell(sum_row, 19, f"=AVERAGE(S5:S{last})")
    ws.cell(sum_row, 20, f"=AVERAGE(T5:T{last})")
    ws.cell(sum_row, 23, f"=AVERAGE(W5:W{last})")
    ws.cell(sum_row, 24, f"=AVERAGE(X5:X{last})")
    for c in range(1, 26):
        ws.cell(sum_row, c).fill = fill_navy
        ws.cell(sum_row, c).font = font_white_b
        ws.cell(sum_row, c).alignment = center
        ws.cell(sum_row, c).border = thin
    for c in (19, 20, 23):
        ws.cell(sum_row, c).number_format = '+0.00%;-0.00%;0.00%'
    ws.cell(sum_row, 24).number_format = '#,##0.00'

    # chart data is the comparison itself; add bar chart for USD change
    chart = BarChart()
    chart.type = "col"
    chart.grouping = "clustered"
    chart.title = "USD birim fiyat değişimi (%)"
    chart.y_axis.title = "Değişim"
    chart.x_axis.title = "Kalem no"
    chart.y_axis.scaling.min = None
    chart.style = 10
    chart.y_axis.numFmt = "0%"
    chart.legend = None
    data_ref = Reference(ws, min_col=19, min_row=4, max_row=last)
    cats = Reference(ws, min_col=1, min_row=5, max_row=last)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats)
    chart.shape = 4
    chart.y_axis.majorGridlines = None
    chart.width = 22
    chart.height = 8
    ws.add_chart(chart, "A" + str(sum_row + 2))

    ws.conditional_formatting.add(
        f"S5:S{last}",
        ColorScaleRule(
            start_type="num", start_value=-0.15, start_color="1E7A46",
            mid_type="num", mid_value=0, mid_color="FFFFFF",
            end_type="num", end_value=0.15, end_color="C0392B",
        ),
    )
    page_setup(ws, landscape=True)
    ws.print_area = f"A1:Y{sum_row}"
    ws.page_setup.fitToWidth = 1
    ws.oddHeader.left.text = title
    return ws


def write_detail_aralik(wb):
    ws = wb.create_sheet("04_Aralik_Detay")
    headers = [
        "Satır", "Kg", "Kod", "Malzeme", "Miktar", "Teklif birim USD",
        "Satır tutarı USD", "Toplam ağırlık kg", "Hesaplanan birim USD",
        "Hesaplanan USD/kg", "Birim yuvarlama farkı",
    ]
    set_widths(ws, [8, 10, 16, 62, 12, 16, 18, 18, 20, 18, 18])
    ws.merge_cells("A1:K1")
    ws.merge_cells("A2:K2")
    ws["A1"] = "24.12.2026 FİYAT TEKLİFİ  ·  SATIR DETAYI (USD)"
    ws["A2"] = "Teklif No 20220390638  |  Rönesans  |  İndirimli fiyatlar  |  Aynı ürün farklı miktar satırlarında tekrar edebilir"
    ws["A1"].font = font_white_title
    ws["A2"].font = font_white_sub
    for c in range(1, 12):
        ws.cell(1, c).fill = fill_navy
        ws.cell(2, c).fill = fill_navy2
    for c, h in enumerate(headers, 1):
        ws.cell(4, c, h)
    apply_header_row(ws, 4, 1, 11)
    ws.freeze_panes = "A5"
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[4].height = 30

    for i, (kg, kod, ad, miktar, birim, toplam, agirlik) in enumerate(ARALIK_SATIRLAR, 1):
        r = 4 + i
        hesap = toplam / miktar
        vals = [i, kg, kod, ad, miktar, birim, toplam, agirlik, hesap, hesap / kg, hesap - birim]
        for c, val in enumerate(vals, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill_white if i % 2 else fill_gray
            cell.alignment = left_align if c == 4 else center
        for c in (2, 6, 7, 8, 9, 10, 11):
            ws.cell(r, c).number_format = '#,##0.00'
        ws.cell(r, 5).number_format = '#,##0'
        ws.row_dimensions[r].height = 18

    last = 4 + len(ARALIK_SATIRLAR)
    tot = last + 1
    ws.cell(tot, 4, "SATIR TOPLAMLARI")
    ws.cell(tot, 5, f"=SUM(E5:E{last})")
    ws.cell(tot, 7, f"=SUM(G5:G{last})")
    ws.cell(tot, 8, f"=SUM(H5:H{last})")
    for c in range(1, 12):
        ws.cell(tot, c).fill = fill_navy
        ws.cell(tot, c).font = font_white_b
        ws.cell(tot, c).border = thin
    ws.cell(tot, 5).number_format = '#,##0'
    ws.cell(tot, 7).number_format = '#,##0.00'
    ws.cell(tot, 8).number_format = '#,##0.00'

    note = tot + 2
    ws.merge_cells(start_row=note, start_column=1, end_row=note, end_column=11)
    satir_toplam = sum(x[5] for x in ARALIK_SATIRLAR)
    satir_kg = sum(x[6] for x in ARALIK_SATIRLAR)
    ws.cell(
        note,
        1,
        f"PDF dipnotu: 2.197.625,30 USD ve 1.171.215,91 kg. Satır toplamı: {satir_toplam:,.2f} USD ve {satir_kg:,.2f} kg. "
        f"Fark: {satir_toplam - 2197625.30:,.2f} USD ve {satir_kg - 1171215.91:,.2f} kg. "
        "Teklif birim fiyatları 2 haneye yuvarlanmıştır; karşılaştırmada satır tutarı / miktar kullanılmıştır.",
    )
    ws.cell(note, 1).font = font_small
    ws.cell(note, 1).alignment = left_align
    ws.row_dimensions[note].height = 32
    ws.auto_filter.ref = f"A4:K{last}"
    page_setup(ws)
    ws.print_area = f"A1:K{note}"


def write_detail_kasim(wb):
    ws = wb.create_sheet("05_Kasim_Detay")
    headers = [
        "S.No", "Kod", "Kg", "Malzeme", "Miktar", "Teklif birim TL",
        "Satır tutarı TL", "Toplam ağırlık kg", "Hesaplanan birim TL",
        "Hesaplanan TL/kg", "Hesaplanan USD (orta kur)",
    ]
    set_widths(ws, [8, 16, 10, 68, 12, 16, 18, 16, 18, 16, 22])
    ws.merge_cells("A1:K1")
    ws.merge_cells("A2:K2")
    ws["A1"] = "24.11.2026 REVİZE İSKELE TEKLİFİ  ·  SATIR DETAYI (TL)"
    ws["A2"] = f"Rönesans  |  Yerli imalat  |  USD karşılığı TCMB 24.11.2026 orta kur {KUR_KASIM:.4f} ile hesaplandı"
    ws["A1"].font = font_white_title
    ws["A2"].font = font_white_sub
    for c in range(1, 12):
        ws.cell(1, c).fill = fill_navy
        ws.cell(2, c).fill = fill_navy2
    for c, h in enumerate(headers, 1):
        ws.cell(4, c, h)
    apply_header_row(ws, 4, 1, 11)
    ws.freeze_panes = "A5"
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[4].height = 30

    for i, (sno, kod, kg, ad, miktar, birim, toplam, agirlik) in enumerate(KASIM_SATIRLAR, 1):
        r = 4 + i
        hesap = toplam / miktar
        vals = [sno, kod, kg, ad, miktar, birim, toplam, agirlik, hesap, hesap / kg, hesap / KUR_KASIM]
        for c, val in enumerate(vals, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill_white if i % 2 else fill_gray
            cell.alignment = left_align if c == 4 else center
        for c in (3, 6, 7, 8, 9, 10, 11):
            ws.cell(r, c).number_format = '#,##0.00'
        ws.cell(r, 5).number_format = '#,##0'
        ws.row_dimensions[r].height = 18

    last = 4 + len(KASIM_SATIRLAR)
    tot = last + 1
    ws.cell(tot, 4, "SATIR TOPLAMLARI")
    ws.cell(tot, 5, f"=SUM(E5:E{last})")
    ws.cell(tot, 7, f"=SUM(G5:G{last})")
    ws.cell(tot, 8, f"=SUM(H5:H{last})")
    for c in range(1, 12):
        ws.cell(tot, c).fill = fill_navy
        ws.cell(tot, c).font = font_white_b
        ws.cell(tot, c).border = thin
    ws.cell(tot, 5).number_format = '#,##0'
    ws.cell(tot, 7).number_format = '#,##0.00'
    ws.cell(tot, 8).number_format = '#,##0.00'

    note = tot + 2
    ws.merge_cells(start_row=note, start_column=1, end_row=note, end_column=11)
    ws.cell(
        note,
        1,
        "PDF genel toplamı 320.115.724,23 TL ve 3.357.324,00 kg satır toplamlarıyla uyumludur. "
        "S.No 24 ve 31 aynı ürün için iki farklı birim fiyat içerir. Bazı kodlar birden fazla ürüne yazılmıştır.",
    )
    ws.cell(note, 1).font = font_small
    ws.auto_filter.ref = f"A4:K{last}"
    page_setup(ws)
    ws.print_area = f"A1:K{note}"


def write_unmatched(wb, aralik, kasim, used_a, used_k):
    ws = wb.create_sheet("06_Sadece_Bir_Teklif")
    set_widths(ws, [14, 18, 62, 12, 12, 16, 16, 16, 50])
    ws.merge_cells("A1:I1")
    ws.merge_cells("A2:I2")
    ws["A1"] = "YALNIZCA BİR TEKLİFTE KALAN KALEMLER"
    ws["A2"] = "Bu kalemler birim fiyat karşılaştırmasına alınmadı; kapsam farkını gösterir."
    ws["A1"].font = font_white_title
    ws["A2"].font = font_white_sub
    for c in range(1, 10):
        ws.cell(1, c).fill = fill_navy
        ws.cell(2, c).fill = fill_navy2
    ws.row_dimensions[1].height = 26

    ws["A4"] = "Yalnızca 24.12.2026 teklifinde"
    ws["A4"].font = font_section
    headers = ["Kaynak", "Kod", "Ürün", "Kg", "Miktar", "Birim fiyat", "Para", "USD/kg veya TL/kg", "Not"]
    for c, h in enumerate(headers, 1):
        ws.cell(5, c, h)
    apply_header_row(ws, 5, 1, 9)

    r = 6
    only_a = [v for k, v in aralik.items() if k not in used_a]
    only_k = [v for k, v in kasim.items() if k not in used_k]
    for item in only_a:
        vals = ["Aralık 2026", item["kod"], item["ad"], item["kg"], item["miktar"], item["birim"], "USD", item["usd_kg"], "Aralık listesinde yeni / farklı kalem"]
        for c, val in enumerate(vals, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill_blue
            cell.alignment = left_align if c in (3, 9) else center
        for c in (4, 6, 8):
            ws.cell(r, c).number_format = '#,##0.00'
        ws.cell(r, 5).number_format = '#,##0'
        r += 1

    r += 1
    ws.cell(r, 1, "Yalnızca 24.11.2026 teklifinde").font = font_section
    r += 1
    for c, h in enumerate(headers, 1):
        ws.cell(r, c, h)
    apply_header_row(ws, r, 1, 9, fill_teal)
    r += 1
    start_k = r
    for item in only_k:
        vals = [
            "Kasım 2026",
            item["kod"],
            item["ad"],
            item["kg"],
            item["miktar"],
            item["birim"],
            "TL",
            item["tl_kg"],
            "Kasım listesinde olup Aralık listesinde karşılığı kurulamayan kalem",
        ]
        for c, val in enumerate(vals, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill_gold
            cell.alignment = left_align if c in (3, 9) else center
        for c in (4, 6, 8):
            ws.cell(r, c).number_format = '#,##0.00'
        ws.cell(r, 5).number_format = '#,##0'
        r += 1

    ws.freeze_panes = "A6"
    page_setup(ws)
    ws.print_area = f"A1:I{r}"
    return only_a, only_k


def write_metodoloji(wb):
    ws = wb.create_sheet("07_Metodoloji")
    set_widths(ws, [28, 110])
    ws.merge_cells("A1:B1")
    ws["A1"] = "METODOLOJİ, EŞLEŞTİRME KURALLARI VE KAYNAK NOTLARI"
    ws["A1"].font = font_white_title
    ws["A1"].fill = fill_navy
    ws["B1"].fill = fill_navy
    ws.row_dimensions[1].height = 28

    rows = [
        ("Amaç", "Aynı müşteriye verilen iki iskele teklifinin indirimli birim fiyatlarını karşılaştırmak."),
        ("Kaynak belgeler", "RÖNESANS REVİZE İSKELE TEKLİFİ _ 2026_11_24.pdf ve FİYAT TEKLİF ÇALIŞMASI _2026_12_24.pdf"),
        ("Birim fiyat hesabı", "Karşılaştırmada kullanılan birim fiyat = satır satış tutarı / miktar. PDF'de görünen yuvarlanmış birim fiyat ayrıca detay sayfalarında durur."),
        ("Tekrarlayan satırlar", "Aynı kod ve aynı ürün adı taşıyan satırlar miktar, tutar ve ağırlık toplanarak tekilleştirildi. Birim fiyat ağırlıklı ortalamadır."),
        ("Kur", f"TCMB orta kur = (döviz alış + döviz satış) / 2. 24.11.2026: {KUR_KASIM:.4f}. 24.12.2026: {KUR_ARALIK:.4f}."),
        ("USD değişim", "Aralık USD birim fiyat / (Kasım TL birim fiyat / Kasım orta kur) - 1. Kur etkisinden arındırılmış ana göstergedir."),
        ("TL değişim", "(Aralık USD birim fiyat × Aralık orta kur) / Kasım TL birim fiyat - 1. Hem fiyat hem kur hareketini içerir."),
        ("USD/kg", "Birim fiyat / birim ağırlık. Kesit veya et kalınlığı değişen kalemlerde adet fiyatından daha sağlıklı kıyastır."),
        ("Örtük kur", "Kasım TL birim fiyat / Aralık USD birim fiyat. Yüksek güven kalemlerde bu oran 51,805 civarında sabittir."),
        ("Kod eşleşmesi", "Aynı stok kodu. Ürün adı farklı olsa bile kod ve ağırlık tutuyorsa yüksek güven verildi."),
        ("İşlevsel eşleşme", "Aynı ürün ailesi ve aynı/çok yakın ölçü; kod, et kalınlığı veya ağırlık değişmiş."),
        ("Miktar örtüşmesi", "Ürün tanımı değişmiş olsa da miktarın birebir veya göz ölçüsünün ortak olduğu satırlar. Düşük güven."),
        ("Kasım kod tekrarları", "Kasım PDF'sinde aynı kod farklı ürünlere yazılmış. Bu yüzden eşleştirme yalnızca koda göre yapılmadı."),
        ("Kasım çift fiyat", "Çapraz 215 (70*200) 12.326 adet için 711,67 TL, 480 adet için 706,63 TL. Ağırlıklı ortalama kullanıldı."),
        ("Kasım S.No 1", "Kod 2020348305251, ad 'Dikme 225 (5F) CB'. Aynı kod S.No 5'te 'Dikme 250 (5F) CB' olarak geçiyor. 225 kalemi eşleştirilmedi."),
        ("Aralık dipnot farkı", "Aralık PDF toplamı satır toplamlarıyla uyuşmuyor. Rapor satır toplamlarını esas alır; dipnot ayrıca gösterilir."),
        ("Kapsam", "Kasım listesinde başlık, tekerlek, kelepçe, merdiven gibi kalemler var; Aralık listesinde yok. Aralıkta yatay çapraz özel kalemleri var."),
        ("Vergi ve teslim", "Her iki teklifte KDV ve nakliye hariç, teslim Antalya fabrika. Aralıkta montaj-demontaj da hariç yazılmış."),
        ("Kullanım", "Yüksek güven satırlar fiyat pazarlığı için doğrudan kullanılabilir. Orta/düşük güven satırlar teknik revizyonla birlikte okunmalıdır."),
        ("Sınır", "Bu çalışma PDF metninden üretilmiştir. Sipariş öncesi güncel stok kodu, kesit ve birim fiyat teyidi gerekir."),
    ]
    ws["A3"] = "Konu"
    ws["B3"] = "Açıklama"
    apply_header_row(ws, 3, 1, 2)
    for i, (k, v) in enumerate(rows):
        r = 4 + i
        ws.cell(r, 1, k).font = Font(name="Calibri", size=10, bold=True, color=NAVY)
        ws.cell(r, 2, v).font = font_body
        ws.cell(r, 1).alignment = left_align
        ws.cell(r, 2).alignment = left_align
        fill = fill_gray if i % 2 else fill_white
        ws.cell(r, 1).fill = fill
        ws.cell(r, 2).fill = fill
        ws.cell(r, 1).border = thin
        ws.cell(r, 2).border = thin
        ws.row_dimensions[r].height = 32
    page_setup(ws, landscape=True)
    ws.print_area = f"A1:B{3+len(rows)}"
    ws.freeze_panes = "A4"


def main():
    aralik = agrega_aralik()
    kasim = agrega_kasim()
    kars, used_a, used_k = build_karsilastirma(aralik, kasim)

    # sanity: every match key exists
    for es in ESLESMELER:
        assert es["aralik"] in aralik, es["aralik"]
        for k in es["kasim"]:
            assert k in kasim, k

    wb = Workbook()
    summary = write_kapak(wb, kars, aralik, kasim)
    write_birim_fiyat(
        wb,
        kars,
        "02_Birim_Fiyat",
        "BİRİM FİYAT KARŞILAŞTIRMASI  ·  24.11.2026 vs 24.12.2026",
    )
    write_birim_fiyat(
        wb,
        kars,
        "03_Yuksek_Guven",
        "YÜKSEK GÜVEN  ·  AYNI KOD VE AYNI AĞIRLIK",
        subset=[x for x in kars if x["guven"] == "Yüksek"],
    )
    write_detail_aralik(wb)
    write_detail_kasim(wb)
    only_a, only_k = write_unmatched(wb, aralik, kasim, used_a, used_k)
    write_metodoloji(wb)

    # freeze / print niceties
    for ws in wb.worksheets:
        ws.page_setup.horizontalCentered = True
        ws.sheet_properties.tabColor = NAVY

    wb.save(OUT)

    print(f"Wrote {OUT}")
    print(f"Matched rows: {len(kars)}")
    print(f"High confidence avg USD change: {summary['avg_yuksek']:+.4%}")
    print(f"Medium confidence avg USD change: {summary['avg_orta']:+.4%}")
    print(f"Only Dec: {len(only_a)}  Only Nov: {len(only_k)}")
    print("HIGH CONFIDENCE DETAIL")
    for x in kars:
        if x["guven"] == "Yüksek":
            print(
                f"  {x['a']['ad'][:50]:50} NovUSD={x['k_birim_usd']:.4f} DecUSD={x['a_birim_usd']:.4f} "
                f"dUSD={x['usd_pct']:+.2%} dTL={x['tl_pct']:+.2%}"
            )
    print("MEDIUM / LOW")
    for x in kars:
        if x["guven"] != "Yüksek":
            print(
                f"  [{x['guven']}] {x['a']['ad'][:42]:42} dUSD={x['usd_pct']:+.2%} dUSD/kg={x['usdkg_pct']:+.2%} dKg={x['kg_pct']:+.2%}"
            )


if __name__ == "__main__":
    main()
