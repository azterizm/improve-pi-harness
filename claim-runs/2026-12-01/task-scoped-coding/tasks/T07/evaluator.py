from pathlib import Path
import sys
workspace=Path(sys.argv[1])
sys.path.insert(0,str(workspace))
from src.catalog import category_line
from src.report import category_summary
entries=[{"category":"Tech","price":"12.345"},{"category":"Arts","price":5},{"category":"Tech","price":7.655}]
original=[dict(entry) for entry in entries]
assert category_line("Tech",12)=="Tech: $12.00"
assert category_summary(entries)==[("Arts",5.0),("Tech",20.0)]
assert entries==original
print("EVALUATOR PASS")
