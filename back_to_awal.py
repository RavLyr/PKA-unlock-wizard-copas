#!/usr/bin/env python3
"""Kembalikan Locking Tree dan atribut ACTIVITY asli ke file hasil kerja.

Pemakaian:
    python back_to_awal.py original.pka hasil_kerja.pka
    python back_to_awal.py original.pka hasil_kerja.pka final.pka

Yang dikembalikan:
  - seluruh blok <LOCKINGTREE> dari file asli
  - tag pembuka <ACTIVITY ...> dari file asli (PASS, VALUE, timer)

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
    work = replace_match(
        work,
        rb"<LOCKINGTREE\b.*?</LOCKINGTREE>",
        orig_lock.group(0),
        "<LOCKINGTREE>",
    )

    orig_act = re.search(rb"<ACTIVITY\b[^>]*>", orig)
    if not orig_act:
        raise SystemExit("[-] Tag <ACTIVITY> tidak ditemukan di file asli.")
    work = replace_match(
        work,
        rb"<ACTIVITY\b[^>]*>",
        orig_act.group(0),
        "<ACTIVITY>",
    )

    save(args.output, work)

    print(f"[+] Setting asli dikembalikan: {args.output}")
    print("[*] Locking Tree, PASS, VALUE, dan timer sekarang sama dengan file asli.")
    print("[*] Network hasil kerja tetap ada. Buka file final di PT untuk memeriksa.")


if __name__ == "__main__":
    main()
