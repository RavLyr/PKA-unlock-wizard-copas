# PKA unlock wizard copas

Membuka lock Copy and Paste dan Export/Import IOS Config pada file aktivitas Packet Tracer tanpa Activity Wizard, lalu mengembalikan setting lock ke kondisi asli sebelum file dikumpulkan.

## Isi repo

| Berkas | Fungsi |
|---|---|
| `copas.py` | membuka lock pada salinan file `.pka` |
| `back_to_awal.py` | mengembalikan Locking Tree dan tag `<ACTIVITY>` dari file asli |
| `pka-bypass.py` | mesin dekripsi dan enkripsi container PKA |

`pka-bypass.py` harus ada di folder yang sama karena kedua script mengimpornya sebagai library.

## Kebutuhan

- Python 3.8 atau lebih baru
- Cisco Packet Tracer 8.x atau 9.x
- file `.pka` yang mau dikerjakan

Tidak ada paket Python tambahan. Semua kriptografi ada di `pka-bypass.py`.

## Cara pakai

### 1. Buka lock

```bash
python3 copas.py "<your pka files>" kerja.pka
```

Ganti `<your pka files>` dengan nama file `.pka` kamu. Script menulis file baru `kerja.pka` dan tidak menyentuh file asli. Kalau argumen output tidak diisi, nama defaultnya `<input>_copas.pka`.

Contoh output:

```
[+] Copy and Paste dibuka: kerja.pka
[+] Export/Import IOS Config dibuka: <n> device + <n> global (total <n> node)
```

### 2. Kerjakan lab

Buka `kerja.pka` di Packet Tracer. Copy and Paste, Export/Import IOS Config, dan menu lain yang sebelumnya terkunci sudah bisa dipakai.

Simpan hasil kerja lewat **File > Save As** ke nama lain, misalnya `kerja_selesai.pka`. Jangan menimpa file asli.

### 3. Kembalikan setting asli

```bash
# sisa waktu ikut sesi terakhir
python3 back_to_awal.py "<your pka files>" kerja_selesai.pka kumpul.pka

# atur sisa waktu manual, misalnya 10 menit
python3 back_to_awal.py "<your pka files>" kerja_selesai.pka kumpul.pka 10
```

Urutan argumen: file asli, hasil kerja, file final, lalu sisa waktu dalam menit (opsional). Nama default file final adalah `<completed>_final.pka`. Kalau argumen menit tidak diisi, sisa waktu diambil dari file hasil kerja (sesi terakhir), bukan dari file asli.

`kumpul.pka` yang dikumpulkan. Network di dalamnya hasil kerja kamu, tetapi Locking Tree, password aktivitas, dan salt sudah sama persis dengan file asli. Sisa waktu mengikuti sesi terakhir, atau nilai yang kamu isi kalau argumen `MENIT` dipakai.

## Yang diubah

`copas.py` hanya menyentuh `<LOCKINGTREE>`:

- `<LOCKINGTREE enabled="yes">` menjadi `enabled="no"`
- node `<ID>Copy and Paste</ID>` menjadi `on="no"`
- semua node `<ID>Export/Import IOS Config</ID>` di tiap device dan `<ID>Export/Import IOS Configs</ID>` global menjadi `on="no"`

`back_to_awal.py` mengambil dua bagian dari file asli:

- seluruh blok `<LOCKINGTREE> ... </LOCKINGTREE>`
- tag pembuka `<ACTIVITY ...>`, termasuk `PASS`, `VALUE`, `COUNTDOWNMS`, `TIMERTYPE`, dan `ELAPSED`

Nilai `COUNTDOWNLEFT` (sisa waktu) diambil dari file hasil kerja (sesi terakhir). Kalau argumen `MENIT` diisi, nilainya diganti menjadi `MENIT × 60000` milidetik. `COUNTDOWNMS` (durasi total) tetap mengikuti file asli.

Sisanya diambil dari file kerja: tiga blok network, scoring tree, instruksi, feedback, dan posisi device.

## Yang tidak diubah

- network dan konfigurasi device
- scoring tree dan bobot penilaian
- instruksi, feedback, dan teks aktivitas
- file asli, karena semua output ditulis ke file baru

## Catatan

- Jangan buka file di Activity Wizard. Wizard menulis ulang Locking Tree saat menyimpan, dan lock bisa aktif kembali atau proses save gagal.
- Setelah `back_to_awal.py`, jangan save lagi dari Packet Tracer. Buka `kumpul.pka` untuk memeriksa, lalu tutup tanpa menyimpan.
- Kalau countdown aktivitas sudah habis, Packet Tracer masih bisa menolak save walaupun lock tree dimatikan. `copas.py` tidak mengubah timer.
- `__pycache__` muncul setiap script dijalankan karena `pka-bypass.py` diimpor. Folder itu sudah masuk `.gitignore`.
- Simpan cadangan file asli sebelum mulai.

## Kredit

Implementasi Twofish di `pka-bypass.py` mengacu pada implementasi Bjorn Edstrom.
