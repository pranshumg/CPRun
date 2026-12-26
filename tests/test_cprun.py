"""Runs the real getsamples and runsamples commands from start to finish.

  python tests/test_cprun.py
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent
ENV = {**os.environ, "PATH": str(TOOL) + os.pathsep + os.environ["PATH"]}
SAMPLES = [("1 2\n", "3\n"), ("5 5\n", "10\n")]
START = "#include <bits/stdc++.h>\nusing namespace std;\n"
failures = 0


def command(name):
    path = shutil.which(name, path=ENV["PATH"])
    if not path:
        sys.exit(f"{name} was not found or can't be run")
    return path


def check(title, output, *expected):
    global failures
    missing = [text for text in expected if not re.search(text, output)]
    print(("ok      " if not missing else "FAILED  ") + title, flush=True)
    if missing:
        failures += 1
        print(f"  missing: {missing}\n  full output:\n{output}", flush=True)


def run(title, code, arguments, *expected):
    Path("A.cpp").write_text(START + code, encoding="utf-8")
    result = subprocess.run([command("runsamples"), "A", *arguments], env=ENV, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
    check(title, result.stdout, *expected)
    return result.stdout


def send(problem):
    """Does what the browser extension does. Retries until getsamples is ready."""
    request = urllib.request.Request("http://127.0.0.1:10043/", json.dumps(problem).encode(),
                                     {"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for attempt in range(60):
        try:
            return opener.open(request, timeout=10).status
        except OSError:
            time.sleep(0.5)
    sys.exit("getsamples never started listening")


def main():
    os.chdir(tempfile.mkdtemp())
    getter = subprocess.Popen([command("getsamples")], env=ENV, text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    for index, letter in enumerate("AB"):
        send({"name": f"{letter}. Sum", "url": f"https://codeforces.com/contest/1/problem/{letter}",
              "timeLimit": 1000, "memoryLimit": 256, "batch": {"id": "test", "size": 2},
              "tests": [{"input": i, "output": o} for i, o in SAMPLES]})
    output = getter.communicate(timeout=30)[0]
    check("getsamples saves a contest and closes", output, "A: A. Sum - 2 samples", "B: B. Sum")
    check("sample files are there", " ".join(sorted(p.name for p in Path().iterdir())),
          "A-1.in A-1.out A-2.in A-2.out B-1.in")

    good = "int main() { int a, b; cin >> a >> b; cout << a + b; }\n"
    shown = run("correct answer passes", good, [], r"Memory: (under )?[1-9]\d* KB",
                r"Time: \d+\.\d+s", "2 / 2 tests passed!")
    run("release mode passes", good, ["-r"], "RELEASE MODE", "2 / 2 tests passed!")
    run("one sample passes", good, ["2"], "Running A-2.in", "1 / 1 tests passed!")
    run("wrong answer fails", "int main() { cout << 3; }\n", [],
        "Mismatch at value 1: got 3, expected 10", "1 / 2 tests passed")
    run("infinite loop is stopped", "int main() { for (volatile int i = 0;;) i = i; }\n",
        ["1", "-t", "2"], "Stopped after", "0 / 1 tests passed")
    run("index outside a vector is caught",
        "int main() { vector<int> v(3); int i; cin >> i; cout << v[i + 9]; }\n", ["1"],
        "Runtime error", "0 / 1 tests passed")
    run("deep recursion works",
        "int f(int n) { volatile char x[100]; x[0] = 1; return n ? f(n - 1) + x[0] : 0; }\n"
        "int main() { int a, b; cin >> a >> b; cout << a + b + f(150000) - 150000; }\n",
        ["-r"], "2 / 2 tests passed!")
    print("\nExample output:\n" + shown)
    print("All tests passed" if not failures else f"{failures} tests failed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
