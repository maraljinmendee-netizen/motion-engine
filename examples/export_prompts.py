"""Rebuild browser metadata and plain-text briefs. Requires Node for export only."""

import json, sys, subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from motion.presets import STYLES

(root / "site/styles.js").write_text(
    "const STYLES = " + json.dumps(STYLES, indent=2, ensure_ascii=False) + ";\n"
)
(root / "prompts").mkdir(exist_ok=True)
js = """
const production=require('./site/prompt.js');
const styles=JSON.parse(require('fs').readFileSync(0,'utf8'));
for (const [k,s] of Object.entries(styles))require('fs').writeFileSync('prompts/'+k+'.txt',production(s,k)+'\\n');
require('fs').writeFileSync('prompts/visual-master.txt',production()+'\\n');
"""
subprocess.run(
    ["node", "-e", js], cwd=root, input=json.dumps(STYLES), check=True, text=True
)
