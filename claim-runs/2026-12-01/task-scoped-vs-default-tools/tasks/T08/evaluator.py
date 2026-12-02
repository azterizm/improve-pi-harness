from pathlib import Path
import sys, tempfile
workspace=Path(sys.argv[1])
sys.path.insert(0,str(workspace))
from src.settings import load
from src.formatter import format_settings
with tempfile.NamedTemporaryFile(mode="w",delete=False) as handle:
    handle.write("# comment\n A = 1 \nB=two\n\n")
    path=handle.name
settings=load(path)
assert settings=={"A":"1","B":"two"}
assert format_settings(settings)=="A=1\nB=two"
with tempfile.NamedTemporaryFile(mode="w",delete=False) as handle:
    handle.write("broken-line\n")
    bad=handle.name
try:
    load(bad)
except ValueError:
    pass
else:
    raise AssertionError("malformed line accepted")
print("EVALUATOR PASS")
