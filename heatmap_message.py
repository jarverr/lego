#!/usr/bin/env python3
import os
import sys
import subprocess
from datetime import datetime, timedelta, date
from pathlib import Path

# 5x7 font (alleen letters die we nodig hebben)
FONT = {
    "A": ["01110","10001","10001","11111","10001","10001","10001"],
    "E": ["11111","10000","10000","11110","10000","10000","11111"],
    "F": ["11111","10000","10000","11110","10000","10000","10000"],
    "H": ["10001","10001","10001","11111","10001","10001","10001"],
    "I": ["11111","00100","00100","00100","00100","00100","11111"],
    "K": ["10001","10010","10100","11000","10100","10010","10001"],
    "L": ["10000","10000","10000","10000","10000","10000","11111"],
    "N": ["10001","11001","10101","10011","10001","10001","10001"],
    "O": ["01110","10001","10001","10001","10001","10001","01110"],
    "P": ["11110","10001","10001","11110","10000","10000","10000"],
    "R": ["11110","10001","10001","11110","10100","10010","10001"],
    "S": ["01111","10000","10000","01110","00001","00001","11110"],
    "T": ["11111","00100","00100","00100","00100","00100","00100"],
    "W": ["10001","10001","10001","10101","10101","11011","10001"],
    " ": ["0","0","0","0","0","0","0"],
}

def render_text(text, spacing=0):
    rows = [""] * 7
    for ch in text:
        if ch not in FONT:
            raise ValueError(f"Unsupported char: {ch}")
        glyph = FONT[ch]
        for i in range(7):
            rows[i] += glyph[i] + ("0" * spacing)
    width = len(rows[0])
    grid = [[c == "1" for c in row] for row in rows]
    return grid, width

def sunday_on_or_before(d):
    # weekday(): Monday=0 ... Sunday=6
    delta = (d.weekday() + 1) % 7
    return d - timedelta(days=delta)

def build_year_grid(year, cols=53):
    jan1 = date(year, 1, 1)
    start = sunday_on_or_before(jan1)
    # 53 weeks to maximize horizontal space (GitHub can show 53)
    grid_dates = [[None for _ in range(cols)] for _ in range(7)]
    for col in range(cols):
        for row in range(7):
            day = start + timedelta(days=col * 7 + row)
            if day.year == year:
                grid_dates[row][col] = day
    return grid_dates

def overlay_message(grid_dates, message, top_row=0, spacing=0):
    msg_grid, width = render_text(message, spacing=spacing)
    cols = len(grid_dates[0])
    if width > cols:
        raise ValueError("Message too long for 52-week grid.")
    left = (cols - width) // 2
    hits = []
    for r in range(7):
        for c in range(width):
            if msg_grid[r][c]:
                row = top_row + r
                col = left + c
                if 0 <= row < 7:
                    day = grid_dates[row][col]
                    if day:
                        hits.append(day)
    return sorted(set(hits))

def git_commit(repo, day, msg):
    env = os.environ.copy()
    stamp = datetime(day.year, day.month, day.day, 12, 0, 0).isoformat()
    env["GIT_AUTHOR_DATE"] = stamp
    env["GIT_COMMITTER_DATE"] = stamp
    # append to a file so every commit changes something
    path = Path(repo) / "heatmap.txt"
    with path.open("a", encoding="utf-8") as f:
        f.write(f"{day.isoformat()} {msg}\n")
    subprocess.run(["git", "add", "heatmap.txt"], cwd=repo, check=True, env=env)
    subprocess.run(["git", "commit", "-m", f"{msg} {day.isoformat()}"], cwd=repo, check=True, env=env)

def main():
    if len(sys.argv) < 2:
        print("Usage: python heatmap_message.py /path/to/repo [--from YEAR]")
        sys.exit(1)

    repo = sys.argv[1]
    start_year = None
    if "--from" in sys.argv:
        idx = sys.argv.index("--from")
        try:
            start_year = int(sys.argv[idx + 1])
        except (IndexError, ValueError):
            print("--from requires a year, e.g. --from 2025")
            sys.exit(1)
    # Configure your messages here
    plan = {
        2024: "SHIP FAST",
        2025: "OPEN TO WORK",
        2026: "LETS TALK",
    }

    for year, msg in plan.items():
        if start_year and year < start_year:
            continue
        grid_dates = build_year_grid(year)
        days = overlay_message(grid_dates, msg.upper(), spacing=0)
        print(f"{year}: {msg} -> {len(days)} commits")
        for day in days:
            git_commit(repo, day, msg)

if __name__ == "__main__":
    main()
