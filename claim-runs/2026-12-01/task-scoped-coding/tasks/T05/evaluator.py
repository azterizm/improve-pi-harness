from pathlib import Path
import sys
workspace=Path(sys.argv[1])
sys.path.insert(0,str(workspace))
from src.metrics import percentage
assert percentage(25,100)==25.0
assert percentage(1,4)==25.0
assert percentage(0,0)==0.0
assert percentage(3,0)==0.0
print("EVALUATOR PASS")
