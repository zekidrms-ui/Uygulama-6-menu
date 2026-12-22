[app]

# Uygulama adı (telefonda görünen)
title = Yönetim Merkezi

# Paket kimliği: com.ornek.fatihkalem -> kendi adınıza göre değiştirebilirsiniz
package.name = yonetimmerkezi
package.domain = org.zd

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
source.exclude_dirs = .github, .buildozer, bin, .git, javasrc
source.exclude_patterns = p4a_hook.py,ZDapp.py

version = 1.1

# Gerekli kütüphaneler
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,pyjnius,android,sqlite3,pillow,openpyxl,et_xmlfile

# Ekran yönü: portrait (dikey), landscape (yatay), all (hepsi)
orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/icon.png
android.presplash_color = #FFFFFF

# Android izinleri (internet + dosya erişimi)
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE,SYSTEM_ALERT_WINDOW,FOREGROUND_SERVICE,FOREGROUND_SERVICE_MEDIA_PROJECTION
# Depoda javasrc klasoru ve p4a_hook.py VARSA alttaki iki satirin basindaki # isaretini silin
# android.add_src = javasrc
# p4a.hook = p4a_hook.py

android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

# Ekran görüntüsünde alttaki uygulamayı da yakalamak için (MediaProjection):
# Java kaynakları + manifeste servisi ekleyen p4a kancası
# android.add_src = javasrc
# p4a.hook = p4a_hook.py
android.allow_backup = True

# python-for-android'in kararlı sürümü (yeni Python 3.14 ile Kivy derlenmiyor)
p4a.branch = v2024.01.21

[buildozer]

log_level = 2
warn_on_root = 1
