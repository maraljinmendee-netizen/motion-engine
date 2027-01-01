"""Optional release checks from a full checkout. Python 3.12 and Node."""

from pathlib import Path
import json, sys, re, subprocess
from html.parser import HTMLParser

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from motion.presets import STYLES
from motion.project import read

site = root / "site"


class Page(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for attr, url in attrs:
            if attr in ("src", "href", "poster") and not url.startswith(
                ("#", "https://")
            ):
                assert (site / url.split("?")[0]).exists(), url


Page().feed((site / "index.html").read_text())
for doc in [root / "README.md", *root.glob("docs/*.md")]:
    for url in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
        if "://" not in url:
            assert (doc.parent / url).exists(), url
for path in (root / "examples").glob("**/*.json"):
    if "clips" in json.loads(path.read_text()):
        read(path)
for k in STYLES:
    for ext in (".jpg", ".mp4"):
        assert (site / "previews" / (k + ext)).stat().st_size > 1000
    assert (root / "examples/previews" / (k + ".json")).is_file()
    q = json.loads((root / "examples/qa" / (k + ".json")).read_text())
    assert (
        q["frames"] == q["sampled"] == 144
        and not q["black_samples"]
        and q["bytes"] == (site / "previews" / (k + ".mp4")).stat().st_size
    )
for js in site.glob("*.js"):
    subprocess.run(["node", "--check", str(js)], check=True)
checker = """
const fs=require('fs'),make=require('./site/prompt.js'),assert=require('node:assert/strict');
const expected=JSON.parse(fs.readFileSync(0,'utf8'));
const styles=JSON.parse(fs.readFileSync('site/styles.js','utf8').trim().slice('const STYLES = '.length,-1));
assert.deepEqual(styles,expected);
assert.equal(fs.readFileSync('prompts/visual-master.txt','utf8').trim(),make());
for(const [k,s] of Object.entries(styles)){
  assert.equal(fs.readFileSync('prompts/'+k+'.txt','utf8').trim(),make(s,k));
  for(const ratio of ['16:9','9:16','1:1'])for(const quality of ['draft','720p','1080p']){
    const b=make(s,k,{ratio,quality,genre:'ambient',mood:'dark',duration:'15'});
    assert.ok(b.includes('--style '+k+' --genre ambient --mood dark'));
    assert.ok(b.includes('--seconds 15') && b.includes('python -m motion bundle'));
    assert.ok(b.includes('https://github.com/maraljinmendee-netizen/motion-engine'));
  }
}
"""
subprocess.run(
    ["node", "-e", checker], cwd=root, input=json.dumps(STYLES), check=True, text=True
)
print(
    "Local links, media reports, timeline references, master, 12 default briefs and 108 option combinations passed."
)
