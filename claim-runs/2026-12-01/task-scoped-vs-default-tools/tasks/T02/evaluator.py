from pathlib import Path
import sys
workspace=Path(sys.argv[1])
sys.path.insert(0,str(workspace))
from src.numbers import median
values=[9,1,7,3]
assert median(values)==5
assert median([4,1,2,3])==2.5
assert median([5])==5
assert values==[9,1,7,3]
try:
    median([])
except ValueError:
    pass
else:
    raise AssertionError("empty median accepted")
print("EVALUATOR PASS")
