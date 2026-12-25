"""Rebuild both README charts, optionally checking the dashboard's Italian CSV."""
import argparse
import csv
from datetime import date, datetime
from pathlib import Path

from .results import base_days, load, reconcile


def cumulative(base, export=None):
    """No synthetic zeroes for missing dates. The x-axis uses calendar distance."""
    series = []
    running = 0.0
    for day, ridge, benchmark in base_days(base):
        running += ridge.margin - benchmark.margin
        series.append((day, running))
    if export is None:
        return series

    with Path(export).open(encoding="utf-8-sig", newline="") as stream:
        table = csv.DictReader(stream, delimiter=";")
        points = []
        for (day, amount), row in zip(series, table, strict=True):
            actual = datetime.strptime(row["Data di consegna"], "%d/%m/%Y").date()
            inputs = ("Capacità (MWh)", "Potenza nominale (MW)", "Passi", "Usura (EUR/MWh venduto)")
            if actual != day or [row[key] for key in inputs] != ["10", "5", "40", "4"]:
                raise ValueError(f"Expected base configuration on {day}")
            value = float(row["Scarto cumulato · tutti i giorni (EUR)"].replace(",", "."))
            reconcile(value, amount, day)
            points.append((actual, value))
    return points


def render(series, lang):
    """Use a common geometry, scale and palette in both languages."""
    en = lang == "en"
    title = "Cumulative simulated margin gain" if en else "Vantaggio cumulato di Ridge"
    description = (
        "Ridge vs previous-day prices over 148 valid days from July to November 2026."
        if en else "Ridge rispetto ai prezzi del giorno prima, 148 giornate valide da luglio a novembre 2026."
    )
    caption = "Ridge vs D−1 · 2026" if en else "Margine simulato vs D−1 · 2026"
    months = ("Jul", "Aug", "Sep", "Oct", "Nov") if en else ("Lug", "Ago", "Set", "Ott", "Nov")
    first = series[0][0]
    last, total = series[-1]
    label = f"+€{total:,.0f}" if en else f"+{total:,.0f} €".replace(",", ".")

    def x(day):
        return 82 + 614 * (day - first).days / (last - first).days

    def y(value):
        return 320 - 205 * value / 25000

    def text(left, top, value, size, colour, weight=400, anchor="start"):
        return (f'<text x="{left}" y="{top}" text-anchor="{anchor}" font-size="{size}" '
                f'fill="{colour}" font-weight="{weight}">{value}</text>')

    header = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="380" '
        'viewBox="0 0 720 380" role="img" aria-labelledby="t d">'
        f'<title id="t">{title}</title><desc id="d">{description}</desc>'
        '<rect width="720" height="380" fill="white"/><g font-family="Arial, Helvetica, sans-serif">'
    )
    items = [text(20, 40, title, 30, "#143c4b", 700), text(20, 78, caption, 25, "#324657")]
    for amount, tick in [(0, "0"), (10000, "10k"), (20000, "20k")]:
        sy = y(amount)
        items.append(text(65, sy + 8, tick, 23, "#485d62", anchor="end"))
        items.append(f'<path d="M78 {sy}L697 {sy}" stroke="#d8e1e4" stroke-width="1.6"/>')
    points = " ".join(f"{x(day):.1f},{y(value):.1f}" for day, value in series)
    items.append(
        f'<polygon points="82,320 {points} 696,320" fill="#d9ecf0" fill-opacity="0.74"/>'
        f'<polyline points="{points}" fill="none" stroke="#076d83" stroke-width="5.6" stroke-linejoin="round"/>'
    )
    items.append(f'<circle cx="{x(last)}" cy="{y(total)}" r="10" fill="#076d83" stroke="white" stroke-width="3"/>')
    items.append(text(697, 98, label, 32, "#076d83", 700, "end"))
    for month, tick in enumerate(months, 7):
        items.append(text(round(x(date(2026, month, 15))), 359, tick, 25, "#425864", anchor="middle"))
    return header + "\n".join(items) + "</g></svg>"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Unfiltered IT daily export, base case")
    parser.add_argument("--out", type=Path, required=True, help="New directory for both SVGs")
    args = parser.parse_args()
    series = cumulative(load()[0], args.csv)
    args.out.mkdir(parents=True, exist_ok=False)
    for lang in ("it", "en"):
        (args.out / f"preview-{lang}.svg").write_bytes(render(series, lang).encode())


if __name__ == "__main__":
    main()
