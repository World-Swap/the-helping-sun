"""Regenerate the <figure> list in site/prints.html from the gallery manifest.

Run after tools/make-gallery.py so the page can never drift from the images
that actually exist. Everything outside the .grid block is left untouched, so
prose, prices and the lightbox script are safe to edit by hand.
"""
import datetime, json, re

PAGE = "site/prints.html"
MAN  = "site/gallery/manifest.json"


def short(m):
    """A compact stamp for the grid: '4 Nov 2026 - 6:43am'.

    The full form wrapped onto two lines in a two-column grid, which pushed
    the photographs apart and made the page taller than the pictures needed.
    """
    d = datetime.datetime.fromisoformat(m["iso"])
    return (d.strftime("%-d %b %Y \u00b7 %-I:%M") +
            d.strftime("%p").lower())


# --- collections -----------------------------------------------------------
# Grouped by time of day, measured from each file's own timestamp. Place was
# the obvious alternative and it does not work: 113 of 147 photographs have no
# specific place recorded, so place-based collections would be four small
# groups and one enormous "Santa Cruz County". Time of day divides the work
# evenly, needs no upkeep, and is the division Ian's own account of the work
# already makes - the dawn ones were a discipline, the dusk ones are a choice.
COLLECTIONS = [
    ("first-light", "First light", "Before 8am"),
    ("daylight",    "Daylight",    "8am to 4pm"),
    ("last-light",  "Last light",  "4pm to 7:30pm"),
    ("after-dark",  "After dark",  "After 7:30pm"),
    ("away",        "Away from home", "Outside Santa Cruz County"),
]

AWAY = {"Lake Camanche, California", "San Francisco, California"}


def collection(m):
    if m["place"] in AWAY:
        return "away"
    d = datetime.datetime.fromisoformat(m["iso"])
    t = d.hour + d.minute / 60
    if t < 8:    return "first-light"
    if t < 16:   return "daylight"
    if t < 19.5: return "last-light"
    return "after-dark"


def label(m):
    """What to call a photograph on the site: when it was taken.

    No titles at all. The machine-made ones collided with the names Ian gives
    things on the shop, and carrying only some titles made the gallery look
    like two different systems. A date and a place are true of every
    photograph and need no upkeep.
    """
    return m["when"]


def sub(m):
    """The second line: where it was taken."""
    return m["place"]


man = json.load(open(MAN))
figures = "\n".join(
f'''      <figure class="shot" data-slug="{m['slug']}" data-title="{label(m)}" data-when="{m['when']}" data-place="{m['place']}" data-collection="{collection(m)}">
        <button type="button" class="shot-btn" aria-label="Enlarge photograph from {m['when']}">
          <img src="gallery/{m['slug']}-t.jpg" alt="Photograph taken {m['when']} at {m['place']}" loading="lazy" width="{m['w']}" height="{m['h']}">
        </button>
        <figcaption><span class="t">{short(m)}</span><span class="w">{sub(m)}</span></figcaption>
      </figure>''' for m in man)


counts = {k: sum(1 for m in man if collection(m) == k) for k, _, _ in COLLECTIONS}
chips = ['      <button class="chip is-on" type="button" data-filter="all">'
         f'All <span>{len(man)}</span></button>']
for key, name, _hint in COLLECTIONS:
    if counts[key]:
        chips.append(f'      <button class="chip" type="button" data-filter="{key}">'
                     f'{name} <span>{counts[key]}</span></button>')
chip_html = "\n".join(chips)

s = open(PAGE).read()
new, n = re.subn(r'(<div class="grid">\n).*?(\n</div>\n\n<p style="margin-top:34px)',
                 lambda _: _.group(1) + figures + _.group(2),
                 s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("could not locate the grid block in " + PAGE)
new, nC = re.subn(r'(<div class="chips" id="chips">)\n?.*?(\s*</div><!-- /chips -->)',
                  lambda mm: mm.group(1) + "\n" + chip_html + mm.group(2), new, count=1, flags=re.S)
if not nC:
    raise SystemExit("could not locate the chips block in " + PAGE)
open(PAGE, "w").write(new)
print(f"rebuilt {PAGE} with {len(man)} photographs")

HOME = "site/index.html"

# --- homepage: a slideshow of every photograph. A column of 147 is a very
# long page on a phone; one at a time, swipeable, is the same work in a
# screenful. These carry class "shot", so the existing lightbox picks them all
# up and opening one starts at the right photograph.
slides = "\n".join(
f'''      <figure class="shot ss-slide" data-slug="{m['slug']}" data-title="{label(m)}" data-when="{m['when']}" data-place="{m['place']}" data-collection="{collection(m)}">
        <button type="button" class="shot-btn" aria-label="Enlarge photograph from {m['when']}">
          <img src="gallery/{m['slug']}-t.jpg" alt="Photograph taken {m['when']} at {m['place']}" loading="lazy" decoding="async" width="{m['w']}" height="{m['h']}">
        </button>
        <figcaption><span class="t">{short(m)}</span><span class="w">{sub(m)}</span></figcaption>
      </figure>''' for m in man)

h = open(HOME).read()
new_h, n2 = re.subn(r'(<div class="ss-track" id="ss-track">\n).*?(\n      </div><!-- /ss-track -->)',
                    lambda _: _.group(1) + slides + _.group(2),
                    h, count=1, flags=re.S)
if n2 != 1:
    raise SystemExit("could not locate the slideshow track in " + HOME)
new_h = re.sub(r'<span id="ss-total">\d+</span>', f'<span id="ss-total">{len(man)}</span>', new_h)
new_h = re.sub(r'See all \d+ photographs', f'See all {len(man)} photographs', new_h)
new_h = re.sub(r'Browse all \d+ photographs', f'Browse all {len(man)} photographs', new_h)

# "Available now": only photographs with a product URL that was read off the
# live shop and answered 200. Everything else in the archive is work you can
# look at but not yet buy, and the page must not blur the two.
# The "Available now" showcase and the in-the-shop badges used to mirror the
# storefront here. They are gone: every photograph now points at the shop
# front and the shop keeps its own catalogue. Nothing on this site needs to
# be re-matched after an upload.

# the same collections, linked from the homepage into the filtered archive
links = []
for key, name, _hint in COLLECTIONS:
    if counts[key]:
        links.append(f'      <a href="/prints#{key}">{name} <span>{counts[key]}</span></a>')
coll_html = "\n".join(links)
new_h, nR = re.subn(r'(<nav class="coll-row" id="coll-row" aria-label="Collections">)\n?.*?(\s*</nav><!-- /coll-row -->)',
                    lambda mm: mm.group(1) + "\n" + coll_html + mm.group(2), new_h, count=1, flags=re.S)
if not nR:
    raise SystemExit("could not locate the collections row in " + HOME)

open(HOME, "w").write(new_h)
print(f"rebuilt {HOME} slideshow ({len(man)} photographs)")
