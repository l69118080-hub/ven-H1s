#!/usr/bin/env python3
"""
AI Code Generator — powered by Claude
Usage: python code_generator.py
       python code_generator.py --lang Go "a rate limiter with token bucket algorithm"
"""
 
import sys
import os
import argparse
 
try:
    import anthropic
except ImportError:
    anthropic = None
 
LANGUAGES = [
    "Python", "JavaScript", "TypeScript", "Rust", "Go", "Java",
    "C++", "C#", "Kotlin", "Swift", "Ruby", "PHP", "Bash", "SQL",
    "R", "Lua", "Haskell", "Elixir",
]
 
EXAMPLES = [
    ("Binary search",  "A binary search function that returns the index of a target value, or -1 if not found"),
    ("REST API",       "A simple HTTP REST API with GET and POST endpoints for a todo list"),
    ("CSV parser",     "Parse a CSV file and return rows as a list of dictionaries"),
    ("Rate limiter",   "A rate limiter class that allows N requests per second per key"),
    ("File watcher",   "Watch a directory for file changes and log them with timestamps"),
    ("Fibonacci",      "Fibonacci sequence using memoization, iterative, and recursive approaches"),
]
 
# ── terminal colours ──────────────────────────────────────────────────────────
RESET  = "\033[0m"
BOLD   = "\033[1m"
DIM    = "\033[2m"
CYAN   = "\033[36m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
RED    = "\033[31m"
BLUE   = "\033[34m"
 
 
def hr(char="─", width=60, color=DIM):
    print(f"{color}{char * width}{RESET}")
 
 
def banner():
    hr("═")
    print(f"{BOLD}{CYAN}  ⚡ AI Code Generator{RESET}  {DIM}powered by Claude{RESET}")
    hr("═")
    print()
 
 
def pick_language() -> str:
    print(f"{BOLD}Available languages:{RESET}")
    cols = 3
    for i, lang in enumerate(LANGUAGES):
        num = f"{CYAN}{i+1:>2}.{RESET}"
        print(f"  {num} {lang:<14}", end="" if (i + 1) % cols else "\n")
    if len(LANGUAGES) % cols:
        print()
    print()
 
    while True:
        raw = input(f"{BOLD}Choose a language (number or name) [{GREEN}Python{RESET}]: {RESET}").strip()
        if not raw:
            return "Python"
        if raw.isdigit():
            idx = int(raw) - 1
            if 0 <= idx < len(LANGUAGES):
                return LANGUAGES[idx]
        else:
            match = next((l for l in LANGUAGES if l.lower() == raw.lower()), None)
            if match:
                return match
        print(f"  {RED}Not recognised — try a number or language name.{RESET}")
 
 
def pick_prompt() -> str:
    print()
    print(f"{BOLD}Quick examples:{RESET}")
    for i, (label, _) in enumerate(EXAMPLES):
        print(f"  {CYAN}{i+1}.{RESET} {label}")
    print()
 
    raw = input(
        f"{BOLD}Describe what to build{RESET}\n"
        f"  {DIM}(or press 1-{len(EXAMPLES)} to load an example){RESET}\n"
        f"> "
    ).strip()
 
    if raw.isdigit():
        idx = int(raw) - 1
        if 0 <= idx < len(EXAMPLES):
            label, prompt = EXAMPLES[idx]
            print(f"  {DIM}→ {prompt}{RESET}")
            return prompt
 
    return raw
 
 
def generate(prompt: str, language: str, api_key: str):
    if anthropic is None:
        print("Missing dependency. Run:  pip install anthropic")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)
 
    system = (
        f"You are an expert {language} programmer. "
        "Output ONLY raw code — no markdown fences, no backticks, "
        "no preamble, no explanation. Just the code, ready to run."
    )
    user_msg = f"Write {language} code for: {prompt}"
 
    print()
    hr()
    print(f"{BOLD}{GREEN}Generating {language} code…{RESET}")
    hr()
    print()
 
    code_lines = []
    with client.messages.stream(
        model="claude-sonnet-4-20250514",
        max_tokens=2048,
        system=system,
        messages=[{"role": "user", "content": user_msg}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
            code_lines.append(text)
 
    print()
    print()
    hr()
    return "".join(code_lines)
 
 
def save_prompt(code: str, language: str) -> str | None:
    ext_map = {
        "Python": "py", "JavaScript": "js", "TypeScript": "ts",
        "Rust": "rs", "Go": "go", "Java": "java", "C++": "cpp",
        "C#": "cs", "Kotlin": "kt", "Swift": "swift", "Ruby": "rb",
        "PHP": "php", "Bash": "sh", "SQL": "sql", "R": "r",
        "Lua": "lua", "Haskell": "hs", "Elixir": "ex",
    }
    ext = ext_map.get(language, "txt")
    default = f"output.{ext}"
 
    ans = input(f"Save to file? [{DIM}{default}{RESET}] (leave blank to skip): ").strip()
    if ans.lower() in ("n", "no", "skip"):
        return None
    filename = ans if ans else default
    with open(filename, "w") as f:
        f.write(code)
    print(f"  {GREEN}✓ Saved to {BOLD}{filename}{RESET}")
    return filename
 
 
def main():
    parser = argparse.ArgumentParser(description="AI Code Generator powered by Claude")
    parser.add_argument("prompt", nargs="?", help="What to build (skip for interactive mode)")
    parser.add_argument("--lang", default=None, help="Language (default: Python)")
    parser.add_argument("--save", metavar="FILE", help="Save output to this file")
    parser.add_argument("--ui", action="store_true", help="Launch the desktop UI")
    args = parser.parse_args()

    if args.ui:
        from ash_ui import main as ui_main

        ui_main()
        return
 
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        api_key = input(f"{YELLOW}ANTHROPIC_API_KEY not set. Paste your key: {RESET}").strip()
    if not api_key:
        print(f"{RED}No API key provided. Exiting.{RESET}")
        sys.exit(1)
 
    banner()
 
    language = args.lang or pick_language()
    prompt   = args.prompt or pick_prompt()
 
    if not prompt:
        print(f"{RED}No prompt given. Exiting.{RESET}")
        sys.exit(1)
 
    code = generate(prompt, language, api_key)
 
    if args.save:
        with open(args.save, "w") as f:
            f.write(code)
        print(f"  {GREEN}✓ Saved to {BOLD}{args.save}{RESET}")
    else:
        save_prompt(code, language)
 
    print()
    print(f"{DIM}Run again?  python code_generator.py{RESET}")
    print()
 
 
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{DIM}Cancelled.{RESET}")
