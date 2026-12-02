from pathlib import Path
import sys
workspace=Path(sys.argv[1])
sys.path.insert(0,str(workspace))
from src.cache import Cache
calls=[]
cache=Cache()
first=cache.get_or_create("a",lambda: calls.append(1) or object())
second=cache.get_or_create("a",lambda: calls.append(2) or object())
assert first is second
assert calls==[1]
assert cache.get_or_create("b",lambda: "bee") == "bee"
print("EVALUATOR PASS")
