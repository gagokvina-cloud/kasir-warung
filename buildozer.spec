[app]
title = Kasir Warung
package.name = kasirwarung
package.domain = org.warung
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 1.0.0

# PIN VERSI PYTHON & DEPS
requirements = python3==3.10.11,hostpython3==3.10.11,kivy==2.3.0,pyjnius,android,certifi,urllib3,chardet,idna

# IZIN ANDROID LENGKAP UNTUK BLUETOOTH
android.permissions = android.permission.BLUETOOTH, android.permission.BLUETOOTH_ADMIN, android.permission.BLUETOOTH_SCAN, android.permission.BLUETOOTH_CONNECT, android.permission.ACCESS_FINE_LOCATION, android.permission.ACCESS_COARSE_LOCATION, android.permission.WRITE_EXTERNAL_STORAGE, android.permission.READ_EXTERNAL_STORAGE

# API & NDK TERKUNCI
android.api = 33
android.minapi = 24
android.ndk = 25b
android.sdk = 24
android.buildtools = 30.0.3

# PAKSA BRANCH DEVELOP (PENTING AGAR TIDAK ERROR DI NDK 25b)
p4a.branch = develop

# OPSIONAL: Matikan strip jika gradle loop
# android.strip_binaries = False

[buildozer]
log_level = 2
warn_on_root = 1