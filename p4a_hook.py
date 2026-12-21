# python-for-android kancasi: APK derlenmeden hemen once AndroidManifest
# sablonuna ekran yakalama servisini ekler.
import os

SERVICE = (
    '<service android:name="com.ornek.zekikalem.CaptureService" '
    'android:exported="false" '
    'android:foregroundServiceType="mediaProjection" />'
)


def before_apk_build(toolchain):
    path = os.path.join("templates", "AndroidManifest.tmpl.xml")
    with open(path, encoding="utf-8") as f:
        xml = f.read()
    if "CaptureService" in xml:
        return
    marker = "</application>"
    if marker not in xml:
        raise RuntimeError("AndroidManifest sablonunda </application> yok")
    xml = xml.replace(marker, "    " + SERVICE + "\n    " + marker, 1)
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)
    print("[zekikalem] CaptureService manifeste eklendi")
