[app]
title = Yönetim Merkezi
package.name = zdmenu
package.domain = org.zd
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ttf
version = 1.0

requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,sqlite3,pillow,openpyxl,et_xmlfile,pyjnius,android

icon.filename = %(source.dir)s/icon.png
icon.adaptive_foreground.filename = %(source.dir)s/icon_fg.png
icon.adaptive_background.filename = %(source.dir)s/icon_bg.png
orientation = portrait
fullscreen = 0

# Depolama izinleri (ZDdrive klasörü ve yedekler için)
android.permissions = READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE

android.api = 33
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
android.allow_backup = True

p4a.branch = v2024.01.21

source.exclude_dirs = .github, .buildozer, bin, venv, __pycache__

[buildozer]
log_level = 2
warn_on_root = 1
