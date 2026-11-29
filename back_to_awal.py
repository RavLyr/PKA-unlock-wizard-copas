#!/usr/bin/env python3
"""Kembalikan Locking Tree dan atribut ACTIVITY asli ke file hasil kerja.

Pemakaian:
    python back_to_awal.py original.pka hasil_kerja.pka
    python back_to_awal.py original.pka hasil_kerja.pka final.pka

Setelah file dimasukkan, script menanyakan sisa waktu:
  1. ambil dari sesi terakhir (file hasil kerja)
  2. atur manual dalam menit

Yang dikembalikan:
  - seluruh blok <LOCKINGTREE> dari file asli
  - tag pembuka <ACTIVITY ...> dari file asli (PASS, VALUE, COUNTDOWNMS)

Yang dipertahankan:
  - tiga blok network, scoring tree, instruksi, dan feedback dari file kerja
"""
import argparse
import importlib.util
import math
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "pka_bypass", os.path.join(BASE, "pka-bypass.py")
)
pb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pb)


def load(path):
    with open(path, "rb") as f:
        return pb._decrypt_pka(f.read())


def save(path, xml):
    with open(path, "wb") as f:
        f.write(pb._encrypt_pka(xml))


def replace_match(xml, pattern, replacement, label):
    m = re.search(pattern, xml, re.S)
    if not m:
        raise SystemExit(f"[-] {label} tidak ditemukan.")
    return xml[: m.start()] + replacement + xml[m.end() :]


def countdown_left(activity):
    m = re.search(rb'COUNTDOWNLEFT="(\d+)"', activity)
    if not m:
        raise SystemExit("[-] Atribut COUNTDOWNLEFT tidak ditemukan di <ACTIVITY>.")
    return int(m.group(1))


def replace_countdown_left(activity, remaining_ms):
    if not re.search(rb'COUNTDOWNLEFT="\d+"', activity):
        raise SystemExit("[-] Atribut COUNTDOWNLEFT tidak ditemukan di <ACTIVITY>.")

    activity = re.sub(
        rb'COUNTDOWNLEFT="\d+"',
        b'COUNTDOWNLEFT="%d"' % remaining_ms,
        activity,
    )
    activity = re.sub(
        rb'COUNTDOWN_EXPIRED="\d+"',
        b'COUNTDOWN_EXPIRED="0"',
        activity,
    )
    return activity


def countdown_total(activity):
    m = re.search(rb'COUNTDOWNMS="(\d+)"', activity)
    return int(m.group(1)) if m else None


def minutes_to_ms(minutes, total_ms):
    if not math.isfinite(minutes) or minutes <= 0:
        raise ValueError("Sisa waktu harus berupa angka lebih dari 0 menit.")

    remaining_ms = int(round(minutes * 60000))
    if total_ms and remaining_ms > total_ms:
        raise ValueError(
            f"Sisa waktu {minutes:g} menit melebihi durasi total "
            f"{total_ms / 60000:g} menit."
        )
    return remaining_ms


def ask(prompt):
    try:
        return input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        raise SystemExit("[-] Dibatalkan.")


def format_duration(ms):
    total_seconds = ms // 1000
    minutes, seconds = divmod(total_seconds, 60)
    return f"{minutes} menit {seconds} detik"


def ask_remaining_time(latest_ms, total_ms):
    print()
    print("Sisa waktu:")
    print(f"  1. Ambil dari sesi terakhir ({format_duration(latest_ms)})")
    batas = f", maksimal {total_ms / 60000:g} menit" if total_ms else ""
    print(f"  2. Atur manual (menit{batas})")

    while True:
        choice = ask("Pilih [1/2]: ").strip()
        if choice == "1":
            return latest_ms, f"diambil dari sesi terakhir: {format_duration(latest_ms)}"
        if choice == "2":
            while True:
                raw = ask("Sisa waktu (menit): ").strip()
                try:
                    minutes = float(raw)
                except ValueError:
                    print("[-] Masukkan angka yang valid, contoh: 10 atau 10.5.")
                    continue
                try:
                    remaining_ms = minutes_to_ms(minutes, total_ms)
                except ValueError as exc:
                    print(f"[-] {exc}")
                    continue
                return remaining_ms, f"diatur manual: {minutes:g} menit"
        print("[-] Pilihan tidak valid. Masukkan 1 atau 2.")


def main():
    ap = argparse.ArgumentParser(
        description="Kembalikan setting asli ke file .pka hasil kerja."
    )
    ap.add_argument("original", help="file .pka asli yang belum dimodifikasi")
    ap.add_argument("completed", help="file .pka hasil kerja (copas terbuka)")
    ap.add_argument(
        "output",
        nargs="?",
        help="file .pka final (default: <completed>_final.pka)",
    )
    args = ap.parse_args()

    for path in (args.original, args.completed):
        if not os.path.isfile(path):
            raise SystemExit(f"[-] File tidak ditemukan: {path}")

    if args.output is None:
        root, _ = os.path.splitext(args.completed)
        args.output = root + "_final.pka"

    orig = load(args.original)
    work = load(args.completed)

    orig_lock = re.search(rb"<LOCKINGTREE\b.*?</LOCKINGTREE>", orig, re.S)
    if not orig_lock:
        raise SystemExit("[-] <LOCKINGTREE> tidak ditemukan di file asli.")

    orig_act = re.search(rb"<ACTIVITY\b[^>]*>", orig)
    if not orig_act:
        raise SystemExit("[-] Tag <ACTIVITY> tidak ditemukan di file asli.")

    work_act = re.search(rb"<ACTIVITY\b[^>]*>", work)
    if not work_act:
        raise SystemExit("[-] Tag <ACTIVITY> tidak ditemukan di file hasil kerja.")

    print(f"[*] File asli   : {args.original}")
    print(f"[*] Hasil kerja : {args.completed}")
    print(f"[*] File final  : {args.output}")

    latest_ms = countdown_left(work_act.group(0))
    total_ms = countdown_total(orig_act.group(0))
    remaining_ms, timer_info = ask_remaining_time(latest_ms, total_ms)

    work = replace_match(
        work,
        rb"<LOCKINGTREE\b.*?</LOCKINGTREE>",
        orig_lock.group(0),
        "<LOCKINGTREE>",
    )

    activity = replace_countdown_left(orig_act.group(0), remaining_ms)
    work = replace_match(
        work,
        rb"<ACTIVITY\b[^>]*>",
        activity,
        "<ACTIVITY>",
    )

    save(args.output, work)

    print(f"[+] Setting asli dikembalikan: {args.output}")
    print("[*] Locking Tree, PASS, dan VALUE sama dengan file asli.")
    print(f"[*] Sisa waktu {timer_info}.")
    print("[*] Network hasil kerja tetap ada. Buka file final di PT untuk memeriksa.")


if __name__ == "__main__":
    main()
