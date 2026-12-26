#!/usr/bin/env python3
"""Fetch sample tests from the browser and run them with one command.

  getsamples            wait for one click on Competitive Companion, save, exit
  getsamples --watch    keep listening until Ctrl+C
  runsamples A          compile A.cc in debug mode and run every A-*.in
  runsamples A -r       same, but with release flags (real speed)

Files live in the current folder: A.cc, A-1.in, A-1.out, A-2.in, ...
Needs only Python 3.9+ and a C++ compiler.
"""
import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

if sys.version_info < (3, 9):
    sys.exit(f"CPRun needs Python 3.9 or newer. This is {sys.version.split()[0]}.")

WINDOWS = os.name == "nt"
HOME = Path(__file__).resolve().parent
STATE = ".cprun"  # per-folder: compiled binaries and problems.json
LINE = "-" * 15
SOURCE_EXTENSIONS = (".cc", ".cpp", ".cxx", ".py")
MAX_OUTPUT = 64 * 1024 * 1024  # kill programs that print more than this
MAX_SHOWN = 4000  # characters shown per section

DEFAULTS = {
    "port": 10043,
    "windows": {
        "compiler": "g++",
        "std": "c++23",
        "debug": ["-O1", "-g", "-Wall", "-Wextra", "-D_GLIBCXX_DEBUG"],
        "release": ["-O2"],
        "always": ["-static", "-Wl,--stack=268435456"],
    },
    "linux": {
        "compiler": "g++",
        "std": "c++23",
        "debug": ["-O1", "-g", "-Wall", "-Wextra", "-D_GLIBCXX_DEBUG",
                  "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined"],
        "release": ["-O2"],
        "always": [],
    },
    "mac": {
        "compiler": "g++",
        "std": "c++23",
        "debug": ["-O1", "-g", "-Wall", "-Wextra", "-D_GLIBCXX_DEBUG"],
        "release": ["-O2"],
        "always": ["-Wl,-stack_size,0x10000000"],  # 256 MB, for deep recursion
    },
}
# Newest first. Older compilers get the newest one that they know.
STANDARDS = ["c++23", "c++2b", "c++20", "c++2a", "c++17", "c++14", "c++11"]


def color(code, text):
    if not sys.stdout.isatty() or os.environ.get("NO_COLOR"):
        return text
    return f"\033[{code}m{text}\033[0m"


def green(text): return color("32", text)
def red(text): return color("31", text)
def yellow(text): return color("33", text)


def die(message):
    print(red(message))
    sys.exit(2)


def load_config():
    """Defaults, then config.json, then config.local.json (personal settings)."""
    system = "windows" if WINDOWS else "mac" if sys.platform == "darwin" else "linux"
    config = {**DEFAULTS[system], "port": DEFAULTS["port"]}
    for name in ("config.json", "config.local.json"):
        path = HOME / name
        if not path.exists():
            continue
        try:
            user = json.loads(path.read_text(encoding="utf-8-sig"))
        except ValueError as error:
            die(f"{path} is not valid JSON: {error}")
        config.update(user.get(system, {}))
        config["port"] = user.get("port", config["port"])
    return config


def mac_gcc():
    """On a Mac, g++ is Apple's Clang. The real one is named g++-15 or similar."""
    folders = os.environ.get("PATH", "").split(os.pathsep) + ["/opt/homebrew/bin", "/usr/local/bin"]
    found = [p for folder in folders if folder for p in Path(folder).glob("g++-*")
             if re.fullmatch(r"g\+\+-\d+", p.name)]
    if not found:
        die("GCC was not found. Install it with: brew install gcc")
    return str(max(found, key=lambda p: int(p.name[4:])))


def supports(compiler, std):
    return subprocess.run([compiler, f"-std={std}", "-x", "c++", "-E", "-"],
                          stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL).returncode == 0


def read_text(path):
    return path.read_text(encoding="utf-8", errors="replace")


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)


def load_problems(folder):
    try:
        return json.loads(read_text(folder / STATE / "problems.json"))
    except (OSError, ValueError):
        return {}


# ---------------------------------------------------------------- getsamples

def problem_id(problem):
    """The short name used for files: A, B, F1 ... or the CodeChef code."""
    url = urlparse(problem.get("url", ""))
    host, path = url.netloc.lower(), url.path.rstrip("/")
    name = problem.get("name", "")
    result = ""
    if "codeforces" in host:
        match = re.search(r"/problem/(?:\d+/)?([A-Za-z]\d*)$", path)
        result = match.group(1).upper() if match else ""
    elif "codechef" in host:
        match = re.search(r"/problems(?:-old)?/([A-Za-z0-9_]+)", path)
        result = match.group(1).upper() if match else ""
    if not result:  # AtCoder and most others: "A - Title" or "A. Title"
        match = re.match(r"\s*([A-Za-z][A-Za-z]?\d*)\s*(?:[.:)]|-\s)", name)
        result = match.group(1) if match else ""
    if not result:
        result = path.rsplit("/", 1)[-1] or name
    return re.sub(r"[^A-Za-z0-9_]+", "_", result).strip("_") or "problem"


def same_problem(url_a, url_b, pid):
    """The same problem can have several addresses (contest page, archive)."""
    def key(url):
        parts = urlparse(url or "")
        host = parts.netloc.lower().removeprefix("www.").removeprefix("m1.")
        if "codeforces" in host:
            return host, re.findall(r"\d+", parts.path)[:1], pid
        if "codechef" in host:
            return host, pid  # CodeChef codes are unique
        return host, parts.path.rstrip("/")
    return key(url_a) == key(url_b)


def save_problem(problem, folder, force=False):
    """Write the samples. Returns a line of text to show."""
    pid = problem_id(problem)
    tests = [(t["input"], t["output"]) for t in problem.get("tests", [])]
    url = problem.get("url", "")
    problems = load_problems(folder)
    old = problems.get(pid)

    if not force:
        if old and not same_problem(old.get("url"), url, pid):
            return red(f"{pid}: skipped, this folder already has another {pid} "
                       f"({old.get('url')}). Use a new folder, or --force.")
        first = folder / f"{pid}-1.in"
        if not old and tests and first.exists() and read_text(first) != tests[0][0]:
            return red(f"{pid}: skipped, {first.name} already exists and is different. "
                       "Use a new folder, or --force.")

    # Drop samples that we saved before; tests added by hand are kept.
    for number in range(1, (old or {}).get("samples", 0) + 1):
        for extension in ("in", "out"):
            path = folder / f"{pid}-{number}.{extension}"
            if path.exists():
                path.unlink()
    for number, (given, expected) in enumerate(tests, 1):
        write_text(folder / f"{pid}-{number}.in", given)
        write_text(folder / f"{pid}-{number}.out", expected)

    problems[pid] = {
        "name": problem.get("name", ""), "url": url, "samples": len(tests),
        "timeLimit": problem.get("timeLimit"), "memoryLimit": problem.get("memoryLimit"),
        "interactive": bool(problem.get("interactive")),
    }
    (folder / STATE).mkdir(exist_ok=True)
    write_text(folder / STATE / "problems.json", json.dumps(problems, indent=2) + "\n")

    made = ""
    has_source = any((folder / (pid + e)).exists() for e in SOURCE_EXTENSIONS)
    for template in sorted(HOME.glob("template.*")):
        if not has_source and template.suffix in SOURCE_EXTENSIONS:
            shutil.copyfile(template, folder / (pid + template.suffix))
            made = f", created {pid}{template.suffix}"
            break
    count = f"{len(tests)} sample{'' if len(tests) == 1 else 's'}"
    line = f"{pid}: {problem.get('name', '')} - {count}{made}"
    if problem.get("interactive"):
        line += yellow(" (interactive: samples can't be checked)")
    elif not tests:
        line += yellow(" (none found on the page)")
    return line


def get_command(args):
    config = load_config()
    port = args.port or config["port"]
    folder = Path.cwd()
    lock = threading.Lock()
    received = {}

    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def do_POST(self):
            # Ordinary web pages can't send JSON here without a permission
            # check that this server never grants; the extension can.
            kind = self.headers.get("Content-Type", "").split(";")[0].strip()
            if kind != "application/json":
                self.send_error(415)
                return
            try:
                body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
                problem = json.loads(body)
                with lock:
                    message = save_problem(problem, folder, args.force)
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                self.send_error(400)
                print(red(f"Could not read a problem: {error!r}"))
                return
            except OSError as error:
                self.send_error(500)
                print(red(f"Could not save a problem: {error}"))
                return
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()
            print(message, flush=True)
            batch = problem.get("batch") or {}
            with lock:
                key = batch.get("id")
                received[key] = received.get(key, 0) + 1
                done = received[key] >= batch.get("size", 1)
            if done and not args.watch:
                threading.Thread(target=self.server.shutdown).start()

        def log_message(self, *_):
            pass

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        request_queue_size = 64
        # On Windows this option would let two listeners share the port.
        allow_reuse_address = not WINDOWS

    try:
        server = Server(("127.0.0.1", port), Handler)
    except OSError:
        die(f"Port {port} is in use. Is getsamples already running in another terminal?")
    print(f"Saving to {folder}")
    print("Click the green + of Competitive Companion on the problem or contest page "
          "(Ctrl+C to stop).", flush=True)
    try:
        server.serve_forever(poll_interval=0.1)
    except KeyboardInterrupt:
        print()
    server.server_close()


# ---------------------------------------------------------------- runsamples

def find_source(name, folder):
    given = Path(name)
    wanted = given.suffix.lower() if given.suffix.lower() in SOURCE_EXTENSIONS else None
    stem = given.stem if wanted else name
    found = [p for p in folder.iterdir()
             if p.is_file() and p.stem.lower() == stem.lower()
             and (p.suffix.lower() == wanted if wanted else p.suffix.lower() in SOURCE_EXTENSIONS)]
    if not found:
        die(f"No {stem}.cc, {stem}.cpp or {stem}.py in {folder}")
    return max(found, key=lambda p: p.stat().st_mtime)


def find_tests(stem, folder):
    def order(path):
        return [(0, int(x), "") if x.isdigit() else (1, 0, x)
                for x in re.split(r"(\d+)", path.stem) if x]
    prefix = stem.lower() + "-"
    return sorted((p for p in folder.iterdir()
                   if p.suffix == ".in" and p.name.lower().startswith(prefix)), key=order)


def build(source, folder, release):
    """Compile if needed and return the command that runs the solution."""
    if source.suffix.lower() == ".py":
        print(f"Running {source.name} with Python.")
        return [sys.executable, str(source)]
    config = load_config()
    compiler, std = config["compiler"], config["std"]
    if sys.platform == "darwin" and compiler == "g++":
        compiler = mac_gcc()
    if not shutil.which(compiler):
        die(f"Compiler '{compiler}' was not found. Install it (see README.md), then open a "
            "new terminal.")
    if std in STANDARDS and not supports(compiler, std):
        std = next((s for s in STANDARDS[STANDARDS.index(std):] if supports(compiler, s)), std)
        print(yellow(f"Your compiler is too old for {config['std']}, so {std} is used."))
    mode = "release" if release else "debug"
    print(f"[{mode.upper()} MODE] Compiling {source.name} with {std}.", flush=True)
    (folder / STATE).mkdir(exist_ok=True)
    binary = folder / STATE / (source.stem + (".exe" if WINDOWS else ""))
    command = [compiler, f"-std={std}", *config[mode], *config["always"],
               str(source), "-o", str(binary)]
    result = subprocess.run(command)
    if result.returncode != 0:
        print(red("Compilation failed!"))
        sys.exit(1)
    return [str(binary)]


def windows_peak_memory(process):
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "PeakWorkingSetSize", "WorkingSetSize",
                "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                "PagefileUsage", "PeakPagefileUsage")]

    query = ctypes.WinDLL("kernel32").K32GetProcessMemoryInfo
    query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    query.restype = wintypes.BOOL
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    if query(int(process._handle), ctypes.byref(counters), counters.cb):
        return counters.PeakWorkingSetSize // 1024
    return None


def own_peak_memory():
    import resource
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak // 1024 if sys.platform == "darwin" else peak


class Run:
    """One execution: output, errors, code, seconds, memory (KB), killed."""

    def __init__(self, command, input_path, limit):
        self.killed = None
        finished = threading.Event()
        floor = 0 if WINDOWS else own_peak_memory()
        with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err, \
                open(input_path, "rb") as given:
            start = time.perf_counter()
            process = subprocess.Popen(command, stdin=given, stdout=out, stderr=err)

            def kill():
                try:
                    if WINDOWS:
                        process.kill()
                    else:
                        os.kill(process.pid, signal.SIGKILL)
                except OSError:
                    pass

            def watch():
                while not finished.wait(0.05):
                    if time.perf_counter() - start > limit:
                        self.killed = "time"
                    elif max(os.fstat(f.fileno()).st_size for f in (out, err)) > MAX_OUTPUT:
                        self.killed = "output"
                    if self.killed:
                        kill()
                        return

            threading.Thread(target=watch, daemon=True).start()
            try:
                if WINDOWS:
                    self.code = process.wait()
                    self.seconds = time.perf_counter() - start
                    try:
                        self.memory = windows_peak_memory(process)
                    except Exception:
                        self.memory = None
                else:
                    _, status, usage = os.wait4(process.pid, 0)
                    self.seconds = time.perf_counter() - start
                    self.code = os.WEXITSTATUS(status) if os.WIFEXITED(status) \
                        else -os.WTERMSIG(status)
                    process.returncode = self.code
                    self.memory = usage.ru_maxrss // (1024 if sys.platform == "darwin" else 1)
            except KeyboardInterrupt:
                kill()
                raise
            finally:
                finished.set()
            # Linux counts this script's own memory in a small child's peak.
            self.memory_text = "unknown" if not self.memory else (
                f"under {floor} KB" if self.memory <= floor * 1.05 else f"{self.memory} KB")
            self.output, self.errors = (self._read(f) for f in (out, err))

    @staticmethod
    def _read(file):
        file.seek(0)
        text = file.read(MAX_OUTPUT).decode("utf-8", errors="replace")
        return text.replace("\r\n", "\n")


def crash_reason(code):
    if WINDOWS:
        code &= 0xFFFFFFFF
        known = {0xC0000005: "access violation", 0xC00000FD: "stack overflow",
                 0xC0000094: "division by zero", 0xC0000135: "missing DLL",
                 0xC0000409: "aborted"}
        return known.get(code, f"exit code {code if code < 0x80000000 else hex(code)}")
    if code < 0:
        try:
            return signal.Signals(-code).name
        except ValueError:
            pass
    return f"exit code {code}"


def same_value(actual, expected):
    if actual == expected:
        return True
    if not re.fullmatch(r"[-+]?\d*\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+\.?\d*[eE][-+]?\d+", expected):
        return False
    try:
        a, b = float(actual), float(expected)
    except ValueError:
        return False
    return abs(a - b) <= 1e-6 * max(1.0, abs(b))


def compare(actual, expected):
    """None when equal (ignoring whitespace), else a description."""
    a, b = actual.split(), expected.split()
    for index, (x, y) in enumerate(zip(a, b), 1):
        if not same_value(x, y):
            note = " (only upper/lower case differs)" if x.lower() == y.lower() else ""
            return f"Mismatch at value {index}: got {x[:60]}, expected {y[:60]}{note}"
    if len(a) != len(b):
        return f"Got {len(a)} values, expected {len(b)}"
    return None


def show(title, text, limit=MAX_SHOWN):
    print(title)
    text = text.rstrip("\n")
    if len(text) > limit:
        text = text[:limit] + f"\n... ({len(text) - limit} more characters)"
    if text:
        print(text)
    print(LINE)


def run_command(args):
    folder = Path.cwd()
    source = find_source(args.problem, folder)
    tests = find_tests(source.stem, folder)
    if not tests:
        die(f"No {source.stem}-*.in files here. Run getsamples first.")
    if args.test:
        tests = [p for p in tests if p.stem[len(source.stem) + 1:] == args.test]
        if not tests:
            die(f"No test {source.stem}-{args.test}.in")
    info = {k.lower(): v for k, v in load_problems(folder).items()}.get(source.stem.lower(), {})
    time_limit = (info.get("timeLimit") or 0) / 1000
    command = build(source, folder, args.release)

    if WINDOWS:  # crash straight away instead of opening an error window
        import ctypes
        ctypes.windll.kernel32.SetErrorMode(0x0001 | 0x0002)
    else:  # judges allow deep recursion
        import resource
        _, hard = resource.getrlimit(resource.RLIMIT_STACK)
        try:
            resource.setrlimit(resource.RLIMIT_STACK, (hard, hard))
        except (ValueError, OSError):
            pass

    passed = checked = 0
    for test in tests:
        run = Run(command, test, args.timeout or max(5.0, 3 * time_limit))
        print(f"Running {test.name}:")
        print(f"Memory: {run.memory_text}")
        print(f"Time: {run.seconds:.3f}s")
        print(LINE)
        if run.errors.strip():
            show("Stderr:", run.errors)
        show("Output:", run.output)

        answer = test.with_suffix(".out")
        problem = None
        if run.killed == "time":
            problem = f"Stopped after {run.seconds:.1f}s (infinite loop or too slow)"
        elif run.killed == "output":
            problem = "Stopped: too much output"
        elif run.code != 0:
            problem = f"Runtime error: {crash_reason(run.code)}"
        if answer.exists():
            expected = read_text(answer)
            show("Expected:", expected)
            problem = problem or compare(run.output, expected)
        if not problem and time_limit and run.seconds > time_limit:
            slow = f"Time limit is {time_limit:g}s"
            if args.release:
                problem = slow
            else:
                print(yellow(f"{slow}, but debug mode is slower than the judge. Try -r."))

        if problem:
            checked += 1
            print(problem)
            print(red("Failed!"))
        elif answer.exists():
            checked += 1
            passed += 1
            print(green("Passed!"))
        else:
            print(yellow(f"Not checked: there is no {answer.name}"))
        print()

    if checked:
        summary = f"{passed} / {checked} tests passed"
        print(green(summary + "!") if passed == checked else red(summary + "."))
    if info.get("interactive"):
        print(yellow("This problem is interactive, so the samples can't judge it."))
    sys.exit(0 if passed == checked else 1)


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if WINDOWS:
        os.system("")  # turns on colors in older consoles
    parser = argparse.ArgumentParser(prog="cprun")
    commands = parser.add_subparsers(dest="command", required=True)

    get = commands.add_parser("get", prog="getsamples", help="save samples from the browser")
    get.add_argument("-w", "--watch", action="store_true", help="keep listening until Ctrl+C")
    get.add_argument("-f", "--force", action="store_true",
                     help="replace samples of a different problem")
    get.add_argument("--port", type=int)
    get.set_defaults(run=get_command)

    run = commands.add_parser("run", prog="runsamples", help="compile and check the samples")
    run.add_argument("problem", help="A, or A.cc")
    run.add_argument("test", nargs="?", help="run only this test, e.g. 2")
    run.add_argument("-r", "--release", action="store_true", help="optimized, no debug checks")
    run.add_argument("-t", "--timeout", type=float, help="seconds before a run is stopped")
    run.set_defaults(run=run_command)

    args = parser.parse_args()
    try:
        args.run(args)
    except KeyboardInterrupt:
        print("\nStopped.")
        sys.exit(130)


if __name__ == "__main__":
    main()
