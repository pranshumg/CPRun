![CPRun: get samples in one click, test in one command](images/banner.svg)

CPRun tests your **Codeforces**, **AtCoder** and **CodeChef** solutions on the sample tests, so you never copy and paste them again.

![Demo: one click saves the samples, a test fails, the code is fixed, and all tests pass](images/demo.gif)

First time here? Do the [setup](#setup) first. It's needed only once.

## How to use it

### 1. Get the samples

Make a folder for the contest, open it, and run `getsamples`:

<img src="images/cmd-getsamples.png" alt="mkdir Round-118, cd Round-118, getsamples" width="420">

Then click the green **+** in your browser. Where you click decides what is saved:

![On the contest page, + saves every problem. On a problem page, + saves only that problem](images/where-to-click.png)

You'll see each problem as it is saved:

<img src="images/contest.png" alt="getsamples saving the samples of five problems" width="580">

In a live contest, wait for it to start before you click.

### 2. Write your code

Save it in the same folder: `A.cpp` for problem A, `B.cpp` for problem B, and so on.

### 3. Test it

<img src="images/cmd-runsamples.png" alt="runsamples A" width="420">

This runs your code on **every sample** of problem A. Left: two samples fail. Right: all of them pass.

![runsamples A on all three samples: 1 of 3 passed on the left, 3 of 3 passed on the right](images/result.png)

Want to test **only one sample**? Add its number:

<img src="images/cmd-one-sample.png" alt="runsamples A 2" width="420">

![runsamples A 2 on only sample 2: failed on the left, passed on the right](images/one-sample.png)

`Failed!` shows you the first wrong value. Fix your code and run it again.
`Passed!` means it's time to submit on the website.

## Setup

### Step 1: Install these

- **Competitive Companion**, the browser extension that adds the green **+** button:
  [Chrome, Edge, Brave](https://chromewebstore.google.com/detail/competitive-companion/cjnmckjndlpiamhfimnnjmnckgghkjbl)
  or [Firefox](https://addons.mozilla.org/firefox/addon/competitive-companion/)
- **Python** 3.9 or newer: [python.org](https://www.python.org/downloads/). On Windows, tick **Add python.exe to PATH** in the installer.
- **g++**, best version 11 or newer
  - Windows: [follow this guide](https://code.visualstudio.com/docs/cpp/config-mingw#_installing-the-mingw-w64-toolchain)
  - Ubuntu: `sudo apt install g++`
  - macOS: `brew install gcc`

Then open a new terminal and check that both show a version. On Linux and macOS, type `python3` instead of `python`. On macOS, `g++` may show Apple Clang. That's fine: CPRun finds the GCC you installed with `brew`.

<img src="images/cmd-version.png" alt="python --version, g++ --version" width="420">

<details>
<summary>Show code</summary>

```
python --version
g++ --version
```

</details>

### Step 2: Download CPRun

<img src="images/cmd-clone.png" alt="git clone the CPRun repo, then cd cprun" width="444">

<details>
<summary>Show code</summary>

```
git clone https://github.com/pranshumg/cprun
cd cprun
```

</details>

No git? Click **Code → Download ZIP** at the top of this page, unzip it, and open a terminal in the folder that contains `cprun.py`.

Keep this folder. The commands run from it.

### Step 3: Turn on the commands

Run the lines for your system **inside the CPRun folder**.

**Windows (PowerShell)**

<img src="images/cmd-path-windows.png" alt="PowerShell: add the CPRun folder to Path" width="680">

<details>
<summary>Show code</summary>

```powershell
[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') + ";$PWD", 'User')
```

</details>

Using Git Bash? Run this line in PowerShell once, then open a new Git Bash window.

**Linux (Bash)**

<img src="images/cmd-path-linux.png" alt="chmod and add CPRun to PATH in .bashrc" width="471">

<details>
<summary>Show code</summary>

```bash
chmod +x getsamples runsamples
echo "export PATH=\"\$PATH:$PWD\"" >> ~/.bashrc
```

</details>

**macOS, or Linux with Zsh**

<img src="images/cmd-path-zsh.png" alt="chmod and add CPRun to PATH in .zshrc" width="462">

<details>
<summary>Show code</summary>

```bash
chmod +x getsamples runsamples
echo "export PATH=\"\$PATH:$PWD\"" >> ~/.zshrc
```

</details>

### Step 4: Check it

Open a **new** terminal. If you use the terminal in VS Code, close VS Code completely and open it again. Then run:

<img src="images/cmd-help.png" alt="runsamples --help" width="420">

<details>
<summary>Show code</summary>

```
runsamples --help
```

</details>

If you see a list of options, you're ready. Go to [How to use it](#how-to-use-it).

## Commands

| Command | What it does |
|---|---|
| `getsamples` | Saves the samples from one click, then closes |
| `getsamples --watch` | Keeps waiting for more clicks. **Ctrl + C** stops it |
| `getsamples --force` | Replaces samples that belong to a different problem |
| `runsamples A` | Tests your solution on every sample of problem A |
| `runsamples A 2` | Runs only sample 2 |
| `runsamples A -r` | Runs at real speed, to check the time limit |
| `runsamples A -t 20` | Lets each sample run for up to 20 seconds |

- Small letters work too: `runsamples a`.
- For CodeChef, use the problem code: `runsamples BUS` tests `BUS.cpp`.
- Without `-r`, your code runs slower but with extra checks that catch bugs, such as using an index outside a vector.

If your code gets stuck in an infinite loop, CPRun stops it for you. Here only sample 1 is run:

<img src="images/loop.png" alt="runsamples stopping an infinite loop" width="580">

## Extras

**Add your own test.** Samples are saved as `A-1.in` (input) and `A-1.out` (correct answer). Create `A-4.in` in the same way, and `A-4.out` if you know the answer.

**Start from your template.** Put your `template.cpp` in the CPRun folder. `getsamples` then creates `A.cpp`, `B.cpp` and so on from it. It never changes code you already have.

**Use Python.** `A.py` works too, and so do `.cc` and `.cxx` files.

**Change the compiler settings.** Edit `config.json`. For personal settings that stay out of git, make a copy named `config.local.json`. It overrides `config.json`.

## Something not working?

| You see | What to do |
|---|---|
| `getsamples` is not recognized, or command not found | Open a new terminal. For VS Code, close it completely and open it again. If you moved or renamed the CPRun folder, repeat [step 3](#step-3-turn-on-the-commands) |
| `Permission denied` on Linux or macOS | Run the `chmod` line from [step 3](#step-3-turn-on-the-commands) |
| `Python was not found` | Install Python, and tick **Add python.exe to PATH** |
| `Compiler 'g++' was not found` | Install g++ ([step 1](#step-1-install-these)), then open a new terminal |
| Nothing happens when you click **+** | Start `getsamples` first, then click |
| VS Code also creates files when you click **+** | The CPH extension listens to the same click. Turn it off if you don't need it |
| `No A-*.in files here` | You are in the wrong folder, or haven't run `getsamples` yet |
| `skipped, this folder already has another A` | Make a new folder for the new contest |
| `Port 10043 is in use` | `getsamples` is already running in another terminal |
| `Failed!`, but your answer looks right | Some problems accept many answers. CPRun only knows the one in the sample |
| `Memory: under 21068 KB` on Linux | Your program used less than CPRun can measure there. That's good |
| A tiny program takes 0.2s or more on Windows | Usually normal. Windows is slow to start a newly compiled program |
| `libasan` or `-lasan` error on Fedora | `sudo dnf install libasan libubsan` |

Interactive problems can't be tested with CPRun.

Still stuck? [Open an issue](https://github.com/pranshumg/cprun/issues) and paste the full terminal output.

## Good to know

- Your code and samples stay on your computer. CPRun uploads nothing.
- Tested on Windows, Linux and macOS. On macOS, you need version 12.3 or newer.
- The samples come from [Competitive Companion](https://github.com/jmerle/competitive-companion) by Jasper van Merle. Thank you!
- CPRun is free to use under the [MIT license](LICENSE).
