import json
from datetime import date, timedelta, datetime

DATA_FILE = "data.json"

# Kurs USD ke IDR (update sesuai kurs terkini)
USD_TO_IDR = 15500.0

# Simpan saldo sebagai float untuk mendukung desimal (contoh: 1000.50)
saldo = 0.0
# Batas pengeluaran mingguan (dalam rupiah)
weekly_limit = 0.0
# Pengeluaran kumulatif untuk minggu berjalan
weekly_spent = 0.0
# Tanggal awal minggu yang sedang dilacak (YYYY-MM-DD)
week_start = None
# History transaksi: list of {'tipe': 'pemasukan'|'pengeluaran', 'jumlah': float, 'tanggal': 'YYYY-MM-DD', 'keterangan': str}
transactions = []


def format_rupiah(amount):
    """Format angka menjadi bentuk rupiah Indonesia, contoh: 1000 -> 'Rp1.000,00'"""
    amount = round(float(amount), 2)
    s = f"{amount:,.2f}"  # menghasilkan '1,000.00'
    # Tukar pemisah ribuan dan desimal menjadi format Indonesia
    s = s.replace(',', 'X').replace('.', ',').replace('X', '.')
    return f"Rp{s}"


def format_usd(amount):
    """Format angka menjadi bentuk USD, contoh: 1000 -> '$1,000.00'"""
    amount = round(float(amount), 2)
    return f"${amount:,.2f}"


def convert_to_usd(amount_idr):
    """Konversi rupiah ke USD"""
    return amount_idr / USD_TO_IDR


def alert_box(title, message, alert_type="warning"):
    """
    Menampilkan alert sederhana dengan emoji dan kalimat.
    alert_type: 'warning' (kuning), 'danger' (merah), 'success' (hijau)
    """
    color_codes = {
        'warning': '\033[93m',    # Kuning
        'danger': '\033[91m',     # Merah
        'success': '\033[92m'     # Hijau
    }
    reset = '\033[0m'
    
    color = color_codes.get(alert_type, color_codes['warning'])
    print(f"\n{color}{title}\n{message}{reset}\n")


def get_week_start_for(d: date) -> date:
    """Kembalikan tanggal hari Senin pada minggu yang sama dengan d."""
    return d - timedelta(days=d.weekday())


def format_date_id(d: date) -> str:
    """Format tanggal ke bahasa Indonesia, contoh: 02 Februari 2026"""
    months = ["Januari", "Februari", "Maret", "April", "Mei", "Juni",
              "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    return f"{d.day:02d} {months[d.month - 1]} {d.year}"


def format_date_iso(iso_str: str) -> str:
    if not iso_str:
        return ""
    try:
        d = datetime.strptime(iso_str, "%Y-%m-%d").date()
        return format_date_id(d)
    except Exception:
        return iso_str


def get_status_indicator(percentage: float) -> str:
    """
    Menampilkan status indicator dengan warna dan format CAPSLOCK.
    - 0-25%: AMAN (Biru)
    - 25-50%: NORMAL (Hijau)
    - 50-75%: HATI-HATI (Kuning)
    - 75-100%: BERBAHAYA (Merah)
    """
    if percentage <= 25:
        color = '\033[94m'  # Biru
        status = "🟦 AMAN"
    elif percentage <= 50:
        color = '\033[92m'  # Hijau
        status = "🟩 NORMAL"
    elif percentage <= 75:
        color = '\033[93m'  # Kuning
        status = "🟨 HATI-HATI"
    else:
        color = '\033[91m'  # Merah
        status = "🟥 BERBAHAYA"
    
    reset = '\033[0m'
    return f"{color}{status}{reset}"


def progress_bar(used, limit, width=30):
    """
    Buat progress bar dengan gradient warna berdasarkan persentase.
    - 0-25%: Biru (aman)
    - 25-50%: Hijau (normal)
    - 50-75%: Kuning (hati-hati)
    - 75-100%: Merah (berbahaya)
    Used: jumlah yang sudah dipakai
    Limit: batas total
    width: lebar bar dalam karakter
    """
    if limit <= 0:
        return "[Bar tidak tersedia - batas belum diatur]"
    
    percentage = min(100, max(0, (used / limit) * 100))
    filled = int((percentage / 100) * width)
    empty = width - filled
    
    # Tentukan warna berdasarkan persentase
    if percentage <= 25:
        color = '\033[94m'  # Biru
        status = "Aman"
    elif percentage <= 50:
        color = '\033[92m'  # Hijau
        status = "Normal"
    elif percentage <= 75:
        color = '\033[93m'  # Kuning
        status = "Hati-hati"
    else:
        color = '\033[91m'  # Merah
        status = "Berbahaya"
    
    reset = '\033[0m'
    bar = f"{color}{'█' * filled}{reset}{'░' * empty}"
    
    return f"{bar} {percentage:.1f}% ({status})"


def ensure_week():
    """Reset weekly_spent jika pindah minggu (dan perbarui week_start)."""
    global weekly_spent, week_start
    today = date.today()
    current_start = get_week_start_for(today)
    current_iso = current_start.isoformat()
    if week_start != current_iso:
        weekly_spent = 0.0
        week_start = current_iso
        save_data()


def load_data():
    global saldo, weekly_limit, weekly_spent, week_start, transactions
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            saldo = float(data.get('saldo', 0.0))
            weekly_limit = float(data.get('weekly_limit', 0.0))
            weekly_spent = float(data.get('weekly_spent', 0.0))
            week_start = data.get('week_start')
            transactions = data.get('transactions', [])
    except FileNotFoundError:
        saldo = 0.0
        weekly_limit = 0.0
        weekly_spent = 0.0
        week_start = None
        transactions = []
    except (ValueError, json.JSONDecodeError):
        print("File data rusak. Menggunakan nilai default.")
        saldo = 0.0
        weekly_limit = 0.0
        weekly_spent = 0.0
        week_start = None
        transactions = []
    # Pastikan minggu yang sedang dilacak up-to-date
    ensure_week()


def save_data():
    try:
        with open(DATA_FILE, 'w', encoding='utf-8') as f:
            json.dump({
                'saldo': saldo,
                'weekly_limit': weekly_limit,
                'weekly_spent': weekly_spent,
                'week_start': week_start,
                'transactions': transactions
            }, f, indent=2)
    except Exception as e:
        print(f"Gagal menyimpan data: {e}")


def tambah_pemasukan():
    global saldo, transactions
    try:
        raw = input("Masukkan jumlah pemasukan: ").strip()
        # Normalisasi input: terima '1.000,50' atau '1000.50' atau '1000'
        if '.' in raw and ',' in raw:
            raw = raw.replace('.', '').replace(',', '.')
        elif ',' in raw and '.' not in raw:
            raw = raw.replace(',', '.')
        jumlah = float(raw)
        if jumlah <= 0:
            print("Jumlah harus lebih dari 0.")
            return
    except ValueError:
        print("Input tidak valid. Masukkan angka (contoh: 1000 atau 1.000,00).")
        return
    saldo += jumlah
    # Catat transaksi
    transactions.append({
        'tipe': 'pemasukan',
        'jumlah': jumlah,
        'tanggal': date.today().isoformat(),
        'keterangan': 'Pemasukan'
    })
    save_data()
    print(f"Berhasil menambahkan pemasukan sebesar {format_rupiah(jumlah)}. Saldo sekarang: {format_rupiah(saldo)}")


def tambah_pengeluaran():
    global saldo, weekly_spent, transactions
    # Pastikan minggu yang dilacak masih relevan
    ensure_week()
    try:
        raw = input("Masukkan jumlah pengeluaran: ").strip()
        if '.' in raw and ',' in raw:
            raw = raw.replace('.', '').replace(',', '.')
        elif ',' in raw and '.' not in raw:
            raw = raw.replace(',', '.')
        jumlah = float(raw)
        if jumlah <= 0:
            print("Jumlah harus lebih dari 0.")
            return
    except ValueError:
        print("Input tidak valid. Masukkan angka (contoh: 1000 atau 1.000,00).")
        return
    if jumlah > saldo:
        print(f"Saldo tidak cukup. Saldo saat ini: {format_rupiah(saldo)}")
        return
    # Periksa batas mingguan jika diatur
    if weekly_limit > 0 and (weekly_spent + jumlah) > weekly_limit:
        sisa = weekly_limit - weekly_spent
        alert_box("⚠️  BATAS PENGELUARAN AKAN TERLAMPAUI", f"Sisa kuota: {format_rupiah(max(0, sisa))}", "danger")
        return
    saldo -= jumlah
    weekly_spent += jumlah
    # Catat transaksi
    transactions.append({
        'tipe': 'pengeluaran',
        'jumlah': jumlah,
        'tanggal': date.today().isoformat(),
        'keterangan': 'Pengeluaran'
    })
    save_data()
    print(f"Berhasil menambahkan pengeluaran sebesar {format_rupiah(jumlah)}. Saldo sekarang: {format_rupiah(saldo)}")


def set_batas_mingguan():
    global weekly_limit
    try:
        raw = input("Masukkan batas pengeluaran mingguan: ").strip()
        if '.' in raw and ',' in raw:
            raw = raw.replace('.', '').replace(',', '.')
        elif ',' in raw and '.' not in raw:
            raw = raw.replace(',', '.')
        jumlah = float(raw)
        if jumlah < 0:
            print("Batas tidak boleh negatif.")
            return
    except ValueError:
        print("Input tidak valid. Masukkan angka (contoh: 1000000 atau 1.000.000,00).")
        return
    weekly_limit = jumlah
    save_data()
    print(f"Batas pengeluaran mingguan diatur menjadi {format_rupiah(weekly_limit)}")


def lihat_laporan():
    """Menampilkan laporan rekap pemasukan dan pengeluaran."""
    print("\n" + "═"*50)
    print("LAPORAN PEMASUKAN DAN PENGELUARAN".center(50))
    print(f"Tanggal: {format_date_id(date.today())}".center(50))
    print("═"*50)
    
    if not transactions:
        print("Belum ada transaksi yang tercatat.")
        print("═"*50 + "\n")
        return
    
    total_pemasukan = 0.0
    total_pengeluaran = 0.0
    
    print("\nDaftar Transaksi:")
    print("─"*50)
    print(f"{'Tanggal':<12} {'Tipe':<15} {'Jumlah':>15}")
    print("─"*50)
    
    for trans in transactions:
        tipe = trans['tipe'].capitalize()
        jumlah = trans['jumlah']
        tanggal = trans['tanggal']
        tanggal_display = format_date_iso(tanggal)
        
        if trans['tipe'] == 'pemasukan':
            total_pemasukan += jumlah
            icon = "+ 💵"
            amount_color = '\033[92m'  # Hijau
        else:
            total_pengeluaran += jumlah
            icon = "- 📋"
            amount_color = '\033[91m'  # Merah
        reset = '\033[0m'
        colored_amount = f"{amount_color}{format_rupiah(jumlah)}{reset}"
        
        print(f"{tanggal_display:<12} {icon} {tipe:<10} {colored_amount:>15}")
    
    print("─"*50)
    green = '\033[92m'
    red = '\033[91m'
    reset = '\033[0m'
    print(f"{'TOTAL PEMASUKAN':<27} {green}{format_rupiah(total_pemasukan):>15}{reset}")
    print(f"{'TOTAL PENGELUARAN':<27} {red}{format_rupiah(total_pengeluaran):>15}{reset}")
    net = total_pemasukan - total_pengeluaran
    if net >= 0:
        print(f"{'NET (Sisa)':<27} {green}{format_rupiah(net):>15}{reset} ✓")
    else:
        print(f"{'NET (Kurang)':<27} {red}{format_rupiah(abs(net)):>15}{reset} ✗")

    print("═"*50 + "\n")


def lihat_status_pengeluaran():
    """Menampilkan status pengeluaran mingguan dengan bar visual."""
    ensure_week()
    print("\n" + "═"*50)
    print("STATUS PENGELUARAN MINGGUAN".center(50))
    print(f"Tanggal: {format_date_id(date.today())}".center(50))
    print("═"*50)
    if week_start:
        start_date = datetime.strptime(week_start, "%Y-%m-%d").date()
        end_date = start_date + timedelta(days=6)
        print(f"Periode: {format_date_id(start_date)} - {format_date_id(end_date)}")
    else:
        print("Periode: Belum ditentukan")
    print("─"*50)
    if weekly_limit > 0:
        sisa = max(0.0, weekly_limit - weekly_spent)
        print(f"Sisa kuota: {format_rupiah(sisa)}")
        print("\nProgress:")
        print(progress_bar(weekly_spent, weekly_limit))
        percentage = min(100, (weekly_spent / weekly_limit) * 100)
        print(f"Status: {get_status_indicator(percentage)}")
        if percentage >= 100:
            alert_box("🛑 BATAS PENGELUARAN SUDAH TERLAMPAUI!", f"Jumlah terlampaui: {format_rupiah(weekly_spent - weekly_limit)}", "danger")
        elif percentage >= 90:
            alert_box("⚠️  KUOTA HAMPIR HABIS!", f"Sisa kuota: {format_rupiah(sisa)}", "warning")
    else:
        print("⚠️  Batas pengeluaran mingguan belum diatur.")
        print("Silakan atur batas terlebih dahulu di menu 4.")
    print("═"*50 + "\n")


def lihat_saldo():
    # Pastikan minggu yang dilacak up-to-date
    ensure_week()
    saldo_usd = convert_to_usd(saldo)
    weekly_spent_usd = convert_to_usd(weekly_spent)
    weekly_limit_usd = convert_to_usd(weekly_limit)
    
    print("═"*50)
    print("SALDO SAAT INI".center(50))
    print(f"Tanggal: {format_date_id(date.today())}".center(50))
    print("═"*50)
    print(f"Saldo: {format_rupiah(saldo)} ({format_usd(saldo_usd)})")
    print("─"*50)
    # Tampilkan rentang minggu (Senin - Minggu)
    if week_start:
        start_date = datetime.strptime(week_start, "%Y-%m-%d").date()
        end_date = start_date + timedelta(days=6)
        print(f"Minggu: {format_date_id(start_date)} s.d. {format_date_id(end_date)}")
    else:
        print("Minggu: Belum ditentukan")
    print(f"Pengeluaran minggu ini: {format_rupiah(weekly_spent)} ({format_usd(weekly_spent_usd)})")
    if weekly_limit > 0:
        sisa = max(0.0, weekly_limit - weekly_spent)
        sisa_usd = convert_to_usd(sisa)
        print(f"Batas minggu ini: {format_rupiah(weekly_limit)} ({format_usd(weekly_limit_usd)}) | Sisa: {format_rupiah(sisa)} ({format_usd(sisa_usd)})")
        print("Status pengeluaran:")
        print(progress_bar(weekly_spent, weekly_limit))
    else:
        print("Batas minggu ini: Belum diatur")
    print("═"*50)


def generate_weekly_chart():
    """Generate and save a weekly chart (PNG) comparing income and expenses per day."""
    ensure_week()
    if not week_start:
        print("Periode minggu belum diatur. Silakan set batas atau mulai transaksi untuk menetapkan minggu.")
        return
    start_date = datetime.strptime(week_start, "%Y-%m-%d").date()
    days = [start_date + timedelta(days=i) for i in range(7)]
    income = [0.0] * 7
    expense = [0.0] * 7

    for trans in transactions:
        try:
            tdate = datetime.strptime(trans['tanggal'], "%Y-%m-%d").date()
        except Exception:
            continue
        if start_date <= tdate <= start_date + timedelta(days=6):
            idx = (tdate - start_date).days
            if trans.get('tipe') == 'pemasukan':
                income[idx] += trans.get('jumlah', 0)
            else:
                expense[idx] += trans.get('jumlah', 0)

    # Try to import matplotlib (installed earlier). Use non-interactive backend.
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except Exception:
        print("Paket 'matplotlib' belum terpasang. Silakan instal paket dengan 'pip install matplotlib'.")
        return

    ind_labels = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min']
    x = list(range(len(days)))
    width = 0.35
    fig, ax = plt.subplots(figsize=(8, 4))

    ax.bar([i - width/2 for i in x], income, width=width, color='#2ecc71', label='Pemasukan')
    ax.bar([i + width/2 for i in x], expense, width=width, color='#e74c3c', label='Pengeluaran')

    ax.set_xticks(x)
    ax.set_xticklabels(ind_labels)
    ax.set_ylabel('Jumlah (Rp)')
    ax.set_title(f'Pemasukan & Pengeluaran Mingguan\n{format_date_id(start_date)} - {format_date_id(start_date + timedelta(days=6))}')
    ax.legend()

    # Add labels for bars
    for i in x:
        if income[i] > 0:
            ax.text(i - width/2, income[i], format_rupiah(income[i]), ha='center', va='bottom', fontsize=8)
        if expense[i] > 0:
            ax.text(i + width/2, expense[i], format_rupiah(expense[i]), ha='center', va='bottom', fontsize=8)

    plt.tight_layout()
    out = 'weekly_chart.png'
    plt.savefig(out)
    plt.close(fig)
    print(f"Grafik mingguan disimpan sebagai '{out}'")


def menu():
    print("═" * 50)
    print("APLIKASI PENGELOLA UANG SAKU".center(50))
    print(f"Tanggal: {format_date_id(date.today())}".center(50))
    print("═" * 50)
    print("1. 💵  TAMBAH PEMASUKAN")
    print("2. 📋  TAMBAH PENGELUARAN")
    print("3. 💳  LIHAT SALDO")
    print("4. 📌  SET BATAS PENGELUARAN MINGGUAN")
    print("5. 📊  STATUS PENGELUARAN MINGGUAN")
    print("6. 📈  LAPORAN PEMASUKAN & PENGELUARAN")
    print("7. 🚪  KELUAR")
    print("8. 🖼️  LIHAT GRAFIK PENGELUARAN DAN PEMASUKKAN")
    print("═" * 50)
    print()

# Muat data saat program mulai
load_data()

while True:
    menu()
    pilihan = input("Pilih menu (masukkan angka) → ")

    if pilihan == "1":
        tambah_pemasukan()
    elif pilihan == "2":
        tambah_pengeluaran()
    elif pilihan == "3":
        lihat_saldo()
    elif pilihan == "4":
        set_batas_mingguan()
    elif pilihan == "5":
        lihat_status_pengeluaran()
    elif pilihan == "6":
        lihat_laporan()
    elif pilihan == "8":
        generate_weekly_chart()
    elif pilihan == "7":
        print("Terima kasih!")
        break
    else:
        print("Pilihan tidak valid")