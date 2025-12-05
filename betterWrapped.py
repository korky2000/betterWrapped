#!/usr/bin/env python3
"""
wrapped_from_history.py

Features:
- Loads all Streaming_History_*.json files in current directory
- Interactive CLI (artist/song/album/alltime + month parsing + top N)
- Colored terminal output via rich
- Generates PNG graphs in ./graphs/
- Generates a Vaporwave / Retro Neon "Wrapped" summary PNG via Pillow:
    wrapped_summary_{YEAR}.png
- Commands:
    artist [MONTH] YEAR [N]
    song   [MONTH] YEAR [N]
    album  [MONTH] YEAR [N]
    alltime artist|song|album [N]
    wrapped YEAR [N]              -> creates wrapped_summary_YEAR.png
    generate_graphs [YEAR]        -> generate graphs (all years or single year)
    open <path>                   -> try to open a file with the OS
    help
    exit
"""

import json
import glob
import os
import sys
from collections import Counter
from datetime import datetime

import pandas as pd
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont
from rich import box
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

# ----------------------------
# SETTINGS
# ----------------------------
GRAPH_DIR = "graphs"
WRAPPED_DIR = "wrapped_cards"
DEFAULT_TOP_N = 5

console = Console()

# ----------------------------
# UTIL: File loading
# ----------------------------
def load_history_files():
    files = glob.glob("Streaming_History_*.json")
    all_rows = []
    if not files:
        console.print("[bold red]No Streaming_History_*.json files found in current directory.[/]")
        return all_rows

    for f in sorted(files):
        try:
            with open(f, "r", encoding="utf-8") as infile:
                data = json.load(infile)
                all_rows.extend(data)
            console.print(f"[green]Loaded {len(data)} rows from [bold]{f}[/]")
        except Exception as e:
            console.print(f"[red]Error reading {f}:[/] {e}")
    return all_rows

# ----------------------------
# DATA PREP
# ----------------------------
def prepare_dataframe(rows):
    df = pd.DataFrame(rows)

    needed = [
        "master_metadata_track_name",
        "master_metadata_album_artist_name",
        "master_metadata_album_album_name",
        "ms_played",
        "ts"
    ]
    for col in needed:
        if col not in df.columns:
            df[col] = None

    df["ts"] = pd.to_datetime(df["ts"], errors="coerce")
    df["year"] = df["ts"].dt.year
    df["month"] = df["ts"].dt.month
    df["minutes"] = df["ms_played"].fillna(0) / 60000.0

    df_music = df[df["master_metadata_track_name"].notnull()].copy()
    return df_music

# ----------------------------
# MONTH PARSING
# ----------------------------
MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12
}

def parse_month(token):
    token = token.lower()
    if token.isdigit():
        try:
            m = int(token)
            if 1 <= m <= 12:
                return m
            return None
        except:
            return None
    return MONTH_MAP.get(token)

# ----------------------------
# TEXT MEASUREMENT (Pillow >=10 compatible)
# ----------------------------
def measure_text(draw, text, font):
    # draw is ImageDraw.Draw instance
    # returns (width, height)
    bbox = draw.textbbox((0, 0), text, font=font)
    width = bbox[2] - bbox[0]
    height = bbox[3] - bbox[1]
    return width, height

# ----------------------------
# FONT LOADING
# ----------------------------
def load_font(size=40):
    # Try a few common fonts that might exist on user's system; fallback to default.
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/Library/Fonts/Arial.ttf",
        "C:\\Windows\\Fonts\\Arial.ttf"
    ]
    for p in candidates:
        try:
            if os.path.exists(p):
                return ImageFont.truetype(p, size=size)
        except Exception:
            continue
    # fallback
    return ImageFont.load_default()

# ----------------------------
# SIMPLE ANALYSIS HELPERS
# ----------------------------
def top_n_from_series(series, n=DEFAULT_TOP_N):
    counts = series.value_counts().head(n)
    # return as list of (value, count)
    return list(zip(counts.index.tolist(), counts.tolist()))

def print_top_list(title, items):
    table = Table(show_header=True, header_style="bold magenta", box=box.MINIMAL)
    table.add_column("#", style="dim", width=3)
    table.add_column("Item", overflow="fold")
    table.add_column("Plays", justify="right")
    for i, (item, count) in enumerate(items, start=1):
        table.add_row(str(i), str(item), str(count))
    console.print(Panel(table, title=title, box=box.ROUNDED))

# ----------------------------
# GRAPH GENERATION
# ----------------------------
def ensure_dirs():
    os.makedirs(GRAPH_DIR, exist_ok=True)
    os.makedirs(WRAPPED_DIR, exist_ok=True)

def generate_minutes_per_year(df):
    ensure_dirs()
    s = df.groupby("year")["minutes"].sum().sort_index()
    plt.figure(figsize=(10,5))
    s.plot(marker="o")
    plt.title("Minutes Listened per Year")
    plt.xlabel("Year")
    plt.ylabel("Minutes")
    plt.tight_layout()
    path = os.path.join(GRAPH_DIR, "minutes_per_year.png")
    plt.savefig(path, dpi=300)
    plt.close()
    console.print(f"[bold green]Saved:[/] {path}")

def generate_minutes_per_month_by_year(df, year):
    ensure_dirs()
    dfy = df[df["year"] == year]
    if dfy.empty:
        console.print(f"[yellow]No data for {year}, skipping monthly graph.[/]")
        return
    s = dfy.groupby("month")["minutes"].sum().reindex(range(1,13), fill_value=0)
    plt.figure(figsize=(10,5))
    s.plot(marker="o")
    plt.title(f"Minutes per Month — {year}")
    plt.xlabel("Month")
    plt.ylabel("Minutes")
    plt.tight_layout()
    path = os.path.join(GRAPH_DIR, f"minutes_per_month_{year}.png")
    plt.savefig(path, dpi=300)
    plt.close()
    console.print(f"[bold green]Saved:[/] {path}")

def generate_top_artists_graph(df, year, top_k=10):
    ensure_dirs()
    dfy = df[df["year"] == year]
    if dfy.empty:
        console.print(f"[yellow]No data for {year}, skipping top artists graph.[/]")
        return
    counts = dfy["master_metadata_album_artist_name"].value_counts().head(top_k)[::-1]
    plt.figure(figsize=(8,6))
    counts.plot(kind="barh")
    plt.title(f"Top {top_k} Artists — {year}")
    plt.xlabel("Plays")
    plt.tight_layout()
    path = os.path.join(GRAPH_DIR, f"top_artists_{year}.png")
    plt.savefig(path, dpi=300)
    plt.close()
    console.print(f"[bold green]Saved:[/] {path}")

def generate_graphs(df, specific_year=None):
    ensure_dirs()
    # Minutes per year always
    generate_minutes_per_year(df)

    years = sorted(df["year"].dropna().unique().astype(int).tolist())
    if specific_year:
        if specific_year not in years:
            console.print(f"[red]No data for year {specific_year}.[/]")
            return
        generate_minutes_per_month_by_year(df, specific_year)
        generate_top_artists_graph(df, specific_year)
    else:
        for y in years:
            generate_minutes_per_month_by_year(df, y)
            generate_top_artists_graph(df, y)
    console.print("[bold cyan]Graph generation complete.[/]")

# ----------------------------
# WRAPPED CARD (PIL) — Vaporwave / Retro Neon
# ----------------------------
def draw_vaporwave_gradient(draw, w, h):
    # create a vertical gradient with multiple stops for retro neon vibe
    top_color = (255, 125, 210)   # pink
    mid_color = (120, 24, 210)    # deep purple
    bot_color = (0, 255, 220)     # teal
    for y in range(h):
        t = y / (h - 1)
        if t < 0.5:
            tt = t / 0.5
            r = int(top_color[0]*(1-tt) + mid_color[0]*tt)
            g = int(top_color[1]*(1-tt) + mid_color[1]*tt)
            b = int(top_color[2]*(1-tt) + mid_color[2]*tt)
        else:
            tt = (t - 0.5) / 0.5
            r = int(mid_color[0]*(1-tt) + bot_color[0]*tt)
            g = int(mid_color[1]*(1-tt) + bot_color[1]*tt)
            b = int(mid_color[2]*(1-tt) + bot_color[2]*tt)
        draw.line([(0,y),(w,y)], fill=(r,g,b))

def make_wrapped_card(df, year, top_n=DEFAULT_TOP_N):
    ensure_dirs()
    dfy = df[df["year"] == year]
    if dfy.empty:
        console.print(f"[red]No data for {year} — cannot create wrapped card.[/]")
        return None

    total_minutes = int(dfy["minutes"].sum())

    top_artists = top_n_from_series(dfy["master_metadata_album_artist_name"], top_n)
    top_songs = top_n_from_series(dfy["master_metadata_track_name"], top_n)
    top_albums = top_n_from_series(dfy["master_metadata_album_album_name"], top_n)

    # Card size
    W, H = 1400, 800
    img = Image.new("RGBA", (W, H), color=(0,0,0,255))
    draw = ImageDraw.Draw(img)

    # Background gradient
    draw_vaporwave_gradient(draw, W, H)

    # Add geometric shapes: a neon sun (circle) and horizontal glare
    sun_center = (W - 300, 200)
    sun_radius = 110
    # draw sun (Pillow doesn't support alpha fill well on RGB; use overlay)
    overlay = Image.new("RGBA", (W, H), (0,0,0,0))
    o_draw = ImageDraw.Draw(overlay)
    o_draw.ellipse([sun_center[0]-sun_radius, sun_center[1]-sun_radius,
                    sun_center[0]+sun_radius, sun_center[1]+sun_radius],
                   fill=(255,230,120,200))
    for i in range(8):
        o_draw.line([(sun_center[0]-sun_radius-20, sun_center[1]-i*6),
                     (sun_center[0]+sun_radius+20, sun_center[1]-i*6)], fill=(255,200,140,120), width=2)
    img = Image.alpha_composite(img.convert("RGBA"), overlay)

    # Recreate draw on final image
    draw = ImageDraw.Draw(img)

    # Fonts
    big_font = load_font(64)
    med_font = load_font(36)
    small_font = load_font(20)
    center_font = load_font(56)

    # Year header
    header_text = f"{year} — Wrapped"
    w_text, h_text = measure_text(draw, header_text, big_font)
    draw.text((60, 40), header_text, font=big_font, fill=(255,255,255,255))

    # summary box background (semi-transparent rectangle)
    box_x, box_y, box_w, box_h = 60, 140, 660, 600
    box_overlay = Image.new("RGBA", (box_w, box_h), (20, 20, 20, 200))
    img.paste(box_overlay, (box_x, box_y), box_overlay)
    draw = ImageDraw.Draw(img)

    # Top artist / song / album text
    y_cursor = box_y + 30
    draw.text((box_x + 20, y_cursor), f"Total minutes listened: {total_minutes}", font=med_font, fill=(255,255,255,255))
    y_cursor += 60

    def draw_list(title, items, offset_y):
        draw.text((box_x + 20, offset_y), title, font=med_font, fill=(255,255,255,255))
        oy = offset_y + 40
        for i, (name, count) in enumerate(items, start=1):
            display = (name[:60] + "...") if len(str(name)) > 60 else str(name)
            draw.text((box_x + 30, oy), f"{i}. {display} ({count})", font=small_font, fill=(230,230,230,255))
            oy += 30
        return oy

    y_after_artists = draw_list("Top Artists", top_artists, y_cursor)
    y_after_songs = draw_list("Top Songs", top_songs, y_after_artists + 20)
    draw_list("Top Albums", top_albums, y_after_songs + 20)

    # Add a large centerpiece: top artist name stylized
    if top_artists:
        top_artist_name = top_artists[0][0]
        center_x = box_x + box_w + 40
        center_y = 220
        # glow by drawing shifted blurred-looking text (simple layered offset)
        for i, alpha in zip(range(8, 0, -1), [30,40,60,80,100,140,200,255]):
            offset = i
            draw.text((center_x - offset, center_y - offset), top_artist_name, font=center_font, fill=(10,10,40,alpha))
        draw.text((center_x, center_y), top_artist_name, font=center_font, fill=(255,255,255,255))

    # Small footer
    footer = "Generated with your Spotify Streaming History • Vaporwave Wrapped"
    draw.text((60, H - 50), footer, font=small_font, fill=(240,240,240,255))

    filename = os.path.join(WRAPPED_DIR, f"wrapped_summary_{year}.png")
    # Convert to RGB for compatibility with viewers that dislike RGBA PNGs
    rgb_img = img.convert("RGB")
    rgb_img.save(filename, dpi=(300,300))
    console.print(f"[bold green]Saved wrapped card:[/] {filename}")
    return filename

# ----------------------------
# OS opener helper
# ----------------------------
def open_file_with_default(path):
    try:
        if sys.platform == "darwin":
            os.system(f"open \"{path}\"")
        elif sys.platform.startswith("linux"):
            os.system(f"xdg-open \"{path}\" &>/dev/null")
        elif sys.platform.startswith("win"):
            os.system(f"start \"\" \"{path}\"")
        else:
            console.print(f"[yellow]Can't auto-open on unknown platform; file saved at {path}[/]")
    except Exception as e:
        console.print(f"[red]Could not open file: {e}[/]")

# ----------------------------
# CLI + COMMANDS
# ----------------------------
def show_help():
    console.print(Panel.fit(
        """[bold magenta]Commands[/]

[cyan]YEAR:[/]
  artist [YEAR] [N]    → Top N artists in YEAR (default 5)
  song   [YEAR] [N]    → Top N songs in YEAR
  album  [YEAR] [N]    → Top N albums in YEAR

[cyan]MONTH + YEAR:[/]
  artist [MONTH] [YEAR] [N]
  song   [MONTH] [YEAR] [N]
  album  [MONTH] [YEAR] [N]
  (MONTH can be 8, Aug, or August)

[cyan]ALL-TIME:[/]
  alltime artist|song|album [N]

[cyan]WRAPPED + GRAPHS:[/]
  wrapped [YEAR] [N]         → Generate wrapped PNG (Vaporwave) for YEAR and print top N lists
  generate_graphs [YEAR?]   → Save graphs to ./graphs/ (all years or single YEAR)

[cyan]OTHER:[/]
  open <path>   → Try to open a file (mac: open, linux: xdg-open)
  help
  exit
""",
        title="Spotify CLI - Vaporwave Wrapped",
        border_style="magenta"))

def command_loop(df):
    show_help()
    while True:
        try:
            raw = console.input("\n[bold cyan]Command > [/]").strip()
        except (KeyboardInterrupt, EOFError):
            console.print("\n[bold yellow]Exiting...[/]")
            break

        if not raw:
            continue

        parts = raw.strip().split()
        key = parts[0].lower()

        if key == "exit":
            console.print("[bold green]Goodbye![/]")
            break
        if key == "help":
            show_help()
            continue

        # open file
        if key == "open":
            if len(parts) < 2:
                console.print("[red]Usage: open <path>[/]")
                continue
            path = " ".join(parts[1:])
            if not os.path.exists(path):
                console.print(f"[red]File not found: {path}[/]")
                continue
            open_file_with_default(path)
            continue

        # generate_graphs
        if key == "generate_graphs":
            if len(parts) == 2 and parts[1].isdigit():
                y = int(parts[1])
                generate_graphs(df, specific_year=y)
            else:
                generate_graphs(df)
            continue

        # wrapped
        if key == "wrapped":
            if len(parts) < 2 or not parts[1].isdigit():
                console.print("[red]Usage: wrapped YEAR [N][/]")
                continue
            year = int(parts[1])
            n = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else DEFAULT_TOP_N
            path = make_wrapped_card(df, year, top_n=n)
            if path:
                dfy = df[df["year"] == year]
                console.print(f"\n[bold magenta]Top {n} Artists in {year}[/]")
                print_top_list(f"Top {n} Artists — {year}", top_n_from_series(dfy["master_metadata_album_artist_name"], n))
                console.print(f"\n[bold magenta]Top {n} Songs in {year}[/]")
                print_top_list(f"Top {n} Songs — {year}", top_n_from_series(dfy["master_metadata_track_name"], n))
                console.print(f"\n[bold magenta]Top {n} Albums in {year}[/]")
                print_top_list(f"Top {n} Albums — {year}", top_n_from_series(dfy["master_metadata_album_album_name"], n))
                open_file_with_default(path)
            continue

        # alltime
        if key == "alltime":
            if len(parts) < 2:
                console.print("[red]Usage: alltime artist|song|album [N][/]")
                continue
            mode = parts[1].lower()
            n = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else DEFAULT_TOP_N
            col = {
                "artist": "master_metadata_album_artist_name",
                "song": "master_metadata_track_name",
                "album": "master_metadata_album_album_name"
            }.get(mode)
            if not col:
                console.print("[red]Unknown alltime category.[/]")
                continue
            items = top_n_from_series(df[col], n)
            print_top_list(f"All-time Top {n} {mode.title()}", items)
            continue

        # artist/song/album (year or month+year)
        if key in ("artist", "song", "album"):
            mode = key
            # possible forms:
            # 1) command YEAR [N]
            # 2) command MONTH YEAR [N]
            if len(parts) >= 2 and parts[1].isdigit():
                year = int(parts[1])
                n = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else DEFAULT_TOP_N
                dfy = df[df["year"] == year]
                if dfy.empty:
                    console.print(f"[yellow]No data for {year}[/]")
                    continue
                col = {
                    "artist": "master_metadata_album_artist_name",
                    "song": "master_metadata_track_name",
                    "album": "master_metadata_album_album_name"
                }[mode]
                items = top_n_from_series(dfy[col], n)
                print_top_list(f"Top {n} {mode.title()} in {year}", items)
                continue

            # month name provided
            if len(parts) >= 3:
                m = parse_month(parts[1])
                if m is None:
                    console.print("[red]Invalid month. Use 8 or Aug or August.[/]")
                    continue
                if not parts[2].isdigit():
                    console.print("[red]Invalid year.[/]")
                    continue
                year = int(parts[2])
                n = int(parts[3]) if len(parts) >= 4 and parts[3].isdigit() else DEFAULT_TOP_N
                dfmy = df[(df["year"] == year) & (df["month"] == m)]
                if dfmy.empty:
                    console.print(f"[yellow]No data for {parts[1]} {year}[/]")
                    continue
                col = {
                    "artist": "master_metadata_album_artist_name",
                    "song": "master_metadata_track_name",
                    "album": "master_metadata_album_album_name"
                }[mode]
                items = top_n_from_series(dfmy[col], n)
                print_top_list(f"Top {n} {mode.title()} in {parts[1]} {year}", items)
                continue

            console.print("[red]Invalid command format. Type help for examples.[/]")
            continue

        console.print("[red]Unknown command. Type 'help' to see options.[/]")

# ----------------------------
# MAIN
# ----------------------------
def main():
    rows = load_history_files()
    if not rows:
        return
    df = prepare_dataframe(rows)
    years_present = sorted(df['year'].dropna().unique().astype(int).tolist())
    console.print(Panel(f"[bold white]Total music plays loaded: [green]{len(df)}[/]\nYears present: [cyan]{years_present}[/]",
                        title="Data Loaded", border_style="bright_magenta"))
    # generate default graphs once on startup
    console.print("[cyan]Generating default graphs (minutes per year + per-month + top artists per year)...[/]")
    generate_graphs(df)
    command_loop(df)

if __name__ == "__main__":
    main()
