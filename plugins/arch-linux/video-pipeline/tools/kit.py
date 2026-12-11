"""The one place that reads a brand file (brand.json). The graphics tools ask a Brand for roles
(background, text, accent ...), font families and a few look switches, and never for a colour by its name.

    brand = kit.Brand("brand/brand.json")
    brand.c["accent"]        a "#rrggbb" colour           brand.f["display"]   a font family
    brand.label("Eyebrow")   upper-cased or as written    brand.mark           inner SVG of the mark, or None

brand.json: "colors" is the brand's own palette; "roles" maps each role to a palette name or a "#hex".
Roles: background, text, accent (required); highlight (default accent), surface (background),
thumbnail_headline (text), caption (text), caption_edge (background), caption_highlight (highlight). Without
"roles", the old palette names
night, paper, blue, blue_hi and tile are used. Optional blocks, with the defaults used when they are absent:
"type": {"label_case": "upper" | "as-written", "label_lead": "slash" | "none", "separator": "/",
         "emphasis": "italic" | "plain"}
"cards": {"title_seconds": 3.2, "chapter_seconds": 3.2, "sound": "none" | "swell"}
"thumbnail": {"layout": null, "tilt": 3.5, "headline_font": "body", "headline_weight": 700}
Also "name", "fonts" {display, body, label}, "fontconfig" (a fonts.conf next to the file) and "mark" (an SVG
with a 32x32 viewBox, or null for a brand without one). Standard library only; fit() also uses Pillow and fc-match
when they are there, and leaves sizes alone when they are not.
"""
import json
import os
import re
import subprocess

HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})\Z")
OLD_NAMES = dict(background="night", text="paper", accent="blue", highlight="blue_hi", surface="tile")
FALLBACK = dict(highlight="accent", surface="background", thumbnail_headline="text", caption="text",
                caption_edge="background", caption_highlight="highlight")  # in the order they are resolved, after the required three
ROLES = ("background", "text", "accent", *FALLBACK)
TYPE = dict(label_case=("upper", "as-written"), label_lead=("slash", "none"), emphasis=("italic", "plain"))


class Brand:
    def __init__(self, path):
        self.path = path
        self.root = os.path.dirname(os.path.abspath(path))
        try:
            self.raw = raw = json.load(open(path, encoding="utf-8"))
        except (OSError, ValueError) as err:
            self.fail(f"cannot be read ({err})")
        self.name = raw.get("name") or self.fail("name is missing")
        palette = raw.get("colors")
        if not isinstance(palette, dict):
            self.fail("colors is missing")
        roles = raw.get("roles") or {r: n for r, n in OLD_NAMES.items() if n in palette}
        self.c = {}
        for role in ROLES:
            if roles.get(role) is not None:
                self.c[role] = self.colour(roles[role], palette, f"roles.{role}")
            elif role in FALLBACK:
                self.c[role] = self.c[FALLBACK[role]]
            else:
                self.fail(f"roles.{role} is missing")
        fonts = raw.get("fonts")
        if not isinstance(fonts, dict):
            self.fail("fonts is missing")
        self.f = {k: fonts.get(k) or self.fail(f"fonts.{k} is missing") for k in ("display", "body", "label")}
        self.env = dict(os.environ)
        conf = raw.get("fontconfig") and os.path.join(self.root, raw["fontconfig"])
        if conf and os.path.exists(conf):
            self.env["FONTCONFIG_FILE"] = conf
        self.mark = None
        if raw.get("mark"):
            mark = os.path.join(self.root, raw["mark"])
            if not os.path.exists(mark):
                self.fail(f"mark: {mark} does not exist")
            self.mark = re.sub(r"</?svg[^>]*>", "", open(mark, encoding="utf-8").read())
        t = {**dict(label_case="upper", label_lead="slash", separator="/", emphasis="italic"), **(raw.get("type") or {})}
        for key, allowed in TYPE.items():
            if t[key] not in allowed:
                self.fail(f"type.{key} is {t[key]!r}, expected one of {', '.join(allowed)}")
        self.lead, self.separator, self.italic = t["label_lead"] == "slash", t["separator"], t["emphasis"] == "italic"
        self.upper = t["label_case"] == "upper"
        self.cards = {**dict(title_seconds=3.2, chapter_seconds=3.2, sound="none"), **(raw.get("cards") or {})}
        if self.cards["sound"] not in ("none", "swell"):
            self.fail(f"cards.sound is {self.cards['sound']!r}, expected none or swell")
        self.thumbnail = {**dict(layout=None, tilt=3.5, headline_font="body", headline_weight=700),
                          **(raw.get("thumbnail") or {})}
        if self.thumbnail["headline_font"] not in self.f:
            self.fail(f"thumbnail.headline_font is {self.thumbnail['headline_font']!r}, expected display, body or label")

    def fail(self, msg):
        raise SystemExit(f"{self.path}: {msg}")

    def colour(self, value, palette, key):
        if isinstance(value, str) and not value.startswith("#"):
            if value not in palette:
                self.fail(f"{key} points at {value!r}, which is not in colors")
            value, key = palette[value], f"colors.{value}"
        if not (isinstance(value, str) and HEX.match(value)):
            self.fail(f"{key} is {value!r}, not a #rgb or #rrggbb colour")
        return "#" + "".join(ch * 2 for ch in value[1:]) if len(value) == 4 else value

    def label(self, text):
        return text.upper() if self.upper else text

    def fit(self, lines, role, size, width, tracking=-0.03, weight=None):
        """The largest size, up to `size`, at which every line fits in `width` px. lines: [(text, italic)].
        A wide typeface at a size chosen for a narrow one would otherwise run off the frame."""
        try:
            from PIL import ImageFont
            need = 0
            for text, italic in lines:
                pattern = self.f[role] + (":italic" if italic and self.italic else "") + (f":weight={weight}" if weight else "")
                file = subprocess.check_output(["fc-match", "-f", "%{file}", pattern], env=self.env, text=True)
                need = max(need, ImageFont.truetype(file, 200).getlength(text) / 200 + tracking * len(text))
            return size if need * size <= width else int(width / need)
        except Exception:
            return size
