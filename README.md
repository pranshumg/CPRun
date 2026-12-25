# CPRun

**Get samples in one click. Test in one command.**

Test your Codeforces, AtCoder and CodeChef solutions without copying samples by hand.

There are only two commands:

| Command | What it does |
|---|---|
| `getsamples` | Saves the samples from your browser |
| `runsamples A` | Tests your solution for problem A |

## How to use it

**1. Make a folder for the contest and open it**

    mkdir Round-1062
    cd Round-1062

**2. Get the samples**

    getsamples

Now click the green **+** in your browser on the contest page. The samples of all
problems are saved. (On a single problem's page, only that problem is saved.)

**3. Write your solution**

Save it as `A.cpp` for problem A, `B.cpp` for problem B, and so on, in the same folder.

**4. Test it**

    runsamples A

You see `Passed!` or `Failed!` for each sample, then the total:

    2 / 2 tests passed!

If it failed, fix your code and run `runsamples A` again.
If it passed, submit on the website as usual.

## Setup (only once)

### Step 1: Install these

- **Competitive Companion**, the browser extension that adds the green **+**:
  [Chrome, Edge, Brave](https://chromewebstore.google.com/detail/competitive-companion/cjnmckjndlpiamhfimnnjmnckgghkjbl)
  or [Firefox](https://addons.mozilla.org/firefox/addon/competitive-companion/)
- **Python** 3.9 or newer: [python.org](https://www.python.org/downloads/).
  On Windows, tick **Add python.exe to PATH** in the installer.
- **g++**, best version 11 or newer (with older ones, CPRun uses an older C++ version)
  - Windows: follow [this guide](https://code.visualstudio.com/docs/cpp/config-mingw#_installing-the-mingw-w64-toolchain)
  - Ubuntu: `sudo apt install g++`
  - macOS: `brew install gcc`

Check them in a new terminal:

    python --version        (Linux and macOS: python3 --version)
    g++ --version

### Step 2: Download CPRun

    git clone https://github.com/pranshumg/cprun
    cd cprun

No git? Click **Code > Download ZIP** on GitHub, unzip it, and open a terminal in the
folder that contains `cprun.py`. Don't delete this folder: the commands run from it.

### Step 3: Turn on the commands

Run the lines for your system **inside the CPRun folder**.

**Windows (PowerShell)**

    [Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') + ";$PWD", 'User')

Using Git Bash? Run this line in PowerShell once, then open a new Git Bash window.

**Linux (Bash)**

    chmod +x getsamples runsamples
    echo "export PATH=\"\$PATH:$PWD\"" >> ~/.bashrc

**macOS, or Linux with Zsh**

    chmod +x getsamples runsamples
    echo "export PATH=\"\$PATH:$PWD\"" >> ~/.zshrc

### Step 4: Check it

Open a **new** terminal. If you use the terminal in VS Code, close VS Code completely and
open it again. Then run:

    runsamples --help

If you see a list of options, you are ready.

## File names

The solution and its samples must start with the same name:

| Problem | Your solution | Samples | Command |
|---|---|---|---|
| A | `A.cpp` | `A-1.in`, `A-1.out`, `A-2.in`, ... | `runsamples A` |
| B | `B.cpp` | `B-1.in`, `B-1.out`, ... | `runsamples B` |
| CodeChef `BUS` | `BUS.cpp` | `BUS-1.in`, `BUS-1.out`, ... | `runsamples BUS` |

- `.in` is the input and `.out` is the correct answer.
- `.cpp`, `.cc` and `.py` files all work.
- Small letters work too: `runsamples a`.

## More options

| Command | What it does |
|---|---|
| `runsamples A 2` | Runs only sample 2 |
| `runsamples A -r` | Runs at real speed, to check the time limit |
| `runsamples A -t 20` | Lets each sample run for up to 20 seconds |
| `getsamples --watch` | Keeps waiting for more clicks. Ctrl+C stops it |
| `getsamples --force` | Replaces samples that belong to a different problem |

Without `-r`, your code runs slower but with extra checks that catch bugs, such as
using an index outside a vector.

**Add your own test:** create `A-3.in`, and `A-3.out` if you know the answer.

**Start from a template:** put your `template.cpp` in this folder. `getsamples` then creates
`A.cpp`, `B.cpp`, ... from it. It never changes a solution you already have.

**Change compiler settings:** edit `config.json`. For personal settings that stay out of git, make
a copy named `config.local.json`. It overrides `config.json`.

## Common problems

| You see | What to do |
|---|---|
| `getsamples` is not recognized, or command not found | Open a new terminal. For VS Code, close it completely and open it again. If you moved or renamed the CPRun folder, repeat setup step 3 |
| `Permission denied` on Linux or macOS | Run the `chmod` line from setup step 3 |
| `Python was not found` | Install Python, and tick **Add python.exe to PATH** |
| Nothing happens when you click **+** | Start `getsamples` first, then click |
| VS Code also creates files when you click **+** | The CPH extension listens to the same click. Turn it off if you don't need it |
| `No A-*.in files here` | You are in the wrong folder, or haven't run `getsamples` yet |
| `skipped, this folder already has another A` | Make a new folder for the new contest |
| `Port 10043 is in use` | `getsamples` is already running in another terminal |
| `Compiler 'g++' was not found` | Install g++ (setup step 1), then open a new terminal |
| `libasan` or `-lasan` error on Fedora | `sudo dnf install libasan libubsan` |
| A tiny program takes 0.2s or more on Windows | Usually normal: Windows is slow to start a newly compiled program |
| `Failed!`, but your answer looks right | Some problems accept many answers. This tool only knows the one in the sample |

Interactive problems can't be tested with this tool.

## Tested on

Windows 11 and Ubuntu. macOS (12.3 or newer) should work but has not been tested yet.
If something doesn't work, please open an issue with the full terminal output.

## Thanks

CPRun gets the samples from [Competitive Companion](https://github.com/jmerle/competitive-companion)
by Jasper van Merle.
