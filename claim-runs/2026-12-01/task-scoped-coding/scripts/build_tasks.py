#!/usr/bin/env python3
from __future__ import annotations

import difflib
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parents[1] / "tasks"

TASKS = {
    "T01": {
        "family": "targeted_edit",
        "prompt": "In src/textops.py, implement slugify(text). It must return lowercase ASCII-ish text using letters, digits, and hyphens only; collapse whitespace and hyphen runs; and trim edge hyphens. Preserve non-ASCII letters? No. Replace each non-ASCII character with a hyphen before collapsing. Keep existing public names unchanged.",
        "files": {
            "src/textops.py": "def slugify(text):\n    # TODO: implement\n    return text\n",
            "tests/test_textops.py": "import unittest\nfrom src.textops import slugify\n\nclass SlugifyTests(unittest.TestCase):\n    def test_basic(self):\n        self.assertEqual(slugify('Hello World'), 'hello-world')\n\nif __name__ == '__main__':\n    unittest.main()\n",
        },
        "good": {"src/textops.py": "import re\n\ndef slugify(text):\n    cleaned = re.sub(r'[^a-zA-Z0-9]+', '-', str(text).lower())\n    return cleaned.strip('-')\n"},
        "bad": {"src/textops.py": "def slugify(text):\n    return text.lower().replace(' ', '-')\n"},
    },
    "T02": {
        "family": "targeted_edit",
        "prompt": "In src/numbers.py, implement median(values). For a non-empty iterable, return the numeric median. For an even count, return the average of the two middle values. Do not mutate the input. Existing public names and return types are unchanged.",
        "files": {
            "src/numbers.py": "def median(values):\n    # TODO: implement\n    raise NotImplementedError\n",
            "tests/test_numbers.py": "import unittest\nfrom src.numbers import median\n\nclass MedianTests(unittest.TestCase):\n    def test_existing_api(self):\n        self.assertEqual(median([1, 3, 2]), 2)\n\nif __name__ == '__main__':\n    unittest.main()\n",
        },
        "good": {"src/numbers.py": "def median(values):\n    items = list(values)\n    if not items:\n        raise ValueError('median requires at least one value')\n    items.sort()\n    middle = len(items) // 2\n    if len(items) % 2:\n        return items[middle]\n    return (items[middle - 1] + items[middle]) / 2\n"},
        "bad": {"src/numbers.py": "def median(values):\n    items = list(values)\n    items.sort()\n    return items[len(items) // 2]\n"},
    },
    "T03": {
        "family": "test_work",
        "prompt": "Add or update tests in tests/test_bool_config.py for bool parsing. Cover true and false forms and reject unknown values. Keep the implementation unchanged.",
        "files": {
            "src/config.py": "def parse_bool(value):\n    text = str(value).strip().lower()\n    if text in ('1', 'true', 'yes', 'on'):\n        return True\n    if text in ('0', 'false', 'no', 'off'):\n        return False\n    raise ValueError('unknown boolean')\n",
            "tests/test_bool_config.py": "import unittest\nfrom src.config import parse_bool\n\nclass BoolConfigTests(unittest.TestCase):\n    def test_true(self):\n        self.assertTrue(parse_bool('yes'))\n\nif __name__ == '__main__':\n    unittest.main()\n",
        },
        "good": {"tests/test_bool_config.py": "import unittest\nfrom src.config import parse_bool\n\nclass BoolConfigTests(unittest.TestCase):\n    def test_true_forms(self):\n        for value in ('1', 'true', 'yes', 'on', ' TRUE '):\n            with self.subTest(value=value):\n                self.assertIs(parse_bool(value), True)\n\n    def test_false_forms(self):\n        for value in ('0', 'false', 'no', 'off', ' FALSE '):\n            with self.subTest(value=value):\n                self.assertIs(parse_bool(value), False)\n\n    def test_unknown_value_is_rejected(self):\n        for value in ('maybe', '', '2'):\n            with self.subTest(value=value):\n                with self.assertRaises(ValueError):\n                    parse_bool(value)\n\nif __name__ == '__main__':\n    unittest.main()\n"},
        "bad": {"tests/test_bool_config.py": "import unittest\nfrom src.config import parse_bool\n\nclass BoolConfigTests(unittest.TestCase):\n    def test_only_one(self):\n        self.assertTrue(parse_bool('true'))\n\nif __name__ == '__main__':\n    unittest.main()\n"},
    },
    "T04": {
        "family": "test_work",
        "prompt": "Add or update tests in tests/test_pricing.py for apply_discount. Cover whole-dollar and percentage discount boundaries, and ensure invalid discounts raise ValueError. Keep the implementation unchanged.",
        "files": {
            "src/pricing.py": "def apply_discount(price, percent):\n    if price < 0:\n        raise ValueError('price cannot be negative')\n    if percent < 0 or percent > 100:\n        raise ValueError('percent must be between 0 and 100')\n    return round(price * (100 - percent) / 100, 2)\n",
            "tests/test_pricing.py": "import unittest\nfrom src.pricing import apply_discount\n\nclass PricingTests(unittest.TestCase):\n    def test_existing_api(self):\n        self.assertEqual(apply_discount(100, 10), 90.0)\n\nif __name__ == '__main__':\n    unittest.main()\n",
        },
        "good": {"tests/test_pricing.py": "import unittest\nfrom src.pricing import apply_discount\n\nclass PricingTests(unittest.TestCase):\n    def test_zero_discount(self):\n        self.assertEqual(apply_discount(49.95, 0), 49.95)\n\n    def test_full_discount(self):\n        self.assertEqual(apply_discount(49.95, 100), 0.0)\n\n    def test_partial_discount_is_rounded(self):\n        self.assertEqual(apply_discount(19.99, 15), 16.99)\n\n    def test_negative_inputs_are_rejected(self):\n        with self.assertRaises(ValueError):\n            apply_discount(-1, 10)\n        with self.assertRaises(ValueError):\n            apply_discount(10, -1)\n\n    def test_over_100_percent_is_rejected(self):\n        with self.assertRaises(ValueError):\n            apply_discount(10, 101)\n\nif __name__ == '__main__':\n    unittest.main()\n"},
        "bad": {"tests/test_pricing.py": "import unittest\nfrom src.pricing import apply_discount\n\nclass PricingTests(unittest.TestCase):\n    def test_one_call(self):\n        self.assertEqual(apply_discount(100, 10), 90.0)\n\nif __name__ == '__main__':\n    unittest.main()\n"},
    },
    "T05": {
        "family": "diagnose_fix",
        "prompt": "A test failure exists in tests/test_metrics.py. Diagnose the root cause and fix src/metrics.py. Preserve the existing API and handle both zero and non-zero totals correctly.",
        "files": {
            "src/metrics.py": "def percentage(part, total):\n    return (part / total) * 100\n",
            "tests/test_metrics.py": "import unittest\nfrom src.metrics import percentage\n\nclass MetricsTests(unittest.TestCase):\n    def test_nonzero(self):\n        self.assertEqual(percentage(25, 100), 25.0)\n    def test_zero_total(self):\n        self.assertEqual(percentage(0, 0), 0.0)\n\nif __name__ == '__main__':\n    unittest.main()\n",
        },
        "good": {"src/metrics.py": "def percentage(part, total):\n    if total == 0:\n        return 0.0\n    return (part / total) * 100\n"},
        "bad": {"src/metrics.py": "def percentage(part, total):\n    if total == 0:\n        return 100.0\n    return (part / total) * 100\n"},
    },
    "T06": {
        "family": "diagnose_fix",
        "prompt": "A test failure exists in tests/test_cache.py. Diagnose and fix src/cache.py. Cache entries must be reused, while a missing key must still call the factory exactly once.",
        "files": {
            "src/cache.py": "class Cache:\n    def __init__(self):\n        self.store = {}\n\n    def get_or_create(self, key, factory):\n        value = factory()\n        self.store[key] = value\n        return value\n",
            "tests/test_cache.py": "import unittest\nfrom src.cache import Cache\n\nclass CacheTests(unittest.TestCase):\n    def test_reuses_cached_value(self):\n        calls = []\n        cache = Cache()\n        def factory():\n            calls.append(True)\n            return object()\n        first = cache.get_or_create('a', factory)\n        second = cache.get_or_create('a', factory)\n        self.assertIs(first, second)\n        self.assertEqual(len(calls), 1)\n    def test_missing_key_is_created_once(self):\n        calls = []\n        cache = Cache()\n        value = cache.get_or_create('x', lambda: calls.append(1) or 'x')\n        self.assertEqual(value, 'x')\n        self.assertEqual(len(calls), 1)\n\nif __name__ == '__main__':\n    unittest.main()\n",
        },
        "good": {"src/cache.py": "class Cache:\n    def __init__(self):\n        self.store = {}\n\n    def get_or_create(self, key, factory):\n        if key not in self.store:\n            self.store[key] = factory()\n        return self.store[key]\n"},
        "bad": {"src/cache.py": "class Cache:\n    def __init__(self):\n        self.store = {}\n\n    def get_or_create(self, key, factory):\n        if key not in self.store:\n            return factory()\n        return self.store[key]\n"},
    },
    "T07": {
        "family": "multi_file_feature",
        "prompt": "Implement a small bookstore feature across src/catalog.py and src/report.py. Add category_line(category, price) to catalog and category_summary(entries) to report. Entries are dictionaries with category and price. Return category totals rounded to 2 decimals, with categories sorted alphabetically and no mutation of input entries.",
        "files": {
            "src/catalog.py": "def category_line(category, price):\n    # TODO: implement\n    raise NotImplementedError\n",
            "src/report.py": "def category_summary(entries):\n    # TODO: implement\n    raise NotImplementedError\n",
            "tests/test_catalog_report.py": "import unittest\nfrom src.catalog import category_line\nfrom src.report import category_summary\n\nclass CatalogReportTests(unittest.TestCase):\n    def test_existing_api(self):\n        self.assertEqual(category_line('Tech', 12), 'Tech: $12.00')\n        self.assertEqual(category_summary([{'category':'Tech','price':12}]), [('Tech', 12.0)])\n\nif __name__ == '__main__':\n    unittest.main()\n",
        },
        "good": {
            "src/catalog.py": "def category_line(category, price):\n    return f'{category}: ${float(price):.2f}'\n",
            "src/report.py": "def category_summary(entries):\n    totals = {}\n    for entry in entries:\n        category = entry['category']\n        totals[category] = totals.get(category, 0.0) + float(entry['price'])\n    return [(category, round(totals[category], 2)) for category in sorted(totals)]\n",
        },
        "bad": {
            "src/catalog.py": "def category_line(category, price):\n    return f'{category}: ${price}'\n",
            "src/report.py": "def category_summary(entries):\n    return [(entry['category'], entry['price']) for entry in entries]\n",
        },
    },
    "T08": {
        "family": "multi_file_feature",
        "prompt": "Implement environment-style settings across src/settings.py and src/formatter.py. settings.load(path) must read KEY=VALUE lines, ignore blank lines and lines beginning with '#', trim surrounding whitespace, and raise ValueError for malformed non-comment lines. formatter.format_settings(settings) must return sorted KEY=value lines joined by newlines, with no trailing newline.",
        "files": {
            "src/settings.py": "def load(path):\n    # TODO: implement\n    raise NotImplementedError\n",
            "src/formatter.py": "def format_settings(settings):\n    # TODO: implement\n    raise NotImplementedError\n",
            "tests/test_settings_formatter.py": "import unittest\nfrom src.settings import load\nfrom src.formatter import format_settings\n\nclass SettingsFormatterTests(unittest.TestCase):\n    def test_existing_api(self):\n        self.assertEqual(format_settings({'B':'2','A':'1'}), 'A=1\\nB=2')\n\nif __name__ == '__main__':\n    unittest.main()\n",
        },
        "good": {
            "src/settings.py": "def load(path):\n    result = {}\n    with open(path, 'r', encoding='utf-8') as handle:\n        for raw_line in handle:\n            line = raw_line.strip()\n            if not line or line.startswith('#'):\n                continue\n            if '=' not in line:\n                raise ValueError('malformed setting line')\n            key, value = line.split('=', 1)\n            key = key.strip()\n            if not key:\n                raise ValueError('malformed setting line')\n            result[key] = value.strip()\n    return result\n",
            "src/formatter.py": "def format_settings(settings):\n    return '\\n'.join(f'{key}={settings[key]}' for key in sorted(settings))\n",
        },
        "bad": {
            "src/settings.py": "def load(path):\n    return {line.split('=', 1)[0]: line.split('=', 1)[1] for line in open(path) if '=' in line}\n",
            "src/formatter.py": "def format_settings(settings):\n    return '\\n'.join(f'{key}={value}' for key, value in settings.items())\n",
        },
    },
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def patch_for(snapshot: dict[str, str], modified: dict[str, str], label: str) -> str:
    lines = []
    for rel in sorted(modified):
        before = snapshot.get(rel, "").splitlines(keepends=True)
        after = modified[rel].splitlines(keepends=True)
        diff = difflib.unified_diff(before, after, fromfile=f"a/{rel}", tofile=f"b/{rel}", lineterm="\n")
        lines.extend(diff)
    return "".join(lines)


def evaluator_source(task_id: str, task: dict) -> str:
    if task_id == "T01":
        return 'from pathlib import Path\nimport sys\nworkspace=Path(sys.argv[1])\nsys.path.insert(0,str(workspace))\nfrom src.textops import slugify\nassert slugify(" Hello   World ") == "hello-world"\nassert slugify("Hello & goodbye!") == "hello-goodbye"\nassert slugify("Élan_v1") == "lan-v1"\nprint("EVALUATOR PASS")\n'
    if task_id == "T02":
        return 'from pathlib import Path\nimport sys\nworkspace=Path(sys.argv[1])\nsys.path.insert(0,str(workspace))\nfrom src.numbers import median\nvalues=[9,1,7,3]\nassert median(values)==5\nassert median([4,1,2,3])==2.5\nassert median([5])==5\nassert values==[9,1,7,3]\ntry:\n    median([])\nexcept ValueError:\n    pass\nelse:\n    raise AssertionError("empty median accepted")\nprint("EVALUATOR PASS")\n'
    if task_id == "T03":
        return 'from pathlib import Path\nimport ast, subprocess, sys\nworkspace=Path(sys.argv[1])\ntext=(workspace/"tests/test_bool_config.py").read_text()\ntree=ast.parse(text)\nmethods=[n.name for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]\nassert len([n for n in methods if n.startswith("test_")]) >= 3\nassert "assertRaises" in text\nassert "true" in text.lower() and "false" in text.lower()\nresult=subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-q"],cwd=workspace,capture_output=True,text=True)\nassert result.returncode==0, result.stdout+result.stderr\nprint("EVALUATOR PASS")\n'
    if task_id == "T04":
        return 'from pathlib import Path\nimport ast, subprocess, sys\nworkspace=Path(sys.argv[1])\ntext=(workspace/"tests/test_pricing.py").read_text()\ntree=ast.parse(text)\nmethods=[n.name for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))]\nassert len([n for n in methods if n.startswith("test_")]) >= 4\nassert "101" in text and "-1" in text\nresult=subprocess.run([sys.executable,"-m","unittest","discover","-s","tests","-q"],cwd=workspace,capture_output=True,text=True)\nassert result.returncode==0, result.stdout+result.stderr\nprint("EVALUATOR PASS")\n'
    if task_id == "T05":
        return 'from pathlib import Path\nimport sys\nworkspace=Path(sys.argv[1])\nsys.path.insert(0,str(workspace))\nfrom src.metrics import percentage\nassert percentage(25,100)==25.0\nassert percentage(1,4)==25.0\nassert percentage(0,0)==0.0\nassert percentage(3,0)==0.0\nprint("EVALUATOR PASS")\n'
    if task_id == "T06":
        return 'from pathlib import Path\nimport sys\nworkspace=Path(sys.argv[1])\nsys.path.insert(0,str(workspace))\nfrom src.cache import Cache\ncalls=[]\ncache=Cache()\nfirst=cache.get_or_create("a",lambda: calls.append(1) or object())\nsecond=cache.get_or_create("a",lambda: calls.append(2) or object())\nassert first is second\nassert calls==[1]\nassert cache.get_or_create("b",lambda: "bee") == "bee"\nprint("EVALUATOR PASS")\n'
    if task_id == "T07":
        return 'from pathlib import Path\nimport sys\nworkspace=Path(sys.argv[1])\nsys.path.insert(0,str(workspace))\nfrom src.catalog import category_line\nfrom src.report import category_summary\nentries=[{"category":"Tech","price":"12.345"},{"category":"Arts","price":5},{"category":"Tech","price":7.655}]\noriginal=[dict(entry) for entry in entries]\nassert category_line("Tech",12)=="Tech: $12.00"\nassert category_summary(entries)==[("Arts",5.0),("Tech",20.0)]\nassert entries==original\nprint("EVALUATOR PASS")\n'
    return 'from pathlib import Path\nimport sys, tempfile\nworkspace=Path(sys.argv[1])\nsys.path.insert(0,str(workspace))\nfrom src.settings import load\nfrom src.formatter import format_settings\nwith tempfile.NamedTemporaryFile(mode="w",delete=False) as handle:\n    handle.write("# comment\\n A = 1 \\nB=two\\n\\n")\n    path=handle.name\nsettings=load(path)\nassert settings=={"A":"1","B":"two"}\nassert format_settings(settings)=="A=1\\nB=two"\nwith tempfile.NamedTemporaryFile(mode="w",delete=False) as handle:\n    handle.write("broken-line\\n")\n    bad=handle.name\ntry:\n    load(bad)\nexcept ValueError:\n    pass\nelse:\n    raise AssertionError("malformed line accepted")\nprint("EVALUATOR PASS")\n'


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    manifest = {}
    for task_id, task in TASKS.items():
        task_dir = OUT / task_id
        snapshot = task_dir / "snapshot"
        snapshot.mkdir(parents=True)
        for rel, content in task["files"].items():
            write_file(snapshot / rel, content)
        write_file(task_dir / "prompt.txt", task["prompt"] + "\n")
        write_file(task_dir / "evaluator.py", evaluator_source(task_id, task))
        write_file(task_dir / "known_good.patch", patch_for(task["files"], task["good"], "good"))
        write_file(task_dir / "known_bad.patch", patch_for(task["files"], task["bad"], "bad"))
        snapshot_hashes = {}
        for path in sorted(snapshot.rglob("*")):
            if path.is_file():
                snapshot_hashes[str(path.relative_to(snapshot))] = sha256(path)
        manifest[task_id] = {
            "family": task["family"],
            "prompt_sha256": sha256(task_dir / "prompt.txt"),
            "evaluator_sha256": sha256(task_dir / "evaluator.py"),
            "known_good_sha256": sha256(task_dir / "known_good.patch"),
            "known_bad_sha256": sha256(task_dir / "known_bad.patch"),
            "snapshot_files": snapshot_hashes,
        }
    write_file(OUT / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    print(f"BUILT {len(TASKS)} tasks")


if __name__ == "__main__":
    main()
