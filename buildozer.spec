[app]
title = Kasir Warung
package.name = kasirwarung
package.domain = org.warung
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 1.0.0

requirements = python3==3.10.11,hostpython3==3.10.11,kivy==2.3.1,pyjnius,android,certifi,urllib3,chardet,idna

android.permissions = android.permission.BLUETOOTH, android.permission.BLUETOOTH_ADMIN, android.permission.BLUETOOTH_SCAN, android.permission.BLUETOOTH_CONNECT, android.permission.ACCESS_FINE_LOCATION, android.permission.ACCESS_COARSE_LOCATION, android.permission.WRITE_EXTERNAL_STORAGE, android.permission.READ_EXTERNAL_STORAGE

android.api = 34
android.minapi = 24
android.ndk = 28c
android.buildtools = 34.0.0

android.accept_sdk_license = True

# 👇 Hemat 50% waktu & RAM — hanya build ARM64 (99% HP modern)
android.archs = arm64-v8a

p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 1
