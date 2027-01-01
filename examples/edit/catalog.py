"""Generate static catalog data directly from the render registries."""

from build import groups, ROOT, json
from motion.director import TEMPLATES

entries = []
for k, v in TEMPLATES.items():
    entries.append(dict(id=k, category="Templates", **v))
for key, items in groups.items():
    for k, v in items.items():
        entries.append(
            dict(
                id=k,
                title=k.replace("-", " ")
                .title()
                .replace("Rgb", "RGB")
                .replace("Vhs", "VHS")
                .replace("Crt", "CRT"),
                description=v,
                category=key,
            )
        )
assert len({row["id"] for row in entries}) == len(entries)
(ROOT / "site/catalog.js").write_text(
    "const catalog = " + json.dumps(entries, ensure_ascii=False, indent=1) + ";\n"
)
