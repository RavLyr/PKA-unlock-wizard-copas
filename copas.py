#!/usr/bin/env python3
"""Buka lock Copy and Paste pada file .pka tanpa Activity Wizard.

Pemakaian:
    python copas.py file.pka
    python copas.py file.pka hasil.pka

Script ini hanya mengubah <LOCKINGTREE>: master switch dimatikan, node
Copy and Paste dibuka, dan node Export/Import IOS Config dibuka di setiap
device. Network, scoring tree, dan instruksi tidak disentuh.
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


def unlock(xml):
    n_device = len(
        re.findall(
            rb'<NODE on="yes">\s*<ID>Export/Import IOS Config</ID>', xml
        )
    )
    n_global = len(
        re.findall(
            rb'<NODE on="yes">\s*<ID>Export/Import IOS Configs</ID>', xml
        )
    )

    xml, n1 = re.subn(
        rb'<LOCKINGTREE enabled="(?:yes|no)">',
        b'<LOCKINGTREE enabled="no">',
        xml,
        count=1,
    )
    xml, n2 = re.subn(
        rb'<NODE on="(?:yes|no)">(\s*<ID>Copy and Paste</ID>)',
        rb'<NODE on="no">\1',
        xml,
        count=1,
    )
    xml, n3 = re.subn(
        rb'<NODE on="yes">(\s*<ID>Export/Import IOS Configs?</ID>)',
        rb'<NODE on="no">\1',
        xml,
    )

    if not n1:
        raise SystemExit("[-] <LOCKINGTREE> tidak ditemukan di file ini.")
    if not n2:
        raise SystemExit("[-] Node <ID>Copy and Paste</ID> tidak ditemukan.")

    return xml, n_device, n_global, n3


def main():
    ap = argparse.ArgumentParser(
        description="Buka lock Copy and Paste pada .pka tanpa Activity Wizard."
    )
    ap.add_argument("input", help="file .pka sumber")
    ap.add_argument(
        "output",
        nargs="?",
        help="file .pka hasil (default: <input>_copas.pka)"
    )
    args = ap.parse_args()

    if not os.path.isfile(args.input):
        raise SystemExit(f"[-] File tidak ditemukan: {args.input}")

    if args.output is None:
        root, _ = os.path.splitext(args.input)
        args.output = root + "_copas.pka"

    xml = load(args.input)
    xml, n_device, n_global, n_total = unlock(xml)
    save(args.output, xml)

    print(f"[+] Copy and Paste dibuka: {args.output}")
    print(
        f"[+] Export/Import IOS Config dibuka: {n_device} device"
        + (f" + {n_global} global" if n_global else "")
        + f" (total {n_total} node)"
    )
    print("[*] Buka file itu di Packet Tracer, kerjakan lab, lalu simpan sebagai file baru.")
    print("[*] Sebelum dikumpulkan, jalankan back_to_awal.py.")


if __name__ == "__main__":
    main()
