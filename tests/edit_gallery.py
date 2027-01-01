"""Exercise every prompt and compare the catalog with the actual engine registries."""

import json, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from motion import director, filters, typekit, project

js = """
const assert=require('node:assert/strict'),fs=require('fs'),make=require('./site/brief.js')
const data=JSON.parse(fs.readFileSync('site/catalog.js','utf8').trim().slice('const catalog = '.length,-1))
assert.equal(make(data),fs.readFileSync('prompts/legacy-start.txt','utf8').trim())
let entries=[]
for(const item of data){
 for(const ratio of ['16:9','9:16','1:1']){
  const template=item.category==='Templates'?item.id:'ub-rap'
  const prompt=make(data,[item.id],{ratio,template})
  const r=JSON.parse(prompt.split('work/recipe.json\\n')[1].split('\\n\\nEXECUTE')[0])
  assert.equal(r.template,template)
  if(item.category==='Templates'&&ratio==='16:9')assert.equal(prompt,fs.readFileSync('prompts/edit/'+item.id+'.txt','utf8').trim())
  if(item.category!=='Templates')assert.ok(r[item.category.toLowerCase()].includes(item.id))
  assert.ok(prompt.includes('python -m motion edit') && prompt.includes('python -m motion bundle'))
  if(ratio==='16:9')entries.push([item.id,item.category,r])
 }
}
console.log(JSON.stringify(entries))
"""
rows = json.loads(subprocess.check_output(["node", "-e", js], cwd=root))
registry = {
    "Templates": director.TEMPLATES,
    "Effects": filters.FX,
    "Typography": {k:v for k,v in typekit.STYLES.items() if k not in typekit.type04.REGISTRY},
    "Motion": {**filters.MOTION, **filters.TIME},
    "Transitions": filters.CUTS,
    "Grades": filters.LOOKS,
}
assert len(rows) == len(set(k for k, c, r in rows)) == sum(map(len, registry.values()))
for key, cat, r in rows:
    assert key in registry[cat]
    for suffix in (".jpg", ".mp4"):
        assert (root / "site/edit" / (key + suffix)).stat().st_size > 1000
    for label in list(registry)[1:]:
        assert set(r[label.lower()]) <= set(registry[label])
for file in ["night-shift", "showcase"]:
    project.read(root / "examples/edit" / (file + ".json"))
print(
    len(rows),
    "catalog entries,",
    3 * len(rows),
    "recipe checks, all template briefs and film references passed.",
)
