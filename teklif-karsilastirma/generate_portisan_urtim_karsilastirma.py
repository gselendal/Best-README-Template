#!/usr/bin/env python3
"""Portisan revize 25.12.2026 EUR teklifi ile URTIM 16.12.2026 EUR teklifinin birim fiyat karşılaştırması."""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path

import pdfplumber
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.page import PageMargins

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Portisan_URTIM_Birim_Fiyat_Karsilastirma_2026-12-16_vs_2026-12-25.xlsx"

PORTISAN_PDF = Path(
    "/home/ubuntu/.cursor/projects/agent-repos-Best-README-Template/uploads/"
    "REV_ZE_F_YAT_TEKL_F__ALI_MASI_2026_12_25___a1ee.pdf"
)
URTIM_PDF = Path(
    "/home/ubuntu/.cursor/projects/agent-repos-Best-README-Template/uploads/"
    "urtim_33-388-03-0301G_b2ef.pdf"
)

# Eşleştirme: Portisan ürün anahtarı -> URTIM kodu
# Portisan anahtarı kod + normalize ürün ailesi; aynı kod farklı ölçüde tekrar edebiliyor.
ESLESMELER = [
    {"grup": "Dikme", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "DIKME_100", "urtim": "31406519.100",
     "not": "Portisan 100 (2F) 48*3.2; URTIM dikey bitiş 100 (2F). Sistem ve ağırlık farklı."},
    {"grup": "Dikme", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "DIKME_150", "urtim": "31406519.150",
     "not": "Portisan 150 (3F); URTIM dikey bitiş 150. URTIM ST52 bitiş 150 ayrıca 16,45 EUR."},
    {"grup": "Dikme", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "DIKME_200", "urtim": "31420049.200",
     "not": "Portisan 200 (4F) CB 10,40 kg; URTIM dikey 200 4F 3,2 mm 10,27 kg. En yakın ağırlık bu kalem."},
    {"grup": "Dikme", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "DIKME_250", "urtim": "31420059.250",
     "not": "Portisan 250 (5F) 12,82 kg; URTIM dikey 250 5F 3,2 mm 13,80 kg."},
    {"grup": "Dikme", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "DIKME_300", "urtim": "31420069.300",
     "not": "Portisan 300 (6F) 13,80 kg; URTIM dikey 300 6F 3,2 mm 15,73 kg. En yüksek tutarlı dikme kalemi."},
    {"grup": "Aksesuar", "tip": "İşlevsel eşleşme", "guven": "Yüksek",
     "portisan": "BASLANGIC", "urtim": "31402039.999-",
     "not": "Başlangıç ayağı / base collar. Ağırlık 1,70 kg vs 1,80 kg."},
    {"grup": "Aksesuar", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "ALT_AYAR", "urtim": "39833019.75-",
     "not": "Portisan alt ayar mili 3,40 kg; URTIM formlu alt ayar 4,28 kg. URTIM ST52 versiyonu 12,63 EUR."},
    {"grup": "Yatay bağlantı", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YATAY_104", "urtim": "31400939.109",
     "not": "Portisan yatay 104; URTIM yatay 109. Göz ölçüsü adlandırası farklı, aynı işlev."},
    {"grup": "Yatay bağlantı", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YATAY_135", "urtim": "31400939.140",
     "not": "Portisan yatay 135; URTIM yatay 140."},
    {"grup": "Yatay bağlantı", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YATAY_150", "urtim": "31400939.157",
     "not": "Portisan yatay 150; URTIM yatay 157."},
    {"grup": "Yatay bağlantı", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YATAY_70", "urtim": "31400939.73",
     "not": "Portisan yatay 70; URTIM yatay 73."},
    {"grup": "Yatay bağlantı", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YATAY_132", "urtim": "LEDGER_1362",
     "not": "Portisan yatay 132; URTIM yatay 136,2."},
    {"grup": "Çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "CAPRAZ_236", "urtim": "DIAG_H200_1362",
     "not": "Portisan çapraz 236 (132*200); URTIM diyagonal H200 G136,2. Portisan aynı kodu 132*100 satırında da kullanmış, birim fiyat aynı."},
    {"grup": "Çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "CAPRAZ_215", "urtim": "31402429.73",
     "not": "Portisan çapraz 215 (70*200); URTIM diyagonal H200 G73. Portisan aynı kod ve fiyatla 70*100 / 70*150 satırları da var."},
    {"grup": "Çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "CAPRAZ_140", "urtim": "31402489.109",
     "not": "Portisan çapraz 140 (104*100); URTIM diyagonal H100 G109."},
    {"grup": "Çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "CAPRAZ_80", "urtim": "31402499.73",
     "not": "Portisan çapraz 80 (70*50); URTIM diyagonal H50 G73."},
    {"grup": "Çapraz", "tip": "İşlevsel eşleşme", "guven": "Düşük",
     "portisan": "CAPRAZ_210", "urtim": "31404819.140",
     "not": "Portisan çapraz 210 (150*150); URTIM diyagonal H150 G140. Ölçü birebir değil."},
    {"grup": "Çapraz", "tip": "İşlevsel eşleşme", "guven": "Düşük",
     "portisan": "CAPRAZ_250", "urtim": "31402429.157",
     "not": "Portisan çapraz 250 (150*200); URTIM diyagonal H200 G157. Ölçü birebir değil."},
    {"grup": "Çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "CAPRAZ_224", "urtim": "31402429.109",
     "not": "Portisan çapraz 224 (104*200); URTIM diyagonal H200 G109."},
    {"grup": "Çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "CAPRAZ_240", "urtim": "31402429.140",
     "not": "Portisan çapraz 240 (140*200); URTIM diyagonal H200 G140."},
    {"grup": "Yatay çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YCAPRAZ_70x104", "urtim": "31435019.109",
     "not": "Portisan yatay çapraz 70*104; URTIM yatay diyagonal L73 G109."},
    {"grup": "Yatay çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YCAPRAZ_70x140", "urtim": "31435019.140",
     "not": "Portisan yatay çapraz 70*140; URTIM yatay diyagonal L73 G140."},
    {"grup": "Yatay çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YCAPRAZ_109x109", "urtim": "31405169.153",
     "not": "Portisan yatay çapraz 109*109; URTIM yatay gönye 1088x1088 G153."},
    {"grup": "Yatay çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YCAPRAZ_109x140", "urtim": "31435029.140",
     "not": "Portisan yatay çapraz 109*140; URTIM yatay diyagonal L109 G140."},
    {"grup": "Yatay çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YCAPRAZ_70.8x109", "urtim": "HD_708x1088",
     "not": "Portisan yatay çapraz 70.8*109; URTIM yatay diyagonal L70,8 G109."},
    {"grup": "Yatay çapraz", "tip": "İşlevsel eşleşme", "guven": "Orta",
     "portisan": "YCAPRAZ_109x136", "urtim": "HD_1362x1088",
     "not": "Portisan yatay çapraz 109*136; URTIM yatay diyagonal L109 G136,2."},
    {"grup": "Boru", "tip": "İşlevsel eşleşme", "guven": "Yüksek",
     "portisan": "BORU_100", "urtim": "39804279.100",
     "not": "Bağlantı / kule borusu L=100 cm, Ø48*3.2."},
    {"grup": "Boru", "tip": "İşlevsel eşleşme", "guven": "Yüksek",
     "portisan": "BORU_150", "urtim": "39804279.150",
     "not": "Bağlantı / kule borusu L=150 cm, Ø48*3.2."},
    {"grup": "Boru", "tip": "İşlevsel eşleşme", "guven": "Yüksek",
     "portisan": "BORU_200", "urtim": "39804279.200",
     "not": "Bağlantı / kule borusu L=200 cm, Ø48*3.2."},
    {"grup": "Boru", "tip": "İşlevsel eşleşme", "guven": "Yüksek",
     "portisan": "BORU_250", "urtim": "39804279.250",
     "not": "Bağlantı / kule borusu L=250 cm, Ø48*3.2."},
    {"grup": "Boru", "tip": "İşlevsel eşleşme", "guven": "Yüksek",
     "portisan": "BORU_300", "urtim": "39804279.300",
     "not": "Bağlantı / kule borusu L=300 cm, Ø48*3.2."},
    {"grup": "Boru", "tip": "İşlevsel eşleşme", "guven": "Yüksek",
     "portisan": "BORU_350", "urtim": "39804279.350",
     "not": "Bağlantı / kule borusu L=350 cm, Ø48*3.2."},
    {"grup": "Boru", "tip": "İşlevsel eşleşme", "guven": "Yüksek",
     "portisan": "BORU_400", "urtim": "39804279.400",
     "not": "Bağlantı / kule borusu L=400 cm, Ø48*3.2."},
    {"grup": "Boru", "tip": "İşlevsel eşleşme", "guven": "Yüksek",
     "portisan": "BORU_500", "urtim": "39804279.500",
     "not": "Bağlantı / kule borusu L=500 cm, Ø48*3.2."},
    {"grup": "Aksesuar", "tip": "İşlevsel eşleşme", "guven": "Düşük",
     "portisan": "KELEPCE", "urtim": "4030024.999",
     "not": "Portisan dönerli kelepçe; URTIM sabit kelepçe. Tip farklı, yalnızca yön göstergesi."},
]


def parse_eu_number(value) -> float:
    if value is None:
        return 0.0
    s = str(value).replace("€", "").replace("EUR", "").replace("kg", "").strip()
    s = s.replace(" ", "")
    if not s or s in {"-", "#BAŞV!", "#SAYI/0!"}:
        return 0.0
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    elif "." in s:
        parts = s.split(".")
        if len(parts) > 2 or (len(parts) == 2 and len(parts[1]) == 3 and parts[0].isdigit()):
            s = s.replace(".", "")
    return float(s)


def portisan_key(kod: str, ad: str) -> str:
    ad_u = ad.upper()
    if "DİKME" in ad_u or "DIKME" in ad_u:
        if " 100 " in f" {ad} " or "100 (2F)" in ad:
            return "DIKME_100"
        if "150 (3F)" in ad:
            return "DIKME_150"
        if "200 (4F)" in ad:
            return "DIKME_200"
        if "250 (5F)" in ad:
            return "DIKME_250"
        if "300 (6F)" in ad:
            return "DIKME_300"
    if "BAŞLANGIÇ" in ad_u or "BASLANGIC" in ad_u:
        return "BASLANGIC"
    if "TEKERLEK" in ad_u:
        return "TEKERLEK"
    if "ALT AYAR" in ad_u:
        return "ALT_AYAR"
    if "YATAY BAĞLANTI" in ad_u or "YATAY BAGLANTI" in ad_u:
        if " 150 " in f" {ad} " or "Bağlantı 150" in ad:
            return "YATAY_150"
        if " 70 " in f" {ad} " or "Bağlantı 70" in ad:
            return "YATAY_70"
        if "104" in ad:
            return "YATAY_104"
        if "135" in ad:
            return "YATAY_135"
        if "132" in ad:
            return "YATAY_132"
    if "YATAY ÇAPRAZ" in ad_u or "YATAY CAPRAZ" in ad_u:
        if "70*104" in ad:
            return "YCAPRAZ_70x104"
        if "70*140" in ad:
            return "YCAPRAZ_70x140"
        if "109*109" in ad:
            return "YCAPRAZ_109x109"
        if "109*140" in ad:
            return "YCAPRAZ_109x140"
        if "70.8*109" in ad:
            return "YCAPRAZ_70.8x109"
        if "109*136" in ad:
            return "YCAPRAZ_109x136"
    if "ÇAPRAZ" in ad_u or "CAPRAZ" in ad_u:
        if "Çaprazı 236" in ad or "Caprazi 236" in ad:
            return "CAPRAZ_236"
        if "Çaprazı 215" in ad or "Caprazi 215" in ad:
            return "CAPRAZ_215"
        if "Çaprazı 240" in ad or "Caprazi 240" in ad:
            return "CAPRAZ_240"
        if "Çaprazı 224" in ad or "Caprazi 224" in ad:
            return "CAPRAZ_224"
        if "Çaprazı 250" in ad or "Caprazi 250" in ad:
            return "CAPRAZ_250"
        if "Çaprazı 210" in ad or "Caprazi 210" in ad:
            return "CAPRAZ_210"
        if "Çaprazı 140" in ad or "Caprazi 140" in ad:
            return "CAPRAZ_140"
        if "Çaprazı 80" in ad or "Caprazi 80" in ad:
            return "CAPRAZ_80"
    if "BORUSU" in ad_u or "BORU" in ad_u:
        m = re.search(r"L=(\d+)", ad)
        if m:
            return f"BORU_{m.group(1)}"
    if "KELEPÇE" in ad_u or "KELEPCE" in ad_u:
        return "KELEPCE"
    return f"DIGER::{kod}::{ad}"


def load_portisan():
    rows = []
    with pdfplumber.open(PORTISAN_PDF) as pdf:
        lot = None
        for page in pdf.pages:
            for table in page.extract_tables() or []:
                for raw in table:
                    cells = [("" if c is None else str(c).replace("\n", " ").strip()) for c in raw]
                    joined = " ".join(cells)
                    if "LOT 1-2" in joined:
                        lot = "LOT 1-2"
                    elif "LOT 3" in joined:
                        lot = "LOT 3"
                    if not cells or not cells[0].isdigit():
                        continue
                    kod = cells[2]
                    kg = parse_eu_number(cells[3])
                    ad = cells[4]
                    miktar = int(parse_eu_number(cells[5]))
                    birim = parse_eu_number(cells[8])
                    toplam = parse_eu_number(cells[9])
                    agirlik = parse_eu_number(cells[10])
                    rows.append({
                        "lot": lot,
                        "sno": int(cells[0]),
                        "kod": kod,
                        "kg": kg,
                        "ad": ad,
                        "miktar": miktar,
                        "teklif_birim": birim,
                        "toplam": toplam,
                        "agirlik": agirlik,
                        "key": portisan_key(kod, ad),
                    })
    grouped = {}
    for row in rows:
        g = grouped.setdefault(row["key"], {
            "key": row["key"], "kod": row["kod"], "ad": row["ad"], "kg": row["kg"],
            "miktar": 0, "toplam": 0.0, "agirlik": 0.0, "lotlar": set(), "adlar": set(),
        })
        g["miktar"] += row["miktar"]
        g["toplam"] += row["toplam"]
        g["agirlik"] += row["agirlik"]
        g["lotlar"].add(row["lot"])
        g["adlar"].add(row["ad"])
    for g in grouped.values():
        g["birim"] = g["toplam"] / g["miktar"]
        g["eur_kg"] = g["birim"] / g["kg"]
        g["lot"] = " + ".join(sorted(x for x in g["lotlar"] if x))
        # Aynı kod farklı ölçüde tekrar ediyorsa ana ölçüyü öne al.
        tercih = {
            "CAPRAZ_236": "132*200",
            "CAPRAZ_215": "70*200",
        }.get(row_key := g["key"])
        adlar = sorted(g["adlar"])
        if tercih:
            adlar = sorted(adlar, key=lambda x: (tercih not in x, x))
        g["ad"] = adlar[0] if tercih or len(adlar) == 1 else " | ".join(adlar)
        if "70.8*109" in g["ad"] and not g["ad"].rstrip().endswith(")"):
            g["ad"] = g["ad"].rstrip() + ")"
    return rows, grouped


def load_urtim():
    rows = []
    with pdfplumber.open(URTIM_PDF) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables() or []:
                for raw in table:
                    cells = [("" if c is None else str(c).replace("\n", " ").strip()) for c in raw]
                    if len(cells) < 17:
                        continue
                    if not cells[3] or "kg" not in cells[3]:
                        continue
                    if not cells[0] or cells[0].startswith("PRODUCT"):
                        continue
                    qty = int(parse_eu_number(cells[14]))
                    rows.append({
                        "kod": cells[0],
                        "ad": cells[1],
                        "ad_en": cells[2],
                        "kg": parse_eu_number(cells[3]),
                        "teklif_birim": parse_eu_number(cells[4]),
                        "miktar": qty,
                        "agirlik": parse_eu_number(cells[15]),
                        "toplam": parse_eu_number(cells[16]),
                    })
    grouped = {}
    for row in rows:
        # Aynı kod iki farklı üründe geçebiliyor (alt ayar / ST52). Kod + ad ile tut.
        key = row["kod"]
        if key in grouped and grouped[key]["ad"] != row["ad"]:
            key = f"{row['kod']}::{row['ad']}"
        g = dict(row)
        g["key"] = key
        g["birim"] = (row["toplam"] / row["miktar"]) if row["miktar"] else row["teklif_birim"]
        g["eur_kg"] = (g["birim"] / g["kg"]) if g["kg"] else 0.0
        grouped[key] = g
        # also index by plain code if unique
        if row["kod"] not in grouped:
            grouped[row["kod"]] = g
    # Ensure plain codes point to the non-ST52 main item when duplicates exist
    by_code = defaultdict(list)
    for row in rows:
        by_code[row["kod"]].append(row)
    index = {}
    for kod, items in by_code.items():
        # prefer the item without ST52 in the name if multiple
        chosen = items[0]
        for item in items:
            if "ST52" not in item["ad"].upper() and "ST 52" not in item["ad"].upper():
                chosen = item
                break
        g = dict(chosen)
        g["birim"] = (chosen["toplam"] / chosen["miktar"]) if chosen["miktar"] else chosen["teklif_birim"]
        g["eur_kg"] = (g["birim"] / g["kg"]) if g["kg"] else 0.0
        index[kod] = g
    return rows, index


NAVY = "1F4E79"
NAVY2 = "2E75B6"
TEAL = "0D7377"
GRAY = "F4F6F8"
WHITE = "FFFFFF"
AMBER = "FFF3CD"
LIGHT_GREEN = "D4EDDA"
LIGHT_BLUE = "D6EAF8"
ORANGE = "FDEBD0"
GOLD = "F4E4C1"
GREEN = "1E7A46"
RED = "C0392B"

thin = Border(
    left=Side(style="thin", color="D0D7DE"),
    right=Side(style="thin", color="D0D7DE"),
    top=Side(style="thin", color="D0D7DE"),
    bottom=Side(style="thin", color="D0D7DE"),
)
fill_navy = PatternFill("solid", fgColor=NAVY)
fill_navy2 = PatternFill("solid", fgColor=NAVY2)
fill_teal = PatternFill("solid", fgColor=TEAL)
fill_gray = PatternFill("solid", fgColor=GRAY)
fill_white = PatternFill("solid", fgColor=WHITE)
fill_amber = PatternFill("solid", fgColor=AMBER)
fill_green = PatternFill("solid", fgColor=LIGHT_GREEN)
fill_blue = PatternFill("solid", fgColor=LIGHT_BLUE)
fill_orange = PatternFill("solid", fgColor=ORANGE)
fill_gold = PatternFill("solid", fgColor=GOLD)

font_white_b = Font(name="Calibri", size=11, bold=True, color=WHITE)
font_white_title = Font(name="Calibri", size=18, bold=True, color=WHITE)
font_white_sub = Font(name="Calibri", size=12, color="D6EAF8")
font_header = Font(name="Calibri", size=10, bold=True, color=WHITE)
font_section = Font(name="Calibri", size=13, bold=True, color=NAVY)
font_label = Font(name="Calibri", size=10, bold=True, color="334155")
font_body = Font(name="Calibri", size=10, color="1F2933")
font_small = Font(name="Calibri", size=9, italic=True, color="52606D")
font_kpi = Font(name="Calibri", size=16, bold=True, color=NAVY)
center = Alignment(horizontal="center", vertical="center", wrap_text=True)
left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)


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


def page_setup(ws):
    ws.page_setup.orientation = "landscape"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.page_setup.horizontalCentered = True
    ws.page_margins = PageMargins(left=0.4, right=0.4, top=0.6, bottom=0.5, header=0.2, footer=0.2)
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.oddFooter.left.text = "Portisan – URTIM birim fiyat karşılaştırması"
    ws.oddFooter.right.text = "Sayfa &P / &N"
    ws.print_title_rows = "1:4"
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 110
    ws.sheet_properties.tabColor = NAVY


def tr_num(value, digits=2):
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def build_matches(portisan, urtim):
    rows = []
    used_p = set()
    used_u = set()
    for es in ESLESMELER:
        p = portisan[es["portisan"]]
        u = urtim[es["urtim"]]
        fark = p["birim"] - u["birim"]
        pct = p["birim"] / u["birim"] - 1 if u["birim"] else None
        kg_pct = p["kg"] / u["kg"] - 1 if u["kg"] else None
        eurkg_pct = p["eur_kg"] / u["eur_kg"] - 1 if u["eur_kg"] else None
        rows.append({
            **es,
            "p": p,
            "u": u,
            "fark": fark,
            "pct": pct,
            "kg_pct": kg_pct,
            "eurkg_pct": eurkg_pct,
        })
        used_p.add(es["portisan"])
        used_u.add(es["urtim"])
    return rows, used_p, used_u


def write_ozet(wb, matches, port_rows, urt_rows, portisan, urtim):
    ws = wb.active
    ws.title = "01_Ozet"
    set_widths(ws, [30, 28, 28, 28, 22, 22, 22, 22, 18])
    ws.merge_cells("A1:I1")
    ws.merge_cells("A2:I2")
    ws.merge_cells("A3:I3")
    ws["A1"] = "PORTİSAN – URTİM  ·  BİRİM FİYAT KARŞILAŞTIRMA RAPORU"
    ws["A2"] = "Portisan revize 25.12.2026 EUR teklifi (Rönesans)   vs   URTİM 16.12.2026 EUR teklifi (RENCONS / Arctic LNG 2)"
    ws["A3"] = "Her iki teklif EUR  |  KDV ve nakliye hariç  |  Karşılaştırma indirimli birim fiyat üzerinden  |  Portisan kaynağı revize teklif"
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

    yuksek = [x for x in matches if x["guven"] == "Yüksek"]
    orta = [x for x in matches if x["guven"] == "Orta"]
    dusuk = [x for x in matches if x["guven"] == "Düşük"]
    avg_all = sum(x["pct"] for x in matches) / len(matches)
    avg_y = sum(x["pct"] for x in yuksek) / len(yuksek)
    avg_o = sum(x["pct"] for x in orta) / len(orta)
    port_cheaper = sum(1 for x in matches if x["pct"] < 0)
    urt_cheaper = sum(1 for x in matches if x["pct"] > 0)

    p_total = sum(r["toplam"] for r in port_rows)
    p_kg = sum(r["agirlik"] for r in port_rows)
    u_total = sum(r["toplam"] for r in urt_rows)
    u_kg = sum(r["agirlik"] for r in urt_rows)

    kpis = [
        (5, "A", "B", "Eşleşen kalem", f"{len(matches)} kalem", fill_blue),
        (5, "C", "D", "Portisan daha ucuz", f"{port_cheaper} kalem", fill_green),
        (5, "E", "F", "URTİM daha ucuz", f"{urt_cheaper} kalem", fill_amber),
        (5, "G", "H", "Ort. birim fiyat farkı (P/U)", f"{avg_all:+.2%}", fill_green if avg_all < 0 else fill_orange),
    ]
    ws.row_dimensions[5].height = 18
    ws.row_dimensions[6].height = 26
    for row, c1, c2, label, value, fill in kpis:
        ws.merge_cells(f"{c1}{row}:{c2}{row}")
        ws.merge_cells(f"{c1}{row+1}:{c2}{row+1}")
        ws[f"{c1}{row}"] = label
        ws[f"{c1}{row+1}"] = value
        for addr in (f"{c1}{row}", f"{c2}{row}", f"{c1}{row+1}", f"{c2}{row+1}"):
            ws[addr].fill = fill
        ws[f"{c1}{row}"].font = font_label
        ws[f"{c1}{row+1}"].font = font_kpi
        ws[f"{c1}{row}"].alignment = center
        ws[f"{c1}{row+1}"].alignment = center

    ws["A8"] = "1. Teklif kimliği ve kapsam"
    ws["A8"].font = font_section
    headers = ["Alan", "URTİM 16.12.2026", "Portisan revize 25.12.2026", "Not"]
    for i, h in enumerate(headers, 1):
        ws.cell(9, i, h)
    apply_header_row(ws, 9, 1, 4)
    ws.merge_cells("D9:I9")
    meta = [
        ("Tedarikçi", "URTİM Kalıp ve İskele Sistemleri", "Portisan İskele ve Kalıp San. A.Ş.", "Farklı üretici / farklı sistem"),
        ("Müşteri", "RENCONS / Arctic LNG 2", "Rönesans / Cevdet Bey", "Müşteri unvanları farklı"),
        ("Teklif no", "33-388-03-0301G", "PDF'de yok", ""),
        ("Tarih", "16.12.2026", "25.12.2026 revize", "9 gün ara; Portisan dosyası güncellendi"),
        ("Para birimi", "EUR", "EUR", "Kur çevrimi gerekmedi"),
        ("Satır toplamı", f"{tr_num(u_total)} EUR", f"{tr_num(p_total)} EUR", "Kapsam ve metraj farklı"),
        ("Toplam ağırlık", f"{tr_num(u_kg)} kg", f"{tr_num(p_kg)} kg", ""),
        ("EUR/kg", f"{tr_num(u_total / u_kg, 3)}", f"{tr_num(p_total / p_kg, 3)}", "Genel toplam / ağırlık; ürün karması farklı"),
        ("Teslim", "Hadımköy fabrika, EXW", "Antalya fabrika, kamyon üzeri", "Nakliye ve KDV hariç"),
        ("Geçerlilik", "3 iş günü", "1 gün", ""),
        ("Ödeme", "%30 avans + %70 fatura sonrası 7 gün", "Karşılıklı belirlenecek", ""),
    ]
    for i, rec in enumerate(meta):
        r = 10 + i
        for c, val in enumerate(rec, 1):
            ws.cell(r, c, val)
            ws.cell(r, c).font = font_body
            ws.cell(r, c).alignment = left_align
            ws.cell(r, c).border = thin
            ws.cell(r, c).fill = fill_gray if i % 2 else fill_white
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=9)
        ws.row_dimensions[r].height = 20

    ws["A22"] = "2. Ana bulgular"
    ws["A22"].font = font_section
    findings = [
        "İki teklif aynı para biriminde (EUR) olduğu için birim fiyatlar doğrudan karşılaştırıldı. Kur çevrimi yapılmadı.",
        "Teklifler farklı müşteri, farklı sistem ve farklı metraj içerir. Portisan flanşlı iskele, URTİM Fly sistemidir. Eşleştirme işlevsel ölçü üzerinden yapıldı.",
        f"Eşleşen {len(matches)} kalemde Portisan birim fiyatı URTİM'e göre ortalama {avg_all:+.2%} seviyesindedir. Negatif değer Portisan'ın daha ucuz olduğunu gösterir.",
        f"Yüksek güven grubunda (başlangıç ayağı ve 100–500 cm borular) ortalama fark {avg_y:+.2%}. Orta güven grubunda ortalama fark {avg_o:+.2%}.",
        f"Portisan revize genel toplamı {tr_num(p_total)} EUR / {tr_num(p_kg)} kg; URTİM {tr_num(u_total)} EUR / {tr_num(u_kg)} kg. Önceki Portisan toplamı 7.087.528,28 EUR idi. Revizede LOT 1-2 ve tüm birim fiyatlar aynı kaldı; LOT 3 miktarları düştü.",
        "Dikmelerde URTİM aynı boy için birden fazla kartela kullanır (dikey eleman, bitiş elemanı, ST52). Karşılaştırmada ana dikey eleman veya en yakın bitiş elemanı seçildi; alternatifler 06_Sadece_Bir_Teklif sayfasındadır.",
        "Portisan LOT 3 teklifinde tekerlekli ayar mili, 600 cm boru ve dönerli kelepçe vardır. URTİM listesinde hybrid makas, payanda ve merdiven kalemleri vardır; bunlar eşleşmedi.",
        "Portisan çapraz 215 ve 236 kodları farklı ölçülerde aynı birim fiyatla tekrar eder. Karşılaştırmada kod bazında tekilleştirildi.",
        "Karar için 02_Birim_Fiyat sayfasındaki kalem bazlı fark ve EUR/kg birlikte okunmalıdır. Ağırlık farkı büyükse adet fiyatı tek başına yeterli değildir.",
    ]
    for i, text in enumerate(findings):
        r = 23 + i
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=9)
        ws.cell(r, 1, f"{i+1}. {text}")
        ws.cell(r, 1).font = font_body
        ws.cell(r, 1).alignment = left_align
        ws.row_dimensions[r].height = 32
        fill = fill_gray if i % 2 else fill_white
        for c in range(1, 10):
            ws.cell(r, c).fill = fill
            ws.cell(r, c).border = thin

    ws["A33"] = "3. Eşleşme özeti"
    ws["A33"].font = font_section
    for i, h in enumerate(["Güven", "Kalem sayısı", "Ortalama birim fiyat farkı (Portisan/URTİM)", "Ortalama EUR/kg farkı", "Yorum"], 1):
        ws.cell(34, i, h)
    apply_header_row(ws, 34, 1, 5, fill_teal)
    ws.merge_cells("E34:I34")
    yorum = {
        "Yüksek": "Aynı işlev ve yakın ölçü. Birim fiyat karşılaştırması doğrudan kullanılabilir.",
        "Orta": "Aynı işlev, farklı sistem veya yakın ölçü. Adet fiyatı ile EUR/kg birlikte okunmalı.",
        "Düşük": "Ölçü veya ürün tipi farklı. Yalnızca yön göstergesi olarak kullanın.",
    }
    fills = {"Yüksek": fill_green, "Orta": fill_amber, "Düşük": fill_orange}
    for i, seviye in enumerate(("Yüksek", "Orta", "Düşük")):
        grup = [x for x in matches if x["guven"] == seviye]
        r = 35 + i
        vals = [
            seviye,
            len(grup),
            sum(x["pct"] for x in grup) / len(grup),
            sum(x["eurkg_pct"] for x in grup) / len(grup),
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

    ws["A39"] = "4. Sayfa rehberi"
    ws["A39"].font = font_section
    rehber = [
        ("01_Ozet", "Yönetici özeti ve ana bulgular"),
        ("02_Birim_Fiyat", "Eşleşen kalemlerin birim fiyat karşılaştırması (ana rapor)"),
        ("03_Yuksek_Guven", "Başlangıç ayağı ve boru kalemleri"),
        ("04_Portisan_Detay", "25.12.2026 revize Portisan EUR teklif satırları"),
        ("05_URTIM_Detay", "16.12.2026 URTİM EUR teklif satırları"),
        ("06_Sadece_Bir_Teklif", "Yalnızca bir listede kalan kalemler"),
        ("07_Metodoloji", "Eşleştirme kuralları ve hesaplar"),
    ]
    for i, h in enumerate(["Sayfa", "İçerik"], 1):
        ws.cell(40, i, h)
    apply_header_row(ws, 40, 1, 2)
    ws.merge_cells("B40:I40")
    for i, (ad, icerik) in enumerate(rehber):
        r = 41 + i
        ws.cell(r, 1, ad).font = Font(name="Calibri", size=10, bold=True, color=NAVY)
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=9)
        ws.cell(r, 2, icerik).font = font_body
        for c in range(1, 10):
            ws.cell(r, c).border = thin
            ws.cell(r, c).fill = fill_white if i % 2 == 0 else fill_gray
            ws.cell(r, c).alignment = left_align

    ws.merge_cells("A49:I49")
    ws["A49"] = (
        "Kaynak: yüklenen PDF teklifler. Fiyatlar KDV ve nakliye hariç indirimli birim fiyatlardır. "
        "Bu dosya çalışma raporudur; sipariş onayı yerine geçmez."
    )
    ws["A49"].font = font_small
    ws.freeze_panes = "A5"
    ws.print_area = "A1:I49"
    page_setup(ws)
    ws.page_setup.fitToHeight = 1
    return {"avg_all": avg_all, "avg_y": avg_y, "p_total": p_total, "u_total": u_total}


def write_birim(wb, matches, sheet_name, title, subset=None):
    ws = wb.create_sheet(sheet_name)
    data = subset if subset is not None else matches
    headers = [
        "No", "Güven", "Eşleşme tipi", "Grup",
        "Portisan kod", "Portisan ürün", "URTİM kod", "URTİM ürün",
        "Portisan kg", "URTİM kg", "Kg farkı",
        "Portisan miktar", "URTİM miktar",
        "Portisan birim EUR", "URTİM birim EUR", "EUR fark", "Birim fiyat farkı",
        "Portisan EUR/kg", "URTİM EUR/kg", "EUR/kg farkı",
        "Daha ucuz", "Karşılaştırma notu",
    ]
    widths = [5, 11, 18, 14, 16, 46, 16, 46, 12, 11, 11, 13, 12, 16, 15, 12, 14, 14, 13, 12, 12, 55]
    set_widths(ws, widths)
    last_col = 22
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
    ws["A1"] = title
    ws["A2"] = (
        "Her iki teklif EUR  |  Birim fiyat = satır tutarı / miktar  |  "
        "Fark = Portisan / URTİM - 1  |  Negatif fark: Portisan daha ucuz  |  Pozitif fark: URTİM daha ucuz"
    )
    ws.row_dimensions[1].height = 26
    ws.row_dimensions[2].height = 20
    for c in range(1, last_col + 1):
        ws.cell(1, c).fill = fill_navy
        ws.cell(2, c).fill = fill_navy2
        ws.cell(1, c).font = font_white_title
        ws.cell(2, c).font = font_white_sub
    for c, h in enumerate(headers, 1):
        ws.cell(4, c, h)
    apply_header_row(ws, 4, 1, last_col)
    ws.row_dimensions[4].height = 32
    ws.freeze_panes = "I5"
    ws.auto_filter.ref = f"A4:V{4 + len(data)}"

    for i, row in enumerate(data, 1):
        r = 4 + i
        cheaper = "Portisan" if row["pct"] < -0.0005 else ("URTİM" if row["pct"] > 0.0005 else "Eşit")
        values = [
            i, row["guven"], row["tip"], row["grup"],
            row["p"]["kod"], row["p"]["ad"], row["u"]["kod"], row["u"]["ad"],
            row["p"]["kg"], row["u"]["kg"], row["kg_pct"],
            row["p"]["miktar"], row["u"]["miktar"],
            row["p"]["birim"], row["u"]["birim"], row["fark"], row["pct"],
            row["p"]["eur_kg"], row["u"]["eur_kg"], row["eurkg_pct"],
            cheaper, row["not"],
        ]
        fill = {"Yüksek": fill_green, "Orta": fill_amber, "Düşük": fill_orange}[row["guven"]]
        for c, val in enumerate(values, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill
            cell.alignment = left_align if c in (6, 8, 22) else center
        for c in (9, 10, 14, 15, 16, 18, 19):
            ws.cell(r, c).number_format = '#,##0.00'
        for c in (11, 17, 20):
            ws.cell(r, c).number_format = '+0.00%;-0.00%;0.00%'
        for c in (12, 13):
            ws.cell(r, c).number_format = '#,##0'
        pct_cell = ws.cell(r, 17)
        if row["pct"] < -0.0005:
            pct_cell.font = Font(name="Calibri", size=10, bold=True, color=GREEN)
        elif row["pct"] > 0.0005:
            pct_cell.font = Font(name="Calibri", size=10, bold=True, color=RED)
        ws.row_dimensions[r].height = 36

    last = 4 + len(data)
    sum_row = last + 1
    ws.merge_cells(start_row=sum_row, start_column=1, end_row=sum_row, end_column=16)
    ws.cell(sum_row, 1, "ORTALAMA (basit, miktar ağırlıksız)")
    ws.cell(sum_row, 17, f"=AVERAGE(Q5:Q{last})")
    ws.cell(sum_row, 20, f"=AVERAGE(T5:T{last})")
    for c in range(1, last_col + 1):
        ws.cell(sum_row, c).fill = fill_navy
        ws.cell(sum_row, c).font = font_white_b
        ws.cell(sum_row, c).alignment = center
        ws.cell(sum_row, c).border = thin
    ws.cell(sum_row, 17).number_format = '+0.00%;-0.00%;0.00%'
    ws.cell(sum_row, 20).number_format = '+0.00%;-0.00%;0.00%'

    chart = BarChart()
    chart.type = "col"
    chart.title = "Birim fiyat farkı (Portisan / URTİM - 1)"
    chart.y_axis.title = "Fark"
    chart.x_axis.title = "Kalem no"
    chart.y_axis.numFmt = "0%"
    chart.legend = None
    chart.add_data(Reference(ws, min_col=17, min_row=4, max_row=last), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=5, max_row=last))
    chart.width = 22
    chart.height = 8
    ws.add_chart(chart, "A" + str(sum_row + 2))
    ws.conditional_formatting.add(
        f"Q5:Q{last}",
        ColorScaleRule(
            start_type="num", start_value=-0.30, start_color="1E7A46",
            mid_type="num", mid_value=0, mid_color="FFFFFF",
            end_type="num", end_value=0.30, end_color="C0392B",
        ),
    )
    page_setup(ws)
    ws.print_area = f"A1:V{sum_row}"


def write_portisan_detail(wb, rows):
    ws = wb.create_sheet("04_Portisan_Detay")
    headers = ["Lot", "S.No", "Kod", "Kg", "Malzeme", "Miktar", "Teklif birim EUR",
               "Satır tutarı EUR", "Toplam ağırlık kg", "Hesaplanan birim EUR", "EUR/kg"]
    set_widths(ws, [12, 8, 16, 10, 68, 12, 16, 16, 16, 20, 12])
    ws.merge_cells("A1:K1")
    ws.merge_cells("A2:K2")
    ws["A1"] = "PORTİSAN REVİZE 25.12.2026 FİYAT TEKLİFİ  ·  SATIR DETAYI (EUR)"
    ws["A2"] = "Rönesans  |  LOT 1-2 ve LOT 3  |  İndirimli fiyatlar  |  Kaynak: REVİZE FİYAT TEKLİF ÇALIŞMASI_2026_12_25_€.pdf"
    for c in range(1, 12):
        ws.cell(1, c).fill = fill_navy
        ws.cell(2, c).fill = fill_navy2
        ws.cell(1, c).font = font_white_title
        ws.cell(2, c).font = font_white_sub
    for c, h in enumerate(headers, 1):
        ws.cell(4, c, h)
    apply_header_row(ws, 4, 1, 11)
    ws.freeze_panes = "A5"
    ws.row_dimensions[1].height = 26
    for i, row in enumerate(rows, 1):
        r = 4 + i
        hesap = row["toplam"] / row["miktar"]
        vals = [row["lot"], row["sno"], row["kod"], row["kg"], row["ad"], row["miktar"],
                row["teklif_birim"], row["toplam"], row["agirlik"], hesap, hesap / row["kg"]]
        for c, val in enumerate(vals, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill_white if i % 2 else fill_gray
            cell.alignment = left_align if c == 5 else center
        for c in (4, 7, 8, 9, 10, 11):
            ws.cell(r, c).number_format = '#,##0.00'
        ws.cell(r, 6).number_format = '#,##0'
    last = 4 + len(rows)
    tot = last + 1
    ws.cell(tot, 5, "SATIR TOPLAMLARI")
    ws.cell(tot, 6, f"=SUM(F5:F{last})")
    ws.cell(tot, 8, f"=SUM(H5:H{last})")
    ws.cell(tot, 9, f"=SUM(I5:I{last})")
    for c in range(1, 12):
        ws.cell(tot, c).fill = fill_navy
        ws.cell(tot, c).font = font_white_b
        ws.cell(tot, c).border = thin
    ws.cell(tot, 6).number_format = '#,##0'
    ws.cell(tot, 8).number_format = '#,##0.00'
    ws.cell(tot, 9).number_format = '#,##0.00'
    ws.auto_filter.ref = f"A4:K{last}"
    page_setup(ws)


def write_urtim_detail(wb, rows):
    ws = wb.create_sheet("05_URTIM_Detay")
    headers = ["Kod", "Kg", "Malzeme", "İngilizce ad", "Miktar", "Teklif birim EUR",
               "Satır tutarı EUR", "Toplam ağırlık kg", "Hesaplanan birim EUR", "EUR/kg"]
    set_widths(ws, [18, 10, 52, 52, 12, 16, 16, 16, 20, 12])
    ws.merge_cells("A1:J1")
    ws.merge_cells("A2:J2")
    ws["A1"] = "URTİM 16.12.2026 TEKLİFİ  ·  SATIR DETAYI (EUR)"
    ws["A2"] = "Teklif No 33-388-03-0301G  |  RENCONS / Arctic LNG 2  |  OVERALL miktar ve tutar"
    for c in range(1, 11):
        ws.cell(1, c).fill = fill_navy
        ws.cell(2, c).fill = fill_navy2
        ws.cell(1, c).font = font_white_title
        ws.cell(2, c).font = font_white_sub
    for c, h in enumerate(headers, 1):
        ws.cell(4, c, h)
    apply_header_row(ws, 4, 1, 10)
    ws.freeze_panes = "A5"
    ws.row_dimensions[1].height = 26
    for i, row in enumerate(rows, 1):
        r = 4 + i
        hesap = (row["toplam"] / row["miktar"]) if row["miktar"] else row["teklif_birim"]
        vals = [row["kod"], row["kg"], row["ad"], row["ad_en"], row["miktar"],
                row["teklif_birim"], row["toplam"], row["agirlik"], hesap,
                (hesap / row["kg"]) if row["kg"] else 0]
        for c, val in enumerate(vals, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill_white if i % 2 else fill_gray
            cell.alignment = left_align if c in (3, 4) else center
        for c in (2, 6, 7, 8, 9, 10):
            ws.cell(r, c).number_format = '#,##0.00'
        ws.cell(r, 5).number_format = '#,##0'
    last = 4 + len(rows)
    tot = last + 1
    ws.cell(tot, 3, "SATIR TOPLAMLARI")
    ws.cell(tot, 5, f"=SUM(E5:E{last})")
    ws.cell(tot, 7, f"=SUM(G5:G{last})")
    ws.cell(tot, 8, f"=SUM(H5:H{last})")
    for c in range(1, 11):
        ws.cell(tot, c).fill = fill_navy
        ws.cell(tot, c).font = font_white_b
        ws.cell(tot, c).border = thin
    ws.cell(tot, 5).number_format = '#,##0'
    ws.cell(tot, 7).number_format = '#,##0.00'
    ws.cell(tot, 8).number_format = '#,##0.00'
    ws.auto_filter.ref = f"A4:J{last}"
    page_setup(ws)


def write_unmatched(wb, portisan, urtim_rows, used_p, used_u):
    ws = wb.create_sheet("06_Sadece_Bir_Teklif")
    set_widths(ws, [16, 20, 62, 12, 12, 16, 14, 50])
    ws.merge_cells("A1:H1")
    ws.merge_cells("A2:H2")
    ws["A1"] = "YALNIZCA BİR TEKLİFTE KALAN KALEMLER"
    ws["A2"] = "Bu kalemler birim fiyat karşılaştırmasına alınmadı; kapsam ve sistem farkını gösterir."
    for c in range(1, 9):
        ws.cell(1, c).fill = fill_navy
        ws.cell(2, c).fill = fill_navy2
        ws.cell(1, c).font = font_white_title
        ws.cell(2, c).font = font_white_sub
    headers = ["Kaynak", "Kod", "Ürün", "Kg", "Miktar", "Birim EUR", "EUR/kg", "Not"]

    ws["A4"] = "Yalnızca Portisan teklifinde"
    ws["A4"].font = font_section
    for c, h in enumerate(headers, 1):
        ws.cell(5, c, h)
    apply_header_row(ws, 5, 1, 8)
    r = 6
    for key, item in portisan.items():
        if key in used_p:
            continue
        vals = ["Portisan", item["kod"], item["ad"], item["kg"], item["miktar"], item["birim"], item["eur_kg"],
                "Portisan listesinde olup URTİM karşılığı kurulamayan kalem"]
        for c, val in enumerate(vals, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill_blue
            cell.alignment = left_align if c in (3, 8) else center
        for c in (4, 6, 7):
            ws.cell(r, c).number_format = '#,##0.00'
        ws.cell(r, 5).number_format = '#,##0'
        r += 1

    r += 1
    ws.cell(r, 1, "Yalnızca URTİM teklifinde").font = font_section
    r += 1
    for c, h in enumerate(headers, 1):
        ws.cell(r, c, h)
    apply_header_row(ws, r, 1, 8, fill_teal)
    r += 1
    for item in urtim_rows:
        if item["kod"] in used_u:
            continue
        if item["miktar"] == 0 and item["toplam"] == 0:
            note = "URTİM listesinde var, miktar sıfır"
        else:
            note = "URTİM listesinde olup Portisan karşılığı kurulamayan kalem"
        birim = (item["toplam"] / item["miktar"]) if item["miktar"] else item["teklif_birim"]
        vals = ["URTİM", item["kod"], item["ad"], item["kg"], item["miktar"], birim,
                (birim / item["kg"]) if item["kg"] else 0, note]
        for c, val in enumerate(vals, 1):
            cell = ws.cell(r, c, val)
            cell.font = font_body
            cell.border = thin
            cell.fill = fill_gold
            cell.alignment = left_align if c in (3, 8) else center
        for c in (4, 6, 7):
            ws.cell(r, c).number_format = '#,##0.00'
        ws.cell(r, 5).number_format = '#,##0'
        r += 1
    ws.freeze_panes = "A6"
    page_setup(ws)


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
        ("Amaç", "Portisan revize 25.12.2026 EUR teklifi ile URTİM 16.12.2026 EUR teklifinin indirimli birim fiyatlarını karşılaştırmak."),
        ("Kaynak belgeler", "REVİZE FİYAT TEKLİF ÇALIŞMASI_2026_12_25_€.pdf ve urtim_33-388-03-0301G.pdf"),
        ("Revize kapsamı", "LOT 1-2 değişmedi. LOT 3 içinde dikme 150/300, tekerlek, yatay 104/135/150 ve yatay çapraz 109*109 / 109*140 miktarları düştü. Birim fiyatlar önceki 25.12.2026 teklifiyle aynıdır."),
        ("Para birimi", "Her iki teklif EUR olduğu için kur çevrimi yapılmadı."),
        ("Birim fiyat hesabı", "Karşılaştırmada kullanılan birim fiyat = satır satış tutarı / miktar."),
        ("Portisan tekilleştirme", "Aynı işlevdeki LOT 1-2 ve LOT 3 satırları miktar ve tutar toplanarak birleştirildi. Çapraz 215 ve 236 kodları farklı ölçülerde aynı fiyatla geçtiği için kod/işlev bazında tekilleştirildi."),
        ("URTİM miktar", "Karşılaştırmada URTİM OVERALL miktar ve toplam fiyat kullanıldı."),
        ("Fark formülü", "Birim fiyat farkı = Portisan birim EUR / URTİM birim EUR - 1. Negatif sonuç Portisan'ın daha ucuz olduğunu gösterir."),
        ("EUR/kg", "Birim fiyat / birim ağırlık. Sistem ve kesit farkında adet fiyatından daha sağlıklı kıyastır."),
        ("Eşleştirme", "Stok kodları farklı olduğu için işlev ve ölçü üzerinden eşleştirildi. Dikmelerde URTİM'in birden fazla kartelası arasından en yakın ana kalem seçildi."),
        ("Güven seviyesi", "Yüksek: boru ve başlangıç ayağı. Orta: aynı işlev, farklı sistem/ölçü adı. Düşük: ölçü veya ürün tipi belirgin farklı."),
        ("Kapsam farkı", "URTİM hybrid makas, payanda, merdiven ve bazı dikme varyantları Portisan listesinde yoktur. Portisan LOT 3 tekerlek, 600 cm boru ve döner kelepçe içerir."),
        ("Müşteri farkı", "Portisan teklifi Rönesans, URTİM teklifi RENCONS / Arctic LNG 2 adınadır. Karşılaştırma ürün fiyatı içindir."),
        ("Sınır", "PDF metninden üretilmiştir. Sipariş öncesi güncel kod, kesit, kaplama ve birim fiyat teyidi gerekir."),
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
    page_setup(ws)
    ws.freeze_panes = "A4"


def main():
    port_rows, portisan = load_portisan()
    urt_rows, urtim = load_urtim()
    for es in ESLESMELER:
        assert es["portisan"] in portisan, es["portisan"]
        assert es["urtim"] in urtim, es["urtim"]

    matches, used_p, used_u = build_matches(portisan, urtim)
    wb = Workbook()
    summary = write_ozet(wb, matches, port_rows, urt_rows, portisan, urtim)
    write_birim(wb, matches, "02_Birim_Fiyat", "BİRİM FİYAT KARŞILAŞTIRMASI  ·  PORTİSAN REVİZE 25.12.2026 vs URTİM 16.12.2026")
    write_birim(
        wb, matches, "03_Yuksek_Guven",
        "YÜKSEK GÜVEN  ·  BAŞLANGIÇ AYAĞI VE BAĞLANTI BORULARI",
        subset=[x for x in matches if x["guven"] == "Yüksek"],
    )
    write_portisan_detail(wb, port_rows)
    write_urtim_detail(wb, urt_rows)
    write_unmatched(wb, portisan, urt_rows, used_p, used_u)
    write_metodoloji(wb)
    wb.save(OUT)

    print(f"Wrote {OUT}")
    print(f"Portisan rows {len(port_rows)} unique {len(portisan)} total {summary['p_total']:.2f}")
    print(f"URTIM rows {len(urt_rows)} total {summary['u_total']:.2f}")
    print(f"Matches {len(matches)} avg diff {summary['avg_all']:+.2%} high {summary['avg_y']:+.2%}")
    for x in matches:
        print(
            f"[{x['guven']}] {x['p']['ad'][:40]:40} P={x['p']['birim']:.2f} U={x['u']['birim']:.2f} "
            f"d={x['pct']:+.1%} dkg={x['eurkg_pct']:+.1%}"
        )


if __name__ == "__main__":
    main()
