"""Render the Gold extract as a dependency-free SVG for GitHub."""
import csv
from decimal import Decimal
from pathlib import Path
from html import escape

folder = Path("evidence")
with (folder/"gold.csv").open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 20
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="900" height="756" viewBox="0 0 900 756">',
       '<rect width="900" height="756" fill="#101e31" rx="14"/>',
       '<g fill="#e1edf9" font-family="Arial,sans-serif" font-size="16">',
       '<text x="30" y="43" font-size="24" font-weight="bold">Стоимость возвращённых позиций после скидки</text>',
       '<text x="30" y="72" fill="#a6bbce">IV квартал 1993  /  20 крупнейших клиентов  /  шкала от 0 до 800 000</text>']
for i,row in enumerate(rows):
    y = 110 + 31*i
    value = Decimal(row["revenue"])
    width = value * 480 / 800000
    color = "#59e1be" if i==0 else "#75ade8"
    label = f"{value:,.2f}".replace(",", " ").replace(".", ",")
    svg.extend([f'<text x="30" y="{y}">{int(row["custkey"]):06d}</text>',
                f'<text x="110" y="{y}" font-size="13">{escape(row["nation"])}</text>',
                f'<rect x="264" y="{y-13}" width="{width:.2f}" height="15" rx="3" fill="{color}"/>',
                f'<text x="867" y="{y}" text-anchor="end">{label}</text>'])
svg.append('<text x="30" y="735" fill="#a6bbce" font-size="14">Код клиента и страна · суммы округлены до сотых только на графике</text></g></svg>')
(folder/"gold.svg").write_text("\n".join(svg), encoding="utf-8")
