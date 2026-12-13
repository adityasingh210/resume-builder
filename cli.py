"""python cli.py build jd.txt [company]        python cli.py check resume.pdf jd.txt"""
import json, sys
from pathlib import Path
from rb import core, jd, score

read = lambda f: Path(f).read_text(encoding="utf-8", errors="ignore")
if len(sys.argv) in (3, 4) and sys.argv[1] == "build":
    print(json.dumps(core.build(read(sys.argv[2]), *sys.argv[3:]), indent=2))
elif len(sys.argv) == 4 and sys.argv[1] == "check":
    text = score.extract(Path(sys.argv[2]).read_bytes(), sys.argv[2])
    print(json.dumps(score.score(text, jd.resolve(jd.parse(read(sys.argv[3])), text)), indent=2))
else:
    print(__doc__)
