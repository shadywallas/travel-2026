#!/usr/bin/env python3
"""Build the Google My Maps import file (KML) for one trip from data/places.json.

    python3 scripts/build_map.py                      # Japan (booked) -> maps/japan-booked.kml
    python3 scripts/build_map.py --country "Japan"    # another trip that has rows in places.json

Each `group` in places.json becomes one KML folder, which My Maps imports as one layer
(My Maps allows at most 10 layers a map). Pins of one group share a colour, and the `kind` of a
place picks the icon inside the pin.
"""
import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
MAX_LAYERS = 10
# My Maps pin colours (RRGGBB), given to the groups in the order they first appear.
COLOURS = ["A52714", "0288D1", "F57C00", "0F9D58", "9C27B0", "C2185B", "006064", "795548", "1A237E", "757575"]
PIN = "https://www.gstatic.com/mapspro/images/stock/503-wht-blank_maps.png"
# The icon of each `kind` of place: the number My Maps gives the icon in its "Choose an icon" list
# (the names in the comments are the names shown there). My Maps reads the number from the style id.
# To find the number of another icon: set it on one pin in the My Maps editor, open the map's
# public page, and search the page source for "icons/onion/": the number comes before the icon's name.
PLAIN_PIN = 1899
ICONS = {
    "hotel": 1602,       # Hotel
    "airport": 1504,     # Airport
    "station": 1716,     # Train
    "food": 1577,        # Restaurant
    "ramen": 1640,       # Noodles
    "sushi": 1835,       # Sushi
    "sweets": 1607,      # Ice Cream
    "shopping": 1684,    # Shopping
    "clothes": 1549,     # Clothing
    "convenience": 1685, # shopping-cart (the name in the icon's file; used for convenience stores)
    "temple": 1706,      # Temple
    "shrine": 1677,      # Shinto
    "mosque": 1673,      # Islamic
    "historic": 1598,    # Historic Building
    "art": 1509,         # Art
    "view": 1523,        # Viewpoint
    "photo": 1535,       # Photo
    "tower": 1715,       # Tower
    "theme-park": 1568,  # Amusement Park
    "event": 1713,       # Ticket (Star)
    "onsen": 1811,       # Hot Spring
    "walk": 1731,        # Walking
}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def maps_url(query):
    return "https://www.google.com/maps/search/?api=1&query=" + quote(query, safe="")


def pin_name(place, group_has_days):
    days = place["days"]
    if not group_has_days or not days:
        return place["name"]
    label = "Day " + str(days[0]) if len(days) == 1 else "Days " + ", ".join(str(d) for d in days)
    return label + ": " + place["name"]


def icon_of(place):
    return ICONS.get(place.get("kind"), PLAIN_PIN)


def style_id(place, colour):
    # The id follows the names My Maps uses in its own exports: icon-<icon number>-<colour>.
    return "icon-%d-%s" % (icon_of(place), colour)


def style(sid):
    # KML colours are aabbggrr.
    colour = sid.rsplit("-", 1)[1]
    kml = "ff" + colour[4:6] + colour[2:4] + colour[0:2]
    one = (
        '  <Style id="{sid}-{state}">\n'
        "   <IconStyle><color>{kml}</color><scale>1</scale><Icon><href>{pin}</href></Icon></IconStyle>\n"
        "   <LabelStyle><scale>{label}</scale></LabelStyle>\n"
        "  </Style>\n"
    )
    return (
        one.format(sid=sid, state="normal", kml=kml.lower(), pin=PIN, label=0)
        + one.format(sid=sid, state="highlight", kml=kml.lower(), pin=PIN, label=1)
        + '  <StyleMap id="{sid}">\n'
        "   <Pair><key>normal</key><styleUrl>#{sid}-normal</styleUrl></Pair>\n"
        "   <Pair><key>highlight</key><styleUrl>#{sid}-highlight</styleUrl></Pair>\n"
        "  </StyleMap>\n"
    ).format(sid=sid)


def build(country, places):
    groups = []
    for p in places:
        if p["group"] not in [g["id"] for g in groups]:
            groups.append({"id": p["group"], "layer": p["layer"], "places": []})
        next(g for g in groups if g["id"] == p["group"])["places"].append(p)
    if len(groups) > MAX_LAYERS:
        sys.exit("%d groups, but My Maps allows %d layers a map" % (len(groups), MAX_LAYERS))
    out = ['<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n <Document>\n']
    out.append("  <name>%s trip map</name>\n" % escape(country))
    for sid in sorted({style_id(p, COLOURS[i]) for i, g in enumerate(groups) for p in g["places"]}):
        out.append(style(sid))
    for i, g in enumerate(groups):
        # The first group holds the hotel and the airport, which belong to no single day.
        with_days = i > 0
        out.append("  <Folder>\n   <name>%s</name>\n" % escape(g["layer"]))
        # Places with no day (shops, for example) come after the places of the day plan.
        for p in sorted(g["places"], key=lambda x: x["days"][0] if x["days"] else 99) if with_days else g["places"]:
            text = p["note"] + "\nGoogle Maps: " + maps_url(p["maps_query"])
            out.append(
                "   <Placemark>\n    <name>%s</name>\n    <description>%s</description>\n"
                "    <styleUrl>#%s</styleUrl>\n    <Point><coordinates>%s,%s,0</coordinates></Point>\n   </Placemark>\n"
                % (escape(pin_name(p, with_days)), escape(text), style_id(p, COLOURS[i]), p["lng"], p["lat"])
            )
        out.append("  </Folder>\n")
    out.append(" </Document>\n</kml>\n")
    return "".join(out), groups


def check(country, places):
    """Report activities of the day plan that have no pin, pins that name an activity the plan no longer has,
    and pins whose kind has no icon (they get the plain pin)."""
    acts = [a["name"] for a in json.loads((ROOT / "data" / "activities.json").read_text()) if a["country"] == country]
    pinned = [name for p in places for name in p.get("activities", [])]
    problems = ["activity with no place: " + n for n in acts if n not in pinned]
    problems += ["place %r names an activity that is not in the plan: %s" % (p["id"], n)
                 for p in places for n in p.get("activities", []) if n not in acts]
    problems += ["place %r has kind %r, which has no icon in ICONS" % (p["id"], p.get("kind"))
                 for p in places if p.get("kind") not in ICONS]
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--country", default="Japan (booked)", help="the trip, as written in trips.json")
    args = ap.parse_args()
    places = [p for p in json.loads((ROOT / "data" / "places.json").read_text()) if p["country"] == args.country]
    if not places:
        sys.exit("no rows for %r in data/places.json" % args.country)
    kml, groups = build(args.country, places)
    target = ROOT / "maps" / (slug(args.country) + ".kml")
    target.parent.mkdir(exist_ok=True)
    target.write_text(kml)
    print("wrote %s: %d pins in %d layers" % (target.relative_to(ROOT), len(places), len(groups)))
    for g in groups:
        print("  %-58s %d" % (g["layer"], len(g["places"])))
    for line in check(args.country, places):
        print("check: " + line)


if __name__ == "__main__":
    main()
