#!/usr/bin/env python3
"""Kembalikan Locking Tree dan atribut ACTIVITY asli ke file hasil kerja.

Pemakaian:
    python back_to_awal.py original.pka hasil_kerja.pka
    python back_to_awal.py original.pka hasil_kerja.pka final.pka
    python back_to_awal.py original.pka hasil_kerja.pka final.pka 10

Sisa waktu:
  - tanpa argumen MENIT : diambil dari file hasil kerja (sesi terakhir)
  - dengan argumen MENIT : diatur manual, misalnya 10 untuk 10 menit

Yang dikembalikan:
  - seluruh blok <LOCKINGTREE> dari file asli
  - tag pembuka <ACTIVITY ...> dari file asli (PASS, VALUE, COUNTDOWNMS)

Yang dipertahankan:
  - tiga blok network, scoring tree, instruksi, dan feedback dari file kerja
"""
import argparse
import importlib.util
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


def set_remaining_time(activity, minutes):
    if minutes <= 0:
        raise SystemExit("[-] Sisa waktu harus lebih dari 0 menit.")

    remaining_ms = int(round(minutes * 60000))

    total = re.search(rb'COUNTDOWNMS="(\d+)"', activity)
    if total:
        total_ms = int(total.group(1))
        if total_ms and remaining_ms > total_ms:
            raise SystemExit(
                f"[-] Sisa waktu {minutes:g} menit melebihi durasi total "
                f"{total_ms / 60000:g} menit."
            )

    return replace_countdown_left(activity, remaining_ms), remaining_ms


def format_duration(ms):
    total_seconds = ms // 1000
    minutes, seconds = divmod(total_seconds, 60)
    return f"{minutes} menit {seconds} detik"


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
    ap.add_argument(
        "sisa_menit",
        nargs="?",
        type=float,
        metavar="MENIT",
        help="sisa waktu aktivitas dalam menit (opsional, contoh: 10)",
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
    work = replace_match(
        work,
        rb"<LOCKINGTREE\b.*?</LOCKINGTREE>",
        orig_lock.group(0),
        "<LOCKINGTREE>",
    )

    orig_act = re.search(rb"<ACTIVITY\b[^>]*>", orig)
    if not orig_act:
        raise SystemExit("[-] Tag <ACTIVITY> tidak ditemukan di file asli.")

    work_act = re.search(rb"<ACTIVITY\b[^>]*>", work)
    if not work_act:
        raise SystemExit("[-] Tag <ACTIVITY> tidak ditemukan di file hasil kerja.")

    activity = orig_act.group(0)
    if args.sisa_menit is not None:
        activity, remaining_ms = set_remaining_time(activity, args.sisa_menit)
        timer_info = f"diatur manual: {args.sisa_menit:g} menit"
    else:
        remaining_ms = countdown_left(work_act.group(0))
        activity = replace_countdown_left(activity, remaining_ms)
        timer_info = f"diambil dari sesi terakhir: {format_duration(remaining_ms)}"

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
