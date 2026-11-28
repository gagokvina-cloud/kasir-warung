# main.py - Aplikasi Kasir Warung Android (Kivy)
# Python 3.10.11 | Kivy 2.3.0 | pyjnius | p4a develop branch

import os
import json
import copy
import socket
import urllib.parse
import webbrowser
import datetime

from kivy.app import App
from kivy.utils import platform, get_color_from_hex
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import ScreenManager, Screen
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.checkbox import CheckBox
from kivy.uix.popup import Popup

# ---------- Android Native API ----------
ANDROID_BT_AVAILABLE = False
ANDROID_SDK_INT = 0
if platform == "android":
    try:
        from jnius import autoclass
        from android.permissions import request_permissions, Permission
        BuildVersion = autoclass("android.os.Build$VERSION")
        ANDROID_SDK_INT = int(BuildVersion.SDK_INT)
        BluetoothAdapter = autoclass("android.bluetooth.BluetoothAdapter")
        UUID = autoclass("java.util.UUID")
        ANDROID_BT_AVAILABLE = True
    except Exception:
        ANDROID_BT_AVAILABLE = False

# ---------- Warna Tema ----------
C_PRIMARY = get_color_from_hex("#2c3e50")
C_AKSEN = get_color_from_hex("#3498db")
C_SUKSES = get_color_from_hex("#27ae60")
C_BATAL = get_color_from_hex("#e74c3c")
C_WARNING = get_color_from_hex("#f39c12")
C_ORANGE = get_color_from_hex("#e67e22")
C_WA = get_color_from_hex("#128C7E")
C_PURPLE = get_color_from_hex("#8e44ad")
C_WHITE = (1, 1, 1, 1)

SPP_UUID = "00001101-0000-1000-8000-00805F9B34FB"

# ---------- Data Awal ----------
DATA_AWAL = {
    "users": {
        "owner": {"password": "owner", "role": "owner", "nama": "Owner Warung"},
        "chief": {"password": "chief", "role": "chief", "nama": "Chief Warung"},
        "coba":  {"password": "1234", "role": "kasir", "nama": "Kasir Coba"}
    },
    "roles": {
        "owner": {"nama": "Owner", "level": 100, "permissions": ["*"]},
        "chief": {"nama": "Chief Warung", "level": 80, "permissions": [
            "edit_struk", "hapus_struk", "laporan", "edit_menu",
            "biaya_ops", "profil_warung", "kelola_pelanggan"
        ]},
        "administrasi": {"nama": "Administrasi", "level": 60, "permissions": [
            "edit_struk", "laporan", "kelola_pelanggan"
        ]},
        "kasir": {"nama": "Kasir", "level": 40, "permissions": ["kelola_pelanggan"]}
    },
    "menu": {
        "1": {"nama": "Nasi Liwet Solo", "harga": 20000, "hpp": 8000, "stok": 30, "kategori": "Makanan"},
        "2": {"nama": "Pempek Palembang", "harga": 25000, "hpp": 10000, "stok": 25, "kategori": "Makanan"},
        "3": {"nama": "Nasi Pecel", "harga": 15000, "hpp": 6000, "stok": 30, "kategori": "Makanan"},
        "4": {"nama": "Es Teh Manis", "harga": 5000, "hpp": 1500, "stok": 50, "kategori": "Minuman"},
        "5": {"nama": "Es Jeruk", "harga": 7000, "hpp": 2000, "stok": 40, "kategori": "Minuman"}
    },
    "customers": {},
    "kategori_menu": ["Makanan", "Minuman", "Snack", "Cemilan"],
    "posisi_duduk": [
        "Take-Away", "Deretan Depan", "Tengah Depan Bar",
        "Depan Band", "Seberang Tenan", "Belakang", "Lesehan"
    ],
    "riwayat_transaksi": [],
    "riwayat_kasir": [],
    "pesanan_belum_bayar": [],
    "profil_toko": {
        "nama": "NASI LIWET PONDOK JATI",
        "alamat": "Jl. Raya Pondok Jati No. 123",
        "kota": "Sidoarjo",
        "telepon": "0812-3456-7890",
        "footer": "Terima Kasih Atas Kunjungan Anda"
    },
    "biaya_operasional": {
        "sewa": 0, "listrik": 0, "air": 0, "gas": 0,
        "karyawan": 0, "transportasi": 0, "lainnya": 0
    },
    "diskon_karyawan_default": 10,
    "pengaturan_printer": {
        "bluetooth_name": "", "bluetooth_mac": "", "bluetooth_channel": 1,
        "lebar_struk": 32, "cutting_paper": True, "cashdrawer": False
    }
}


def get_storage_dir():
    app = App.get_running_app()
    if app and hasattr(app, "user_data_dir") and app.user_data_dir:
        os.makedirs(app.user_data_dir, exist_ok=True)
        return app.user_data_dir
    return os.getcwd()


def simpan_teks_ke_pdf_murni(teks_laporan, path_output):
    lines = teks_laporan.splitlines()
    per_halaman = 48
    halaman_list = [lines[i:i + per_halaman] for i in range(0, max(1, len(lines)), per_halaman)]
    objects = ["1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"]
    page_obj_nums = []
    next_obj = 4
    page_entries = []
    for hal in halaman_list:
        page_num = next_obj
        content_num = next_obj + 1
        next_obj += 2
        page_obj_nums.append(page_num)
        stream_cmds = ["BT", "/F1 10 Tf", "40 790 Td", "14 TL"]
        for idx, baris in enumerate(hal):
            aman = baris.encode("latin-1", errors="replace").decode("latin-1")
            aman = aman.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            stream_cmds.append(f"({'(' if idx==0 else 'T* ('}{aman}) Tj")
        stream_cmds.append("ET")
        stream_data = "\n".join(stream_cmds)
        page_entries.append((
            page_num,
            f"{page_num} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_num} 0 R >>\nendobj\n",
            content_num,
            f"{content_num} 0 obj\n<< /Length {len(stream_data)} >>\nstream\n{stream_data}\nendstream\nendobj\n"
        ))
    kids_str = " ".join(f"{n} 0 R" for n in page_obj_nums)
    objects.append(f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_nums)} >>\nendobj\n")
    objects.append("3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>\nendobj\n")
    for _, p_str, _, c_str in page_entries:
        objects.append(p_str)
        objects.append(c_str)
    pdf_bytes = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj_str in objects:
        offsets.append(len(pdf_bytes))
        pdf_bytes.extend(obj_str.encode("latin-1"))
    xref_pos = len(pdf_bytes)
    pdf_bytes.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    pdf_bytes.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf_bytes.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    pdf_bytes.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1"))
    with open(path_output, "wb") as f:
        f.write(pdf_bytes)


def normalisasi_no_wa(nomor):
    digits = "".join(ch for ch in str(nomor) if ch.isdigit())
    if not digits:
        return ""
    if digits.startswith("0"):
        return "62" + digits[1:]
    if digits.startswith("8"):
        return "62" + digits
    return digits


def kirim_struk_whatsapp(no_wa, teks_struk):
    wa_num = normalisasi_no_wa(no_wa)
    if not wa_num:
        tampilkan_pesan("No. WA Kosong", "Masukkan No. WhatsApp customer terlebih dahulu!")
        return
    encoded = urllib.parse.quote(teks_struk)
    url = f"https://wa.me/{wa_num}?text={encoded}"
    try:
        webbrowser.open(url)
    except Exception as e:
        tampilkan_pesan("Gagal Membuka WA", f"Pastikan WhatsApp terinstal:\n{e}")


def catat_audit(role, username, aksi, detail=""):
    waktu = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    baris = f"[{waktu}] [{role}/{username}] {aksi}: {detail}\n" if detail else f"[{waktu}] [{role}/{username}] {aksi}\n"
    try:
        path_audit = os.path.join(get_storage_dir(), "audit_role.log")
        with open(path_audit, "a", encoding="utf-8") as f:
            f.write(baris)
    except Exception:
        pass


def tampilkan_pesan(judul, pesan):
    box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
    scroll = ScrollView(size_hint=(1, 1))
    lbl = Label(text=pesan, size_hint_y=None, halign="left", valign="top",
                color=C_WHITE, font_size=dp(14))
    lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val, None)))
    lbl.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1]))
    scroll.add_widget(lbl)
    box.add_widget(scroll)
    btn = Button(text="OK", size_hint_y=None, height=dp(42),
                 background_color=C_AKSEN, bold=True)
    popup = Popup(title=judul, content=box, size_hint=(0.88, 0.55))
    btn.bind(on_release=popup.dismiss)
    box.add_widget(btn)
    popup.open()


def user_punya_izin(app, permission):
    if not app or not getattr(app, "role_aktif", None):
        return False
    roles = app.db.get("roles", {})
    role_name = app.role_aktif
    if role_name not in roles:
        return role_name == "owner"
    perms = roles[role_name].get("permissions", [])
    return "*" in perms or permission in perms


def migrasi_database(app):
    if "roles" not in app.db:
        app.db["roles"] = copy.deepcopy(DATA_AWAL["roles"])
        app.simpan_database()


# ---------- Bluetooth Manager ----------
class BluetoothPrinterManager:
    def __init__(self):
        self.bt_socket = None
        self.out_stream = None
        self.connected_mac = None
        self._izin_sudah_diminta = False

    def minta_izin(self):
        if self._izin_sudah_diminta:
            return
        if platform == "android" and ANDROID_BT_AVAILABLE:
            try:
                if ANDROID_SDK_INT >= 31:
                    request_permissions([
                        "android.permission.BLUETOOTH_SCAN",
                        "android.permission.BLUETOOTH_CONNECT",
                        "android.permission.ACCESS_FINE_LOCATION",
                    ])
                else:
                    request_permissions([
                        Permission.BLUETOOTH,
                        Permission.BLUETOOTH_ADMIN,
                        Permission.ACCESS_FINE_LOCATION,
                        Permission.WRITE_EXTERNAL_STORAGE,
                        Permission.READ_EXTERNAL_STORAGE,
                    ])
                self._izin_sudah_diminta = True
            except Exception:
                pass

    def scan_paired_devices(self):
        devices = []
        if platform == "android" and ANDROID_BT_AVAILABLE:
            try:
                adapter = BluetoothAdapter.getDefaultAdapter()
                if adapter is None or not adapter.isEnabled():
                    return []
                paired = adapter.getBondedDevices().toArray()
                for dev in paired:
                    nama = dev.getName() or "Printer BT"
                    mac = dev.getAddress()
                    devices.append((nama, mac))
            except Exception:
                pass
        return devices

    def is_connected(self):
        if self.bt_socket is not None:
            try:
                if hasattr(self.bt_socket, "isConnected"):
                    return self.bt_socket.isConnected()
                return True
            except Exception:
                return False
        return False

    def disconnect(self):
        try:
            if self.out_stream:
                self.out_stream.close()
            if self.bt_socket:
                self.bt_socket.close()
        except Exception:
            pass
        self.out_stream = None
        self.bt_socket = None
        self.connected_mac = None

    def connect(self, mac, channel=1):
        if not mac:
            return False, "MAC Address printer belum dipilih."
        if self.is_connected() and self.connected_mac == mac:
            return True, "Sudah terhubung"
        self.disconnect()
        if platform == "android" and ANDROID_BT_AVAILABLE:
            try:
                adapter = BluetoothAdapter.getDefaultAdapter()
                if adapter is None:
                    return False, "Perangkat tidak mendukung Bluetooth."
                if not adapter.isEnabled():
                    return False, "Bluetooth HP mati! Nyalakan Bluetooth."
                adapter.cancelDiscovery()
                device = adapter.getRemoteDevice(mac)
                uuid_obj = UUID.fromString(SPP_UUID)
                try:
                    sock = device.createRfcommSocketToServiceRecord(uuid_obj)
                    sock.connect()
                except Exception:
                    create_method = device.getClass().getMethod(
                        "createRfcommSocket", autoclass("java.lang.Integer").TYPE)
                    sock = create_method.invoke(device, int(channel))
                    sock.connect()
                self.bt_socket = sock
                self.out_stream = sock.getOutputStream()
                self.connected_mac = mac
                return True, f"Terhubung ke {device.getName() or mac}"
            except Exception as e:
                self.disconnect()
                return False, f"Gagal koneksi Bluetooth: {e}"
        try:
            sock = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
            sock.settimeout(8)
            sock.connect((mac, int(channel)))
            self.bt_socket = sock
            self.connected_mac = mac
            return True, f"Terhubung ke {mac}"
        except Exception as e:
            self.disconnect()
            return False, f"Gagal koneksi socket: {e}"

    def kirim_data(self, teks, mac, channel=1, cutting=True, cashdrawer=False):
        ok, msg = self.connect(mac, channel)
        if not ok:
            return False, msg
        try:
            payload = bytearray(b"\x1B\x40")
            for line in teks.split("\n"):
                payload.extend((line + "\n").encode("utf-8", errors="replace"))
            if cutting:
                payload.extend(b"\n\n\x1D\x56\x00")
            if cashdrawer:
                payload.extend(b"\x1B\x70\x00\x19\xFA")
            if platform == "android" and self.out_stream is not None:
                self.out_stream.write(bytes(payload))
                self.out_stream.flush()
            else:
                self.bt_socket.send(bytes(payload))
            return True, "Berhasil dicetak!"
        except Exception as e:
            self.disconnect()
            return False, f"Koneksi terputus: {e}"


# ================= LOGIN SCREEN =================
class LoginScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        root = BoxLayout(orientation="vertical", padding=dp(20), spacing=dp(12))
        header = BoxLayout(orientation="vertical", size_hint_y=0.25)
        self.lbl_nama_warung = Label(text="NASI LIWET PONDOK JATI", font_size=dp(22),
                                     bold=True, color=C_WHITE)
        header.add_widget(self.lbl_nama_warung)
        header.add_widget(Label(text="Sistem Kasir Android (Multi-Role)",
                                font_size=dp(14), color=(0.8, 0.8, 0.8, 1)))
        root.add_widget(header)
        form = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=0.6)
        self.inp_user = TextInput(hint_text="Username (owner / chief / coba)",
                                  multiline=False, font_size=dp(16),
                                  size_hint_y=None, height=dp(46))
        self.inp_pass = TextInput(hint_text="Password", password=True,
                                  multiline=False, font_size=dp(16),
                                  size_hint_y=None, height=dp(46))
        self.inp_modal = TextInput(hint_text="Modal Awal Kas (Rp)", text="500000",
                                   input_filter="int", multiline=False,
                                   font_size=dp(16), size_hint_y=None, height=dp(46))
        form.add_widget(Label(text="Username:", size_hint_y=None, height=dp(22), halign="left"))
        form.add_widget(self.inp_user)
        form.add_widget(Label(text="Password:", size_hint_y=None, height=dp(22), halign="left"))
        form.add_widget(self.inp_pass)
        form.add_widget(Label(text="Modal Awal (Shift Baru):", size_hint_y=None,
                              height=dp(22), halign="left"))
        form.add_widget(self.inp_modal)
        btn_login = Button(text="LOGIN MASUK", size_hint_y=None, height=dp(50),
                           background_color=C_SUKSES, bold=True, font_size=dp(16))
        btn_login.bind(on_release=self.proses_login)
        form.add_widget(btn_login)
        btn_ganti_pw = Button(text="Ganti Password", size_hint_y=None, height=dp(40),
                              background_color=C_WARNING, font_size=dp(14))
        btn_ganti_pw.bind(on_release=self.dialog_ganti_password)
        form.add_widget(btn_ganti_pw)
        root.add_widget(form)
        root.add_widget(Label(text="Default: owner/owner | chief/chief | coba/1234",
                              font_size=dp(11), size_hint_y=0.1, color=(0.7, 0.7, 0.7, 1)))
        self.add_widget(root)

    def on_pre_enter(self):
        app = App.get_running_app()
        if app and hasattr(app, "db"):
            self.lbl_nama_warung.text = app.db["profil_toko"].get("nama", "WARUNG")

    def proses_login(self, *args):
        app = App.get_running_app()
        uname = self.inp_user.text.strip()
        pwd = self.inp_pass.text.strip()
        if not uname or not pwd:
            tampilkan_pesan("Peringatan", "Username dan Password wajib diisi!")
            return
        users = app.db.get("users", {})
        if uname not in users:
            catat_audit("unknown", uname, "LOGIN_FAIL", f"user tidak ditemukan: {uname}")
            tampilkan_pesan("Login Gagal", "Username tidak terdaftar!")
            return
        user_data = users[uname]
        role = user_data.get("role", "kasir")
        if user_data.get("password") != pwd:
            catat_audit(role, uname, "LOGIN_FAIL", f"password salah: {uname}")
            tampilkan_pesan("Login Gagal", "Password salah!")
            return
        try:
            modal = int(self.inp_modal.text.strip() or 0)
        except ValueError:
            modal = 0
        app.user_aktif = uname
        app.role_aktif = role
        app.modal_awal = modal
        app.saldo_kas += modal
        app.db["riwayat_kasir"].append({
            "tanggal": datetime.datetime.now().strftime("%d-%m-%Y"),
            "waktu": datetime.datetime.now().strftime("%H:%M:%S"),
            "nama": uname, "role": role, "modal_awal": modal,
            "saldo_kas": app.saldo_kas, "status": "Mulai Shift"
        })
        app.simpan_database()
        catat_audit(role, uname, "LOGIN_OK", f"role={role}")
        app.bt_manager.minta_izin()
        mac = app.db["pengaturan_printer"].get("bluetooth_mac", "")
        if mac:
            app.bt_manager.connect(mac, app.db["pengaturan_printer"].get("bluetooth_channel", 1))
        self.inp_pass.text = ""
        app.root.current = "main"
        app.main_screen.on_enter_session()

    def dialog_ganti_password(self, *args):
        app = App.get_running_app()
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        u_in = TextInput(hint_text="Username", multiline=False, size_hint_y=None, height=dp(42))
        old_in = TextInput(hint_text="Password Lama", password=True,
                           multiline=False, size_hint_y=None, height=dp(42))
        new_in = TextInput(hint_text="Password Baru", password=True,
                           multiline=False, size_hint_y=None, height=dp(42))
        box.add_widget(u_in)
        box.add_widget(old_in)
        box.add_widget(new_in)
        btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        btn_ok = Button(text="Simpan", background_color=C_SUKSES, bold=True)
        btn_batal = Button(text="Batal", background_color=C_BATAL)
        btn_row.add_widget(btn_ok)
        btn_row.add_widget(btn_batal)
        box.add_widget(btn_row)
        popup = Popup(title="Ganti Password", content=box, size_hint=(0.88, 0.52))
        btn_batal.bind(on_release=popup.dismiss)

        def simpan(*_):
            u = u_in.text.strip()
            old_p = old_in.text.strip()
            new_p = new_in.text.strip()
            users = app.db.get("users", {})
            if u not in users or users[u]["password"] != old_p:
                tampilkan_pesan("Error", "Username atau password lama salah!")
                return
            if not new_p:
                tampilkan_pesan("Error", "Password baru tidak boleh kosong!")
                return
            users[u]["password"] = new_p
            app.simpan_database()
            catat_audit(users[u]["role"], u, "PASSWORD_CHANGE", f"user={u}")
            popup.dismiss()
            tampilkan_pesan("Sukses", f"Password untuk '{u}' berhasil diperbarui!")
        btn_ok.bind(on_release=simpan)
        popup.open()


# ================= MAIN SCREEN =================
class MainScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.keranjang = []
        self.meja_val = 0
        self.kategori_aktif = "Semua"
        self.idx_pesanan_ditemukan = -1
        self.paired_map = {}
        self.diskon_manual_val = 0
        self.diskon_karyawan_aktif = False
        self.layout_utama = BoxLayout(orientation="vertical")
        self.lbl_banner_warung = Label(text="NASI LIWET PONDOK JATI", size_hint_y=None,
                                       height=dp(34), bold=True, font_size=dp(17),
                                       color=(1, 0.9, 0.3, 1))
        self.layout_utama.add_widget(self.lbl_banner_warung)
        self.topbar = BoxLayout(size_hint_y=None, height=dp(42),
                                padding=[dp(8), dp(2)], spacing=dp(6))
        self.lbl_status = Label(text="Kasir: -", bold=True, font_size=dp(12), halign="left")
        self.lbl_bt_badge = Label(text="BT: Offline", bold=True, font_size=dp(11),
                                  color=(1, 0.4, 0.4, 1))
        btn_logout = Button(text="Logout", size_hint_x=None, width=dp(68),
                            background_color=C_BATAL, font_size=dp(12), bold=True)
        btn_logout.bind(on_release=self.logout_user)
        self.topbar.add_widget(self.lbl_status)
        self.topbar.add_widget(self.lbl_bt_badge)
        self.topbar.add_widget(btn_logout)
        self.layout_utama.add_widget(self.topbar)
        nav_scroll = ScrollView(size_hint_y=None, height=dp(44), do_scroll_y=False)
        self.nav_bar = BoxLayout(orientation="horizontal", size_hint_x=None,
                                 spacing=dp(4), padding=[dp(4), dp(2)])
        self.nav_bar.bind(minimum_width=self.nav_bar.setter("width"))
        nav_scroll.add_widget(self.nav_bar)
        self.layout_utama.add_widget(nav_scroll)
        self.area_konten = BoxLayout(orientation="vertical", padding=dp(6))
        self.layout_utama.add_widget(self.area_konten)
        self.add_widget(self.layout_utama)

    def refresh_nama_warung_display(self):
        app = App.get_running_app()
        nama_baru = app.db["profil_toko"].get("nama", "WARUNG")
        self.lbl_banner_warung.text = nama_baru.upper()
        app.login_screen.lbl_nama_warung.text = nama_baru.upper()
        app.title = nama_baru

    def update_bt_badge(self):
        app = App.get_running_app()
        cfg = app.db["pengaturan_printer"]
        if app.bt_manager.is_connected():
            nama = cfg.get("bluetooth_name") or cfg.get("bluetooth_mac")
            self.lbl_bt_badge.text = f"BT: {nama[:12]}"
            self.lbl_bt_badge.color = (0.3, 1, 0.4, 1)
        elif cfg.get("bluetooth_mac"):
            self.lbl_bt_badge.text = "BT: Siap (Auto)"
            self.lbl_bt_badge.color = (1, 0.85, 0.2, 1)
        else:
            self.lbl_bt_badge.text = "BT: Belum Set"
            self.lbl_bt_badge.color = (1, 0.4, 0.4, 1)

    def on_enter_session(self):
        app = App.get_running_app()
        migrasi_database(app)
        self.refresh_nama_warung_display()
        self.lbl_status.text = f"{app.user_aktif} ({app.role_aktif.upper()}) | Rp {app.saldo_kas:,}"
        self.update_bt_badge()
        self.bangun_navigasi()
        self.tampilkan_kasir(buka_popup_menu=True)

    def bangun_navigasi(self):
        app = App.get_running_app()
        self.nav_bar.clear_widgets()
        menus = [
            ("Kasir", lambda: self.tampilkan_kasir(buka_popup_menu=True)),
            ("Pelanggan", self.tampilkan_pelanggan),
            ("Printer BT", self.tampilkan_printer),
        ]
        if user_punya_izin(app, "edit_struk") or user_punya_izin(app, "hapus_struk"):
            menus.append(("Edit Struk", self.tampilkan_edit_struk))
        if user_punya_izin(app, "kelola_role"):
            menus.append(("Kelola Role", self.tampilkan_manajemen_role))
        if app.role_aktif == "owner" or user_punya_izin(app, "edit_menu"):
            menus.append(("Edit Menu", self.tampilkan_edit_menu))
        if user_punya_izin(app, "profil_warung"):
            menus.append(("Profil Warung", self.tampilkan_profil_warung))
        if user_punya_izin(app, "biaya_ops"):
            menus.append(("Biaya Ops", self.tampilkan_promosi_ops))
        if user_punya_izin(app, "laporan"):
            menus.append(("Laporan", lambda: self.tampilkan_laporan(buka_popup_periode=True)))
        if app.role_aktif == "owner":
            menus.append(("User & Role", self.tampilkan_manajemen_user))
        for label, callback in menus:
            btn = Button(text=label, size_hint_x=None, width=dp(118),
                         background_color=C_AKSEN, font_size=dp(12), bold=True)
            btn.bind(on_release=lambda inst, cb=callback: cb())
            self.nav_bar.add_widget(btn)

    def logout_user(self, *args):
        app = App.get_running_app()
        app.bt_manager.disconnect()
        catat_audit(app.role_aktif, app.user_aktif, "LOGOUT", f"saldo_akhir={app.saldo_kas}")
        app.db["riwayat_kasir"].append({
            "tanggal": datetime.datetime.now().strftime("%d-%m-%Y"),
            "waktu": datetime.datetime.now().strftime("%H:%M:%S"),
            "nama": app.user_aktif, "role": app.role_aktif,
            "saldo_akhir": app.saldo_kas, "status": "Logout"
        })
        app.user_aktif = None
        app.role_aktif = None
        app.simpan_database()
        app.root.current = "login"

    # ---------- KASIR ----------
    def tampilkan_kasir(self, buka_popup_menu=False):
        app = App.get_running_app()
        self.area_konten.clear_widgets()
        main_scroll = ScrollView()
        container = BoxLayout(orientation="vertical", size_hint_y=None,
                              spacing=dp(7), padding=dp(4))
        container.bind(minimum_height=container.setter("height"))
        row_cust = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(4))
        self.inp_cust_nama = TextInput(hint_text="Nama Customer (opsional)",
                                        multiline=False, font_size=dp(13))
        self.inp_cust_wa = TextInput(hint_text="No. WA (08xx)", input_filter="int",
                                      multiline=False, font_size=dp(13))
        btn_pilih_cust = Button(text="DB WA", size_hint_x=None, width=dp(62),
                                background_color=C_WA, bold=True, font_size=dp(12))
        btn_pilih_cust.bind(on_release=self.dialog_pilih_customer)
        row_cust.add_widget(self.inp_cust_nama)
        row_cust.add_widget(self.inp_cust_wa)
        row_cust.add_widget(btn_pilih_cust)
        container.add_widget(row_cust)
        row_psn = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
        self.inp_cari_psn = TextInput(hint_text="Cari nama pesanan pending...",
                                       multiline=False, font_size=dp(13))
        btn_cari_psn = Button(text="Muat", size_hint_x=None, width=dp(58),
                              background_color=C_AKSEN, font_size=dp(12))
        btn_cari_psn.bind(on_release=self.muat_pesanan_pending)
        self.btn_list_psn = Button(text=f"Pending ({len(app.db['pesanan_belum_bayar'])})",
                                    size_hint_x=None, width=dp(92),
                                    background_color=C_ORANGE, font_size=dp(12))
        self.btn_list_psn.bind(on_release=self.lihat_semua_pending)
        row_psn.add_widget(self.inp_cari_psn)
        row_psn.add_widget(btn_cari_psn)
        row_psn.add_widget(self.btn_list_psn)
        container.add_widget(row_psn)
        row_meja = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
        btn_min_meja = Button(text="-", size_hint_x=None, width=dp(36),
                              background_color=C_WARNING, bold=True)
        self.lbl_meja = Label(text=f"Meja: {self.meja_val}",
                               size_hint_x=None, width=dp(72), bold=True)
        btn_plus_meja = Button(text="+", size_hint_x=None, width=dp(36),
                                background_color=C_SUKSES, bold=True)
        btn_min_meja.bind(on_release=lambda *_: self.ubah_meja(-1))
        btn_plus_meja.bind(on_release=lambda *_: self.ubah_meja(1))
        self.spn_posisi = Spinner(text=app.db["posisi_duduk"][0],
                                   values=app.db["posisi_duduk"], font_size=dp(13))
        row_meja.add_widget(btn_min_meja)
        row_meja.add_widget(self.lbl_meja)
        row_meja.add_widget(btn_plus_meja)
        row_meja.add_widget(self.spn_posisi)
        container.add_widget(row_meja)
        btn_buka_menu = Button(text="+ PILIH MENU / TAMBAH ITEM (POP-UP MENU)",
                                size_hint_y=None, height=dp(46),
                                background_color=C_PRIMARY, bold=True, font_size=dp(14))
        btn_buka_menu.bind(on_release=lambda *_: self.popup_pilih_menu())
        container.add_widget(btn_buka_menu)
        container.add_widget(Label(text="KERANJANG BELANJA", bold=True,
                                    size_hint_y=None, height=dp(26), font_size=dp(14)))
        self.box_keranjang = BoxLayout(orientation="vertical", size_hint_y=None,
                                        spacing=dp(4))
        self.box_keranjang.bind(minimum_height=self.box_keranjang.setter("height"))
        container.add_widget(self.box_keranjang)
        row_disk = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        self.btn_diskon_pop = Button(text="ATUR DISKON (POP-UP)", size_hint_x=0.48,
                                      background_color=C_PURPLE, bold=True, font_size=dp(12))
        self.btn_diskon_pop.bind(on_release=self.buka_popup_diskon)
        self.lbl_info_diskon = Label(text="Diskon: Rp 0", size_hint_x=0.52,
                                      font_size=dp(12.5), bold=True, color=(1, 0.85, 0.3, 1))
        row_disk.add_widget(self.btn_diskon_pop)
        row_disk.add_widget(self.lbl_info_diskon)
        container.add_widget(row_disk)
        self.lbl_total = Label(text="TOTAL: Rp 0", font_size=dp(19), bold=True,
                                color=(0.2, 0.9, 0.4, 1),
                                size_hint_y=None, height=dp(38))
        container.add_widget(self.lbl_total)
        row_aksi = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(5))
        btn_bayar = Button(text="BAYAR", background_color=C_SUKSES, bold=True, font_size=dp(14))
        btn_bayar.bind(on_release=self.buka_popup_pembayaran)
        btn_prev = Button(text="PREVIEW", size_hint_x=None, width=dp(76),
                           background_color=C_AKSEN, bold=True, font_size=dp(12))
        btn_prev.bind(on_release=self.preview_keranjang_sekarang)
        btn_simpan_psn = Button(text="PENDING", size_hint_x=None, width=dp(76),
                                 background_color=C_ORANGE, bold=True, font_size=dp(12))
        btn_simpan_psn.bind(on_release=self.simpan_pending)
        btn_reset = Button(text="RESET", size_hint_x=None, width=dp(62),
                            background_color=C_BATAL, font_size=dp(12))
        btn_reset.bind(on_release=lambda *_: self.reset_transaksi())
        row_aksi.add_widget(btn_bayar)
        row_aksi.add_widget(btn_prev)
        row_aksi.add_widget(btn_simpan_psn)
        row_aksi.add_widget(btn_reset)
        container.add_widget(row_aksi)
        main_scroll.add_widget(container)
        self.area_konten.add_widget(main_scroll)
        self.refresh_keranjang()
        if buka_popup_menu:
            self.popup_pilih_menu()

    def buka_popup_diskon(self, *args):
        app = App.get_running_app()
        subtotal = sum(i["subtotal"] for i in self.keranjang)
        persen_karyawan = app.db.get("diskon_karyawan_default", 10)
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        box.add_widget(Label(text=f"Subtotal Keranjang: Rp {subtotal:,}",
                              font_size=dp(16), bold=True, color=(0.3, 0.9, 1, 1),
                              size_hint_y=None, height=dp(30)))
        box.add_widget(Label(text="Masukkan Diskon Manual (Rp):",
                              size_hint_y=None, height=dp(22), halign="left", font_size=dp(13)))
        inp_disk_pop = TextInput(text=str(self.diskon_manual_val), hint_text="Contoh: 5000",
                                  input_filter="int", multiline=False,
                                  font_size=dp(18), size_hint_y=None, height=dp(46))
        box.add_widget(inp_disk_pop)
        row_quick_d = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(5))
        for lbl_q, val_q in [("Rp 0", 0), ("2.000", 2000), ("5.000", 5000), ("10.000", 10000)]:
            bq = Button(text=lbl_q, background_color=C_PRIMARY, font_size=dp(12), bold=True)
            bq.bind(on_release=lambda inst, v=val_q: setattr(inp_disk_pop, "text", str(v)))
            row_quick_d.add_widget(bq)
        box.add_widget(row_quick_d)
        row_kary = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        chk_kary_pop = CheckBox(active=self.diskon_karyawan_aktif,
                                 size_hint_x=None, width=dp(40))
        lbl_kary_pop = Label(text=f"Aktifkan Diskon Karyawan ({persen_karyawan}%)",
                              font_size=dp(13.5), bold=True, halign="left")
        row_kary.add_widget(chk_kary_pop)
        row_kary.add_widget(lbl_kary_pop)
        box.add_widget(row_kary)
        lbl_preview_disk = Label(text="", font_size=dp(15), bold=True,
                                  color=(0.2, 0.95, 0.45, 1), halign="center",
                                  size_hint_y=None, height=dp(54))
        box.add_widget(lbl_preview_disk)

        def update_preview_diskon(*_):
            try:
                d_man = int(inp_disk_pop.text.strip() or 0)
            except ValueError:
                d_man = 0
            d_kar = int(subtotal * (persen_karyawan / 100)) if chk_kary_pop.active else 0
            tot_d = min(subtotal, d_man + d_kar)
            tot_akhir = max(0, subtotal - tot_d)
            lbl_preview_disk.text = (f"Total Potongan: Rp {tot_d:,}\n"
                                     f"Total Akhir Bayar: Rp {tot_akhir:,}")
        inp_disk_pop.bind(text=update_preview_diskon)
        chk_kary_pop.bind(active=update_preview_diskon)
        update_preview_diskon()
        row_btn = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        btn_terapkan = Button(text="TERAPKAN DISKON", background_color=C_SUKSES,
                              bold=True, font_size=dp(13))
        btn_batal = Button(text="Batal", size_hint_x=None, width=dp(85),
                            background_color=C_BATAL, font_size=dp(13))
        row_btn.add_widget(btn_terapkan)
        row_btn.add_widget(btn_batal)
        box.add_widget(row_btn)
        popup_disk = Popup(title="Pengaturan Diskon Transaksi", content=box,
                            size_hint=(0.92, 0.62),
                            pos_hint={"center_x": 0.5, "top": 0.96})
        btn_batal.bind(on_release=popup_disk.dismiss)

        def terapkan_diskon(*_):
            try:
                self.diskon_manual_val = int(inp_disk_pop.text.strip() or 0)
            except ValueError:
                self.diskon_manual_val = 0
            self.diskon_karyawan_aktif = chk_kary_pop.active
            self.hitung_total()
            popup_disk.dismiss()
        btn_terapkan.bind(on_release=terapkan_diskon)
        popup_disk.open()

    def popup_pilih_menu(self):
        app = App.get_running_app()
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        lbl_info_cart = Label(text=self._ringkasan_keranjang_teks(),
                                size_hint_y=None, height=dp(28), bold=True,
                                font_size=dp(13), color=(0.3, 1, 0.5, 1))
        box.add_widget(lbl_info_cart)
        row_kat = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(6))
        row_kat.add_widget(Label(text="Kategori:", size_hint_x=None,
                                  width=dp(72), font_size=dp(13)))
        kat_list = ["Semua"] + app.db.get("kategori_menu", ["Makanan", "Minuman"])
        if self.kategori_aktif not in kat_list:
            self.kategori_aktif = "Semua"
        spn_kat_pop = Spinner(text=self.kategori_aktif, values=kat_list, font_size=dp(13))
        row_kat.add_widget(spn_kat_pop)
        box.add_widget(row_kat)
        scroll_menu = ScrollView()
        grid_pop = GridLayout(cols=2, spacing=dp(6), size_hint_y=None)
        grid_pop.bind(minimum_height=grid_pop.setter("height"))
        scroll_menu.add_widget(grid_pop)
        box.add_widget(scroll_menu)

        def render_menu_pop(kat_filter):
            grid_pop.clear_widgets()
            for kode, item in app.db["menu"].items():
                if kat_filter != "Semua" and item.get("kategori") != kat_filter:
                    continue
                stok = int(item.get("stok", 0))
                qty_pilih = sum(i["jumlah"] for i in self.keranjang
                                if i.get("kode") == kode or i["nama"] == item["nama"])
                warna_btn = C_PRIMARY if stok > 0 else C_BATAL
                tanda_qty = f" [+{qty_pilih}]" if qty_pilih > 0 else ""
                btn = Button(text=f"{item['nama']}{tanda_qty}\nRp {item['harga']:,} | Stok: {stok}",
                             size_hint_y=None, height=dp(62),
                             background_color=warna_btn, font_size=dp(12), halign="center")

                def klik_item(inst, k=kode):
                    self.tambah_item(k)
                    lbl_info_cart.text = self._ringkasan_keranjang_teks()
                    render_menu_pop(spn_kat_pop.text)
                btn.bind(on_release=klik_item)
                grid_pop.add_widget(btn)

        def ubah_kat_pop(spinner, text):
            self.kategori_aktif = text
            render_menu_pop(text)
        spn_kat_pop.bind(text=ubah_kat_pop)
        render_menu_pop(self.kategori_aktif)
        popup = Popup(title="Daftar Menu Warung", content=box, size_hint=(0.94, 0.85))
        btn_selesai = Button(text="SELESAI PILIH MENU", size_hint_y=None, height=dp(44),
                              background_color=C_SUKSES, bold=True, font_size=dp(14))
        btn_selesai.bind(on_release=popup.dismiss)
        box.add_widget(btn_selesai)
        popup.open()

    def _ringkasan_keranjang_teks(self):
        tot_qty = sum(i["jumlah"] for i in self.keranjang)
        tot_rp = sum(i["subtotal"] for i in self.keranjang)
        return f"Dipilih: {tot_qty} item | Subtotal: Rp {tot_rp:,}"

    def buka_popup_pembayaran(self, *args):
        if not self.keranjang:
            tampilkan_pesan("Peringatan", "Keranjang belanja masih kosong!")
            return
        app = App.get_running_app()
        for item in self.keranjang:
            kode = item.get("kode")
            if kode and kode in app.db["menu"]:
                stok_kini = int(app.db["menu"][kode].get("stok", 0))
                if item["jumlah"] > stok_kini:
                    tampilkan_pesan("Stok Tidak Cukup",
                                    f"Stok '{item['nama']}' tersisa {stok_kini}.")
                    return
        _, _, total_akhir = self.hitung_total()
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12))
        box.add_widget(Label(text=f"TOTAL TAGIHAN\nRp {total_akhir:,}",
                              font_size=dp(22), bold=True, color=(0.2, 0.95, 0.45, 1),
                              halign="center", size_hint_y=None, height=dp(70)))
        box.add_widget(Label(text="Pilih Metode Pembayaran:",
                              font_size=dp(15), size_hint_y=None, height=dp(28)))
        row_pilihan = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(10))
        btn_tunai = Button(text="TUNAI (CASH)", background_color=C_SUKSES,
                            bold=True, font_size=dp(16))
        btn_qris = Button(text="QRIS", background_color=C_AKSEN, bold=True, font_size=dp(16))
        row_pilihan.add_widget(btn_tunai)
        row_pilihan.add_widget(btn_qris)
        box.add_widget(row_pilihan)
        btn_batal = Button(text="Batal", size_hint_y=None, height=dp(42),
                            background_color=C_BATAL, font_size=dp(14))
        box.add_widget(btn_batal)
        popup_pilih = Popup(title="Metode Pembayaran", content=box, size_hint=(0.88, 0.48))
        btn_batal.bind(on_release=popup_pilih.dismiss)

        def pilih_tunai(*_):
            popup_pilih.dismiss()
            self.buka_popup_tunai(total_akhir)

        def pilih_qris(*_):
            popup_pilih.dismiss()
            self.buka_popup_qris(total_akhir)
        btn_tunai.bind(on_release=pilih_tunai)
        btn_qris.bind(on_release=pilih_qris)
        popup_pilih.open()

    def buka_popup_tunai(self, total_akhir):
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        lbl_tagihan = Label(text=f"HARUS DIBAYAR:\nRp {total_akhir:,}",
                             font_size=dp(21), bold=True, color=(1, 0.9, 0.3, 1),
                             halign="center", size_hint_y=None, height=dp(64))
        box.add_widget(lbl_tagihan)
        box.add_widget(Label(text="Masukkan Uang Dibayarkan (Rp):",
                              size_hint_y=None, height=dp(24), font_size=dp(13)))
        inp_bayar = TextInput(hint_text="Contoh: 50000", input_filter="int",
                                multiline=False, font_size=dp(20),
                                size_hint_y=None, height=dp(50))
        box.add_widget(inp_bayar)
        row_quick = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(5))
        for nom_label, nom_val in [("Uang Pas", total_akhir), ("50.000", 50000),
                                     ("100.000", 100000)]:
            b_q = Button(text=nom_label, background_color=C_PRIMARY,
                          font_size=dp(12), bold=True)
            b_q.bind(on_release=lambda inst, v=nom_val: setattr(inp_bayar, "text", str(v)))
            row_quick.add_widget(b_q)
        box.add_widget(row_quick)
        lbl_status_bayar = Label(text=f"KURANG BAYAR: Rp {total_akhir:,}",
                                   font_size=dp(18), bold=True, color=(1, 0.4, 0.4, 1),
                                   size_hint_y=None, height=dp(44))
        box.add_widget(lbl_status_bayar)
        row_btn = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        btn_cetak = Button(text="PROSES & CETAK STRUK", background_color=C_SUKSES,
                            bold=True, font_size=dp(13), disabled=True)
        btn_batal = Button(text="Batal", size_hint_x=None, width=dp(80),
                            background_color=C_BATAL, font_size=dp(13))
        row_btn.add_widget(btn_cetak)
        row_btn.add_widget(btn_batal)
        box.add_widget(row_btn)
        popup_tunai = Popup(title="Pembayaran Tunai (Cash)", content=box,
                             size_hint=(0.92, 0.65),
                             pos_hint={"center_x": 0.5, "top": 0.96})
        btn_batal.bind(on_release=popup_tunai.dismiss)

        def cek_nominal(instance, text):
            try:
                uang = int(text.strip() or 0)
            except ValueError:
                uang = 0
            selisih = uang - total_akhir
            if selisih >= 0:
                lbl_status_bayar.text = f"KEMBALIAN: Rp {selisih:,}"
                lbl_status_bayar.color = (0.2, 0.95, 0.45, 1)
                btn_cetak.disabled = False
            else:
                lbl_status_bayar.text = f"KURANG BAYAR: Rp {abs(selisih):,}"
                lbl_status_bayar.color = (1, 0.4, 0.4, 1)
                btn_cetak.disabled = True
        inp_bayar.bind(text=cek_nominal)

        def konfirmasi_tunai(*_):
            try:
                uang = int(inp_bayar.text.strip() or 0)
            except ValueError:
                uang = 0
            if uang < total_akhir:
                tampilkan_pesan("Kurang Bayar", f"Uang masih kurang Rp {total_akhir - uang:,}")
                return
            popup_tunai.dismiss()
            self.selesaikan_transaksi(metode="Tunai", bayar=uang)
        btn_cetak.bind(on_release=konfirmasi_tunai)
        popup_tunai.open()

    def buka_popup_qris(self, total_akhir):
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12))
        box.add_widget(Label(text=f"PEMBAYARAN QRIS\n\nNominal:\nRp {total_akhir:,}",
                              font_size=dp(20), bold=True, color=(0.3, 0.9, 1, 1),
                              halign="center", size_hint_y=None, height=dp(120)))
        lbl_note = Label(text="Pastikan customer sudah bayar QRIS sesuai nominal.",
                          font_size=dp(13), halign="center",
                          size_hint_y=None, height=dp(44))
        lbl_note.bind(width=lambda inst, val: setattr(inst, "text_size", (val, None)))
        box.add_widget(lbl_note)
        row_btn = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        btn_cetak = Button(text="CETAK STRUK QRIS", background_color=C_SUKSES,
                            bold=True, font_size=dp(14))
        btn_batal = Button(text="Batal", size_hint_x=None, width=dp(80),
                            background_color=C_BATAL, font_size=dp(14))
        row_btn.add_widget(btn_cetak)
        row_btn.add_widget(btn_batal)
        box.add_widget(row_btn)
        popup_qris = Popup(title="Pembayaran QRIS", content=box, size_hint=(0.90, 0.55))
        btn_batal.bind(on_release=popup_qris.dismiss)

        def konfirmasi_qris(*_):
            popup_qris.dismiss()
            self.selesaikan_transaksi(metode="QRIS", bayar=total_akhir)
        btn_cetak.bind(on_release=konfirmasi_qris)
        popup_qris.open()

    def selesaikan_transaksi(self, metode, bayar):
        app = App.get_running_app()
        sub, disk, total_akhir = self.hitung_total()
        kembalian = max(0, bayar - total_akhir)
        for item in self.keranjang:
            kode = item.get("kode")
            if kode and kode in app.db["menu"]:
                app.db["menu"][kode]["stok"] = max(0,
                    int(app.db["menu"][kode].get("stok", 0)) - item["jumlah"])
        cust_nama = self.inp_cust_nama.text.strip()
        cust_wa = self.inp_cust_wa.text.strip()
        self.simpan_customer_ke_db(cust_nama, cust_wa)
        if 0 <= self.idx_pesanan_ditemukan < len(app.db["pesanan_belum_bayar"]):
            app.db["pesanan_belum_bayar"].pop(self.idx_pesanan_ditemukan)
            self.idx_pesanan_ditemukan = -1
        data_nota = {
            "tanggal": datetime.datetime.now().strftime("%d-%m-%Y"),
            "waktu": datetime.datetime.now().strftime("%H:%M:%S"),
            "meja": str(self.meja_val), "posisi": self.spn_posisi.text,
            "customer_nama": cust_nama, "customer_wa": cust_wa,
            "keranjang": copy.deepcopy(self.keranjang),
            "total": total_akhir, "total_awal": sub, "diskon": disk,
            "metode": metode, "dibayar": bayar, "kembalian": kembalian,
            "kasir": app.user_aktif
        }
        app.db["riwayat_transaksi"].append(data_nota)
        app.saldo_kas += total_akhir
        app.simpan_database()
        self.lbl_status.text = f"{app.user_aktif} ({app.role_aktif.upper()}) | Rp {app.saldo_kas:,}"
        if hasattr(self, "btn_list_psn"):
            self.btn_list_psn.text = f"Pending ({len(app.db['pesanan_belum_bayar'])})"
        struk = self.format_struk(data_nota)
        cfg = app.db["pengaturan_printer"]
        if cfg.get("bluetooth_mac"):
            self.kirim_bluetooth(struk, silent_success=True)
        self.preview_dan_cetak_struk(struk, no_wa=cust_wa,
                                      judul=f"Struk Lunas ({metode})")
        self.reset_transaksi()

    def dialog_pilih_customer(self, *args):
        app = App.get_running_app()
        custs = app.db.get("customers", {})
        if not custs:
            tampilkan_pesan("Database Pelanggan",
                "Belum ada data pelanggan.\nIsi Nama & No. WA saat transaksi.")
            return
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))
        scroll = ScrollView()
        lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        lst.bind(minimum_height=lst.setter("height"))
        popup = Popup(title="Pilih Customer Tersimpan", content=box, size_hint=(0.88, 0.7))
        for wa_key, info in custs.items():
            btn = Button(text=f"{info['nama']} - {info['no_wa']}",
                          size_hint_y=None, height=dp(42),
                          background_color=C_PRIMARY, font_size=dp(13))

            def pilih(inst, n=info["nama"], w=info["no_wa"]):
                self.inp_cust_nama.text = n
                self.inp_cust_wa.text = w
                popup.dismiss()
            btn.bind(on_release=pilih)
            lst.add_widget(btn)
        scroll.add_widget(lst)
        box.add_widget(scroll)
        btn_tutup = Button(text="Tutup", size_hint_y=None, height=dp(40),
                            background_color=C_BATAL)
        btn_tutup.bind(on_release=popup.dismiss)
        box.add_widget(btn_tutup)
        popup.open()

    def preview_keranjang_sekarang(self, *args):
        if not self.keranjang:
            tampilkan_pesan("Peringatan", "Keranjang masih kosong!")
            return
        app = App.get_running_app()
        sub, disk, total_akhir = self.hitung_total()
        data_nota = {
            "tanggal": datetime.datetime.now().strftime("%d-%m-%Y"),
            "waktu": datetime.datetime.now().strftime("%H:%M:%S"),
            "meja": str(self.meja_val), "posisi": self.spn_posisi.text,
            "customer_nama": self.inp_cust_nama.text.strip(),
            "customer_wa": self.inp_cust_wa.text.strip(),
            "keranjang": copy.deepcopy(self.keranjang),
            "total": total_akhir, "total_awal": sub, "diskon": disk,
            "metode": "Preview", "dibayar": total_akhir, "kembalian": 0,
            "kasir": app.user_aktif
        }
        self.preview_dan_cetak_struk(self.format_struk(data_nota),
            no_wa=data_nota["customer_wa"], judul="Preview Struk Transaksi")

    def ubah_meja(self, delta):
        self.meja_val = max(0, min(999, self.meja_val + delta))
        self.lbl_meja.text = f"Meja: {self.meja_val}"

    def tambah_item(self, kode):
        app = App.get_running_app()
        m = app.db["menu"][kode]
        stok_tersedia = int(m.get("stok", 0))
        qty_di_keranjang = 0
        for item in self.keranjang:
            if item.get("kode") == kode or item["nama"] == m["nama"]:
                qty_di_keranjang = item["jumlah"]
                break
        if qty_di_keranjang + 1 > stok_tersedia:
            tampilkan_pesan("Stok Habis / Kurang",
                f"Stok '{m['nama']}' hanya tersisa {stok_tersedia} porsi.")
            return
        for item in self.keranjang:
            if item.get("kode") == kode or item["nama"] == m["nama"]:
                item["jumlah"] += 1
                item["subtotal"] = item["harga"] * item["jumlah"]
                self.refresh_keranjang()
                return
        self.keranjang.append({
            "kode": kode, "nama": m["nama"], "harga": m["harga"],
            "hpp": m.get("hpp", 0), "jumlah": 1, "subtotal": m["harga"],
            "kategori": m.get("kategori", "Makanan")
        })
        self.refresh_keranjang()

    def refresh_keranjang(self):
        self.box_keranjang.clear_widgets()
        if not self.keranjang:
            self.box_keranjang.add_widget(Label(
                text="Keranjang masih kosong (Klik tombol Pilih Menu di atas)",
                size_hint_y=None, height=dp(30), font_size=dp(12),
                color=(0.7, 0.7, 0.7, 1)))
        else:
            for idx, item in enumerate(self.keranjang):
                row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
                row.add_widget(Label(text=f"{item['nama']} x{item['jumlah']}",
                                      halign="left", font_size=dp(13)))
                row.add_widget(Label(text=f"Rp {item['subtotal']:,}",
                                      size_hint_x=None, width=dp(95), font_size=dp(13)))
                b_min = Button(text="-", size_hint_x=None, width=dp(34),
                                background_color=C_WARNING)
                b_plus = Button(text="+", size_hint_x=None, width=dp(34),
                                 background_color=C_SUKSES)
                b_del = Button(text="X", size_hint_x=None, width=dp(34),
                                background_color=C_BATAL)
                b_min.bind(on_release=lambda inst, i=idx: self.ubah_qty(i, -1))
                b_plus.bind(on_release=lambda inst, i=idx: self.ubah_qty(i, 1))
                b_del.bind(on_release=lambda inst, i=idx: self.hapus_item(i))
                row.add_widget(b_min)
                row.add_widget(b_plus)
                row.add_widget(b_del)
                self.box_keranjang.add_widget(row)
        self.hitung_total()

    def ubah_qty(self, idx, delta):
        app = App.get_running_app()
        if idx < 0 or idx >= len(self.keranjang):
            return
        item = self.keranjang[idx]
        if delta > 0:
            kode = item.get("kode")
            if kode and kode in app.db["menu"]:
                stok_tersedia = int(app.db["menu"][kode].get("stok", 0))
                if item["jumlah"] + 1 > stok_tersedia:
                    tampilkan_pesan("Stok Kurang",
                        f"Stok maksimal '{item['nama']}' adalah {stok_tersedia}.")
                    return
        item["jumlah"] += delta
        if item["jumlah"] <= 0:
            self.keranjang.pop(idx)
        else:
            item["subtotal"] = item["harga"] * item["jumlah"]
        self.refresh_keranjang()

    def hapus_item(self, idx):
        if 0 <= idx < len(self.keranjang):
            self.keranjang.pop(idx)
        self.refresh_keranjang()

    def hitung_total(self):
        app = App.get_running_app()
        subtotal = sum(i["subtotal"] for i in self.keranjang)
        disk_manual = int(self.diskon_manual_val or 0)
        disk_karyawan = 0
        if self.diskon_karyawan_aktif:
            disk_karyawan = int(subtotal * (app.db["diskon_karyawan_default"] / 100))
        total_diskon = min(subtotal, disk_manual + disk_karyawan)
        total_akhir = max(0, subtotal - total_diskon)
        if hasattr(self, "lbl_info_diskon"):
            ket_kary = (f" (+Kary {app.db['diskon_karyawan_default']}%)"
                        if self.diskon_karyawan_aktif else "")
            self.lbl_info_diskon.text = f"Diskon: Rp {total_diskon:,}{ket_kary}"
        self.lbl_total.text = f"TOTAL: Rp {total_akhir:,} (Diskon: Rp {total_diskon:,})"
        return subtotal, total_diskon, total_akhir

    def reset_transaksi(self):
        self.keranjang = []
        self.meja_val = 0
        self.lbl_meja.text = "Meja: 0"
        self.diskon_manual_val = 0
        self.diskon_karyawan_aktif = False
        self.inp_cust_nama.text = ""
        self.inp_cust_wa.text = ""
        self.idx_pesanan_ditemukan = -1
        self.refresh_keranjang()

    def simpan_customer_ke_db(self, nama, no_wa):
        app = App.get_running_app()
        wa_norm = normalisasi_no_wa(no_wa)
        if not wa_norm and not nama:
            return
        key = wa_norm if wa_norm else nama.lower()
        existing = app.db["customers"].get(key, {})
        app.db["customers"][key] = {
            "nama": nama if nama else existing.get("nama", "Pelanggan"),
            "no_wa": no_wa.strip() if no_wa.strip() else existing.get("no_wa", ""),
            "total_kunjungan": existing.get("total_kunjungan", 0) + 1,
            "terakhir_belanja": datetime.datetime.now().strftime("%d-%m-%Y %H:%M")
        }

    def simpan_pending(self, *args):
        if not self.keranjang:
            tampilkan_pesan("Peringatan", "Keranjang masih kosong!")
            return
        app = App.get_running_app()
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        inp_nama = TextInput(text=self.inp_cust_nama.text.strip(),
                              hint_text="Masukkan Nama Pemesan",
                              multiline=False, size_hint_y=None,
                              height=dp(44), font_size=dp(15))
        box.add_widget(inp_nama)
        row_btn = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        btn_ok = Button(text="Simpan Pesanan", background_color=C_SUKSES, bold=True)
        btn_batal = Button(text="Batal", size_hint_x=None, width=dp(80),
                            background_color=C_BATAL)
        row_btn.add_widget(btn_ok)
        row_btn.add_widget(btn_batal)
        box.add_widget(row_btn)
        popup = Popup(title="Simpan Pesanan Belum Bayar", content=box,
                       size_hint=(0.88, 0.36),
                       pos_hint={"center_x": 0.5, "top": 0.92})
        btn_batal.bind(on_release=popup.dismiss)

        def do_save(*_):
            nama = inp_nama.text.strip()
            if not nama:
                tampilkan_pesan("Error", "Nama pemesan wajib diisi!")
                return
            sub, disk, tot = self.hitung_total()
            app.db["pesanan_belum_bayar"].append({
                "nama_pemesan": nama,
                "customer_wa": self.inp_cust_wa.text.strip(),
                "tanggal": datetime.datetime.now().strftime("%d-%m-%Y"),
                "waktu": datetime.datetime.now().strftime("%H:%M:%S"),
                "meja": str(self.meja_val), "posisi": self.spn_posisi.text,
                "keranjang": copy.deepcopy(self.keranjang),
                "total": tot, "total_awal": sub, "diskon": disk,
                "diskon_manual": self.diskon_manual_val,
                "diskon_karyawan": self.diskon_karyawan_aktif,
                "kasir": app.user_aktif
            })
            app.simpan_database()
            popup.dismiss()
            self.reset_transaksi()
            self.tampilkan_kasir(buka_popup_menu=False)
            tampilkan_pesan("Sukses", f"Pesanan '{nama}' disimpan!")
        btn_ok.bind(on_release=do_save)
        popup.open()

    def muat_pesanan_pending(self, *args):
        app = App.get_running_app()
        cari = self.inp_cari_psn.text.strip().lower()
        if not cari:
            tampilkan_pesan("Peringatan", "Masukkan nama pemesan!")
            return
        for idx, psn in enumerate(app.db["pesanan_belum_bayar"]):
            if cari in psn["nama_pemesan"].lower():
                self.keranjang = copy.deepcopy(psn["keranjang"])
                self.inp_cust_nama.text = psn["nama_pemesan"]
                self.inp_cust_wa.text = psn.get("customer_wa", "")
                self.meja_val = int(psn.get("meja", 0))
                self.lbl_meja.text = f"Meja: {self.meja_val}"
                self.spn_posisi.text = psn.get("posisi", "Take-Away")
                self.diskon_manual_val = int(psn.get("diskon_manual",
                                                     psn.get("diskon", 0)))
                self.diskon_karyawan_aktif = bool(psn.get("diskon_karyawan", False))
                self.idx_pesanan_ditemukan = idx
                self.refresh_keranjang()
                tampilkan_pesan("Ditemukan", f"Pesanan '{psn['nama_pemesan']}' dimuat.")
                return
        tampilkan_pesan("Info", f"Pesanan '{cari}' tidak ditemukan.")

    def lihat_semua_pending(self, *args):
        app = App.get_running_app()
        psn_list = app.db["pesanan_belum_bayar"]
        if not psn_list:
            tampilkan_pesan("Info", "Tidak ada pesanan pending.")
            return
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))
        box.add_widget(Label(text="Klik pesanan untuk memuat ke kasir:",
                              size_hint_y=None, height=dp(26), font_size=dp(12.5)))
        scroll = ScrollView()
        lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        lst.bind(minimum_height=lst.setter("height"))
        scroll.add_widget(lst)
        box.add_widget(scroll)
        popup = Popup(title="Daftar Pesanan Pending", content=box, size_hint=(0.90, 0.72))
        for idx, p in enumerate(psn_list):
            btn_p = Button(
                text=f"{idx + 1}. {p['nama_pemesan']} | Meja {p['meja']} | Rp {p['total']:,}",
                size_hint_y=None, height=dp(44),
                background_color=C_PRIMARY, font_size=dp(13))

            def pilih_psn(inst, index_p=idx, data_p=p):
                self.keranjang = copy.deepcopy(data_p["keranjang"])
                self.inp_cust_nama.text = data_p["nama_pemesan"]
                self.inp_cust_wa.text = data_p.get("customer_wa", "")
                self.meja_val = int(data_p.get("meja", 0))
                self.lbl_meja.text = f"Meja: {self.meja_val}"
                self.spn_posisi.text = data_p.get("posisi", "Take-Away")
                self.diskon_manual_val = int(data_p.get("diskon_manual",
                                                         data_p.get("diskon", 0)))
                self.diskon_karyawan_aktif = bool(data_p.get("diskon_karyawan", False))
                self.idx_pesanan_ditemukan = index_p
                self.refresh_keranjang()
                popup.dismiss()
            btn_p.bind(on_release=pilih_psn)
            lst.add_widget(btn_p)
        btn_tutup = Button(text="Tutup", size_hint_y=None, height=dp(40),
                            background_color=C_BATAL)
        btn_tutup.bind(on_release=popup.dismiss)
        box.add_widget(btn_tutup)
        popup.open()

    def format_struk(self, nota):
        app = App.get_running_app()
        lebar = int(app.db["pengaturan_printer"].get("lebar_struk", 32))
        profil = app.db["profil_toko"]
        garis = "=" * lebar
        tipis = "-" * lebar
        nama_toko = profil.get("nama", "WARUNG").upper()
        alamat_toko = profil.get("alamat", "")
        kota_toko = profil.get("kota", "")
        telp_toko = profil.get("telepon", "")
        footer_toko = profil.get("footer", "Terima Kasih")
        teks = f"{nama_toko:^{lebar}}\n"
        if alamat_toko:
            teks += f"{alamat_toko:^{lebar}}\n"
        if kota_toko:
            teks += f"{kota_toko:^{lebar}}\n"
        if telp_toko:
            teks += f"{'Telp: ' + telp_toko:^{lebar}}\n"
        teks += garis + "\n"
        teks += f"Tgl  : {nota['tanggal']} {nota['waktu'][:5]}\n"
        teks += f"Kasir: {nota['kasir']} | Meja: {nota['meja']}\n"
        if nota.get("customer_nama"):
            teks += f"Cust : {nota['customer_nama']}\n"
        teks += tipis + "\n"
        for item in nota["keranjang"]:
            teks += f"{item['nama'][:lebar]}\n"
            teks += f"  {item['jumlah']} x {item['harga']:,} = Rp {item['subtotal']:,}\n"
        teks += tipis + "\n"
        teks += f"SUBTOTAL : Rp {nota['total_awal']:,}\n"
        if nota["diskon"] > 0:
            teks += f"DISKON   : Rp ({nota['diskon']:,})\n"
        teks += f"TOTAL    : Rp {nota['total']:,}\n"
        teks += f"METODE   : {nota['metode']}\n"
        if nota["metode"] == "Tunai":
            teks += f"TUNAI    : Rp {nota['dibayar']:,}\n"
            teks += f"KEMBALI  : Rp {nota['kembalian']:,}\n"
        if nota.get("diedit_oleh"):
            teks += f"EDIT oleh: {nota['diedit_oleh']}\n"
        teks += garis + "\n"
        teks += f"{footer_toko:^{lebar}}\n"
        return teks

    def preview_dan_cetak_struk(self, teks_struk, no_wa="", judul="Preview Struk"):
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        scroll = ScrollView()
        lbl = Label(text=teks_struk, font_size=dp(13), size_hint_y=None,
                     halign="left", valign="top")
        lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val, None)))
        lbl.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1]))
        scroll.add_widget(lbl)
        box.add_widget(scroll)
        row_wa = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        inp_wa_popup = TextInput(text=no_wa, hint_text="No. WA Customer (08xxx)",
                                   input_filter="int", multiline=False, font_size=dp(13))
        row_wa.add_widget(inp_wa_popup)
        box.add_widget(row_wa)
        btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
        btn_cetak = Button(text="Cetak BT", background_color=C_SUKSES,
                            bold=True, font_size=dp(13))
        btn_wa = Button(text="Kirim WA", background_color=C_WA,
                         bold=True, font_size=dp(13))
        btn_tutup = Button(text="Tutup", size_hint_x=None, width=dp(70),
                            background_color=C_BATAL, font_size=dp(13))
        btn_row.add_widget(btn_cetak)
        btn_row.add_widget(btn_wa)
        btn_row.add_widget(btn_tutup)
        box.add_widget(btn_row)
        popup = Popup(title=judul, content=box, size_hint=(0.92, 0.82))
        btn_cetak.bind(on_release=lambda *_: self.kirim_bluetooth(teks_struk))
        btn_wa.bind(on_release=lambda *_: kirim_struk_whatsapp(
            inp_wa_popup.text.strip(), teks_struk))
        btn_tutup.bind(on_release=popup.dismiss)
        popup.open()

    def kirim_bluetooth(self, teks, silent_success=False):
        app = App.get_running_app()
        cfg = app.db["pengaturan_printer"]
        mac = cfg.get("bluetooth_mac", "").strip()
        channel = int(cfg.get("bluetooth_channel", 1))
        cutting = cfg.get("cutting_paper", True)
        cashdrawer = cfg.get("cashdrawer", False)
        if not mac:
            if not silent_success:
                tampilkan_pesan("Printer Belum Dipilih",
                    "Buka menu 'Printer BT' lalu pilih perangkat Bluetooth.")
            return
        sukses, pesan = app.bt_manager.kirim_data(teks, mac, channel, cutting, cashdrawer)
        self.update_bt_badge()
        if sukses:
            if not silent_success:
                tampilkan_pesan("Sukses", pesan)
        else:
            tampilkan_pesan("Info Printer", pesan)

    # ---------- PELANGGAN ----------
    def dialog_edit_pelanggan(self, cust_key, on_done_callback=None):
        app = App.get_running_app()
        custs = app.db.get("customers", {})
        if cust_key not in custs:
            return
        info = custs[cust_key]
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
        box.add_widget(Label(text="Edit Data Pelanggan:", bold=True,
                              font_size=dp(15), size_hint_y=None, height=dp(28)))
        inp_nama_edit = TextInput(text=info.get("nama", ""),
                                    hint_text="Nama Pelanggan", multiline=False,
                                    size_hint_y=None, height=dp(44), font_size=dp(14))
        inp_wa_edit = TextInput(text=info.get("no_wa", ""),
                                 hint_text="No. WhatsApp (08xxx)", input_filter="int",
                                 multiline=False, size_hint_y=None,
                                 height=dp(44), font_size=dp(14))
        box.add_widget(inp_nama_edit)
        box.add_widget(inp_wa_edit)
        row_btn = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        btn_simpan = Button(text="Simpan Perubahan", background_color=C_SUKSES,
                             bold=True, font_size=dp(13))
        btn_batal = Button(text="Batal", size_hint_x=None, width=dp(80),
                            background_color=C_BATAL, font_size=dp(13))
        row_btn.add_widget(btn_simpan)
        row_btn.add_widget(btn_batal)
        box.add_widget(row_btn)
        popup = Popup(title="Edit Data Pelanggan", content=box, size_hint=(0.88, 0.52))
        btn_batal.bind(on_release=popup.dismiss)

        def simpan_perubahan(*_):
            nama_baru = inp_nama_edit.text.strip()
            wa_baru = inp_wa_edit.text.strip()
            if not nama_baru and not wa_baru:
                tampilkan_pesan("Peringatan", "Nama atau No. WA wajib diisi!")
                return
            wa_norm = normalisasi_no_wa(wa_baru)
            new_key = wa_norm if wa_norm else nama_baru.lower()
            updated_data = {
                "nama": nama_baru if nama_baru else "Pelanggan",
                "no_wa": wa_baru,
                "total_kunjungan": info.get("total_kunjungan", 1),
                "terakhir_belanja": info.get("terakhir_belanja",
                    datetime.datetime.now().strftime("%d-%m-%Y %H:%M"))
            }
            if new_key != cust_key:
                del custs[cust_key]
            custs[new_key] = updated_data
            app.simpan_database()
            catat_audit(app.role_aktif or "user", app.user_aktif or "-",
                          "CUSTOMER_EDIT", f"{nama_baru} ({wa_baru})")
            popup.dismiss()
            tampilkan_pesan("Sukses",
                f"Data pelanggan '{updated_data['nama']}' berhasil diperbarui!")
            if on_done_callback:
                on_done_callback()
        btn_simpan.bind(on_release=simpan_perubahan)
        popup.open()

    def tampilkan_pelanggan(self):
        app = App.get_running_app()
        self.area_konten.clear_widgets()
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                         spacing=dp(8), padding=dp(8))
        box.bind(minimum_height=box.setter("height"))
        box.add_widget(Label(text="DATABASE PELANGGAN & WHATSAPP", bold=True,
                              font_size=dp(16), size_hint_y=None, height=dp(30)))
        inp_nama = TextInput(hint_text="Nama Customer Baru", multiline=False,
                              size_hint_y=None, height=dp(42))
        inp_wa = TextInput(hint_text="No. WhatsApp (08123456789)", input_filter="int",
                             multiline=False, size_hint_y=None, height=dp(42))
        box.add_widget(inp_nama)
        box.add_widget(inp_wa)

        def tambah_cust(*_):
            n = inp_nama.text.strip()
            w = inp_wa.text.strip()
            if not n or not w:
                tampilkan_pesan("Error", "Nama dan No. WA wajib diisi!")
                return
            self.simpan_customer_ke_db(n, w)
            app.simpan_database()
            tampilkan_pesan("Sukses", f"Pelanggan '{n}' ({w}) tersimpan!")
            self.tampilkan_pelanggan()
        btn_save = Button(text="SIMPAN DATA PELANGGAN BARU", size_hint_y=None,
                           height=dp(44), background_color=C_SUKSES, bold=True)
        btn_save.bind(on_release=tambah_cust)
        box.add_widget(btn_save)
        custs = app.db.get("customers", {})
        box.add_widget(Label(text=f"DAFTAR PELANGGAN ({len(custs)}):", bold=True,
                              size_hint_y=None, height=dp(28)))
        for k, info in list(custs.items()):
            row = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(4))
            row.add_widget(Label(text=f"{info['nama']}\nWA: {info['no_wa']} "
                                       f"({info.get('total_kunjungan', 1)}x)",
                                  font_size=dp(11.5), halign="left"))
            btn_edit = Button(text="Edit", size_hint_x=None, width=dp(48),
                               background_color=C_AKSEN, font_size=dp(11), bold=True)
            btn_chat = Button(text="WA", size_hint_x=None, width=dp(44),
                               background_color=C_WA, font_size=dp(11), bold=True)
            btn_del = Button(text="X", size_hint_x=None, width=dp(36),
                              background_color=C_BATAL, font_size=dp(11), bold=True)

            def hapus_cust(key_del=k, nama_del=info["nama"]):
                if key_del in app.db["customers"]:
                    del app.db["customers"][key_del]
                    app.simpan_database()
                    tampilkan_pesan("Terhapus", f"Pelanggan '{nama_del}' dihapus.")
                    self.tampilkan_pelanggan()
            btn_edit.bind(on_release=lambda inst, ck=k: self.dialog_edit_pelanggan(
                ck, on_done_callback=self.tampilkan_pelanggan))
            btn_chat.bind(on_release=lambda inst, w=info["no_wa"]: kirim_struk_whatsapp(
                w, f"Halo kak, salam dari {app.db['profil_toko']['nama']}!"))
            btn_del.bind(on_release=lambda inst, kd=k, nd=info["nama"]: hapus_cust(kd, nd))
            row.add_widget(btn_edit)
            row.add_widget(btn_chat)
            row.add_widget(btn_del)
            box.add_widget(row)
        scroll.add_widget(box)
        self.area_konten.add_widget(scroll)

    # ---------- PROFIL WARUNG ----------
    def tampilkan_profil_warung(self):
        if not user_punya_izin(App.get_running_app(), "profil_warung"):
            tampilkan_pesan("Akses Ditolak", "Role Anda tidak berwenang.")
            return
        app = App.get_running_app()
        profil = app.db["profil_toko"]
        self.area_konten.clear_widgets()
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                         spacing=dp(8), padding=dp(8))
        box.bind(minimum_height=box.setter("height"))
        box.add_widget(Label(text="PENGATURAN NAMA WARUNG & STRUK", bold=True,
                              font_size=dp(16), size_hint_y=None, height=dp(30)))
        inp_nama = TextInput(text=profil.get("nama", ""),
                              hint_text="Nama Warung", multiline=False,
                              size_hint_y=None, height=dp(44), font_size=dp(14))
        inp_alamat = TextInput(text=profil.get("alamat", ""),
                                hint_text="Alamat Warung", multiline=False,
                                size_hint_y=None, height=dp(44), font_size=dp(14))
        inp_kota = TextInput(text=profil.get("kota", ""),
                              hint_text="Kota / Kabupaten", multiline=False,
                              size_hint_y=None, height=dp(44), font_size=dp(14))
        inp_telp = TextInput(text=profil.get("telepon", ""),
                              hint_text="No. Telepon / WA", multiline=False,
                              size_hint_y=None, height=dp(44), font_size=dp(14))
        inp_footer = TextInput(text=profil.get("footer", ""),
                                hint_text="Pesan Footer Bawah Struk", multiline=False,
                                size_hint_y=None, height=dp(44), font_size=dp(14))
        for lbl_txt, widget in [("Nama Warung:", inp_nama), ("Alamat:", inp_alamat),
                                  ("Kota:", inp_kota), ("Telepon / WA:", inp_telp),
                                  ("Footer Struk:", inp_footer)]:
            box.add_widget(Label(text=lbl_txt, size_hint_y=None, height=dp(20),
                                  halign="left", font_size=dp(12)))
            box.add_widget(widget)

        def terapkan_form_ke_db():
            nama_baru = inp_nama.text.strip()
            if not nama_baru:
                tampilkan_pesan("Peringatan", "Nama Warung tidak boleh kosong!")
                return False
            profil["nama"] = nama_baru
            profil["alamat"] = inp_alamat.text.strip()
            profil["kota"] = inp_kota.text.strip()
            profil["telepon"] = inp_telp.text.strip()
            profil["footer"] = inp_footer.text.strip()
            app.simpan_database()
            self.refresh_nama_warung_display()
            return True

        def simpan_profil(*_):
            if terapkan_form_ke_db():
                catat_audit(app.role_aktif, app.user_aktif, "PROFIL_UPDATE",
                              f"nama={profil['nama']}")
                tampilkan_pesan("Sukses",
                    f"Nama warung diubah menjadi:\n{profil['nama'].upper()}")

        def preview_profil_struk(*_):
            if not terapkan_form_ke_db():
                return
            contoh_nota = {
                "tanggal": datetime.datetime.now().strftime("%d-%m-%Y"),
                "waktu": datetime.datetime.now().strftime("%H:%M:%S"),
                "meja": "3", "posisi": "Lesehan", "customer_nama": "Budi",
                "keranjang": [
                    {"nama": "Nasi Liwet Solo", "harga": 20000,
                     "jumlah": 2, "subtotal": 40000},
                    {"nama": "Es Teh Manis", "harga": 5000,
                     "jumlah": 2, "subtotal": 10000}
                ],
                "total": 50000, "total_awal": 50000, "diskon": 0,
                "metode": "QRIS", "dibayar": 50000, "kembalian": 0,
                "kasir": app.user_aktif or "owner"
            }
            teks = self.format_struk(contoh_nota)
            self.preview_dan_cetak_struk(teks,
                judul=f"Preview Struk - {profil['nama'].upper()}")

        row_btn = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        btn_simpan = Button(text="SIMPAN NAMA WARUNG", background_color=C_SUKSES,
                             bold=True, font_size=dp(12))
        btn_simpan.bind(on_release=simpan_profil)
        btn_preview = Button(text="PREVIEW & CETAK STRUK", background_color=C_AKSEN,
                              bold=True, font_size=dp(12))
        btn_preview.bind(on_release=preview_profil_struk)
        row_btn.add_widget(btn_simpan)
        row_btn.add_widget(btn_preview)
        box.add_widget(row_btn)
        scroll.add_widget(box)
        self.area_konten.add_widget(scroll)

    # ---------- PRINTER ----------
    def tampilkan_printer(self):
        app = App.get_running_app()
        cfg = app.db["pengaturan_printer"]
        self.area_konten.clear_widgets()
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                         spacing=dp(10), padding=dp(8))
        box.bind(minimum_height=box.setter("height"))
        box.add_widget(Label(text="INSTALASI PRINTER BLUETOOTH", bold=True,
                              font_size=dp(16), size_hint_y=None, height=dp(30)))
        lbl_step1 = Label(
            text="1. Printer sudah di-Pair di Pengaturan Bluetooth HP.\n"
                 "2. Tekan Scan lalu pilih nama printer:",
            font_size=dp(12), size_hint_y=None, height=dp(38), halign="left")
        lbl_step1.bind(width=lambda inst, val: setattr(inst, "text_size", (val, None)))
        box.add_widget(lbl_step1)
        row_scan = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        default_label = (f"{cfg['bluetooth_name']} ({cfg['bluetooth_mac']})"
                          if cfg.get("bluetooth_mac") else "Pilih Printer Bluetooth...")
        self.spn_bt_devices = Spinner(text=default_label, values=[], font_size=dp(13))
        btn_scan = Button(text="Scan BT", size_hint_x=None, width=dp(85),
                           background_color=C_AKSEN, bold=True)
        row_scan.add_widget(self.spn_bt_devices)
        row_scan.add_widget(btn_scan)
        box.add_widget(row_scan)
        inp_mac = TextInput(text=cfg.get("bluetooth_mac", ""),
                              hint_text="MAC Address (otomatis)", multiline=False,
                              size_hint_y=None, height=dp(42))
        spn_lebar = Spinner(text=str(cfg.get("lebar_struk", 32)),
                             values=["32", "42", "48"],
                             size_hint_y=None, height=dp(42))

        def jalankan_scan(*_):
            app.bt_manager.minta_izin()
            devices = app.bt_manager.scan_paired_devices()
            self.paired_map = {}
            if not devices:
                tampilkan_pesan("Perangkat Tidak Ditemukan",
                    "Tidak ada perangkat ter-pair.\n\nPastikan:\n"
                    "1. Bluetooth HP menyala\n"
                    "2. Printer sudah di-Pair\n"
                    "3. Izin Perangkat Terdekat diizinkan.")
                return
            pilihan = []
            for nama, mac in devices:
                label = f"{nama} ({mac})"
                self.paired_map[label] = (nama, mac)
                pilihan.append(label)
            self.spn_bt_devices.values = pilihan
            self.spn_bt_devices.text = pilihan[0]

        def saat_printer_dipilih(spinner, text):
            if text in self.paired_map:
                nama, mac = self.paired_map[text]
                inp_mac.text = mac
                cfg["bluetooth_name"] = nama
                cfg["bluetooth_mac"] = mac
                app.simpan_database()
                ok, msg = app.bt_manager.connect(mac, cfg.get("bluetooth_channel", 1))
                self.update_bt_badge()
                tampilkan_pesan("Status Koneksi", msg)
        btn_scan.bind(on_release=jalankan_scan)
        self.spn_bt_devices.bind(text=saat_printer_dipilih)
        box.add_widget(Label(text="MAC Address Aktif:", size_hint_y=None, height=dp(22)))
        box.add_widget(inp_mac)
        box.add_widget(Label(text="Lebar Kertas (58mm=32 | 80mm=42):",
                              size_hint_y=None, height=dp(22)))
        box.add_widget(spn_lebar)

        def simpan_dan_sambungkan(*_):
            mac_val = inp_mac.text.strip().upper()
            cfg["bluetooth_mac"] = mac_val
            if not cfg.get("bluetooth_name"):
                cfg["bluetooth_name"] = "Printer Thermal"
            cfg["lebar_struk"] = int(spn_lebar.text)
            app.simpan_database()
            ok, msg = app.bt_manager.connect(mac_val, cfg.get("bluetooth_channel", 1))
            self.update_bt_badge()
            tampilkan_pesan("Simpan & Koneksi", f"Pengaturan disimpan.\nStatus: {msg}")
        btn_save = Button(text="SIMPAN & SAMBUNGKAN", size_hint_y=None, height=dp(48),
                           background_color=C_SUKSES, bold=True)
        btn_save.bind(on_release=simpan_dan_sambungkan)
        btn_test = Button(text="TEST CETAK STRUK", size_hint_y=None, height=dp(48),
                            background_color=C_WARNING, bold=True)
        btn_test.bind(on_release=lambda *_: self.kirim_bluetooth(
            f"=== {app.db['profil_toko']['nama'].upper()} ===\n"
            f"Koneksi Bluetooth Berhasil!\n\n"))
        box.add_widget(btn_save)
        box.add_widget(btn_test)
        scroll.add_widget(box)
        self.area_konten.add_widget(scroll)
        jalankan_scan()

    # ---------- EDIT MENU ----------
    def dialog_kelola_kategori(self):
        app = App.get_running_app()
        box = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        box.add_widget(Label(text="KELOLA & EDIT KATEGORI MENU", bold=True,
                              font_size=dp(15), size_hint_y=None, height=dp(28)))
        row_add = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(6))
        inp_kat_baru = TextInput(hint_text="Nama Kategori Baru", multiline=False,
                                    font_size=dp(13))
        btn_add_kat = Button(text="Tambah", size_hint_x=None, width=dp(80),
                              background_color=C_SUKSES, bold=True, font_size=dp(13))
        row_add.add_widget(inp_kat_baru)
        row_add.add_widget(btn_add_kat)
        box.add_widget(row_add)
        scroll_kat = ScrollView()
        list_kat = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        list_kat.bind(minimum_height=list_kat.setter("height"))
        scroll_kat.add_widget(list_kat)
        box.add_widget(scroll_kat)
        popup_kat = Popup(title="Edit Kategori Menu", content=box, size_hint=(0.90, 0.75))

        def render_daftar_kategori():
            list_kat.clear_widgets()
            kat_list = app.db.get("kategori_menu", [])
            for idx_k, nama_k in enumerate(kat_list):
                row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(5))
                row.add_widget(Label(text=f"{idx_k + 1}. {nama_k}", halign="left",
                                      font_size=dp(13), bold=True))
                btn_ubah = Button(text="Edit Nama", size_hint_x=None, width=dp(82),
                                    background_color=C_AKSEN, font_size=dp(12))
                btn_hapus = Button(text="Hapus", size_hint_x=None, width=dp(64),
                                     background_color=C_BATAL, font_size=dp(12))

                def buka_ubah_nama(inst, index_k=idx_k, lama_k=nama_k):
                    b_edit = BoxLayout(orientation="vertical", padding=dp(12),
                                          spacing=dp(8))
                    ti_edit = TextInput(text=lama_k, multiline=False,
                                          size_hint_y=None, height=dp(44),
                                          font_size=dp(14))
                    b_edit.add_widget(Label(text=f"Ubah nama kategori '{lama_k}':",
                                              size_hint_y=None, height=dp(24)))
                    b_edit.add_widget(ti_edit)
                    r_b = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(8))
                    b_ok = Button(text="Simpan", background_color=C_SUKSES, bold=True)
                    b_cn = Button(text="Batal", background_color=C_BATAL)
                    r_b.add_widget(b_ok)
                    r_b.add_widget(b_cn)
                    b_edit.add_widget(r_b)
                    pop_e = Popup(title="Ubah Nama Kategori", content=b_edit,
                                    size_hint=(0.84, 0.4))
                    b_cn.bind(on_release=pop_e.dismiss)

                    def simpan_nama_kat(*_):
                        baru_k = ti_edit.text.strip()
                        if not baru_k:
                            tampilkan_pesan("Error", "Nama kategori kosong!")
                            return
                        app.db["kategori_menu"][index_k] = baru_k
                        for m_item in app.db["menu"].values():
                            if m_item.get("kategori") == lama_k:
                                m_item["kategori"] = baru_k
                        app.simpan_database()
                        pop_e.dismiss()
                        render_daftar_kategori()
                        self.tampilkan_edit_menu()
                    b_ok.bind(on_release=simpan_nama_kat)
                    pop_e.open()

                def hapus_kat(inst, index_k=idx_k, nama_hapus=nama_k):
                    if len(app.db["kategori_menu"]) <= 1:
                        tampilkan_pesan("Peringatan", "Minimal harus ada 1 kategori!")
                        return
                    app.db["kategori_menu"].pop(index_k)
                    app.simpan_database()
                    render_daftar_kategori()
                    self.tampilkan_edit_menu()
                btn_ubah.bind(on_release=buka_ubah_nama)
                btn_hapus.bind(on_release=hapus_kat)
                row.add_widget(btn_ubah)
                row.add_widget(btn_hapus)
                list_kat.add_widget(row)

        def tambah_kat_baru(*_):
            nk = inp_kat_baru.text.strip()
            if not nk:
                tampilkan_pesan("Peringatan", "Masukkan nama kategori baru!")
                return
            if nk in app.db["kategori_menu"]:
                tampilkan_pesan("Info", f"Kategori '{nk}' sudah ada.")
                return
            app.db["kategori_menu"].append(nk)
            app.simpan_database()
            inp_kat_baru.text = ""
            render_daftar_kategori()
            self.tampilkan_edit_menu()
        btn_add_kat.bind(on_release=tambah_kat_baru)
        render_daftar_kategori()
        btn_tutup = Button(text="Selesai & Tutup", size_hint_y=None, height=dp(44),
                             background_color=C_PRIMARY, bold=True)
        btn_tutup.bind(on_release=popup_kat.dismiss)
        box.add_widget(btn_tutup)
        popup_kat.open()

    def tampilkan_edit_menu(self):
        if not user_punya_izin(App.get_running_app(), "edit_menu"):
            tampilkan_pesan("Akses Ditolak", "Role Anda tidak berwenang.")
            return
        app = App.get_running_app()
        self.area_konten.clear_widgets()
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                         spacing=dp(8), padding=dp(6))
        box.bind(minimum_height=box.setter("height"))
        box.add_widget(Label(text="KELOLA MENU, KATEGORI, HPP & STOK", bold=True,
                              font_size=dp(15), size_hint_y=None, height=dp(30)))
        btn_kelola_kat = Button(text="EDIT / TAMBAH KATEGORI MENU",
                                 size_hint_y=None, height=dp(42),
                                 background_color=C_PURPLE, bold=True, font_size=dp(13))
        btn_kelola_kat.bind(on_release=lambda *_: self.dialog_kelola_kategori())
        box.add_widget(btn_kelola_kat)
        inp_kode = TextInput(hint_text="Kode Menu (cth: 6)", multiline=False,
                               size_hint_y=None, height=dp(42))
        inp_nama = TextInput(hint_text="Nama Menu", multiline=False,
                               size_hint_y=None, height=dp(42))
        inp_harga = TextInput(hint_text="Harga Jual (Rp)", input_filter="int",
                                multiline=False, size_hint_y=None, height=dp(42))
        inp_hpp = TextInput(hint_text="HPP / Modal (Rp)", input_filter="int",
                              multiline=False, size_hint_y=None, height=dp(42))
        inp_stok = TextInput(hint_text="Jumlah Stok Tersedia", input_filter="int",
                              multiline=False, size_hint_y=None, height=dp(42))
        kat_values = app.db.get("kategori_menu", ["Makanan", "Minuman"])
        spn_kat = Spinner(text=kat_values[0], values=kat_values,
                            size_hint_y=None, height=dp(42))
        for w in [inp_kode, inp_nama, inp_harga, inp_hpp, inp_stok, spn_kat]:
            box.add_widget(w)

        def simpan_menu(*_):
            k = inp_kode.text.strip()
            n = inp_nama.text.strip()
            if not k or not n:
                tampilkan_pesan("Error", "Kode dan Nama menu wajib diisi!")
                return
            try:
                h = int(inp_harga.text.strip() or 0)
                hpp = int(inp_hpp.text.strip() or 0)
                stok = int(inp_stok.text.strip() or 0)
            except ValueError:
                tampilkan_pesan("Error", "Harga, HPP, dan Stok harus angka!")
                return
            app.db["menu"][k] = {"nama": n, "harga": h, "hpp": hpp,
                                  "stok": stok, "kategori": spn_kat.text}
            app.simpan_database()
            tampilkan_pesan("Sukses",
                f"Menu '{n}' [{spn_kat.text}] (Stok: {stok}) tersimpan!")
            self.tampilkan_edit_menu()
        btn_simpan = Button(text="SIMPAN / UPDATE MENU & STOK", size_hint_y=None,
                              height=dp(46), background_color=C_SUKSES, bold=True)
        btn_simpan.bind(on_release=simpan_menu)
        box.add_widget(btn_simpan)
        box.add_widget(Label(text="DAFTAR MENU & KATEGORI SAAT INI:", bold=True,
                              size_hint_y=None, height=dp(30)))
        for k, v in app.db["menu"].items():
            row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(4))
            row.add_widget(Label(
                text=f"[{k}] {v['nama']} ({v.get('kategori', '-')})\n"
                     f"Jual: {v['harga']:,} | HPP: {v.get('hpp', 0):,} | "
                     f"Stok: {v.get('stok', 0)}",
                font_size=dp(11), halign="left"))
            btn_edit = Button(text="Edit", size_hint_x=None, width=dp(48),
                                background_color=C_AKSEN, font_size=dp(11))
            btn_hapus = Button(text="Hapus", size_hint_x=None, width=dp(55),
                                 background_color=C_BATAL, font_size=dp(11))

            def isi_form(kode_e=k, data_e=v):
                inp_kode.text = kode_e
                inp_nama.text = data_e["nama"]
                inp_harga.text = str(data_e["harga"])
                inp_hpp.text = str(data_e.get("hpp", 0))
                inp_stok.text = str(data_e.get("stok", 0))
                kat_e = data_e.get("kategori", kat_values[0])
                if kat_e not in spn_kat.values:
                    spn_kat.values = list(spn_kat.values) + [kat_e]
                spn_kat.text = kat_e

            def hapus(kode_del=k):
                del app.db["menu"][kode_del]
                app.simpan_database()
                self.tampilkan_edit_menu()
            btn_edit.bind(on_release=lambda inst, ke=k, de=v: isi_form(ke, de))
            btn_hapus.bind(on_release=lambda inst, kd=k: hapus(kd))
            row.add_widget(btn_edit)
            row.add_widget(btn_hapus)
            box.add_widget(row)
        scroll.add_widget(box)
        self.area_konten.add_widget(scroll)

    # ---------- BIAYA OPERASIONAL ----------
    def tampilkan_promosi_ops(self):
        if not user_punya_izin(App.get_running_app(), "biaya_ops"):
            tampilkan_pesan("Akses Ditolak", "Role Anda tidak berwenang.")
            return
        app = App.get_running_app()
        self.area_konten.clear_widgets()
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                         spacing=dp(8), padding=dp(6))
        box.bind(minimum_height=box.setter("height"))
        box.add_widget(Label(text="BIAYA OPERASIONAL BULANAN", bold=True,
                              font_size=dp(16), size_hint_y=None, height=dp(30)))
        ops = app.db["biaya_operasional"]
        fields = {}
        for key in ["sewa", "listrik", "air", "gas", "karyawan",
                     "transportasi", "lainnya"]:
            row = BoxLayout(size_hint_y=None, height=dp(40))
            row.add_widget(Label(text=key.capitalize(), size_hint_x=0.4))
            ti = TextInput(text=str(ops.get(key, 0)), input_filter="int",
                            multiline=False)
            fields[key] = ti
            row.add_widget(ti)
            box.add_widget(row)

        def simpan_ops(*_):
            for k, ti in fields.items():
                try:
                    ops[k] = int(ti.text.strip() or 0)
                except ValueError:
                    ops[k] = 0
            app.simpan_database()
            total_ops = sum(ops.values())
            tampilkan_pesan("Sukses",
                f"Biaya Operasional tersimpan!\nTotal: Rp {total_ops:,} / bulan")
        btn_ops = Button(text="SIMPAN BIAYA OPERASIONAL", size_hint_y=None,
                           height=dp(46), background_color=C_SUKSES, bold=True)
        btn_ops.bind(on_release=simpan_ops)
        box.add_widget(btn_ops)
        scroll.add_widget(box)
        self.area_konten.add_widget(scroll)

    # ---------- LAPORAN ----------
    def tampilkan_laporan(self, buka_popup_periode=False,
                            mode_awal="Laporan Hari Ini", sub_jenis_awal="SEMUA"):
        if not user_punya_izin(App.get_running_app(), "laporan"):
            tampilkan_pesan("Akses Ditolak", "Role Anda tidak berwenang.")
            return
        app = App.get_running_app()
        self.area_konten.clear_widgets()
        self.sub_laporan_aktif = sub_jenis_awal
        self.filter_pelanggan_laporan = ""
        root_lap = BoxLayout(orientation="vertical", spacing=dp(6), padding=dp(4))
        row_ctrl1 = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(5))
        btn_pilih_periode = Button(text="1. Periode", size_hint_x=0.32,
                                     background_color=C_ORANGE, bold=True, font_size=dp(12))
        btn_pilih_sub = Button(text="2. Jenis Laporan", size_hint_x=0.38,
                                 background_color=C_PURPLE, bold=True, font_size=dp(12))
        now = datetime.datetime.now()
        default_kunci = (now.strftime("%d-%m-%Y") if mode_awal == "Laporan Hari Ini"
                          else (now.strftime("%m-%Y") if mode_awal == "Laporan Bulanan"
                                else now.strftime("%Y")))
        self.inp_filter_lap = TextInput(text=default_kunci,
                                          hint_text="DD-MM-YYYY / MM-YYYY / YYYY",
                                          multiline=False, size_hint_x=0.30,
                                          font_size=dp(12))
        row_ctrl1.add_widget(btn_pilih_periode)
        row_ctrl1.add_widget(btn_pilih_sub)
        row_ctrl1.add_widget(self.inp_filter_lap)
        root_lap.add_widget(row_ctrl1)
        row_ctrl2 = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(6))
        self.spn_periode_lap = Spinner(
            text=mode_awal,
            values=["Laporan Hari Ini", "Laporan Bulanan", "Laporan Tahunan"],
            size_hint_x=0.58, font_size=dp(12))
        btn_hitung = Button(text="Tampilkan", size_hint_x=0.42,
                             background_color=C_AKSEN, bold=True, font_size=dp(12))
        row_ctrl2.add_widget(self.spn_periode_lap)
        row_ctrl2.add_widget(btn_hitung)
        root_lap.add_widget(row_ctrl2)
        scroll = ScrollView()
        lbl_laporan = Label(text="", font_size=dp(12.5), size_hint_y=None,
                              halign="left", valign="top")
        lbl_laporan.bind(width=lambda inst, val: setattr(inst, "text_size", (val, None)))
        lbl_laporan.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1]))
        scroll.add_widget(lbl_laporan)
        root_lap.add_widget(scroll)
        btn_pdf = Button(text="SIMPAN LAPORAN INI KE PDF", size_hint_y=None,
                           height=dp(46), background_color=C_BATAL, bold=True,
                           font_size=dp(13))
        root_lap.add_widget(btn_pdf)
        self.data_laporan_terakhir = {}
        self.area_konten.add_widget(root_lap)

        def saat_ganti_jenis(spinner, val, buka_sub_pop=False):
            sekarang = datetime.datetime.now()
            if val == "Laporan Hari Ini":
                self.inp_filter_lap.text = sekarang.strftime("%d-%m-%Y")
            elif val == "Laporan Bulanan":
                self.inp_filter_lap.text = sekarang.strftime("%m-%Y")
            else:
                self.inp_filter_lap.text = sekarang.strftime("%Y")
            hitung_dan_tampilkan()
            if buka_sub_pop:
                popup_pilih_sub_laporan()

        def hitung_dan_tampilkan(*_):
            jenis_periode = self.spn_periode_lap.text
            kunci_waktu = self.inp_filter_lap.text.strip()
            trx_semua = app.db["riwayat_transaksi"]
            if jenis_periode == "Laporan Hari Ini":
                trx_filtered = [t for t in trx_semua
                                if t.get("tanggal", "") == kunci_waktu]
                pengali_ops = 0
                judul_periode = f"HARIAN ({kunci_waktu})"
            elif jenis_periode == "Laporan Bulanan":
                trx_filtered = [t for t in trx_semua
                                if t.get("tanggal", "").endswith(kunci_waktu)]
                pengali_ops = 1
                judul_periode = f"BULANAN ({kunci_waktu})"
            else:
                trx_filtered = [t for t in trx_semua
                                if t.get("tanggal", "").endswith(kunci_waktu)]
                pengali_ops = 12
                judul_periode = f"TAHUNAN ({kunci_waktu})"
            total_omset = sum(t.get("total", 0) for t in trx_filtered)
            total_hpp = 0
            total_item = 0
            sub_tunai = {"trx": 0, "omset": 0}
            sub_qris = {"trx": 0, "omset": 0}
            sub_lain = {"trx": 0, "omset": 0}
            rekap_menu = {}
            sales_per_jam = {}
            for t in trx_filtered:
                m = t.get("metode", "Tunai").upper()
                nom = t.get("total", 0)
                if m == "TUNAI":
                    sub_tunai["trx"] += 1
                    sub_tunai["omset"] += nom
                elif m == "QRIS":
                    sub_qris["trx"] += 1
                    sub_qris["omset"] += nom
                else:
                    sub_lain["trx"] += 1
                    sub_lain["omset"] += nom
                wkt_trx = t.get("waktu", "00:00:00")
                jam_str = wkt_trx[:2] if len(wkt_trx) >= 2 else "00"
                slot_jam = f"{jam_str}:00 - {jam_str}:59"
                if slot_jam not in sales_per_jam:
                    sales_per_jam[slot_jam] = {"trx": 0, "omset": 0}
                sales_per_jam[slot_jam]["trx"] += 1
                sales_per_jam[slot_jam]["omset"] += nom
                for it in t.get("keranjang", []):
                    qty = int(it.get("jumlah", 0))
                    sub_it = int(it.get("subtotal", 0))
                    nama_mn = it.get("nama", "Menu")
                    total_hpp += int(it.get("hpp", 0)) * qty
                    total_item += qty
                    if nama_mn not in rekap_menu:
                        rekap_menu[nama_mn] = {"qty": 0, "omset": 0}
                    rekap_menu[nama_mn]["qty"] += qty
                    rekap_menu[nama_mn]["omset"] += sub_it
            gross_profit = total_omset - total_hpp
            biaya_ops_bulanan = sum(app.db["biaya_operasional"].values())
            total_biaya_ops = biaya_ops_bulanan * pengali_ops
            net_profit = gross_profit - total_biaya_ops
            status_rl = "LABA BERSIH" if net_profit >= 0 else "RUGI BERSIH"
            atv = (total_omset / len(trx_filtered)) if trx_filtered else 0
            gm_persen = (gross_profit / total_omset * 100) if total_omset > 0 else 0
            nm_persen = (net_profit / total_omset * 100) if total_omset > 0 else 0
            sec_metode = (
                f"[REKAP PER METODE BAYAR]\n"
                f"  - TUNAI : {sub_tunai['trx']} transaksi | Rp {sub_tunai['omset']:,}\n"
                f"  - QRIS  : {sub_qris['trx']} transaksi | Rp {sub_qris['omset']:,}\n"
            )
            if sub_lain["trx"] > 0:
                sec_metode += (f"  - Lain  : {sub_lain['trx']} transaksi | "
                               f"Rp {sub_lain['omset']:,}\n")
            sec_metode += (
                f"  ----------------------------------------\n"
                f"  TOTAL   : {len(trx_filtered)} transaksi ({total_item} porsi) "
                f"| Rp {total_omset:,}\n\n"
            )
            sec_keuangan = (
                f"[RINGKASAN KEUANGAN]\n"
                f"  Omset         : Rp {total_omset:,}\n"
                f"  HPP (modal)   : Rp {total_hpp:,}\n"
                f"  Laba Kotor    : Rp {gross_profit:,} ({gm_persen:.1f}%)\n"
                f"  Biaya Ops     : Rp {total_biaya_ops:,}\n"
                f"  {status_rl:<13} : Rp {net_profit:,} ({nm_persen:.1f}%)\n\n"
            )
            sec_stat = (
                f"[STATISTIK PENJUALAN]\n"
                f"  Transaksi     : {len(trx_filtered)}\n"
                f"  Item Terjual  : {total_item} porsi\n"
                f"  Rata-rata/Trx : Rp {int(atv):,}\n\n"
            )
            sec_menu = "[REKAP MENU TERLARIS]\n"
            menu_sorted = sorted(rekap_menu.items(),
                                  key=lambda x: x[1]["qty"], reverse=True)
            for i, (nm, d) in enumerate(menu_sorted[:20], 1):
                sec_menu += (f"  {i}. {nm[:22]:<22} | {d['qty']:>4} porsi | "
                             f"Rp {d['omset']:,}\n")
            sec_menu += "\n"
            sec_jam = "[PENJUALAN PER JAM]\n"
            for jam in sorted(sales_per_jam.keys()):
                d = sales_per_jam[jam]
                sec_jam += (f"  {jam:<15} | {d['trx']:>3} trx | "
                            f"Rp {d['omset']:,}\n")
            sec_jam += "\n"
            sec_pelanggan = ""
            if self.sub_laporan_aktif == "PER_PELANGGAN":
                filter_c = self.filter_pelanggan_laporan.lower()
                trx_cust = [t for t in trx_filtered
                            if filter_c in t.get("customer_nama", "").lower()]
                if trx_cust:
                    sec_pelanggan = (f"[LAPORAN CUSTOMER: "
                                     f"{self.filter_pelanggan_laporan}]\n")
                    tot_cust = sum(t.get("total", 0) for t in trx_cust)
                    sec_pelanggan += f"  Total transaksi: {len(trx_cust)}\n"
                    sec_pelanggan += f"  Total belanja: Rp {tot_cust:,}\n"
                    for t in trx_cust:
                        sec_pelanggan += (f"  - {t.get('tanggal')} "
                                          f"{t.get('waktu', '')[:5]} | "
                                          f"Rp {t.get('total', 0):,}\n")
                    sec_pelanggan += "\n"
            teks = f"LAPORAN {judul_periode}\n"
            teks += "=" * 45 + "\n"
            teks += f"Jenis Filter: {self.sub_laporan_aktif}\n\n"
            teks += sec_stat
            teks += sec_metode
            teks += sec_keuangan
            teks += sec_menu
            teks += sec_jam
            teks += sec_pelanggan
            lbl_laporan.text = teks
            self.data_laporan_terakhir = {
                "teks": teks,
                "judul": f"Laporan_{judul_periode.replace(' ', '_').replace('(', '').replace(')', '')}"
            }

        def popup_pilih_sub_laporan():
            box_sub = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
            options = ["SEMUA", "PER_METODE", "PER_MENU", "PER_PELANGGAN"]
            popup = Popup(title="Jenis Laporan", content=box_sub, size_hint=(0.88, 0.55))

            def pilih_opt(inst, opt):
                self.sub_laporan_aktif = opt
                if opt == "PER_PELANGGAN":
                    box_filter = BoxLayout(orientation="vertical", padding=dp(12),
                                              spacing=dp(8))
                    inp_fc = TextInput(hint_text="Nama customer",
                                          multiline=False, size_hint_y=None,
                                          height=dp(44), font_size=dp(14))
                    box_filter.add_widget(inp_fc)
                    rowb = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
                    b_ok = Button(text="Terapkan", background_color=C_SUKSES, bold=True)
                    b_cn = Button(text="Batal", background_color=C_BATAL)
                    rowb.add_widget(b_ok)
                    rowb.add_widget(b_cn)
                    box_filter.add_widget(rowb)
                    p2 = Popup(title="Filter Pelanggan", content=box_filter,
                                size_hint=(0.85, 0.4))
                    b_cn.bind(on_release=p2.dismiss)

                    def apply_cust(*_):
                        self.filter_pelanggan_laporan = inp_fc.text.strip()
                        p2.dismiss()
                        popup.dismiss()
                        hitung_dan_tampilkan()
                    b_ok.bind(on_release=apply_cust)
                    p2.open()
                else:
                    popup.dismiss()
                    hitung_dan_tampilkan()

            for opt in options:
                b = Button(text=opt.replace("_", " "), size_hint_y=None,
                            height=dp(44), background_color=C_AKSEN)
                b.bind(on_release=lambda inst, o=opt: pilih_opt(inst, o))
                box_sub.add_widget(b)
            popup.open()

        def simpan_pdf(*_):
            if not self.data_laporan_terakhir:
                tampilkan_pesan("Info", "Tampilkan laporan dulu.")
                return
            try:
                path = os.path.join(get_storage_dir(),
                                     f"{self.data_laporan_terakhir['judul']}.pdf")
                simpan_teks_ke_pdf_murni(self.data_laporan_terakhir["teks"], path)
                tampilkan_pesan("Sukses", f"PDF disimpan:\n{path}")
            except Exception as e:
                tampilkan_pesan("Gagal", f"Error: {e}")

        btn_hitung.bind(on_release=hitung_dan_tampilkan)
        btn_pdf.bind(on_release=simpan_pdf)
        btn_pilih_periode.bind(on_release=lambda *_: setattr(
            self.spn_periode_lap, "text",
            ["Laporan Hari Ini", "Laporan Bulanan", "Laporan Tahunan"][
                (["Laporan Hari Ini", "Laporan Bulanan", "Laporan Tahunan"]
                  .index(self.spn_periode_lap.text) + 1) % 3]))
        self.spn_periode_lap.bind(text=saat_ganti_jenis)
        btn_pilih_sub.bind(on_release=lambda *_: popup_pilih_sub_laporan())
        hitung_dan_tampilkan()
        if buka_popup_periode:
            popup_pilih_sub_laporan()

    # ---------- MANAJEMEN USER ----------
    def tampilkan_manajemen_user(self):
        app = App.get_running_app()
        if app.role_aktif != "owner":
            tampilkan_pesan("Akses Ditolak", "Hanya Owner yang dapat mengelola user.")
            return
        self.area_konten.clear_widgets()
        scroll = ScrollView()
        box = BoxLayout(orientation="vertical", size_hint_y=None,
                         spacing=dp(8), padding=dp(8))
        box.bind(minimum_height=box.setter("height"))
        box.add_widget(Label(text="MANAJEMEN USER & ROLE", bold=True,
                              font_size=dp(16), size_hint_y=None, height=dp(30)))
        inp_uname = TextInput(hint_text="Username baru", multiline=False,
                                size_hint_y=None, height=dp(42))
        inp_pass = TextInput(hint_text="Password", password=True, multiline=False,
                              size_hint_y=None, height=dp(42))
        inp_nama = TextInput(hint_text="Nama lengkap", multiline=False,
                              size_hint_y=None, height=dp(42))
        roles_list = list(app.db.get("roles", {}).keys()) or ["kasir"]
        spn_role = Spinner(text=roles_list[0], values=roles_list,
                             size_hint_y=None, height=dp(42))
        box.add_widget(inp_uname)
        box.add_widget(inp_pass)
        box.add_widget(inp_nama)
        box.add_widget(spn_role)

        def tambah_user(*_):
            u = inp_uname.text.strip()
            p = inp_pass.text.strip()
            n = inp_nama.text.strip()
            if not u or not p:
                tampilkan_pesan("Error", "Username dan password wajib diisi!")
                return
            if u in app.db["users"]:
                tampilkan_pesan("Error", f"Username '{u}' sudah ada!")
                return
            app.db["users"][u] = {"password": p, "role": spn_role.text, "nama": n or u}
            app.simpan_database()
            catat_audit(app.role_aktif, app.user_aktif, "USER_TAMBAH", f"user={u}")
            tampilkan_pesan("Sukses", f"User '{u}' ditambahkan.")
            self.tampilkan_manajemen_user()
        btn_add = Button(text="TAMBAH USER BARU", size_hint_y=None, height=dp(44),
                           background_color=C_SUKSES, bold=True)
        btn_add.bind(on_release=tambah_user)
        box.add_widget(btn_add)
        box.add_widget(Label(text="DAFTAR USER:", bold=True,
                              size_hint_y=None, height=dp(26)))
        for uname, uinfo in list(app.db["users"].items()):
            row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(4))
            row.add_widget(Label(
                text=f"{uname}\n{uinfo.get('nama', '-')} | {uinfo.get('role', '-')}",
                font_size=dp(11), halign="left"))
            b_pw = Button(text="PW", size_hint_x=None, width=dp(44),
                            background_color=C_WARNING, font_size=dp(11), bold=True)
            b_role = Button(text="Role", size_hint_x=None, width=dp(50),
                              background_color=C_AKSEN, font_size=dp(11), bold=True)
            b_del = Button(text="X", size_hint_x=None, width=dp(36),
                             background_color=C_BATAL, font_size=dp(11), bold=True,
                             disabled=(uname == "owner"))

            def ubah_pw(inst, u=uname):
                bx = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
                ti_pw = TextInput(hint_text="Password Baru", password=True,
                                    multiline=False, size_hint_y=None, height=dp(44))
                bx.add_widget(ti_pw)
                rb = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
                b_ok = Button(text="Simpan", background_color=C_SUKSES, bold=True)
                b_cn = Button(text="Batal", background_color=C_BATAL)
                rb.add_widget(b_ok)
                rb.add_widget(b_cn)
                bx.add_widget(rb)
                pp = Popup(title=f"Ganti PW: {u}", content=bx, size_hint=(0.85, 0.4))
                b_cn.bind(on_release=pp.dismiss)

                def do_pw(*_):
                    if ti_pw.text.strip():
                        app.db["users"][u]["password"] = ti_pw.text.strip()
                        app.simpan_database()
                        pp.dismiss()
                        tampilkan_pesan("Sukses", f"Password {u} diubah.")
                b_ok.bind(on_release=do_pw)
                pp.open()

            def ubah_role(inst, u=uname):
                bx = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
                bx.add_widget(Label(text=f"Pilih role baru untuk {u}:",
                                     size_hint_y=None, height=dp(24)))
                spn_r = Spinner(text=app.db["users"][u].get("role", "kasir"),
                                  values=list(app.db.get("roles", {}).keys()),
                                  size_hint_y=None, height=dp(44))
                bx.add_widget(spn_r)
                rb = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(6))
                b_ok = Button(text="Simpan", background_color=C_SUKSES, bold=True)
                b_cn = Button(text="Batal", background_color=C_BATAL)
                rb.add_widget(b_ok)
                rb.add_widget(b_cn)
                bx.add_widget(rb)
                pp = Popup(title=f"Ubah Role: {u}", content=bx, size_hint=(0.85, 0.4))
                b_cn.bind(on_release=pp.dismiss)

                def do_role(*_):
                    app.db["users"][u]["role"] = spn_r.text
                    app.simpan_database()
                    pp.dismiss()
                    tampilkan_pesan("Sukses", f"Role {u} diubah ke {spn_r.text}.")
                    self.tampilkan_manajemen_user()
                b_ok.bind(on_release=do_role)
                pp.open()

            def hapus_user(inst, u=uname):
                if u == "owner":
                    tampilkan_pesan("Error", "Owner tidak bisa dihapus!")
                    return
                if u == app.user_aktif:
                    tampilkan_pesan("Error", "Tidak bisa hapus user aktif!")
                    return
                del app.db["users"][u]
                app.simpan_database()
                catat_audit(app.role_aktif, app.user_aktif, "USER_HAPUS", f"user={u}")
                self.tampilkan_manajemen_user()
            b_pw.bind(on_release=ubah_pw)
            b_role.bind(on_release=ubah_role)
            b_del.bind(on_release=hapus_user)
            row.add_widget(b_pw)
            row.add_widget(b_role)
            row.add_widget(b_del)
            box.add_widget(row)
        scroll.add_widget(box)
        self.area_konten.add_widget(scroll)

    # ================= EDIT / HAPUS STRUK =================
    def tampilkan_edit_struk(self):
        app = App.get_running_app()
        bisa_edit = user_punya_izin(app, "edit_struk")
        bisa_hapus = user_punya_izin(app, "hapus_struk")
        if not bisa_edit and not bisa_hapus:
            tampilkan_pesan("Akses Ditolak",
                "Role Anda tidak memiliki izin Edit/Hapus Struk.")
            return
        self.area_konten.clear_widgets()
        scroll = ScrollView()
        container = BoxLayout(orientation="vertical", size_hint_y=None,
                              spacing=dp(8), padding=dp(8))
        container.bind(minimum_height=container.setter("height"))
        container.add_widget(Label(text="EDIT / HAPUS STRUK TRANSAKSI", bold=True,
                                    font_size=dp(16), size_hint_y=None, height=dp(30)))
        akses = []
        if bisa_edit: akses.append("EDIT")
        if bisa_hapus: akses.append("HAPUS")
        container.add_widget(Label(text=f"Akses Anda: {', '.join(akses)}",
                                    font_size=dp(12), size_hint_y=None, height=dp(22),
                                    color=(0.3, 1, 0.5, 1), bold=True))
        row1 = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        row1.add_widget(Label(text="Tanggal (DD-MM-YYYY):", size_hint_x=None,
                                width=dp(150), font_size=dp(12)))
        inp_tgl = TextInput(hint_text="Kosongkan = semua", multiline=False,
                              font_size=dp(13))
        row1.add_widget(inp_tgl)
        container.add_widget(row1)
        row2 = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(6))
        row2.add_widget(Label(text="Nama Customer:", size_hint_x=None,
                                width=dp(150), font_size=dp(12)))
        inp_cust = TextInput(hint_text="Kosongkan = semua", multiline=False,
                              font_size=dp(13))
        row2.add_widget(inp_cust)
        container.add_widget(row2)
        box_hasil = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        box_hasil.bind(minimum_height=box_hasil.setter("height"))
        container.add_widget(box_hasil)

        def cari_struk(*_):
            box_hasil.clear_widgets()
            tgl_cari = inp_tgl.text.strip()
            cust_cari = inp_cust.text.strip().lower()
            hasil = []
            for idx, t in enumerate(app.db["riwayat_transaksi"]):
                ok = True
                if tgl_cari and t.get("tanggal", "") != tgl_cari:
                    ok = False
                if cust_cari and cust_cari not in t.get("customer_nama", "").lower():
                    ok = False
                if ok:
                    hasil.append((idx, t))
            if not hasil:
                box_hasil.add_widget(Label(text="Tidak ada transaksi yang cocok.",
                                             size_hint_y=None, height=dp(40),
                                             font_size=dp(13), color=(1, 0.5, 0.5, 1)))
                return
            hasil.sort(key=lambda x: (x[1].get("tanggal", ""),
                                       x[1].get("waktu", "")), reverse=True)
            box_hasil.add_widget(Label(
                text=f"Ditemukan {len(hasil)} transaksi. Klik untuk detail:",
                size_hint_y=None, height=dp(26), font_size=dp(12.5), bold=True))
            for idx, t in hasil:
                nama = t.get("customer_nama") or "(tanpa nama)"
                tanda = " (diedit)" if t.get("diedit_oleh") else ""
                btn = Button(
                    text=f"{t.get('tanggal')} {t.get('waktu', '')[:5]}{tanda}\n"
                         f"{nama} | Meja {t.get('meja', '-')} | "
                         f"Rp {t.get('total', 0):,}",
                    size_hint_y=None, height=dp(58),
                    background_color=C_AKSEN, font_size=dp(11.5))
                btn.bind(on_release=lambda inst, i=idx: self.buka_detail_struk(i))
                box_hasil.add_widget(btn)

        btn_cari = Button(text="CARI STRUK", size_hint_y=None, height=dp(46),
                            background_color=C_SUKSES, bold=True, font_size=dp(14))
        btn_cari.bind(on_release=cari_struk)
        container.add_widget(btn_cari)

        def tampil_semua(*_):
            inp_tgl.text = ""
            inp_cust.text = ""
            cari_struk()
        btn_semua = Button(text="TAMPILKAN SEMUA TRANSAKSI", size_hint_y=None,
                             height=dp(40), background_color=C_ORANGE,
                             bold=True, font_size=dp(12))
        btn_semua.bind(on_release=tampil_semua)
        container.add_widget(btn_semua)
        scroll.add_widget(container)
        self.area_konten.add_widget(scroll)
        cari_struk()

    def buka_detail_struk(self, idx):
        app = App.get_running_app()
        if idx < 0 or idx >= len(app.db["riwayat_transaksi"]):
            tampilkan_pesan("Error", "Transaksi tidak ditemukan.")
            return
        nota = app.db["riwayat_transaksi"][idx]
        bisa_edit = user_punya_izin(app, "edit_struk")
        bisa_hapus = user_punya_izin(app, "hapus_struk")
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        info = (f"Tanggal: {nota.get('tanggal')} {nota.get('waktu', '')}\n"
                f"Kasir: {nota.get('kasir', '-')} | Metode: {nota.get('metode', '-')}\n"
                f"Customer: {nota.get('customer_nama') or '-'}\n"
                f"Total: Rp {nota.get('total', 0):,}")
        if nota.get("diedit_oleh"):
            info += f"\nDiedit oleh: {nota['diedit_oleh']} ({nota.get('diedit_pada', '')})"
        box.add_widget(Label(text=info, size_hint_y=None, height=dp(100),
                              font_size=dp(12), halign="left", color=C_WHITE))
        scroll_prev = ScrollView(size_hint_y=0.4)
        lbl_prev = Label(text=self.format_struk(nota), font_size=dp(11),
                          size_hint_y=None, halign="left", valign="top")
        lbl_prev.bind(width=lambda inst, v: setattr(inst, "text_size", (v, None)))
        lbl_prev.bind(texture_size=lambda inst, v: setattr(inst, "height", v[1]))
        scroll_prev.add_widget(lbl_prev)
        box.add_widget(scroll_prev)
        row_btn = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(6))
        btn_edit = Button(text="EDIT", background_color=C_AKSEN, bold=True,
                            font_size=dp(13), disabled=not bisa_edit)
        btn_hapus = Button(text="HAPUS", background_color=C_BATAL, bold=True,
                             font_size=dp(13), size_hint_x=None, width=dp(85),
                             disabled=not bisa_hapus)
        btn_tutup = Button(text="Tutup", background_color=C_PRIMARY,
                             font_size=dp(13), size_hint_x=None, width=dp(75))
        row_btn.add_widget(btn_edit)
        row_btn.add_widget(btn_hapus)
        row_btn.add_widget(btn_tutup)
        box.add_widget(row_btn)
        popup = Popup(title="Detail Struk", content=box, size_hint=(0.94, 0.9))
        btn_tutup.bind(on_release=popup.dismiss)
        btn_edit.bind(on_release=lambda *_: (popup.dismiss(),
                                               self.dialog_edit_transaksi(idx)))
        btn_hapus.bind(on_release=lambda *_: (popup.dismiss(),
                                                self.konfirmasi_hapus_transaksi(idx)))
        popup.open()

    def dialog_edit_transaksi(self, idx):
        app = App.get_running_app()
        if not user_punya_izin(app, "edit_struk"):
            tampilkan_pesan("Akses Ditolak",
                "Hanya Chief / Owner yang bisa edit transaksi.")
            return
        nota_orig = app.db["riwayat_transaksi"][idx]
        keranjang_edit = copy.deepcopy(nota_orig.get("keranjang", []))
        diskon_awal = int(nota_orig.get("diskon", 0))
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))
        box.add_widget(Label(text="Nama Customer:", size_hint_y=None, height=dp(20),
                              font_size=dp(12), halign="left"))
        inp_cust = TextInput(text=nota_orig.get("customer_nama", ""),
                              multiline=False, size_hint_y=None,
                              height=dp(42), font_size=dp(13))
        box.add_widget(inp_cust)
        box.add_widget(Label(text="Diskon (Rp):", size_hint_y=None, height=dp(20),
                              font_size=dp(12), halign="left"))
        inp_disk = TextInput(text=str(diskon_awal), input_filter="int",
                              multiline=False, size_hint_y=None,
                              height=dp(42), font_size=dp(13))
        box.add_widget(inp_disk)
        box.add_widget(Label(text="Item dalam struk (ubah qty / hapus):",
                              size_hint_y=None, height=dp(22),
                              font_size=dp(12), bold=True))
        scroll_items = ScrollView(size_hint_y=0.4)
        lst_items = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        lst_items.bind(minimum_height=lst_items.setter("height"))
        scroll_items.add_widget(lst_items)
        box.add_widget(scroll_items)
        lbl_total = Label(text="", size_hint_y=None, height=dp(32), bold=True,
                            font_size=dp(14), color=(0.2, 0.9, 0.4, 1))
        box.add_widget(lbl_total)

        def hitung_ulang():
            sub = sum(i["subtotal"] for i in keranjang_edit)
            try:
                disk = int(inp_disk.text.strip() or 0)
            except ValueError:
                disk = 0
            disk = min(sub, disk)
            total = max(0, sub - disk)
            lbl_total.text = (f"Subtotal: Rp {sub:,} | Diskon: Rp {disk:,} | "
                              f"TOTAL: Rp {total:,}")
            return sub, disk, total

        def render_items():
            lst_items.clear_widgets()
            if not keranjang_edit:
                lst_items.add_widget(Label(
                    text="(keranjang kosong - klik Tambah Item)",
                    size_hint_y=None, height=dp(30),
                    font_size=dp(12), color=(0.7, 0.7, 0.7, 1)))
                hitung_ulang()
                return
            for i_idx, item in enumerate(keranjang_edit):
                row = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(3))
                row.add_widget(Label(text=item["nama"], size_hint_x=0.45,
                                      font_size=dp(12), halign="left"))
                row.add_widget(Label(text=f"x{item['jumlah']}", size_hint_x=0.15,
                                      font_size=dp(12)))
                b_min = Button(text="-", size_hint_x=None, width=dp(30),
                                background_color=C_WARNING, font_size=dp(12))
                b_plus = Button(text="+", size_hint_x=None, width=dp(30),
                                 background_color=C_SUKSES, font_size=dp(12))
                b_del = Button(text="X", size_hint_x=None, width=dp(30),
                                background_color=C_BATAL, font_size=dp(12))

                def ubah_qty(inst, ii=i_idx, d=1):
                    if not (0 <= ii < len(keranjang_edit)):
                        return
                    keranjang_edit[ii]["jumlah"] += d
                    if keranjang_edit[ii]["jumlah"] <= 0:
                        keranjang_edit.pop(ii)
                    else:
                        keranjang_edit[ii]["subtotal"] = (
                            keranjang_edit[ii]["harga"] * keranjang_edit[ii]["jumlah"])
                    render_items()

                def hapus_item(inst, ii=i_idx):
                    if 0 <= ii < len(keranjang_edit):
                        keranjang_edit.pop(ii)
                    render_items()
                b_min.bind(on_release=lambda inst, ii=i_idx: ubah_qty(inst, ii, -1))
                b_plus.bind(on_release=lambda inst, ii=i_idx: ubah_qty(inst, ii, 1))
                b_del.bind(on_release=lambda inst, ii=i_idx: hapus_item(inst, ii))
                row.add_widget(b_min)
                row.add_widget(b_plus)
                row.add_widget(b_del)
                lst_items.add_widget(row)
            hitung_ulang()

        btn_add = Button(text="+ TAMBAH ITEM DARI MENU", size_hint_y=None,
                           height=dp(40), background_color=C_PRIMARY,
                           bold=True, font_size=dp(12))
        box.add_widget(btn_add)

        def buka_tambah_menu(*_):
            p_add = Popup(title="Tambah Item dari Menu", size_hint=(0.9, 0.78))
            cont = BoxLayout(orientation="vertical", padding=dp(8), spacing=dp(5))
            sc = ScrollView()
            gl = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
            gl.bind(minimum_height=gl.setter("height"))

            def pilih(inst, it=it, k=kode):
                for e in keranjang_edit:
                    if e.get("kode") == k or e["nama"] == it["nama"]:
                        e["jumlah"] += 1
                        e["subtotal"] = e["harga"] * e["jumlah"]
                        break
                else:
                    keranjang_edit.append({
                        "kode": k, "nama": it["nama"], "harga": it["harga"],
                        "hpp": it.get("hpp", 0), "jumlah": 1,
                        "subtotal": it["harga"], "kategori": it.get("kategori", "")
                    })
                p_add.dismiss()
                render_items()
            for kode, it in app.db["menu"].items():
                b = Button(text=f"{it['nama']} - Rp {it['harga']:,}",
                             size_hint_y=None, height=dp(42),
                             background_color=C_AKSEN, font_size=dp(13))
                b.bind(on_release=pilih)
                gl.add_widget(b)
            sc.add_widget(gl)
            cont.add_widget(sc)
            btn_close = Button(text="Tutup", size_hint_y=None, height=dp(40),
                                 background_color=C_BATAL)
            btn_close.bind(on_release=p_add.dismiss)
            cont.add_widget(btn_close)
            p_add.content = cont
            p_add.open()
        btn_add.bind(on_release=buka_tambah_menu)
        inp_disk.bind(text=lambda inst, v: hitung_ulang())
        row_btn = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        btn_simpan = Button(text="SIMPAN PERUBAHAN", background_color=C_SUKSES,
                              bold=True, font_size=dp(13))
        btn_batal = Button(text="Batal", size_hint_x=None, width=dp(80),
                             background_color=C_BATAL, font_size=dp(13))
        row_btn.add_widget(btn_simpan)
        row_btn.add_widget(btn_batal)
        box.add_widget(row_btn)
        popup = Popup(title="Edit Transaksi", content=box, size_hint=(0.94, 0.92),
                       pos_hint={"center_x": 0.5, "top": 0.98})
        btn_batal.bind(on_release=popup.dismiss)

        def simpan_edit(*_):
            if not keranjang_edit:
                tampilkan_pesan("Error",
                    "Keranjang tidak boleh kosong.\n"
                    "Gunakan HAPUS jika ingin menghapus transaksi.")
                return
            sub, disk, total = hitung_ulang()
            for it in nota_orig.get("keranjang", []):
                k = it.get("kode")
                if k and k in app.db["menu"]:
                    app.db["menu"][k]["stok"] = (int(app.db["menu"][k].get("stok", 0))
                                                  + int(it["jumlah"]))
            for it in keranjang_edit:
                k = it.get("kode")
                if k and k in app.db["menu"]:
                    app.db["menu"][k]["stok"] = max(0,
                        int(app.db["menu"][k].get("stok", 0)) - int(it["jumlah"]))
            total_lama = nota_orig.get("total", 0)
            try:
                app.saldo_kas = app.saldo_kas - total_lama + total
            except Exception:
                pass
            nota_orig["keranjang"] = copy.deepcopy(keranjang_edit)
            nota_orig["customer_nama"] = inp_cust.text.strip()
            nota_orig["total_awal"] = sub
            nota_orig["diskon"] = disk
            nota_orig["total"] = total
            nota_orig["diedit_oleh"] = app.user_aktif
            nota_orig["diedit_pada"] = datetime.datetime.now().strftime(
                "%Y-%m-%d %H:%M:%S")
            app.db["riwayat_transaksi"][idx] = nota_orig
            app.simpan_database()
            catat_audit(app.role_aktif, app.user_aktif, "STRUK_EDIT",
                          f"idx={idx} total_lama={total_lama} total_baru={total}")
            popup.dismiss()
            tampilkan_pesan("Sukses",
                f"Transaksi berhasil diubah.\nTotal baru: Rp {total:,}\n"
                f"Stok & saldo kas disesuaikan.")
            self.lbl_status.text = (f"{app.user_aktif} ({app.role_aktif.upper()}) "
                                     f"| Rp {app.saldo_kas:,}")
            self.tampilkan_edit_struk()
        btn_simpan.bind(on_release=simpan_edit)
        render_items()
        popup.open()

    def konfirmasi_hapus_transaksi(self, idx):
        app = App.get_running_app()
        if not user_punya_izin(app, "hapus_struk"):
            tampilkan_pesan("Akses Ditolak",
                "Hanya Chief Warung / Owner yang boleh menghapus struk.")
            return
        if idx < 0 or idx >= len(app.db["riwayat_transaksi"]):
            return
        nota = app.db["riwayat_transaksi"][idx]
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        box.add_widget(Label(
            text=(f"Yakin MENGHAPUS transaksi ini?\n\n"
                  f"Tanggal : {nota.get('tanggal')} {nota.get('waktu', '')}\n"
                  f"Customer: {nota.get('customer_nama') or '-'}\n"
                  f"Total   : Rp {nota.get('total', 0):,}\n\n"
                  f"Stok akan dikembalikan & saldo kas disesuaikan.\n"
                  f"Tindakan ini TIDAK dapat dibatalkan!"),
            font_size=dp(13), halign="center"))
        row = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        btn_ya = Button(text="YA, HAPUS", background_color=C_BATAL,
                         bold=True, font_size=dp(13))
        btn_tidak = Button(text="Batal", background_color=C_PRIMARY, font_size=dp(13))
        row.add_widget(btn_ya)
        row.add_widget(btn_tidak)
        box.add_widget(row)
        popup = Popup(title="Konfirmasi Hapus Struk", content=box, size_hint=(0.9, 0.55))
        btn_tidak.bind(on_release=popup.dismiss)

        def do_hapus(*_):
            for it in nota.get("keranjang", []):
                k = it.get("kode")
                if k and k in app.db["menu"]:
                    app.db["menu"][k]["stok"] = (int(app.db["menu"][k].get("stok", 0))
                                                  + int(it["jumlah"]))
            try:
                app.saldo_kas -= nota.get("total", 0)
            except Exception:
                pass
            app.db["riwayat_transaksi"].pop(idx)
            app.simpan_database()
            catat_audit(app.role_aktif, app.user_aktif, "STRUK_HAPUS",
                          f"idx={idx} total={nota.get('total', 0)}")
            popup.dismiss()
            tampilkan_pesan("Terhapus",
                "Transaksi dihapus, stok & saldo kas dikembalikan.")
            self.lbl_status.text = (f"{app.user_aktif} ({app.role_aktif.upper()}) "
                                     f"| Rp {app.saldo_kas:,}")
            self.tampilkan_edit_struk()
        btn_ya.bind(on_release=do_hapus)
        popup.open()

    # ================= MANAJEMEN ROLE =================
    def tampilkan_manajemen_role(self):
        app = App.get_running_app()
        if not user_punya_izin(app, "kelola_role"):
            tampilkan_pesan("Akses Ditolak", "Hanya Owner yang dapat mengelola Role.")
            return
        self.area_konten.clear_widgets()
        scroll = ScrollView()
        container = BoxLayout(orientation="vertical", size_hint_y=None,
                               spacing=dp(8), padding=dp(8))
        container.bind(minimum_height=container.setter("height"))
        container.add_widget(Label(text="MANAJEMEN ROLE & IZIN AKSES", bold=True,
                                     font_size=dp(16), size_hint_y=None, height=dp(30)))
        roles = app.db.get("roles", {})
        for role_key, role_data in list(roles.items()):
            row = BoxLayout(size_hint_y=None, height=dp(86), spacing=dp(4))
            perms_str = ", ".join(role_data.get("permissions", [])) or "(kosong)"
            info = (f"[{role_key}] {role_data.get('nama', '-')}\n"
                    f"Level: {role_data.get('level', 0)}\n"
                    f"Izin: {perms_str}")
            row.add_widget(Label(text=info, font_size=dp(10.5), halign="left"))
            b_edit = Button(text="Edit", size_hint_x=None, width=dp(52),
                              background_color=C_AKSEN, font_size=dp(11), bold=True)
            b_del = Button(text="Hapus", size_hint_x=None, width=dp(52),
                             background_color=C_BATAL, font_size=dp(11), bold=True,
                             disabled=(role_key == "owner"))
            b_edit.bind(on_release=lambda inst, rk=role_key: self.dialog_edit_role(rk))
            b_del.bind(on_release=lambda inst, rk=role_key: self.hapus_role(rk))
            row.add_widget(b_edit)
            row.add_widget(b_del)
            container.add_widget(row)
        row_new = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        inp_new = TextInput(hint_text="Nama role baru (cth: supervisor)",
                              multiline=False, font_size=dp(13))
        b_new = Button(text="+ Tambah Role", size_hint_x=None, width=dp(115),
                         background_color=C_SUKSES, bold=True, font_size=dp(12))
        row_new.add_widget(inp_new)
        row_new.add_widget(b_new)
        container.add_widget(row_new)

        def tambah_role(*_):
            nama = inp_new.text.strip().lower().replace(" ", "_")
            if not nama:
                tampilkan_pesan("Error", "Nama role tidak boleh kosong")
                return
            if nama in app.db["roles"]:
                tampilkan_pesan("Error", "Role sudah ada")
                return
            app.db["roles"][nama] = {
                "nama": inp_new.text.strip(), "level": 10, "permissions": []
            }
            app.simpan_database()
            catat_audit(app.role_aktif, app.user_aktif, "ROLE_TAMBAH", f"role={nama}")
            self.tampilkan_manajemen_role()
        b_new.bind(on_release=tambah_role)
        container.add_widget(Label(
            text=("\nPERMISSION YANG TERSEDIA:\n"
                  "  edit_struk      = Edit transaksi struk\n"
                  "  hapus_struk     = Hapus transaksi\n"
                  "  kelola_role     = Kelola role & permission\n"
                  "  kelola_user     = Kelola user\n"
                  "  laporan         = Akses laporan\n"
                  "  edit_menu       = Edit menu & stok\n"
                  "  biaya_ops       = Biaya operasional\n"
                  "  profil_warung   = Profil warung\n"
                  "  kelola_pelanggan= Database pelanggan\n"
                  "  kelola_printer  = Setting printer\n"
                  "  *               = FULL ACCESS (khusus owner)"),
            font_size=dp(11), size_hint_y=None, height=dp(230), halign="left"))
        scroll.add_widget(container)
        self.area_konten.add_widget(scroll)

    def dialog_edit_role(self, role_key):
        app = App.get_running_app()
        if not user_punya_izin(app, "kelola_role"):
            return
        if role_key not in app.db.get("roles", {}):
            return
        role_data = app.db["roles"][role_key]
        all_perms = ["edit_struk", "hapus_struk", "kelola_role", "kelola_user",
                     "laporan", "edit_menu", "biaya_ops", "profil_warung",
                     "kelola_pelanggan", "kelola_printer"]
        box = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))
        box.add_widget(Label(text=f"Nama Role ({role_key}):", size_hint_y=None,
                              height=dp(20), font_size=dp(12), halign="left"))
        inp_nama = TextInput(text=role_data.get("nama", role_key), multiline=False,
                              size_hint_y=None, height=dp(40), font_size=dp(13))
        box.add_widget(inp_nama)
        box.add_widget(Label(text="Level (semakin tinggi semakin kuat):",
                              size_hint_y=None, height=dp(20), font_size=dp(12),
                              halign="left"))
        inp_level = TextInput(text=str(role_data.get("level", 10)), input_filter="int",
                                multiline=False, size_hint_y=None,
                                height=dp(40), font_size=dp(13))
        box.add_widget(inp_level)
        box.add_widget(Label(text="Pilih Permission:", size_hint_y=None,
                              height=dp(22), font_size=dp(12), bold=True))
        scroll = ScrollView(size_hint_y=0.55)
        lst = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2))
        lst.bind(minimum_height=lst.setter("height"))
        scroll.add_widget(lst)
        box.add_widget(scroll)
        current = set(role_data.get("permissions", []))
        chk_map = {}
        for perm in all_perms:
            row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(4))
            chk = CheckBox(active=perm in current, size_hint_x=None, width=dp(40))
            row.add_widget(chk)
            row.add_widget(Label(text=perm, font_size=dp(12), halign="left"))
            lst.add_widget(row)
            chk_map[perm] = chk
        row_all = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(4))
        chk_all = CheckBox(active=("*" in current), size_hint_x=None, width=dp(40))
        row_all.add_widget(chk_all)
        row_all.add_widget(Label(text="* FULL ACCESS (khusus Owner)",
                                   font_size=dp(12), bold=True,
                                   color=(1, 0.85, 0.2, 1)))
        lst.add_widget(row_all)
        row_btn = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(6))
        b_save = Button(text="Simpan", background_color=C_SUKSES, bold=True,
                         font_size=dp(13))
        b_cancel = Button(text="Batal", size_hint_x=None, width=dp(80),
                            background_color=C_BATAL, font_size=dp(13))
        row_btn.add_widget(b_save)
        row_btn.add_widget(b_cancel)
        box.add_widget(row_btn)
        popup = Popup(title=f"Edit Role: {role_key}", content=box,
                       size_hint=(0.92, 0.92),
                       pos_hint={"center_x": 0.5, "top": 0.98})
        b_cancel.bind(on_release=popup.dismiss)

        def simpan_role(*_):
            try:
                lvl = int(inp_level.text.strip() or 10)
            except ValueError:
                lvl = 10
            perms = [p for p in all_perms if chk_map[p].active]
            if chk_all.active:
                perms = ["*"]
            role_data["nama"] = inp_nama.text.strip() or role_key
            role_data["level"] = lvl
            role_data["permissions"] = perms
            app.simpan_database()
            catat_audit(app.role_aktif, app.user_aktif, "ROLE_EDIT",
                          f"role={role_key}")
            popup.dismiss()
            self.tampilkan_manajemen_role()
        b_save.bind(on_release=simpan_role)
        popup.open()

    def hapus_role(self, role_key):
        app = App.get_running_app()
        if not user_punya_izin(app, "kelola_role"):
            return
        if role_key == "owner":
            tampilkan_pesan("Error", "Role 'owner' tidak dapat dihapus!")
            return
        for uname, udata in app.db.get("users", {}).items():
            if udata.get("role") == role_key:
                tampilkan_pesan("Tidak Bisa Hapus",
                    f"Masih ada user '{uname}' dengan role ini.\n"
                    f"Ubah role user tersebut terlebih dahulu.")
                return
        del app.db["roles"][role_key]
        app.simpan_database()
        catat_audit(app.role_aktif, app.user_aktif, "ROLE_HAPUS", f"role={role_key}")
        tampilkan_pesan("Sukses", f"Role '{role_key}' telah dihapus.")
        self.tampilkan_manajemen_role()


# ================= APP =================
class KasirWarungApp(App):
    def build(self):
        self.title = "Kasir Warung"
        self.user_aktif = None
        self.role_aktif = None
        self.modal_awal = 0
        self.saldo_kas = 0
        self.bt_manager = BluetoothPrinterManager()
        self.db = copy.deepcopy(DATA_AWAL)
        self.muat_database()
        sm = ScreenManager()
        self.login_screen = LoginScreen(name="login")
        self.main_screen = MainScreen(name="main")
        sm.add_widget(self.login_screen)
        sm.add_widget(self.main_screen)
        return sm

    def muat_database(self):
        try:
            path = os.path.join(get_storage_dir(), "kasir_data.json")
        except Exception:
            path = os.path.join(os.getcwd(), "kasir_data.json")
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                for k, v in DATA_AWAL.items():
                    if k not in loaded:
                        loaded[k] = copy.deepcopy(v)
                if "roles" not in loaded:
                    loaded["roles"] = copy.deepcopy(DATA_AWAL["roles"])
                self.db = loaded
            except Exception:
                self.db = copy.deepcopy(DATA_AWAL)
        else:
            self.db = copy.deepcopy(DATA_AWAL)

    def simpan_database(self):
        try:
            path = os.path.join(get_storage_dir(), "kasir_data.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.db, f, indent=2, ensure_ascii=False)
        except Exception:
            pass


if __name__ == "__main__":
    KasirWarungApp().run()