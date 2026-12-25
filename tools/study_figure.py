"""Draw the five historical strategies from Table 3 of the public study."""
import argparse
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Report, Table 3. Rounded published MAE (EUR/MWh) and total simulated margin (EUR).
STRATEGIES = (
    ("Ridge", 34.68, 188190),
    ("D−1", 37.06, 163697),
    ("Hybrid rule", 39.28, 163044),
    ("D−7", 48.21, 150489),
    ("Gradient Boosting", 42.33, 136034),
)
INK, MUTED, TEAL = "#172634", "#506374", "#006577"


def chart(lang):
    it = lang == "it"
    title = ("Ridge ha l’errore più basso e il margine più alto" if it else
             "Ridge has the lowest error and highest margin")
    subtitle = ("Sicilia, luglio–novembre 2026  ·  148 giorni di simulazione  ·  Batteria da 10 MWh e 5 MW"
                if it else "Sicily, July–November 2026  ·  148 simulated days  ·  10 MWh, 5 MW battery")
    rows = sorted(STRATEGIES, key=lambda row: -row[2])
    names = {"Hybrid rule": "Regola ibrida"} if it else {}
    labels = [(names.get(name, name), f"{mae:.2f}".replace(".", ",") if it else f"{mae:.2f}",
               f"{margin:,}".replace(",", ".") if it else f"{margin:,}") for name, mae, margin in rows]
    desc = ("Errore assoluto medio e margine simulato totale. " if it else
            "Mean absolute error and total simulated margin. ")
    desc += ". ".join(f"{n}, {a} €/MWh, {b} €" for n, a, b in labels) + "."
    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="960" height="414" viewBox="0 0 960 414" '
        f'xml:lang="{lang}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>',
        '<rect width="960" height="414" fill="#ffffff"/>',
        '<g font-family="Arial, Helvetica, Liberation Sans, sans-serif">',
    ]

    def text(x, y, value, size=20, weight=400, color=INK, anchor="start"):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                   f'font-weight="{weight}" fill="{color}">{escape(value)}</text>')

    text(24, 43, title, 30, 700)
    text(24, 78, subtitle, color=MUTED)
    text(24, 128, "Strategia" if it else "Strategy", 20, 700)
    text(234, 128, "Errore assoluto medio (€/MWh)" if it else "Mean absolute error (€/MWh)", 20, 700)
    text(592, 128, "Margine simulato totale (€)" if it else "Total simulated margin (€)", 20, 700)
    svg.append('<path d="M24 142H936" stroke="#cfdbdf"/>')
    for origin, width, end in [(234, 230, "50"), (592, 233, "200.000" if it else "200,000")]:
        svg.append(f'<path d="M{origin} 154V374h{width}" stroke="#a9bac0" fill="none"/>')
        text(origin, 399, "0", 17, color=MUTED, anchor="middle")
        text(origin + width, 399, end, 17, color=MUTED, anchor="middle")
    for i, ((_, mae, margin), (name, err, eur)) in enumerate(zip(rows, labels)):
        y = 172 + 46 * i
        text(24, y + 7, name, 20, 700 if i == 0 else 400)
        for x, length, color, label in [(234, 230 * mae / 50, "#498d96", err),
                                         (592, 233 * margin / 200000, TEAL, eur)]:
            svg.append(f'<rect x="{x}" y="{y - 10}" width="{length:.3f}" height="20" fill="{color}"/>')
            text(round(x + length + 12, 2), y + 7, label, 20, 700)
    return ("\n".join(svg + ["</g>", "</svg>"]) + "\n").encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare both SVGs without writing files")
    args = parser.parse_args()
    for lang in ("en", "it"):
        path = ROOT / "assets" / f"study-{lang}.svg"
        content = chart(lang)
        if args.check:
            if not path.is_file() or path.read_bytes() != content:
                raise SystemExit(f"Missing or outdated figure: {path.name}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)


if __name__ == "__main__":
    main()
