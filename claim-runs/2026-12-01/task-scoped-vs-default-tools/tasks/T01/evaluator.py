from pathlib import Path
import sys
workspace=Path(sys.argv[1])
sys.path.insert(0,str(workspace))
from src.textops import slugify
assert slugify(" Hello   World ") == "hello-world"
assert slugify("Hello & goodbye!") == "hello-goodbye"
assert slugify("Élan_v1") == "lan-v1"
print("EVALUATOR PASS")
