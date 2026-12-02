from pathlib import Path
import ast, subprocess, sys
workspace=Path(sys.argv[1])
text=(workspace/"tests/test_pricing.py").read_text()
tree=ast.parse(text)
methods=[n.name for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]
assert len([n for n in methods if n.startswith("test_")]) >= 4
assert "101" in text and "-1" in text
result=subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-q"],cwd=workspace,capture_output=True,text=True)
assert result.returncode==0, result.stdout+result.stderr
print("EVALUATOR PASS")
