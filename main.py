####ZD MENU
####
#######
#####
#####
#####
#####
#####
#####
#####
####
#
#
#
#
#
#
#
#
#
#
#
#
import kivy
kivy.require("2.0.0")
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.filechooser import FileChooserListView
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp
from kivy.properties import ListProperty, NumericProperty
from kivy.utils import get_color_from_hex, escape_markup
from kivy.clock import Clock
from kivy.utils import platform
import os
import sys
import copy
import json
import time
import pprint
import traceback

# Bu dosyanın kendi yolu (çalışma dizini değişse bile bozulmaz)
SCRIPT_PATH = os.path.abspath(__file__)

LONG_PRESS_SECONDS = 1         # uzun basma süresi (saniye)
MAX_BACKUPS = 5                 # saklanacak en fazla yedek sayısı
EMPTY_NAME = "? Boş Buton"
EMPTY_COLOR = [0.6, 0.6, 0.6, 1]
DEFAULT_COLOR = [0.1, 0.5, 0.8, 1]
PALETTE = ["#1A80CC", "#33A6E6", "#4DB3B3", "#66CC99", "#2E9E4F", "#B3802E",
           "#E8A020", "#D94040", "#E0589B", "#8E5BD0", "#5A6B7B", "#999999"]

# Ayar bloklarının sınır satırları. Bu satırları SİLMEYİN/DEĞİŞTİRMEYİN.
CFG_BEGIN = "# >>> BUTON_AYARLARI_BASLA (program otomatik günceller)"
CFG_END = "# <<< BUTON_AYARLARI_BITIS"
STORE_NAME = "ZDmenu_Backup.json"   # kalıcı ayar + yedek dosyası

# >>> BUTON_AYARLARI_BASLA (program otomatik günceller)
BUTTONS = [   {   'name': 'ZD todo',
        'path': '/storage/emulated/0/ZDdrive/ZD todo/ZDtodo.py',
        'workdir': '/storage/emulated/0/ZDdrive/ZD todo',
        'color': [0.102, 0.502, 0.8, 1]},
    {   'name': 'ZD Hesap',
        'path': '/storage/emulated/0/ZDdrive/ZDHesap27/ZD2027.py',
        'workdir': '/storage/emulated/0/ZDdrive/ZDHesap27',
        'color': [0.2, 0.6, 0.902, 1]},
    {   'name': 'ZD Takip',
        'path': '/storage/emulated/0/ZDdrive/ZDtakip27/ZDTakip27.py',
        'workdir': '/storage/emulated/0/ZDdrive/ZDtakip27',
        'color': [0.298, 0.698, 0.698, 1]},
    {   'name': 'ZD Kira',
        'path': '/storage/emulated/0/ZDdrive/ZDkira/ZDKira.py',
        'workdir': '/storage/emulated/0/ZDdrive/ZDkira',
        'color': [0.4, 0.8, 0.6, 1]},
    {   'name': 'Zekikalem',
        'path': '/storage/emulated/0/ZDdrive/ZDkalem/zekikalem.py',
        'workdir': '/storage/emulated/0/ZDdrive/ZDkalem',
        'color': [0.698, 0.502, 0.2, 1]},
    {'name': '? Boş Buton 1', 'path': '', 'color': [0.6, 0.6, 0.6, 1]},
    {'name': '? Boş Buton 2', 'path': '', 'color': [0.6, 0.6, 0.6, 1]},
    {'name': '? Boş Buton 3', 'path': '', 'color': [0.6, 0.6, 0.6, 1]},
    {'name': 'Çıkış', 'path': 'exit', 'color': [0.8, 0.2, 0.2, 1]}]
# <<< BUTON_AYARLARI_BITIS

# ====================== Yardımcı fonksiyonlar ======================
def save_block_to_self(begin_marker, end_marker, var_name, value):
    """Bu .py dosyasındaki işaretli bloğu yeni değerle yeniden yazar."""
    with open(SCRIPT_PATH, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)

    begin = end = None
    for i, line in enumerate(lines):
        s = line.strip()
        if begin is None and s == begin_marker:
            begin = i
        elif begin is not None and s == end_marker:
            end = i
            break
    if begin is None or end is None:
        raise RuntimeError("Ayar bloğu bulunamadı (sınır satırları silinmiş).")

    block = var_name + " = " + pprint.pformat(value, indent=4, width=100, sort_dicts=False)
    new_lines = lines[:begin + 1] + block.split("\n") + lines[end:]

    tmp = SCRIPT_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(nl.join(new_lines))
    os.replace(tmp, SCRIPT_PATH)


def find_store_path():
    """Kalıcı ayar/yedek dosyasının yolunu bulur (önce varolan dosya, yoksa yazılabilir klasör)."""
    cands = ["/storage/emulated/0/ZDdrive", os.path.dirname(SCRIPT_PATH),
             os.path.expanduser("~"), os.getcwd()]
    for d in cands:
        p = os.path.join(d, STORE_NAME)
        if os.path.isfile(p):
            return p
    for d in cands:
        try:
            if not os.path.isdir(d):
                continue
            t = os.path.join(d, ".zdmenu_test")
            with open(t, "w") as f:
                f.write("1")
            os.remove(t)
            return os.path.join(d, STORE_NAME)
        except Exception:
            continue
    return os.path.join(os.getcwd(), STORE_NAME)


def write_store(path, buttons, backups):
    """Ayarları + yedekleri dış dosyaya yazar (hata olursa istisna fırlatır)."""
    data = {"version": 1, "saved": time.strftime("%d.%m.%Y %H:%M:%S"),
            "buttons": buttons, "backups": backups}
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


def load_store(path):
    """(buttons, backups, hata) döndürür. Dosya yoksa gömülü varsayılanlar kullanılır."""
    buttons, backups, err = copy.deepcopy(BUTTONS), [], None
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d.get("buttons"), list) and d["buttons"]:
                buttons = d["buttons"]
            if isinstance(d.get("backups"), list):
                backups = d["backups"]
        except Exception as e:
            err = f"{path}\n{e}"
            try:
                os.replace(path, path + ".bad")
            except Exception:
                pass
    return buttons, backups, err


def color_to_hex(c):
    return "#%02X%02X%02X" % tuple(int(round(max(0, min(1, x)) * 255)) for x in c[:3])


def hex_to_color(h):
    h = h.strip()
    if not h.startswith("#"):
        h = "#" + h
    if len(h) == 4:
        h = "#" + "".join(ch * 2 for ch in h[1:])
    if len(h) != 7:
        raise ValueError("Geçersiz renk")
    int(h[1:], 16)
    return [round(x, 3) for x in get_color_from_hex(h)[:3]] + [1]


def show_message(title, message):
    box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
    lbl = Label(text=message, halign="center", valign="middle")
    lbl.bind(size=lbl.setter("text_size"))
    box.add_widget(lbl)
    btn = Button(text="Tamam", size_hint_y=None, height=dp(50))
    box.add_widget(btn)
    popup = Popup(title=title, content=box, size_hint=(0.85, 0.4))
    btn.bind(on_release=popup.dismiss)
    popup.open()


def confirm_popup(title, msg, on_yes, yes_text="Evet", no_text="Hayır", size=(0.92, 0.6)):
    """Kaydırılabilir mesajlı onay penceresi."""
    box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
    sv = ScrollView(do_scroll_x=False)
    lbl = Label(text=msg, markup=True, halign="left", valign="top", size_hint_y=None)
    lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
    lbl.bind(texture_size=lambda inst, s: setattr(inst, "height", s[1]))
    sv.add_widget(lbl)
    box.add_widget(sv)
    row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
    yes = Button(text=yes_text)
    no = Button(text=no_text)
    row.add_widget(yes)
    row.add_widget(no)
    box.add_widget(row)
    popup = Popup(title=title, content=box, size_hint=size)

    def _yes(*a):
        popup.dismiss()
        on_yes()
    yes.bind(on_release=_yes)
    no.bind(on_release=popup.dismiss)
    popup.open()


STORE_PATH = find_store_path()


# ====================== Yuvarlak buton ======================
class RoundedButton(Button):
    bg_color = ListProperty([0.1, 0.5, 0.8, 1])
    radius = NumericProperty(dp(18))

    def __init__(self, **kwargs):
        kwargs.setdefault("background_normal", "")
        kwargs.setdefault("background_down", "")
        kwargs["background_color"] = (0, 0, 0, 0)
        super().__init__(**kwargs)
        with self.canvas.before:
            self._c = Color(*self.bg_color)
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        self.bind(pos=self._upd, size=self._upd, bg_color=self._upd,
                  state=self._upd, radius=self._upd)
        self._upd()

    def _upd(self, *args):
        c = list(self.bg_color)
        if self.state == "down":
            c = [x * 0.75 for x in c[:3]] + [c[3] if len(c) > 3 else 1]
        self._c.rgba = c
        self._r.pos = self.pos
        self._r.size = self.size
        self._r.radius = [self.radius]


# ====================== Dosya seçici ======================
class FilePickerPopup(Popup):
    """Kod dosyası (.py) seçme penceresi."""
    def __init__(self, start_path, on_select, **kwargs):
        super().__init__(**kwargs)
        self.title = "Kod Dosyası Seç"
        self.size_hint = (0.95, 0.9)
        self.on_select = on_select

        start_dir = self._start_dir(start_path)
        content = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(8))

        self.chooser = FileChooserListView(path=start_dir, filters=["*.py"])
        self.chooser.bind(on_submit=self._submit)
        content.add_widget(self.chooser)

        row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        row.add_widget(Button(text="Seç", on_release=self._choose))
        row.add_widget(Button(text="İptal", on_release=self.dismiss))
        content.add_widget(row)
        self.content = content

    @staticmethod
    def _start_dir(path):
        if path:
            d = os.path.dirname(os.path.abspath(path))
            if os.path.isdir(d):
                return d
        for p in ("/storage/emulated/0", os.path.expanduser("~")):
            if os.path.isdir(p):
                return p
        return os.getcwd()

    def _submit(self, chooser, selection, touch):
        if selection:
            self._finish(selection[0])

    def _choose(self, *args):
        if self.chooser.selection:
            self._finish(self.chooser.selection[0])

    def _finish(self, path):
        if os.path.isfile(path):
            self.on_select(path)
            self.dismiss()


# ====================== Buton düzenleme ======================
class EditButtonPopup(Popup):
    """Buton adı + kod dosyası + renk düzenleme penceresi."""
    def __init__(self, app, index, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.index = index
        data = app.buttons[index]
        self.sel_color = list(data.get("color", DEFAULT_COLOR))

        self.title = "Buton Düzenle"
        self.size_hint = (0.94, 0.92)

        outer = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(8))
        sv = ScrollView(do_scroll_x=False)
        form = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
        form.bind(minimum_height=form.setter("height"))

        def lbl(text):
            l = Label(text=text, size_hint_y=None, height=dp(28), halign="left")
            l.bind(size=l.setter("text_size"))
            return l

        # Ad
        form.add_widget(lbl("Buton Adı:"))
        is_empty = data["name"].startswith(EMPTY_NAME)
        self.name_input = TextInput(
            text="" if is_empty else data["name"], hint_text="Buton Adı",
            multiline=False, size_hint_y=None, height=dp(45))
        form.add_widget(self.name_input)

        # Yol
        form.add_widget(lbl("Kod Dosyası Yolu:"))
        self.path_input = TextInput(
            text=data["path"], hint_text="/yol/dosya.py", multiline=False,
            size_hint_y=None, height=dp(45))
        form.add_widget(self.path_input)
        form.add_widget(Button(text="Dosya Seç...", size_hint_y=None, height=dp(48),
                               on_release=self.open_picker))

        # Renk
        form.add_widget(lbl("Buton Rengi:"))
        sw = GridLayout(cols=6, spacing=dp(6), size_hint_y=None, height=dp(2 * 44 + 6))
        for h in PALETTE:
            sw.add_widget(RoundedButton(
                bg_color=hex_to_color(h), radius=dp(10),
                on_release=lambda b, c=h: self.pick_swatch(c)))
        form.add_widget(sw)

        self.hex_input = TextInput(
            text=color_to_hex(self.sel_color), hint_text="#RRGGBB", multiline=False,
            size_hint_y=None, height=dp(45))
        self.hex_input.bind(text=self._hex_changed)
        form.add_widget(self.hex_input)

        # Önizleme
        form.add_widget(lbl("Önizleme:"))
        self.preview = RoundedButton(
            text=data["name"], bg_color=self.sel_color, size_hint_y=None, height=dp(64),
            color=get_color_from_hex("#FFFFFF"))
        form.add_widget(self.preview)
        self.name_input.bind(text=self._name_changed)

        sv.add_widget(form)
        outer.add_widget(sv)

        row = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        row.add_widget(Button(text="Kaydet", on_release=self.ask_confirm))
        row.add_widget(Button(text="Sıfırla", on_release=self.reset_button))
        row.add_widget(Button(text="İptal", on_release=self.dismiss))
        outer.add_widget(row)
        self.content = outer

    # --- renk / isim ---
    def pick_swatch(self, hex_str):
        self.hex_input.text = hex_str

    def _hex_changed(self, inst, value):
        try:
            c = hex_to_color(value)
        except Exception:
            return
        self.sel_color = c
        self.preview.bg_color = c

    def _name_changed(self, inst, value):
        self.preview.text = value or "(ad yok)"

    # --- dosya seçme ---
    def open_picker(self, *args):
        FilePickerPopup(self.path_input.text.strip(), self._picked).open()

    def _picked(self, path):
        self.path_input.text = path
        if not self.name_input.text.strip():
            self.name_input.text = os.path.splitext(os.path.basename(path))[0]
        if self.sel_color == EMPTY_COLOR:       # gri butona dosya atandıysa mavi yap
            self.hex_input.text = color_to_hex(DEFAULT_COLOR)

    # --- kaydet / sıfırla ---
    def ask_confirm(self, *args):
        new_name = self.name_input.text.strip()
        new_path = self.path_input.text.strip()
        if not new_name:
            show_message("Uyarı", "Buton adı boş olamaz.")
            return
        try:
            new_color = hex_to_color(self.hex_input.text)
        except Exception:
            show_message("Uyarı", "Renk kodu geçersiz.\nÖrnek: #1A80CC")
            return
        old = self.app.buttons[self.index]
        msg = (
            "Değişiklik onaylansın mı?\n\n"
            f"[b]Eski ad:[/b] {escape_markup(old['name'])}\n"
            f"[b]Yeni ad:[/b] {escape_markup(new_name)}\n\n"
            f"[b]Eski yol:[/b] {escape_markup(old['path'] or '-')}\n"
            f"[b]Yeni yol:[/b] {escape_markup(new_path or '-')}\n\n"
            f"[b]Eski renk:[/b] {color_to_hex(old.get('color', DEFAULT_COLOR))}\n"
            f"[b]Yeni renk:[/b] {color_to_hex(new_color)}"
        )
        confirm_popup("Onay", msg, lambda: self._apply(new_name, new_path, new_color),
                      yes_text="Evet, Değiştir")

    def reset_button(self, *args):
        confirm_popup(
            "Onay", "Bu buton sıfırlansın mı?\n(Ad, kod yolu ve renk silinecek)",
            lambda: self._apply(EMPTY_NAME, "", EMPTY_COLOR, reset=True),
            yes_text="Evet, Sıfırla", size=(0.9, 0.4))

    def _apply(self, name, path, color, reset=False):
        if self.app.update_button(self.index, name, path, color, reset):
            self.dismiss()


# ====================== Ayarlar / Yedek ======================
class SettingsPopup(Popup):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.title = "Ayarlar"
        self.size_hint = (0.92, 0.7)

        box = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
        self.info = Label(halign="center", valign="middle", font_size="14sp")
        self.info.bind(size=self.info.setter("text_size"))
        box.add_widget(self.info)
        box.add_widget(Button(text="Yedek Al", size_hint_y=None, height=dp(52),
                              on_release=self.do_backup))
        box.add_widget(Button(text="Yedekten Dön", size_hint_y=None, height=dp(52),
                              on_release=self.open_restore))
        box.add_widget(Button(text="Kapat", size_hint_y=None, height=dp(52),
                              on_release=self.dismiss))
        self.content = box
        self.refresh_info()

    def refresh_info(self):
        n = len(self.app.backups)
        last = self.app.backups[0]["date"] if n else "-"
        self.info.text = (f"Kayıtlı yedek: {n} / {MAX_BACKUPS}\nSon yedek: {last}\n\n"
                          f"Yedek dosyası:\n{STORE_PATH}")

    def do_backup(self, *args):
        entry = self.app.make_backup()
        if entry:
            self.refresh_info()
            show_message("Yedek alındı", f"{entry['date']}\n{len(entry['buttons'])} buton kaydedildi.\n\n{STORE_PATH}")

    def open_restore(self, *args):
        if not self.app.backups:
            show_message("Yedek yok", "Henüz alınmış bir yedek yok.")
            return
        self.dismiss()
        RestorePopup(self.app).open()


class RestorePopup(Popup):
    def __init__(self, app, **kwargs):
        super().__init__(**kwargs)
        self.app = app
        self.title = "Yedekten Dön"
        self.size_hint = (0.92, 0.8)

        box = BoxLayout(orientation="vertical", spacing=dp(8), padding=dp(8))
        sv = ScrollView(do_scroll_x=False)
        grid = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
        grid.bind(minimum_height=grid.setter("height"))
        for i, bk in enumerate(app.backups):
            names = ", ".join(b["name"] for b in bk["buttons"][:3])
            b = Button(text=f"{bk['date']}\n{len(bk['buttons'])} buton: {names}...",
                       size_hint_y=None, height=dp(70), halign="center", valign="middle")
            b.bind(size=b.setter("text_size"))
            b.bind(on_release=lambda btn, idx=i: self.pick(idx))
            grid.add_widget(b)
        sv.add_widget(grid)
        box.add_widget(sv)
        box.add_widget(Button(text="İptal", size_hint_y=None, height=dp(50),
                              on_release=self.dismiss))
        self.content = box

    def pick(self, idx):
        bk = self.app.backups[idx]
        lines = []
        for b in bk["buttons"]:
            lines.append(
                f"• {escape_markup(b['name'])}  |  {escape_markup(b.get('file') or '-')}  |  "
                f"{color_to_hex(b.get('color', DEFAULT_COLOR))}")
        msg = (f"[b]{bk['date']}[/b] yedeğine dönülsün mü?\n"
               "Mevcut tüm buton ayarları (ad, renk, yol, dosya) bu yedektekiyle değiştirilecek.\n\n"
               "[b]Ad | Dosya | Renk[/b]\n" + "\n".join(lines))
        confirm_popup("Yedekten Dön", msg, lambda: self._restore(idx),
                      yes_text="Evet, Dön", size=(0.94, 0.8))

    def _restore(self, idx):
        if self.app.restore_backup(idx):
            self.dismiss()
            show_message("Geri yüklendi", "Buton ayarları yedekten geri getirildi.")


# ====================== Ana uygulama ======================
# ====================== GÖMÜLÜ PROGRAMLAR ======================
# Her programın kodu kendi ayrı alanında çalışır (aynı adlar çakışmaz).
# Not: bu metinlerin içinde ters bölü işaretleri çift yazılmıştır.
SOURCES = {}

SOURCES['zdtodo.py'] = '''# -*- coding: utf-8 -*-
import os
import json
import sqlite3
import sys
import shutil
from datetime import datetime

from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.checkbox import CheckBox
from kivy.uix.popup import Popup
from kivy.core.window import Window
from kivy.utils import platform
from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle, Rectangle, Line
from kivy.clock import Clock

# ============================================================
# VERİTABANI VE DOSYA SİSTEMİ
# ============================================================
def _eski_klasor():
    yol = os.path.join(os.environ.get('PYTHONPATH', '').split(':')[0], 'zdtodo_data')
    if not os.path.exists(yol):
        yol = os.path.join(os.path.expanduser('~'), 'zdtodo_data')
    return yol

if platform == 'android':
    # Pydroid ve APK aynı kayıtları görsün diye ortak klasör
    DATA_DIR = '/storage/emulated/0/ZDdrive/ZD todo/zdtodo_data'
else:
    DATA_DIR = os.path.join(os.path.expanduser('~'), '.zdtodo_data')

DB_PATH = os.path.join(DATA_DIR, 'yapilacaklar.db')
BACKUP_PATH = os.path.join(DATA_DIR, 'yedek')

def _bos_mu(db):
    if not os.path.exists(db):
        return True
    conn = sqlite3.connect(db)
    try:
        return not any(conn.execute('SELECT 1 FROM %s LIMIT 1' % t).fetchone()
                       for t in ('kategoriler', 'yapilacaklar'))
    except sqlite3.OperationalError:
        return True
    finally:
        conn.close()

def eski_kayitlari_tasi():
    """Pydroid'in kendi alanındaki eski kayıtları bir kez ortak klasöre kopyalar."""
    if platform != 'android':
        return
    eski = _eski_klasor()
    eski_db = os.path.join(eski, 'yapilacaklar.db')
    try:
        if not _bos_mu(DB_PATH) or _bos_mu(eski_db):
            return
    except sqlite3.DatabaseError:
        return
    shutil.copyfile(eski_db, DB_PATH)
    eski_yedek = os.path.join(eski, 'yedek')
    if os.path.isdir(eski_yedek):
        for ad in os.listdir(eski_yedek):
            hedef = os.path.join(BACKUP_PATH, ad)
            if not os.path.exists(hedef):
                shutil.copyfile(os.path.join(eski_yedek, ad), hedef)

def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(BACKUP_PATH, exist_ok=True)

def get_db():
    ensure_data_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    ensure_data_dir()
    eski_kayitlari_tasi()
    conn = get_db()
    c = conn.cursor()
    c.execute(\'\'\'CREATE TABLE IF NOT EXISTS kategoriler (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ad TEXT UNIQUE NOT NULL,
        olusturma_tarihi TEXT DEFAULT (datetime('now','localtime')),
        siralama INTEGER DEFAULT 0
    )\'\'\')
    c.execute(\'\'\'CREATE TABLE IF NOT EXISTS yapilacaklar (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        kategori_id INTEGER NOT NULL,
        metin TEXT NOT NULL,
        tamamlandi INTEGER DEFAULT 0,
        siralama INTEGER DEFAULT 0,
        olusturma_tarihi TEXT DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (kategori_id) REFERENCES kategoriler(id) ON DELETE CASCADE
    )\'\'\')
    conn.commit()
    conn.close()

class VeriYoneticisi:
    @staticmethod
    def kategori_ekle(ad):
        conn = get_db()
        try:
            res = conn.execute("SELECT COALESCE(MAX(siralama)+1, 0) FROM kategoriler").fetchone()
            s = res[0]
            cursor = conn.execute("INSERT INTO kategoriler (ad, siralama) VALUES (?, ?)", (ad, s))
            new_id = cursor.lastrowid
            conn.commit()
            return new_id
        except sqlite3.IntegrityError:
            return None
        finally:
            conn.close()

    @staticmethod
    def kategorileri_getir():
        conn = get_db()
        rows = conn.execute("SELECT * FROM kategoriler ORDER BY siralama ASC").fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def kategori_guncelle(kategori_id, yeni_ad):
        conn = get_db()
        conn.execute("UPDATE kategoriler SET ad=? WHERE id=?", (yeni_ad, kategori_id))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def kategori_sil(kategori_id):
        conn = get_db()
        conn.execute("DELETE FROM yapilacaklar WHERE kategori_id=?", (kategori_id,))
        conn.execute("DELETE FROM kategoriler WHERE id=?", (kategori_id,))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def kategori_siralama_guncelle(kategoriler_listesi):
        conn = get_db()
        for i, kat_id in enumerate(kategoriler_listesi):
            conn.execute("UPDATE kategoriler SET siralama=? WHERE id=?", (i, kat_id))
        conn.commit()
        conn.close()

    @staticmethod
    def yapilacak_ekle(kategori_id, metin):
        conn = get_db()
        res = conn.execute("SELECT COALESCE(MAX(siralama)+1, 0) FROM yapilacaklar WHERE kategori_id=?", (kategori_id,)).fetchone()
        s = res[0]
        conn.execute("INSERT INTO yapilacaklar (kategori_id, metin, siralama) VALUES (?, ?, ?)", (kategori_id, metin, s))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def yapilacaklari_getir(kategori_id=None):
        conn = get_db()
        query = """
            SELECT y.*, k.ad as kategori_ad 
            FROM yapilacaklar y 
            LEFT JOIN kategoriler k ON y.kategori_id = k.id
        """
        if kategori_id:
            rows = conn.execute(query + " WHERE y.kategori_id=? ORDER BY y.siralama ASC", (kategori_id,)).fetchall()
        else:
            rows = conn.execute(query + " ORDER BY y.siralama ASC").fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def yapilacak_guncelle(yapilacak_id, yeni_metin):
        conn = get_db()
        conn.execute("UPDATE yapilacaklar SET metin=? WHERE id=?", (yeni_metin, yapilacak_id))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def yapilacak_sil(yapilacak_id):
        conn = get_db()
        conn.execute("DELETE FROM yapilacaklar WHERE id=?", (yapilacak_id,))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def yapilacak_siralama_toplu_guncelle(yapilacaklar_id_listesi):
        conn = get_db()
        for i, y_id in enumerate(yapilacaklar_id_listesi):
            conn.execute("UPDATE yapilacaklar SET siralama=? WHERE id=?", (i, y_id))
        conn.commit()
        conn.close()

    @staticmethod
    def yapilacaklari_sil_kategori(kategori_id):
        conn = get_db()
        if kategori_id:
            conn.execute("DELETE FROM yapilacaklar WHERE kategori_id=?", (kategori_id,))
        else:
            conn.execute("DELETE FROM yapilacaklar")
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def tamamlananlari_sil(kategori_id):
        conn = get_db()
        if kategori_id:
            conn.execute("DELETE FROM yapilacaklar WHERE kategori_id=? AND tamamlandi=1", (kategori_id,))
        else:
            conn.execute("DELETE FROM yapilacaklar WHERE tamamlandi=1")
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def yapilacak_tamamlandi_toggled(yapilacak_id, durum):
        conn = get_db()
        conn.execute("UPDATE yapilacaklar SET tamamlandi=? WHERE id=?", (int(durum), yapilacak_id))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def yapilacak_siralama_degistir(id1, s1, id2, s2):
        conn = get_db()
        conn.execute("UPDATE yapilacaklar SET siralama=? WHERE id=?", (s2, id1))
        conn.execute("UPDATE yapilacaklar SET siralama=? WHERE id=?", (s1, id2))
        conn.commit()
        conn.close()
        return True

    @staticmethod
    def yedekle():
        zaman = datetime.now().strftime('%Y%m%d_%H%M%S')
        dosya_adi = 'yedek_{}.json'.format(zaman)
        conn = get_db()
        kat = conn.execute("SELECT * FROM kategoriler ORDER BY siralama").fetchall()
        yap = conn.execute("SELECT * FROM yapilacaklar ORDER BY kategori_id, siralama").fetchall()
        conn.close()
        veri = {
            'kategoriler': [dict(r) for r in kat],
            'yapilacaklar': [dict(r) for r in yap],
            'yedekleme_tarihi': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        yol = os.path.join(BACKUP_PATH, dosya_adi)
        with open(yol, 'w', encoding='utf-8') as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        return yol

    @staticmethod
    def yedekten_geri_yukle(dosya_yolu):
        with open(dosya_yolu, 'r', encoding='utf-8') as f:
            veri = json.load(f)
        conn = get_db()
        c = conn.cursor()
        c.execute("DELETE FROM yapilacaklar")
        c.execute("DELETE FROM kategoriler")
        for kat in veri.get('kategoriler', []):
            c.execute("INSERT INTO kategoriler (id, ad, olusturma_tarihi, siralama) VALUES (?, ?, ?, ?)",
                      (kat['id'], kat['ad'], kat['olusturma_tarihi'], kat['siralama']))
        for yap in veri.get('yapilacaklar', []):
            c.execute("INSERT INTO yapilacaklar (id, kategori_id, metin, tamamlandi, siralama, olusturma_tarihi) VALUES (?, ?, ?, ?, ?, ?)",
                      (yap['id'], yap['kategori_id'], yap['metin'], yap['tamamlandi'], yap['siralama'], yap['olusturma_tarihi']))
        conn.commit()
        conn.close()
        return True

# ============================================================
# TEMA VE STİLLER
# ============================================================
class Tema:
    BG = [0.96, 0.97, 0.98, 1]
    HEADER_BG = [0.17, 0.24, 0.31, 1]
    CAT_COLORS = [
        [0.2, 0.6, 0.86, 1],  # Mavi
        [0.18, 0.8, 0.44, 1], # Yeşil
        [0.9, 0.49, 0.13, 1], # Turuncu
        [0.61, 0.35, 0.71, 1], # Mor
        [0.1, 0.74, 0.61, 1], # Turkuaz
        [0.91, 0.3, 0.24, 1], # Kırmızı
    ]
    TEXT_PRIMARY = [0.17, 0.24, 0.31, 1]
    TEXT_SECONDARY = [0.5, 0.55, 0.55, 1]
    WHITE = [1, 1, 1, 1]
    SELECTED_BORDER = [0.2, 0.6, 0.86, 1]
    DRAG_HIGHLIGHT = [1, 0.8, 0.2, 0.6] # Sürükleme vurgusu

# ============================================================
# ÖZEL BİLEŞENLER
# ============================================================
class RoundedButton(Button):
    def __init__(self, bgcolor=Tema.CAT_COLORS[0], **kwargs):
        super().__init__(**kwargs)
        self.background_normal = ''
        self.background_color = [0,0,0,0]
        self.bgcolor = bgcolor
        self.bind(pos=self.update_canvas, size=self.update_canvas)

    def update_canvas(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.bgcolor)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(10)])
            
            # Seçili kategoriyi daha belirgin yapmak için beyaz kalın çerçeve
            if self.is_active:
                Color(1, 1, 1, 1)
                Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(10)), width=dp(3))

class TaskItem(BoxLayout):
    def __init__(self, task_data, on_toggle, on_click, **kwargs):
        super().__init__(**kwargs)
        self.task_data = task_data
        self.on_toggle_callback = on_toggle
        self.on_click_callback = on_click
        self.orientation = 'horizontal'
        self.size_hint_y = None
        self.height = dp(65)
        self.padding = [dp(10), dp(5)]
        self.spacing = dp(10)
        self.selected = False
        self._is_dragging = False
        self._was_dragging = False
        
        # Checkbox
        self.cb = CheckBox(active=bool(task_data['tamamlandi']), size_hint_x=None, width=dp(40))
        self.cb.bind(active=self._on_checkbox_active)
        
        # İçerik Layout (Metin + Kategori Referansı)
        content_layout = BoxLayout(orientation='vertical', padding=[0, dp(5)])
        
        # Metin Butonu
        self.btn = Button(text=self._get_formatted_text(), background_normal='', background_color=[0,0,0,0], 
                         color=Tema.TEXT_PRIMARY, halign='left', valign='middle',
                         markup=True, size_hint_y=0.7)
        self.btn.bind(size=self.btn.setter('text_size'))
        self.btn.bind(on_release=lambda x: self.on_click_callback(self))
        
        # Kategori Referansı (Küçük yazı)
        kat_ad = task_data.get('kategori_ad', '')
        self.lbl_ref = Label(text=f"Kategori: {kat_ad}" if kat_ad else "", 
                            font_size='11sp', color=Tema.TEXT_SECONDARY,
                            halign='left', valign='top', size_hint_y=0.3)
        self.lbl_ref.bind(size=self.lbl_ref.setter('text_size'))
        
        content_layout.add_widget(self.btn)
        content_layout.add_widget(self.lbl_ref)
        
        if task_data['tamamlandi']:
            self.btn.color = Tema.TEXT_SECONDARY

        self.add_widget(self.cb)
        self.add_widget(content_layout)
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _get_formatted_text(self):
        if self.task_data['tamamlandi']:
            return f"[s]{self.task_data['metin']}[/s]"
        return self.task_data['metin']

    def _on_checkbox_active(self, cb, value):
        self.task_data['tamamlandi'] = int(value)
        self.on_toggle_callback(self.task_data['id'], value)
        self.btn.text = self._get_formatted_text()
        self.btn.color = Tema.TEXT_SECONDARY if value else Tema.TEXT_PRIMARY
        self.on_click_callback(self)

    def _update_rect(self, *args):
        # Arka planı canvas.before'a alıyoruz ki metnin üzerine binmesin
        self.canvas.before.clear()
        with self.canvas.before:
            if self._is_dragging:
                Color(*Tema.DRAG_HIGHLIGHT)
            elif self.selected:
                Color(0.85, 0.92, 1, 1)
            else:
                Color(1, 1, 1, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
            
        # Seçim çerçevesini canvas.after'da tutabiliriz
        self.canvas.after.clear()
        with self.canvas.after:
            if self.selected or self._is_dragging:
                Color(*(Tema.DRAG_HIGHLIGHT[:3] + [1] if self._is_dragging else Tema.SELECTED_BORDER))
                Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(8)), width=dp(2))

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            touch.grab(self)
            self._drag_start_y = touch.y
            self._drag_start_x = touch.x
            self._is_dragging = False
            self._was_dragging = False
            return super().on_touch_down(touch)
        return False

    def on_touch_move(self, touch):
        if touch.grab_current is self:
            dy = touch.y - self._drag_start_y
            dx = abs(touch.x - getattr(self, '_drag_start_x', touch.x))
            # Sadece dikey hareket sürükleme sayılır, yatay olmasın
            if abs(dy) > dp(10) and dx < dp(30):
                if not self._is_dragging:
                    self._is_dragging = True
                    self._was_dragging = True
                    self._update_rect()
                
                parent = self.parent
                if parent:
                    idx = parent.children.index(self)
                    if touch.y > self.center_y + dp(25) and idx < len(parent.children) - 1:
                        parent.remove_widget(self)
                        parent.add_widget(self, index=idx + 1)
                    elif touch.y < self.center_y - dp(25) and idx > 0:
                        parent.remove_widget(self)
                        parent.add_widget(self, index=idx - 1)
            return True
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            if self._is_dragging:
                self._is_dragging = False
                self._update_rect()
                app = App.get_running_app()
                if app and hasattr(app.root, 'yapilacak_reorder_kaydet'):
                    app.root.yapilacak_reorder_kaydet()
                return True
        return super().on_touch_up(touch)


class CategoryButton(RoundedButton):
    """
    Kategori butonu – yatay ScrollView içinde sürüklenebilir.
    Parmağı yatay olarak tutarak sürüklediğinizde komşu butonlarla yer değiştirir.
    Sürükleme bittiğinde sıralama veritabanına kaydedilir.
    """

    def __init__(self, kat_data, is_active=False, color_idx=0, **kwargs):
        self.kat_data = kat_data
        self.color_idx = color_idx
        # Kategori rengini belirle (Tümü için mavi, diğerleri için listeden)
        if kat_data.get('id') == 0:
            self.base_color = Tema.CAT_COLORS[0]
        else:
            self.base_color = Tema.CAT_COLORS[color_idx % len(Tema.CAT_COLORS)]
            
        self.is_active = is_active
        # Aktif değilse rengi daha belirgin yapalım
        bgcolor = self.base_color if is_active else [self.base_color[0], self.base_color[1], self.base_color[2], 0.5]
        super().__init__(bgcolor=bgcolor, **kwargs)
        self.text = kat_data['ad']
        self.color = [1, 1, 1, 1] if is_active else [1, 1, 1, 0.9] # Yazı hep beyaz/açık olsun
        self.font_size = '15sp'
        self.bold = True
        self.size_hint_y = None
        self.height = dp(45)
        self.size_hint_x = None
        self.width = dp(110) # Sabit genişlik daha düzenli durur
        # Sürükleme durumları
        self._is_dragging = False
        self._was_dragging = False  # Bir dokunma döngüsünde sürüklendi mi?
        self._drag_start_x = 0
        self._drag_start_y = 0
        self._last_touch_pos = None
        self._long_press_event = None
        self._scroll_event = None

    # ------------------------------------------------------------------
    # YARDIMCI METOTLAR
    # ------------------------------------------------------------------
    def _on_long_press_fired(self, dt):
        """Long-press geri çağrısı – sadece sürükleme yoksa tetiklenir."""
        if not self._is_dragging:
            app = App.get_running_app()
            if app and hasattr(app.root, 'kategori_menu_popup'):
                app.root.kategori_menu_popup(self.kat_data)

    def _do_drag_swap(self):
        """Parmak pozisyonuna göre komşu butonlarla yer değiştirir.
        Bu metot hem on_touch_move hem de _auto_scroll'dan çağrılır.
        """
        if not self._is_dragging:
            return
        parent = self.parent
        if parent is None or self._last_touch_pos is None:
            return

        # "Tümü" butonu (id=0) yer değiştirmesin
        if self.kat_data.get('id', 0) == 0:
            return

        idx = parent.children.index(self)
        # Dokunma noktasının yerel x pozisyonu
        local_x = self._last_touch_pos[0]
        threshold = dp(20)

        # Parmağımız widget'ın sol kenarından yeterince uzaklaştıysa → SOLA kaydır (görsel)
        # Kivy GridLayout: children sağdan sola, görsel SOLA = index ARTIR
        if local_x < self.x - threshold and idx < len(parent.children) - 1:
            target = parent.children[idx + 1]
            if hasattr(target, 'kat_data') and target.kat_data.get('id', 0) != 0:
                parent.remove_widget(self)
                parent.add_widget(self, index=idx + 1)

        # Parmağımız widget'ın sağ kenarından yeterince uzaklaştıysa → SAĞA kaydır
        elif local_x > self.x + self.width + threshold and idx > 0:
            target = parent.children[idx - 1]
            if hasattr(target, 'kat_data') and target.kat_data.get('id', 0) != 0:
                parent.remove_widget(self)
                parent.add_widget(self, index=idx - 1)

    def _auto_scroll(self, dt):
        """Kenarlara yaklaştığında otomatik kaydırma."""
        if not self._is_dragging or self._last_touch_pos is None:
            return

        # ScrollView'ı bul
        p = self.parent
        sv = None
        while p is not None:
            if isinstance(p, ScrollView):
                sv = p
                break
            p = p.parent
        if sv is None:
            return

        try:
            tx, _ = self.to_window(*self._last_touch_pos)
            sv_left, _ = sv.to_window(0, 0)
            sv_right, _ = sv.to_window(sv.width, 0)
            speed = 0.04

            if tx < sv_left + dp(40):
                sv.scroll_x = max(0, sv.scroll_x - speed)
            elif tx > sv_right - dp(40):
                sv.scroll_x = min(1, sv.scroll_x + speed)

            self._do_drag_swap()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # DOKUNMA OLAYLARI
    # ------------------------------------------------------------------
    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)

        touch.grab(self)
        self._drag_start_x = touch.x
        self._drag_start_y = touch.y
        self._is_dragging = False
        self._was_dragging = False
        self._long_press_event = Clock.schedule_once(self._on_long_press_fired, 0.6)

        # Normal buton davranışını da tetikle (on_press vs)
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_move(touch)

        self._last_touch_pos = touch.pos

        # Yatay mesafe yeterliyse sürükleme moduna geç
        dx = touch.x - self._drag_start_x
        if abs(dx) > dp(10):
            # Long-press'i iptal et
            if self._long_press_event is not None:
                Clock.unschedule(self._long_press_event)
                self._long_press_event = None

            if not self._is_dragging:
                self._is_dragging = True
                self._was_dragging = True
                self.opacity = 0.85
                # Otomatik kaydırma başlat
                self._scroll_event = Clock.schedule_interval(self._auto_scroll, 0.04)

            # Yer değiştirme dene
            self._do_drag_swap()

        # Sürükleme modunda değilken bile True döndür ki ScrollView'ı engellemesin
        # ama sürükleme modundaysak da ScrollView'ın x kaydırmasını engelle
        if self._is_dragging:
            return True
        # Sürükleme başlamadıysa ScrollView'ın kendi kaydırmasına izin ver
        return super().on_touch_move(touch)

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_up(touch)

        touch.ungrab(self)

        # Long-press zamanlayıcısını iptal et
        if self._long_press_event is not None:
            Clock.unschedule(self._long_press_event)
            self._long_press_event = None

        # Otomatik kaydırma zamanlayıcısını iptal et
        if self._scroll_event is not None:
            Clock.unschedule(self._scroll_event)
            self._scroll_event = None

        if self._is_dragging:
            self._is_dragging = False
            self.opacity = 1.0
            # Sürükleme bitti → yeni sıralamayı kaydet
            app = App.get_running_app()
            if app and hasattr(app.root, 'kategori_reorder_kaydet'):
                app.root.kategori_reorder_kaydet()
            # Bu butonun sonraki on_release'ı atlanacak
            if app and hasattr(app.root, '_dragged_btn'):
                app.root._dragged_btn = self
            return True

        # Sürükleme yoksa normal davranış
        self._last_touch_pos = None
        return super().on_touch_up(touch)


# ============================================================
# ANA EKRAN
# ============================================================
class MainScreen(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.orientation = 'vertical'
        self.su_anki_kategori_id = None
        self.secili_task_widget = None
        self._exit_long_press_event = None
        
        # Header
        self.header = BoxLayout(size_hint_y=None, height=dp(65), padding=dp(10))
        self.lbl_baslik = Label(text='ZD TO DO', font_size='22sp', color=(0, 0, 1, 1), bold=True, halign='center')
        self.lbl_baslik.bind(size=self.lbl_baslik.setter('text_size'))
        
        btn_ayarlar = Button(text='Ayarlar', size_hint_x=None, width=dp(90), bold=True)
        btn_ayarlar.bind(on_release=self.ayarlar_popup)

        btn_exit = Button(text='Exit', size_hint_x=None, width=dp(90), bold=True, background_color=[0.9, 0.3, 0.2, 1])
        btn_exit.bind(on_release=self.cikis_yap)
        btn_exit.bind(on_press=self._on_exit_press)
        btn_exit.bind(on_touch_up=self._on_exit_touch_up)
        
        self.header.add_widget(btn_exit)
        self.header.add_widget(self.lbl_baslik)
        self.header.add_widget(btn_ayarlar)
        self.add_widget(self.header)

        # Inputs
        input_area = BoxLayout(orientation='vertical', size_hint_y=None, height=dp(120), padding=dp(10), spacing=dp(8))
        kat_input = BoxLayout(spacing=dp(5))
        self.ent_kat = TextInput(hint_text='Kategori adı...', multiline=False, font_size='16sp')
        btn_kat_ekle = Button(text='+', size_hint_x=None, width=dp(60), bold=True, font_size='24sp')
        btn_kat_ekle.bind(on_release=self.kategori_ekle)
        kat_input.add_widget(self.ent_kat)
        kat_input.add_widget(btn_kat_ekle)
        
        yap_input = BoxLayout(spacing=dp(5))
        self.ent_yap = TextInput(hint_text='Yapılacak yazın...', multiline=False, font_size='16sp')
        btn_yap_ekle = Button(text='+', size_hint_x=None, width=dp(60), bold=True, font_size='24sp')
        btn_yap_ekle.bind(on_release=self.yapilacak_ekle)
        yap_input.add_widget(self.ent_yap)
        yap_input.add_widget(btn_yap_ekle)
        
        input_area.add_widget(kat_input)
        input_area.add_widget(yap_input)
        self.add_widget(input_area)

        # Kategori Listesi (yatay kaydırılabilir)
        self.kat_scroll = ScrollView(size_hint_y=None, height=dp(75), do_scroll_x=True, do_scroll_y=False)
        self.kat_layout = GridLayout(rows=1, spacing=dp(10), padding=dp(10), size_hint_x=None)
        self.kat_layout.bind(minimum_width=self.kat_layout.setter('width'))
        self.kat_scroll.add_widget(self.kat_layout)
        self.add_widget(self.kat_scroll)

        # Görev Listesi
        self.yap_scroll = ScrollView()
        self.yap_layout = GridLayout(cols=1, spacing=dp(10), padding=dp(10), size_hint_y=None)
        self.yap_layout.bind(minimum_height=self.yap_layout.setter('height'))
        self.yap_scroll.add_widget(self.yap_layout)
        self.add_widget(self.yap_scroll)

        # Alt Kontroller
        self.control_area = BoxLayout(size_hint_y=None, height=dp(60), orientation='horizontal', padding=dp(5), spacing=dp(5))
        self.control_area.bind(pos=self._update_control_bg, size=self._update_control_bg)

        self.btn_duz = Button(text='Düzenle', bold=True, font_size='13sp')
        self.btn_duz.bind(on_release=self.yapilacak_duzenle)
        
        self.btn_sil = Button(text='Sil', bold=True, font_size='13sp')
        self.btn_sil.bind(on_release=self.yapilacak_sil)
        
        self.btn_sil_tamam = Button(text='Bitenleri Sil', bold=True, background_color=[0.2, 0.6, 0.8, 1], font_size='13sp')
        self.btn_sil_tamam.bind(on_release=self.tamamlananlari_sil_onay)
        
        self.btn_sil_tumu = Button(text='Tümünü Sil', bold=True, background_color=[0.9, 0.3, 0.2, 1], font_size='13sp')
        self.btn_sil_tumu.bind(on_release=self.yapilacaklari_sil_onay)
        
        self.control_area.add_widget(self.btn_duz)
        self.control_area.add_widget(self.btn_sil)
        self.control_area.add_widget(self.btn_sil_tamam)
        self.control_area.add_widget(self.btn_sil_tumu)
        self.add_widget(self.control_area)

        self.bind(pos=self._update_bg, size=self._update_bg)
        self.kategorileri_yukle()
        self.yapilacaklari_yukle()

    def _on_exit_press(self, *args):
        self._exit_is_long = False
        self._exit_long_press_event = Clock.schedule_once(self._zdmenuye_gec, 1.0)

    def _on_exit_touch_up(self, *args):
        if hasattr(self, '_exit_long_press_event') and self._exit_long_press_event and not self._exit_long_press_event.is_triggered:
            Clock.unschedule(self._exit_long_press_event)
            self._exit_long_press_event = None

    def _zdmenuye_gec(self, *args):
        self._exit_is_long = True
        self._exit_long_press_event = None
        zd_menu()

    def _update_bg(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*Tema.BG)
            Rectangle(pos=self.pos, size=self.size)

    def _update_control_bg(self, instance, value):
        instance.canvas.before.clear()
        with instance.canvas.before:
            Color(0.9, 0.9, 0.9, 1)
            Rectangle(pos=instance.pos, size=instance.size)

    def kategorileri_yukle(self, *args):
        self.kat_layout.clear_widgets()
        self._dragged_btn = None  # Son sürüklenen butonu takip et
        tumu_btn = CategoryButton({'id': 0, 'ad': 'Tümü'}, is_active=(self.su_anki_kategori_id is None))
        tumu_btn.width = dp(100)
        tumu_btn.size_hint_x = None
        tumu_btn.bind(on_release=lambda x: self.kategori_sec(0))
        self.kat_layout.add_widget(tumu_btn)

        kategoriler = VeriYoneticisi.kategorileri_getir()
        for i, kat in enumerate(kategoriler):
            btn = CategoryButton(kat, is_active=(self.su_anki_kategori_id == kat['id']), color_idx=i)
            btn.bind(on_release=lambda x, kid=kat['id']: self.kategori_sec(kid))
            self.kat_layout.add_widget(btn)

    def kategori_reorder_kaydet(self):
        """Sürükleme sonrası mevcut sırayı veritabanına kaydeder."""
        children = [c for c in self.kat_layout.children
                    if isinstance(c, CategoryButton) and c.kat_data.get('id', 0) != 0]
        # GridLayout children'ları sağdan sola olduğundan görsel soldan sağa sıralamak için x'e göre sırala
        sorted_children = sorted(children, key=lambda c: c.x)
        kat_id_listesi = [c.kat_data['id'] for c in sorted_children]
        VeriYoneticisi.kategori_siralama_guncelle(kat_id_listesi)

    def kategori_sec(self, kid):
        # Sürükleme sırasında hiçbir seçim yapma
        for child in self.kat_layout.children:
            if isinstance(child, CategoryButton) and child._is_dragging:
                return

        # Az önce sürüklenen butonun kendi on_release'ı tetiklenmişse atla
        if hasattr(self, '_dragged_btn') and self._dragged_btn is not None:
            dragged = self._dragged_btn
            self._dragged_btn = None
            # Buton hala çocuklar arasında mı ve bu kid ile mi eşleşiyor?
            for child in self.kat_layout.children:
                if child is dragged and child.kat_data.get('id', -1) == kid:
                    return

        self.su_anki_kategori_id = kid if kid != 0 else None
        if self.su_anki_kategori_id:
            kategoriler = VeriYoneticisi.kategorileri_getir()
            idx = next((i for i, k in enumerate(kategoriler) if k['id'] == self.su_anki_kategori_id), 0)
            Tema.SELECTED_BORDER = Tema.CAT_COLORS[idx % len(Tema.CAT_COLORS)]
        else:
            Tema.SELECTED_BORDER = Tema.CAT_COLORS[0]
        
        for child in self.kat_layout.children:
            if isinstance(child, CategoryButton):
                is_act = (self.su_anki_kategori_id == child.kat_data['id']) if child.kat_data['id'] != 0 else (self.su_anki_kategori_id is None)
                child.is_active = is_act
                child.bgcolor = child.base_color if is_act else [child.base_color[0], child.base_color[1], child.base_color[2], 0.5]
                child.color = [1, 1, 1, 1] if is_act else [1, 1, 1, 0.9]
                child.update_canvas()
        
        self.yapilacaklari_yukle()

    def kategori_ekle(self, *args):
        ad = self.ent_kat.text.strip()
        if ad:
            new_id = VeriYoneticisi.kategori_ekle(ad)
            if new_id:
                self.ent_kat.text = ''
                self.kategorileri_yukle()
                # Yeni eklenen kategoriyi otomatik seç
                self.kategori_sec(new_id)
            else:
                self.mesaj_popup("Hata", "Bu kategori zaten var!")

    def yapilacaklari_yukle(self, *args):
        self.yap_layout.clear_widgets()
        self.secili_task_widget = None
        yaplar = VeriYoneticisi.yapilacaklari_getir(self.su_anki_kategori_id)
        for yap in yaplar:
            item = TaskItem(yap, on_toggle=self.tamamlandi_degistir, on_click=self.task_sec)
            self.yap_layout.add_widget(item)

    def yapilacak_reorder_kaydet(self):
        children = [c for c in self.yap_layout.children if isinstance(c, TaskItem)]
        sorted_children = sorted(children, key=lambda x: x.y, reverse=True)
        y_id_listesi = [c.task_data['id'] for c in sorted_children]
        VeriYoneticisi.yapilacak_siralama_toplu_guncelle(y_id_listesi)

    def task_sec(self, widget):
        if widget._is_dragging or getattr(widget, '_was_dragging', False):
            if getattr(widget, '_was_dragging', False):
                widget._was_dragging = False
            return
        if self.secili_task_widget == widget:
            return
        if self.secili_task_widget:
            self.secili_task_widget.selected = False
            self.secili_task_widget._update_rect()
        self.secili_task_widget = widget
        widget.selected = True
        widget._update_rect()

    def tamamlandi_degistir(self, tid, val):
        VeriYoneticisi.yapilacak_tamamlandi_toggled(tid, val)

    def yapilacak_ekle(self, *args):
        metin = self.ent_yap.text.strip()
        if not metin:
            return
            
        # Eğer kategori seçili değilse (Tümü modundaysa)
        if not self.su_anki_kategori_id:
            kategoriler = VeriYoneticisi.kategorileri_getir()
            if kategoriler:
                # İlk kategoriyi seç ve ona ekle
                self.kategori_sec(kategoriler[0]['id'])
            else:
                self.mesaj_popup("Uyarı", "Lütfen önce bir kategori oluşturun!")
                return
                
        VeriYoneticisi.yapilacak_ekle(self.su_anki_kategori_id, metin)
        self.ent_yap.text = ''
        self.yapilacaklari_yukle()

    def yapilacak_duzenle(self, *args):
        if not self.secili_task_widget:
            self.mesaj_popup("Uyarı", "Lütfen önce bir görev seçin!")
            return
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        txt = TextInput(text=self.secili_task_widget.task_data['metin'], multiline=False, font_size='18sp')
        content.add_widget(txt)
        popup = Popup(title="Görevi Düzenle", content=content, size_hint=(0.9, 0.4))
        def save(*args):
            if txt.text.strip():
                VeriYoneticisi.yapilacak_guncelle(self.secili_task_widget.task_data['id'], txt.text.strip())
                self.yapilacaklari_yukle()
                popup.dismiss()
        btn_kaydet = Button(text="Kaydet", size_hint_y=None, height=dp(50), bold=True)
        btn_kaydet.bind(on_release=save)
        content.add_widget(btn_kaydet)
        popup.open()

    def yapilacak_sil(self, *args):
        if not self.secili_task_widget:
            self.mesaj_popup("Uyarı", "Lütfen önce bir görev seçin!")
            return
        VeriYoneticisi.yapilacak_sil(self.secili_task_widget.task_data['id'])
        self.yapilacaklari_yukle()

    def yapilacaklari_sil_onay(self, *args):
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        txt = "Bu kategorideki TÜM görevler silinecek. Emin misiniz?"
        if not self.su_anki_kategori_id:
            txt = "TÜM kategorilerdeki TÜM görevler silinecek. Emin misiniz?"
        content.add_widget(Label(text=txt, halign='center'))
        btn_layout = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        popup = Popup(title="Tümünü Sil Onayı", content=content, size_hint=(0.9, 0.4))
        def sil_hepsini(*args):
            VeriYoneticisi.yapilacaklari_sil_kategori(self.su_anki_kategori_id)
            self.yapilacaklari_yukle()
            popup.dismiss()
        btn_evet = Button(text="Evet, Sil", background_color=[0.9, 0.3, 0.2, 1], bold=True)
        btn_evet.bind(on_release=sil_hepsini)
        btn_hayir = Button(text="Hayır", bold=True)
        btn_hayir.bind(on_release=popup.dismiss)
        btn_layout.add_widget(btn_evet)
        btn_layout.add_widget(btn_hayir)
        content.add_widget(btn_layout)
        popup.open()

    def tamamlananlari_sil_onay(self, *args):
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        txt = "Tamamlanan görevler silinecek. Emin misiniz?"
        content.add_widget(Label(text=txt, halign='center'))
        btn_layout = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))
        popup = Popup(title="Tamamlananları Sil Onayı", content=content, size_hint=(0.9, 0.4))
        def sil_tamamlananlar(*args):
            VeriYoneticisi.tamamlananlari_sil(self.su_anki_kategori_id)
            self.yapilacaklari_yukle()
            popup.dismiss()
        btn_evet = Button(text="Evet, Sil", background_color=[0.2, 0.6, 0.8, 1], bold=True)
        btn_evet.bind(on_release=sil_tamamlananlar)
        btn_hayir = Button(text="Hayır", bold=True)
        btn_hayir.bind(on_release=popup.dismiss)
        btn_layout.add_widget(btn_evet)
        btn_layout.add_widget(btn_hayir)
        content.add_widget(btn_layout)
        popup.open()

    def kategori_menu_popup(self, kat_data):
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        popup = Popup(title=f"Kategori: {kat_data['ad']}", content=content, size_hint=(0.8, 0.4))
        def duzenle(*args):
            popup.dismiss()
            self.kategori_duzenle_popup(kat_data)
        def sil(*args):
            VeriYoneticisi.kategori_sil(kat_data['id'])
            if self.su_anki_kategori_id == kat_data['id']:
                self.su_anki_kategori_id = None
            self.kategorileri_yukle()
            self.yapilacaklari_yukle()
            popup.dismiss()
        btn_duz = Button(text="Düzenle", bold=True)
        btn_duz.bind(on_release=duzenle)
        btn_sil = Button(text="Sil", background_color=[0.9, 0.3, 0.2, 1], bold=True)
        btn_sil.bind(on_release=sil)
        content.add_widget(btn_duz)
        content.add_widget(btn_sil)
        popup.open()

    def kategori_duzenle_popup(self, kat_data):
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        txt = TextInput(text=kat_data['ad'], multiline=False, font_size='18sp')
        content.add_widget(txt)
        popup = Popup(title="Kategori Düzenle", content=content, size_hint=(0.9, 0.4))
        def save(*args):
            if txt.text.strip():
                VeriYoneticisi.kategori_guncelle(kat_data['id'], txt.text.strip())
                self.kategorileri_yukle()
                popup.dismiss()
        btn_kaydet = Button(text="Kaydet", size_hint_y=None, height=dp(50), bold=True)
        btn_kaydet.bind(on_release=save)
        content.add_widget(btn_kaydet)
        popup.open()

    # ------------------------------------------------------------
    # AYARLAR
    # ------------------------------------------------------------
    SURUM = "26.27.td.01"

    def ayarlar_popup(self, *args):
        ensure_data_dir()
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(8))
        popup = Popup(title="Ayarlar", content=content, size_hint=(0.95, 0.92))

        # --- Üst butonlar ---
        ust = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        btn_yedek = Button(text="Yedek Al (JSON)", bold=True)
        btn_hak = Button(text="Hakkında", bold=True)
        ust.add_widget(btn_yedek)
        ust.add_widget(btn_hak)
        content.add_widget(ust)

        content.add_widget(Label(text="Yedekler (yeniden eskiye)", bold=True,
                                 size_hint_y=None, height=dp(30), font_size='16sp'))

        # --- Yedek listesi ---
        sv = ScrollView(do_scroll_x=False)
        liste = GridLayout(cols=1, spacing=dp(4), size_hint_y=None)
        liste.bind(minimum_height=liste.setter('height'))
        sv.add_widget(liste)
        content.add_widget(sv)

        lbl_sayac = Label(text="", size_hint_y=None, height=dp(28), font_size='14sp')
        content.add_widget(lbl_sayac)

        satir1 = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        btn_hepsi = Button(text="Hepsini Seç", bold=True)
        btn_yukle = Button(text="Geri Yükle", bold=True)
        satir1.add_widget(btn_hepsi)
        satir1.add_widget(btn_yukle)

        satir2 = BoxLayout(size_hint_y=None, height=dp(50), spacing=dp(8))
        btn_sil = Button(text="Sil", bold=True, background_color=[0.9, 0.3, 0.2, 1])
        btn_kapat = Button(text="Kapat", bold=True)
        satir2.add_widget(btn_sil)
        satir2.add_widget(btn_kapat)
        content.add_widget(satir1)
        content.add_widget(satir2)

        secimler = []  # (dosya_adi, CheckBox)

        def secili_dosyalar():
            return [d for d, c in secimler if c.active]

        def sayac_guncelle(*a):
            lbl_sayac.text = f"{len(secili_dosyalar())} / {len(secimler)} seçili"
            btn_hepsi.text = ("Seçimi Kaldır"
                              if secimler and all(c.active for _, c in secimler)
                              else "Hepsini Seç")

        def listeyi_doldur():
            liste.clear_widgets()
            secimler.clear()
            # Tarihe göre yeniden eskiye sıralı
            dosyalar = sorted(
                [f for f in os.listdir(BACKUP_PATH)
                 if f.startswith('yedek_') and f.endswith('.json')],
                reverse=True)
            if not dosyalar:
                liste.add_widget(Label(text="Yedek bulunamadı!", size_hint_y=None,
                                       height=dp(48)))
            for dosya in dosyalar:
                satir = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
                cb = CheckBox(size_hint_x=None, width=dp(48))
                lbl = Label(text=self._yedek_tarih_metni(dosya), halign='left',
                            valign='middle', font_size='16sp')
                lbl.bind(size=lambda w, s: setattr(w, 'text_size', s))
                # Yazıya dokununca da seçilsin
                lbl.bind(on_touch_down=lambda w, t, c=cb: (
                    setattr(c, 'active', not c.active) if w.collide_point(*t.pos) else None))
                cb.bind(active=sayac_guncelle)
                satir.add_widget(cb)
                satir.add_widget(lbl)
                liste.add_widget(satir)
                secimler.append((dosya, cb))
            sayac_guncelle()

        def yedekle(*a):
            yol = VeriYoneticisi.yedekle()
            listeyi_doldur()
            self.mesaj_popup("Başarılı", f"Yedek alındı:\\n{os.path.basename(yol)}")

        def hakkinda(*a):
            popup.dismiss()
            self.hakkinda_popup()

        def hepsini_sec(*a):
            hepsi_secili = bool(secimler) and all(c.active for _, c in secimler)
            for _, c in secimler:
                c.active = not hepsi_secili
            sayac_guncelle()

        def geri_yukle(*a):
            sec = secili_dosyalar()
            if len(sec) != 1:
                self.mesaj_popup("Uyarı", "Geri yüklemek için tek bir yedek seçin!")
                return
            dosya = sec[0]

            def onayli_yukle():
                try:
                    VeriYoneticisi.yedekten_geri_yukle(os.path.join(BACKUP_PATH, dosya))
                except Exception as e:
                    self.mesaj_popup("Hata", f"Geri yükleme başarısız:\\n{e}")
                    return
                self.kategorileri_yukle()
                self.yapilacaklari_yukle()
                popup.dismiss()
                self.mesaj_popup("Başarılı", "Seçilen yedek geri yüklendi.")

            self.onay_popup(
                "Geri Yükleme Onayı",
                f"{self._yedek_tarih_metni(dosya)} tarihli yedek yüklenecek.\\n"
                "Mevcut tüm veriler silinip yerine yedek gelecek. Emin misiniz?",
                onayli_yukle, evet_metin="Evet, Yükle",
                renk=[0.2, 0.6, 0.8, 1])

        def sil(*a):
            sec = secili_dosyalar()
            if not sec:
                self.mesaj_popup("Uyarı", "Silmek için en az bir yedek seçin!")
                return

            def onayli_sil():
                for d in sec:
                    try:
                        os.remove(os.path.join(BACKUP_PATH, d))
                    except Exception:
                        pass
                listeyi_doldur()

            self.onay_popup(
                "Yedek Silme Onayı",
                f"{len(sec)} yedek kalıcı olarak silinecek. Emin misiniz?",
                onayli_sil, evet_metin="Evet, Sil",
                renk=[0.9, 0.3, 0.2, 1])

        btn_yedek.bind(on_release=yedekle)
        btn_hak.bind(on_release=hakkinda)
        btn_hepsi.bind(on_release=hepsini_sec)
        btn_yukle.bind(on_release=geri_yukle)
        btn_sil.bind(on_release=sil)
        btn_kapat.bind(on_release=popup.dismiss)

        listeyi_doldur()
        popup.open()

    @staticmethod
    def _yedek_tarih_metni(dosya_adi):
        """yedek_20261220_201033.json -> 20.12.2026 20:10:33"""
        try:
            govde = dosya_adi[len('yedek_'):-len('.json')]
            dt = datetime.strptime(govde, '%Y%m%d_%H%M%S')
            return dt.strftime('%d.%m.%Y %H:%M:%S')
        except Exception:
            return dosya_adi

    def onay_popup(self, baslik, metin, on_evet, evet_metin="Evet", renk=None):
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        lbl = Label(text=metin, halign='center', valign='middle')
        lbl.bind(size=lambda w, s: setattr(w, 'text_size', (s[0], None)))
        content.add_widget(lbl)
        popup = Popup(title=baslik, content=content, size_hint=(0.85, 0.4))
        btn_layout = BoxLayout(spacing=dp(10), size_hint_y=None, height=dp(50))

        def evet(*a):
            popup.dismiss()
            on_evet()

        btn_evet = Button(text=evet_metin, bold=True,
                          background_color=renk or [0.9, 0.3, 0.2, 1])
        btn_evet.bind(on_release=evet)
        btn_hayir = Button(text="Vazgeç", bold=True)
        btn_hayir.bind(on_release=popup.dismiss)
        btn_layout.add_widget(btn_evet)
        btn_layout.add_widget(btn_hayir)
        content.add_widget(btn_layout)
        popup.open()

    def hakkinda_popup(self, *args):
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        metin = ("ZD TO DO\\n\\n"
                 "Zeki Durmuş\\n"
                 "zekidrms@gmail.com\\n\\n"
                 f"Sürüm: {self.SURUM}")
        content.add_widget(Label(text=metin, halign='center', valign='middle',
                                 font_size='18sp'))
        popup = Popup(title="Hakkında", content=content, size_hint=(0.8, 0.45))
        btn = Button(text="Tamam", size_hint_y=None, height=dp(50), bold=True)
        btn.bind(on_release=popup.dismiss)
        content.add_widget(btn)
        popup.open()

    def mesaj_popup(self, baslik, metin):
        content = BoxLayout(orientation='vertical', padding=dp(10), spacing=dp(10))
        content.add_widget(Label(text=metin, halign='center'))
        popup = Popup(title=baslik, content=content, size_hint=(0.8, 0.3))
        btn = Button(text="Tamam", size_hint_y=None, height=dp(50))
        btn.bind(on_release=popup.dismiss)
        content.add_widget(btn)
        popup.open()

    def cikis_yap(self, *args):
        if hasattr(self, '_exit_is_long') and self._exit_is_long:
            return
        App.get_running_app().stop()


class ZDTodoApp(App):
    def build(self):
        init_db()
        return MainScreen()

if __name__ == '__main__':
    ZDTodoApp().run()
'''

SOURCES['zd2027.py'] = '''####
#ZD HESAP UYGULAMASIDIR
import json
import math
import datetime
import os
import shutil
import glob
#import pandas as pd
from kivy.app import App
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.core.window import Window

# Klavye açılınca yazılan kutu klavyenin üstünde görünsün
Window.softinput_mode = "below_target"
from kivy.utils import get_color_from_hex
from kivy.graphics import Color, Rectangle, RoundedRectangle, Line
from kivy.uix.popup import Popup
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock
from kivy.uix.filechooser import FileChooserListView
from kivy.utils import platform
from kivy.uix.scrollview import ScrollView

class RoundedButton(Button):
    def __init__(self, **kwargs):
        # Orijinal rengi al ve sakla
        self.real_background_color = kwargs.get('background_color', [0.2, 0.6, 0.8, 1])
        # Kivy'nin varsayılan çizimini iptal et
        kwargs['background_normal'] = ''
        kwargs['background_down'] = ''
        kwargs['background_color'] = (0, 0, 0, 0)
        super(RoundedButton, self).__init__(**kwargs)
        
        with self.canvas.before:
            self.canvas_color = Color(rgba=self.real_background_color)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[20,])
        
        self.bind(pos=self.update_rect, size=self.update_rect)

    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size
        # Butonun yüksekliğinin yarısı kadar radius vererek tam oval yapıyoruz
        self.rect.radius = [self.height / 3]

    def on_state(self, instance, value):
        if value == 'down':
            self.canvas_color.rgba = [c * 0.8 for c in self.real_background_color[:3]] + [self.real_background_color[3]]
        else:
            self.canvas_color.rgba = self.real_background_color

class RoundedSpinner(Spinner):
    def __init__(self, **kwargs):
        self.real_background_color = kwargs.get('background_color', [0.2, 0.6, 0.8, 1])
        kwargs['background_normal'] = ''
        kwargs['background_down'] = ''
        kwargs['background_color'] = (0, 0, 0, 0)
        super(RoundedSpinner, self).__init__(**kwargs)
        
        with self.canvas.before:
            self.canvas_color = Color(rgba=self.real_background_color)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[20,])
        
        self.bind(pos=self.update_rect, size=self.update_rect)

    def update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size
        self.rect.radius = [self.height / 2]

    def on_state(self, instance, value):
        if value == 'down':
            self.canvas_color.rgba = [c * 0.8 for c in self.real_background_color[:3]] + [self.real_background_color[3]]
        else:
            self.canvas_color.rgba = self.real_background_color

# ===== SATIR AYIRAÇ (LİSTELERDE SATIRLAR ARASI ÇİZGİ) =====
AYIRAC_RENK = (1, 0.45, 0.45, 0.65)
AYIRAC_KALINLIK = 1.4

def ayirac_ekle(widget, renk=None, kalinlik=None):
    """Satırın alt kenarına ince ayraç çizgisi çizer (ekran görüntüsünde de çıkar)."""
    if getattr(widget, '_ayirac_grup', None) is not None:
        return widget
    renk = renk or AYIRAC_RENK
    kalinlik = kalinlik or AYIRAC_KALINLIK
    with widget.canvas.after:
        c = Color(*renk)
        r = Rectangle(pos=(widget.x, widget.y), size=(widget.width, kalinlik))
    widget._ayirac_grup = (c, r)

    def _guncelle(inst, *a):
        r.pos = (inst.x, inst.y)
        r.size = (inst.width, kalinlik)
    widget.bind(pos=_guncelle, size=_guncelle)
    # Yerleşim bittikten sonra bir kez daha hesapla (ilk boyut 100x100 kalmasın)
    Clock.schedule_once(lambda dt: _guncelle(widget), 0)
    Clock.schedule_once(lambda dt: _guncelle(widget), 0.3)
    return widget

def ayirac_kaldir(widget):
    """Ana satırın altındaki çizgiyi kaldırır (alt satırlar varsa çizgi grubun sonuna konur)."""
    g = getattr(widget, '_ayirac_grup', None)
    if g is not None:
        try:
            widget.canvas.after.remove(g[0])
            widget.canvas.after.remove(g[1])
        except Exception:
            pass
        widget._ayirac_grup = None
    return widget

def taksit_silindi_mi(odeme_durumu, aciklama):
    """Taksit 'ana' kaydı silinmiş (is_deleted) ise True döner."""
    try:
        for o in odeme_durumu:
            if o.get('aciklama') == aciklama and o.get('tip') == 'ana' and o.get('is_deleted'):
                return True
    except Exception:
        pass
    return False

def tr_lower(text):
    if not text:
        return ""
    return text.replace('İ', 'i').replace('I', 'ı').lower()

def get_external_storage_path():
    if platform == 'android':
        try:
            from android.storage import primary_external_storage_path
            return primary_external_storage_path()
        except ImportError:
            return os.path.expanduser('~')
    return os.path.expanduser('~')

try:
    from android.permissions import request_permissions, Permission
    from android.storage import app_storage_path
    ANDROID = True
except ImportError:
    ANDROID = False

try:
    from android_intent import Intent, Activity
    INTENT_AVAILABLE = True
except ImportError:
    INTENT_AVAILABLE = False

Window.fullscreen = 'auto'
Window.clearcolor = get_color_from_hex('#F8F9FA')

class KlasorSecimPopup(Popup):
    def __init__(self, callback, **kwargs):
        super().__init__(**kwargs)
        self.callback = callback
        self.title = 'Yedek Klasörü Seçin'
        self.size_hint = (0.9, 0.9)
        layout = BoxLayout(orientation='vertical')
        self.file_chooser = FileChooserListView(
            path=get_external_storage_path(),
            dirselect=True,
            filters=[]
        )
        layout.add_widget(self.file_chooser)
        button_layout = BoxLayout(size_hint_y=None, height=100)
        btn_iptal = RoundedButton(text='İptal')
        btn_sec = RoundedButton(text='Seç')
        btn_iptal.bind(on_press=self.dismiss)
        btn_sec.bind(on_press=self.select_folder)
        button_layout.add_widget(btn_iptal)
        button_layout.add_widget(btn_sec)
        layout.add_widget(button_layout)
        self.content = layout

    def select_folder(self, instance):
        if self.file_chooser.selection:
            selected_path = self.file_chooser.selection[0]
            if os.path.isdir(selected_path):
                self.callback(selected_path)
                self.dismiss()
            else:
                selected_path = os.path.dirname(self.file_chooser.selection[0])
                self.callback(selected_path)
                self.dismiss()
        else:
            selected_path = self.file_chooser.path
            self.callback(selected_path)
            self.dismiss()

class MainApp(App):
    icon = 'icon.png'  # Uygulama ikonu
#*  
    def capture_scroll_content(self, target_widget, title_text, t_odenen=0, t_odenecek=0, t_kalan=0):
        """Ekran görüntüsü alır - scrollview içeriğini PNG olarak kaydeder"""
        try:
            if hasattr(self, 'secilen_kisi') and self.secilen_kisi:
                ad_soyad = self.secilen_kisi.get('ad_soyad', 'Bilinmiyor')
                sinif = self.secilen_kisi.get('sinif', '')
                grup = self.secilen_kisi.get('grup', '')
            else:
                ad_soyad = self.ad_soyad_input.text if hasattr(self, 'ad_soyad_input') else 'Bilinmiyor'
                sinif = self.sinif_spinner.text if hasattr(self, 'sinif_spinner') else ''
                grup = self.grup_spinner.text if hasattr(self, 'grup_spinner') else ''
    
            if title_text == 'ÖĞRENCİ LİSTESİ':
                bilgi_metni = "ÖĞRENCİ LİSTESİ VE AYLIK TAKSİTLER"
            else:
                bilgi_metni = f"{ad_soyad} | {sinif}/{grup} - {title_text}"
    
            with target_widget.canvas.before:
                self.full_bg_color = Color(1, 1, 1, 1)
                self.full_bg_rect = Rectangle(size=target_widget.size, pos=target_widget.pos)
    
            def update_rect(instance, value):
                self.full_bg_rect.pos = instance.pos
                self.full_bg_rect.size = instance.size
            target_widget.bind(pos=update_rect, size=update_rect)
    
            bilgi_label = Label(
                text=bilgi_metni,
                size_hint_y=None,
                height=120,
                color=(0, 0, 0, 1),
                bold=True,
                font_size='20sp',
                halign='center',
                valign='middle'
            )
            bilgi_label.bind(size=bilgi_label.setter('text_size'))
            with bilgi_label.canvas.before:
                Color(1, 1, 1, 1)
                self.rect_bg = Rectangle(size=bilgi_label.size, pos=bilgi_label.pos)
            bilgi_label.bind(pos=lambda inst, pos: setattr(self.rect_bg, 'pos', pos),
                            size=lambda inst, size: setattr(self.rect_bg, 'size', size))
    
            header_row = FloatLayout(size_hint_y=None, height=80)
            with header_row.canvas.before:
                Color(0.9, 0.9, 0.9, 1)
                self.rect_bg_header = Rectangle(size=header_row.size, pos=header_row.pos)
            header_row.bind(pos=lambda inst, pos: setattr(self.rect_bg_header, 'pos', pos),
                           size=lambda inst, size: setattr(self.rect_bg_header, 'size', size))
    
            headers = ['Tarih', 'İzah', 'Ödenen']
            toplam_row = FloatLayout(size_hint_y=None, height=100)
            with toplam_row.canvas.before:
                Color(0.95, 0.95, 0.95, 1)
                self.rect_bg_toplam = Rectangle(size=toplam_row.size, pos=toplam_row.pos)
            toplam_row.bind(pos=lambda inst, pos: setattr(self.rect_bg_toplam, 'pos', pos),
                           size=lambda inst, size: setattr(self.rect_bg_toplam, 'size', size))
        
            if title_text == 'ÖĞRENCİ LİSTESİ':
                toplam_row.add_widget(Label(text='TOPLAM AYLIK:', size_hint=(0.4, 1), pos_hint={'x': 0.05, 'y': 0}, color=(0,0,0,1), font_size='16sp', bold=True, halign='left'))
                toplam_row.add_widget(Label(text=str(int(t_odenen)) + ' ₺', size_hint=(0.4, 1), pos_hint={'x': 0.5, 'y': 0}, color=(0.2,0.6,0.2,1), font_size='16sp', bold=True, halign='right'))
            else:
                toplam_row.add_widget(Label(text='TOPLAM', size_hint=(0.18, 1), pos_hint={'x': 0.05, 'y': 0}, color=(0,0,0,1), font_size='16sp', bold=True, halign='center'))
                toplam_row.add_widget(Label(text=str(int(t_odenen)), size_hint=(0.16, 1), pos_hint={'x': 0.45, 'y': 0}, color=(0.2,0.6,0.2,1), font_size='16sp', bold=True, halign='center'))
                toplam_row.add_widget(Label(text=str(int(t_odenecek)), size_hint=(0.16, 1), pos_hint={'x': 0.61, 'y': 0}, color=(0.8,0.2,0.2,1), font_size='16sp', bold=True, halign='center'))
                toplam_row.add_widget(Label(text=str(int(t_kalan)), size_hint=(0.18, 1), pos_hint={'x': 0.77, 'y': 0}, color=(0.8,0.6,0.2,1), font_size='16sp', bold=True, halign='center'))
        
            existing_children = list(target_widget.children)
            target_widget.clear_widgets()
            target_widget.add_widget(header_row)
            target_widget.add_widget(bilgi_label)
            for child in reversed(existing_children):
                target_widget.add_widget(child)
            target_widget.add_widget(toplam_row)
        
            def do_capture(dt):
                try:
                    target_widget.do_layout()
                    backup_dir = getattr(self, 'backup_path', 'backup')
                    save_dir = os.path.join(backup_dir, "ödemeler")
                    if not os.path.exists(save_dir):
                        os.makedirs(save_dir, exist_ok=True)
        
                    kisi_ad_safe = ad_soyad.replace(" ", "_")
                    timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M')
                    filename = f"{kisi_ad_safe}_{timestamp}.png"
                    save_path = os.path.join(save_dir, filename)
        
                    target_widget.export_to_png(save_path)
        
                    target_widget.remove_widget(header_row)
                    target_widget.remove_widget(bilgi_label)
                    target_widget.remove_widget(toplam_row)
                    target_widget.unbind(pos=update_rect, size=update_rect)
                    target_widget.canvas.before.clear()
        
                    if platform == 'android':
                        try:
                            from jnius import autoclass
                            PythonActivity = autoclass('org.kivy.android.PythonActivity')
                            Intent = autoclass('android.content.Intent')
                            Uri = autoclass('android.net.Uri')
                            File = autoclass('java.io.File')
                            file = File(save_path)
                            intent = Intent(Intent.ACTION_MEDIA_SCANNER_SCAN_FILE)
                            intent.setData(Uri.fromFile(file))
                            PythonActivity.mActivity.sendBroadcast(intent)
                        except Exception as scan_error:
                            print(f"Medya tarama hatası: {scan_error}")
        
                    popup = Popup(
                        title='BAŞARILI - KAYDEDİLDİ',
                        content=Label(text=f"Dosya: {filename}\\n\\nKonum: {save_dir}", halign='center', font_size='14sp'),
                        size_hint=(0.9, 0.4)
                    )
                    popup.open()
                except Exception as e:
                    try:
                        target_widget.remove_widget(header_row)
                        target_widget.remove_widget(bilgi_label)
                        target_widget.remove_widget(toplam_row)
                    except:
                        pass
                    popup = Popup(title='Hata', content=Label(text=f"Kaydedilirken hata oluştu:\\n{str(e)}"), size_hint=(0.8, 0.4))
                    popup.open()
        
            Clock.schedule_once(do_capture, 0.5)
        
        except Exception as e:
            popup = Popup(title='Hata', content=Label(text=f"İşlem başlatılamadı:\\n{str(e)}"), size_hint=(0.8, 0.4))
            popup.open()
##*
    def _load_data(self):
        if not os.path.exists(self.data_file):
            return []
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except:
            return []

    def _save_data(self, data_list):
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data_list, f, ensure_ascii=False, indent=4)
            return True
        except Exception as e:
            print(f"Kaydetme hatası: {e}")
            return False

    def _update_person_in_list(self, person_data):
        if not hasattr(self, 'kisi_listesi'):
            self.kisi_listesi = self._load_data()
        
        found = False
        for i, kisi in enumerate(self.kisi_listesi):
            if (kisi.get('ad_soyad') == person_data.get('ad_soyad') and 
                kisi.get('sinif') == person_data.get('sinif') and 
                kisi.get('grup') == person_data.get('grup')):
                self.kisi_listesi[i] = person_data
                found = True
                break
        if not found:
            self.kisi_listesi.append(person_data)
        self._save_data(self.kisi_listesi)

    def _get_current_month_debt(self, kisi_verisi, secili_ay=None, secili_yil=None):

        bugun = datetime.datetime.now()
        curr_ay = secili_ay if secili_ay is not None else bugun.month
        curr_yil = secili_yil if secili_yil is not None else (bugun.year % 100)
        
        toplam_aylik_borc = 0
        borc_var_mi = False
        
        odeme_durumu = kisi_verisi.get('odeme_durumu', [])
        if not isinstance(odeme_durumu, list):
            odeme_durumu = []

        # İşlenen taksit açıklamalarını takip etmek için (çift sayımı önlemek için)
        islenen_aciklamalar = set()

        # 1. Peşinat kontrolü
        p_ay = int(kisi_verisi.get('pesinat_ay', 1))
        p_yil = int(kisi_verisi.get('pesinat_yil', 25))
        if curr_ay == p_ay and curr_yil == p_yil:
            pesinat_tutar = int(float(kisi_verisi.get('pesinat_tutar', 0)))
            # Özel peşinat tutarı var mı?
            for o in odeme_durumu:
                if o.get('aciklama') == "peşinat" and o.get('tip') == 'ana':
                    pesinat_tutar = int(float(o.get('orijinal_tutar', pesinat_tutar)))
                    break
            
            odenen_pesinat = sum(int(float(o.get('odenen', 0))) for o in odeme_durumu if o.get('aciklama') == "peşinat")
            kalan_pesinat = pesinat_tutar - odenen_pesinat
            if kalan_pesinat > 0:
                toplam_aylik_borc += kalan_pesinat
                borc_var_mi = True
            islenen_aciklamalar.add("peşinat")
            
        # 2. Otomatik Taksitler
        b_ay = int(kisi_verisi.get('taksit_baslangic_ay', 1))
        b_yil = int(kisi_verisi.get('taksit_baslangic_yil', 25))
        bt_ay = int(kisi_verisi.get('taksit_bitis_ay', 12))
        bt_yil = int(kisi_verisi.get('taksit_bitis_yil', 25))
        
        if b_yil == bt_yil: t_sayisi = bt_ay - b_ay + 1
        else: t_sayisi = (12 - b_ay + 1) + (bt_ay) + (bt_yil - b_yil - 1) * 12
            
        t_tutar = int(float(kisi_verisi.get('taksitleme_tutari', 0)))
        if t_tutar == 0: t_tutar = int(float(kisi_verisi.get('hesaplanan_tutar', 0)))
            
        temp_ay, temp_yil = b_ay, b_yil
        for i in range(t_sayisi):
            if temp_ay == curr_ay and temp_yil == curr_yil:
                aciklama_str = f"taksit {i+1}"
                is_deleted = False
                gercek_t_tutar = t_tutar
                for o in odeme_durumu:
                    if o.get('aciklama') == aciklama_str and o.get('tip') == 'ana':
                        if o.get('is_deleted'): is_deleted = True
                        else: gercek_t_tutar = int(float(o.get('orijinal_tutar', t_tutar)))
                        break
                
                if not is_deleted:
                    odenen_taksit = sum(int(float(o.get('odenen', 0))) for o in odeme_durumu if o.get('aciklama') == aciklama_str)
                    kalan_taksit = gercek_t_tutar - odenen_taksit
                    if kalan_taksit > 0:
                        toplam_aylik_borc += kalan_taksit
                        borc_var_mi = True
                islenen_aciklamalar.add(aciklama_str)
            
            temp_ay += 1
            if temp_ay > 12:
                temp_ay = 1
                temp_yil += 1

        # 3. Manuel Eklenen Taksitler (veya listede olmayanlar)
        for o in odeme_durumu:
            if o.get('tip') == 'ana' and not o.get('is_deleted'):
                aciklama = o.get('aciklama', '')
                if aciklama not in islenen_aciklamalar:
                    # Tarih kontrolü
                    try:
                        t_parca = o.get('tarih', '').split('.')
                        o_ay = int(t_parca[1])
                        o_yil = int(t_parca[2])
                        if o_ay == curr_ay and o_yil == curr_yil:
                            ana_tutar = int(float(o.get('orijinal_tutar', 0)))
                            odenen_tutar = sum(int(float(x.get('odenen', 0))) for x in odeme_durumu if x.get('aciklama') == aciklama)
                            kalan = ana_tutar - odenen_tutar
                            if kalan > 0:
                                toplam_aylik_borc += kalan
                                borc_var_mi = True
                    except: pass
                
        return max(0, toplam_aylik_borc), borc_var_mi

    def on_back_button(self, window, key, *args):
        # Keycode 27 (Escape) Android geri tuşuna karşılık gelir
        if key == 27:
            # Eğer herhangi bir popup açıksa, o popup'ı kapatmayı deneyebiliriz.
            # Ancak çıkış onayı için doğrudan kendi popup'ımızı gösterelim.
            # self.exit_popup'ın açık olup olmadığını kontrol etmek yerine,
            # Kivy'nin Window.children'ını kontrol ederek başka bir popup'ın açık olup olmadığını kontrol edebiliriz.
            # Basitlik ve güvenilirlik için sadece çıkış popup'ını gösteriyoruz.
            self.show_exit_popup()
            return True # Olayı tüket, varsayılan davranışı engelle
        return False # Diğer olayların işlenmesine izin ver

    def show_exit_popup(self):
        # Eğer çıkış popup'ı zaten açıksa, tekrar açmayı engelle
        if hasattr(self, '_exit_popup') and self._exit_popup.is_open:
            return

        content = BoxLayout(orientation='vertical', padding=20, spacing=20)
        content.add_widget(Label(text='Programdan çıkıyorsunuz?', font_size='18sp', color=self.text_light))
        
        button_layout = BoxLayout(size_hint_y=None, height=120, spacing=10)
        
        btn_evet = RoundedButton(text='Evet', background_color=self.danger_color, color=self.text_light)
        btn_hayir = RoundedButton(text='Hayır', background_color=self.success_color, color=self.text_light)
        
        button_layout.add_widget(btn_hayir)
        button_layout.add_widget(btn_evet)
        
        content.add_widget(button_layout)
        
        # Popup'ı _exit_popup olarak tanımlayarak diğer popup'larla karışmasını önleyelim
        self._exit_popup = Popup(
            title='Çıkış Onayı', 
            content=content, 
            size_hint=(0.7, 0.4), 
            auto_dismiss=False
        )
        
        def cikis_yap(instance):
            self._exit_popup.dismiss()
            App.get_running_app().stop()

        def iptal_et(instance):
            self._exit_popup.dismiss()
            # Popup kapandıktan sonra referansı temizle
            if hasattr(self, '_exit_popup'):
                del self._exit_popup

        btn_evet.bind(on_press=cikis_yap)
        btn_hayir.bind(on_press=iptal_et)
        
        # Popup kapandığında referansı temizlemek için bir bind daha ekleyelim
        def on_dismiss(instance):
            if hasattr(self, '_exit_popup'):
                del self._exit_popup
        
        self._exit_popup.bind(on_dismiss=on_dismiss)
        self._exit_popup.open()

    def get_days_in_month(self, month, year):
        try:
            month = int(month)
            year = int(year)
            if year < 100:
                year += 2000
            if month == 12:
                next_month = 1
                next_year = year + 1
            else:
                next_month = month + 1
                next_year = year
            last_day = datetime.date(next_year, next_month, 1) - datetime.timedelta(days=1)
            return last_day.day
        except (ValueError, TypeError):
            return 31
        except Exception:
            return 31

    def update_day_spinners(self, instance, value):
        try:
            ay1 = self.tarih1_ay_spinner.text
            yil1 = self.tarih1_yil_spinner.text
            max_gun1 = self.get_days_in_month(ay1, yil1)
            new_values1 = [f"{i:02d}" for i in range(1, max_gun1 + 1)]
            self.tarih1_gun_spinner.values = new_values1
            if int(self.tarih1_gun_spinner.text) > max_gun1:
                self.tarih1_gun_spinner.text = f"{max_gun1:02d}"
        except (ValueError, AttributeError, KeyError):
            pass
        try:
            ay2 = self.tarih2_ay_spinner.text
            yil2 = self.tarih2_yil_spinner.text
            max_gun2 = self.get_days_in_month(ay2, yil2)
            new_values2 = [f"{i:02d}" for i in range(1, max_gun2 + 1)]
            self.tarih2_gun_spinner.values = new_values2
            if int(self.tarih2_gun_spinner.text) > max_gun2:
                self.tarih2_gun_spinner.text = f"{max_gun2:02d}"
        except (ValueError, AttributeError, KeyError):
            pass
#**
    def _hesapla_kisi_bakiyesi(self, kisi_verisi):
        if not kisi_verisi:
            return 0, 0, 0
        toplam_odenecek = 0
        toplam_odenen = 0
        odeme_durumu = kisi_verisi.get('odeme_durumu', [])
        if not isinstance(odeme_durumu, list):
            odeme_durumu = []
        
        # A) PEŞİNAT - Önce manuel ana kayıtları kontrol et
        pesinat_tarih = f"{kisi_verisi.get('pesinat_gun', 1)}.{kisi_verisi.get('pesinat_ay', 1)}.{kisi_verisi.get('pesinat_yil', 25)}"
        pesinat_tutar = kisi_verisi.get('pesinat_tutar', 0)
        pesinat_silindi = False
        
        for odeme in odeme_durumu:
            if odeme.get('aciklama') == "peşinat" and odeme.get('tip') == 'ana':
                if odeme.get('is_deleted'):
                    pesinat_silindi = True
                    pesinat_tutar = 0
                else:
                    pesinat_tutar = odeme.get('orijinal_tutar', pesinat_tutar)
                break
        
        if not pesinat_silindi and pesinat_tutar > 0:
            toplam_odenecek += pesinat_tutar
        
        # B) TAKSİTLER - MANUEL KAYITLARI ÖNCELİKLE KONTROL ET
        manuel_taksitler = {}
        for odeme in odeme_durumu:
            if odeme.get('tip') == 'ana' and odeme.get('aciklama', '').startswith('taksit'):
                aciklama = odeme.get('aciklama')
                if odeme.get('is_deleted'):
                    manuel_taksitler[aciklama] = 0
                else:
                    manuel_taksitler[aciklama] = odeme.get('orijinal_tutar', 0)
        
        # Otomatik taksitleri hesapla
        try:
            baslangic_ay = int(kisi_verisi.get('taksit_baslangic_ay', 1))
            baslangic_yil = int(kisi_verisi.get('taksit_baslangic_yil', 25))
            bitis_ay = int(kisi_verisi.get('taksit_bitis_ay', 12))
            bitis_yil = int(kisi_verisi.get('taksit_bitis_yil', 25))
            taksit_gun = int(kisi_verisi.get('taksit_gun', 1))
            varsayilan_taksit_tutari = int(float(kisi_verisi.get('taksitleme_tutari', 0)))
            if varsayilan_taksit_tutari == 0:
                varsayilan_taksit_tutari = int(float(kisi_verisi.get('hesaplanan_tutar', 0)))
            
            if baslangic_yil == bitis_yil:
                taksit_sayisi = bitis_ay - baslangic_ay + 1
                if taksit_sayisi < 0:
                    taksit_sayisi = 0
            else:
                yil_farki = bitis_yil - baslangic_yil
                if yil_farki == 1:
                    taksit_sayisi = (12 - baslangic_ay + 1) + bitis_ay
                else:
                    taksit_sayisi = (12 - baslangic_ay + 1) + bitis_ay + ((yil_farki - 1) * 12)
            
            current_ay, current_yil = baslangic_ay, baslangic_yil
            for taksit_no in range(taksit_sayisi):
                aciklama = f"taksit {taksit_no+1}"
                
                if aciklama in manuel_taksitler:
                    toplam_odenecek += manuel_taksitler[aciklama]
                else:
                    toplam_odenecek += varsayilan_taksit_tutari
                
                current_ay += 1
                if current_ay > 12:
                    current_ay = 1
                    current_yil += 1
        except Exception as e:
            print(f"Taksit hesaplama hatası: {e}")
        
        # C) Toplam Ödenen Tutarı Hesapla
        for odeme in odeme_durumu:
            odenen_tutar = odeme.get('odenen', 0)
            if odenen_tutar <= 0:
                continue
            
            is_parent_deleted = False
            p_aciklama = odeme.get('aciklama')
            
            if odeme.get('tip') != 'ana':
                for ana in odeme_durumu:
                    if ana.get('tip') == 'ana' and ana.get('aciklama') == p_aciklama:
                        if ana.get('is_deleted'):
                            is_parent_deleted = True
                        break
            
            if not is_parent_deleted:
                toplam_odenen += odenen_tutar
        
        # D) Kalanı Hesapla
        kalan_borc = toplam_odenecek - toplam_odenen
        if kalan_borc < 0:
            kalan_borc = 0
        
        return toplam_odenecek, toplam_odenen, kalan_borc
#***
    def duzelt_tek_satir_tutari(self, aciklama, tarih):
        # Mevcut orijinal tutarı bul
        if aciklama == "peşinat":
            varsayilan_tutar = self.secilen_kisi.get('pesinat_tutar', 0)
        else:
            varsayilan_tutar = int(float(self.secilen_kisi.get('taksitleme_tutari', 0)))
            if varsayilan_tutar == 0:
                varsayilan_tutar = int(float(self.secilen_kisi.get('hesaplanan_tutar', 0)))
        
        # odeme_durumu içinde bu satıra ait özel orijinal_tutar var mı?
        ozel_tutar = None
        for odeme in self.secilen_kisi.get('odeme_durumu', []):
            if odeme.get('aciklama') == aciklama and odeme.get('tarih') == tarih and odeme.get('tip') == 'ana':
                ozel_tutar = odeme.get('orijinal_tutar', varsayilan_tutar)
                break
        mevcut_tutar = ozel_tutar if ozel_tutar is not None else varsayilan_tutar
        
        content = BoxLayout(orientation='vertical', padding=20, spacing=10)
        title = Label(text=f"{aciklama} Düzenle", size_hint_y=None, height=40, font_size='16sp', bold=True)
        content.add_widget(title)
        
        # Tarih seçimi için spinner'lar
        tarih_layout = BoxLayout(size_hint_y=None, height=80, spacing=5)
        try:
            t_parca = tarih.split('.')
            d_gun, d_ay, d_yil = t_parca[0], t_parca[1], t_parca[2]
        except:
    
            bugun = datetime.datetime.now()
            d_gun, d_ay, d_yil = f"{bugun.day:02d}", f"{bugun.month:02d}", f"{bugun.year % 100:02d}"
            
        gun_spinner = RoundedSpinner(text=d_gun, values=[f"{i:02d}" for i in range(1,32)], size_hint_x=0.3)
        ay_spinner = RoundedSpinner(text=d_ay, values=[f"{i:02d}" for i in range(1,13)], size_hint_x=0.3)
        yil_spinner = RoundedSpinner(text=d_yil, values=[f"{i:02d}" for i in range(25,33)], size_hint_x=0.4)
        tarih_layout.add_widget(gun_spinner)
        tarih_layout.add_widget(ay_spinner)
        tarih_layout.add_widget(yil_spinner)
        content.add_widget(Label(text="Tarih (G/A/Y):", size_hint_y=None, height=40))
        content.add_widget(tarih_layout)
        
        content.add_widget(Label(text="Tutar:", size_hint_y=None, height=40))
        input_tutar = TextInput(
            text=str(mevcut_tutar),
            multiline=False,
            input_type='number',
            hint_text="Yeni tutar",
            font_size='16sp'
        )
        content.add_widget(input_tutar)
        
        button_layout = BoxLayout(size_hint_y=None, height=100, spacing=10)
        btn_kaydet = RoundedButton(text='Güncelle', size_hint_x=0.33, background_color=self.success_color)
        btn_sil = RoundedButton(text='Sil', size_hint_x=0.33, background_color=self.danger_color)
        btn_vazgec = RoundedButton(text='Vazgeç', size_hint_x=0.33)
        
        button_layout.add_widget(btn_kaydet)
        button_layout.add_widget(btn_sil)
        button_layout.add_widget(btn_vazgec)
        content.add_widget(button_layout)
        
        popup = Popup(title='Taksit Düzenle', content=content, size_hint=(0.8, 0.7), auto_dismiss=False)
        
        def kaydet_tutar(instance):
            try:
                yeni_tutar = int(input_tutar.text or 0)
                if yeni_tutar < 0:
                    raise ValueError("Tutar negatif olamaz!")
                
                yeni_tarih = f"{gun_spinner.text}.{ay_spinner.text}.{yil_spinner.text}"
                
                # Mevcut veriyi al
                odeme_durumu = self.secilen_kisi.get('odeme_durumu', [])
                if not isinstance(odeme_durumu, list):
                    odeme_durumu = []
                
                # Mevcut ana satır kaydını bul ve güncelle
                guncellendi = False
                for odeme in odeme_durumu:
                    # Hem açıklama hem tarih eşleşmeli (eski tarih ile arıyoruz)
                    if odeme.get('aciklama') == aciklama and odeme.get('tarih') == tarih and odeme.get('tip') == 'ana':
                        odeme['orijinal_tutar'] = yeni_tutar
                        odeme['tarih'] = yeni_tarih
                        guncellendi = True
                        break
                
                if not guncellendi:
                    # Eğer ana kayıt yoksa (otomatik taksitse), yeni bir ana kayıt oluştur
    
                    odeme_durumu.append({
                        "id": f"ana_{aciklama}_{yeni_tarih}_{datetime.datetime.now().strftime('%H%M%S')}",
                        "tarih": yeni_tarih,
                        "aciklama": aciklama,
                        "odenen": 0,
                        "orijinal_tutar": yeni_tutar,
                        "tip": "ana"
                    })
                
                # Bu taksite ait diğer ödemelerin (tahsilatların) de tarihini güncelle
                if yeni_tarih != tarih:
                    for odeme in odeme_durumu:
                        if odeme.get('aciklama') == aciklama and odeme.get('tarih') == tarih and odeme.get('tip') != 'ana':
                            odeme['tarih'] = yeni_tarih
    
                # Veriyi geri yaz ve kaydet
                self.secilen_kisi['odeme_durumu'] = odeme_durumu
                
                # Uygulama genelindeki veriyi de güncelle (ÖNEMLİ)
                # kisi_listesi, kisi_secildi sırasında referans olarak atandığı için 
                # aslında self.secilen_kisi['odeme_durumu'] güncellemesi yeterli olmalı.
                # Ancak garantiye almak için listede de güncelleyelim.
                if hasattr(self, 'kisi_listesi'):
                    for i, kisi in enumerate(self.kisi_listesi):
                        if kisi.get('ad_soyad') == self.secilen_kisi.get('ad_soyad') and \\
                           kisi.get('sinif') == self.secilen_kisi.get('sinif') and \\
                           kisi.get('grup') == self.secilen_kisi.get('grup'):
                            self.kisi_listesi[i] = self.secilen_kisi
                            break
                
                # Dosyaya kaydet
                self.kaydet_odeme(None)
                
                # Popup'ı kapat
                popup.dismiss()
                
                # Ekranı yenile
                self.main_layout.clear_widgets()
                self.create_odeme_girisi_screen()
                
            except Exception as e:
                hata = Popup(title='Hata', content=Label(text=str(e)), size_hint=(0.6, 0.3))
                hata.open()
    
        def silme_onayi_popup(instance):
            onay_content = BoxLayout(orientation='vertical', padding=20, spacing=10)
            onay_content.add_widget(Label(text=f"{aciklama} ({tarih}) taksitini silmek istediğinize emin misiniz?", halign='center'))
            
            onay_buton_layout = BoxLayout(size_hint_y=None, height=80, spacing=10)
            btn_evet = RoundedButton(text='Evet', background_color=self.danger_color)
            btn_hayir = RoundedButton(text='Vazgeç')
            onay_buton_layout.add_widget(btn_evet)
            onay_buton_layout.add_widget(btn_hayir)
            onay_content.add_widget(onay_buton_layout)
            
            onay_popup = Popup(title='Silme Onayı', content=onay_content, size_hint=(0.7, 0.4))
            
            def taksiti_sil(inst):
                odeme_durumu = self.secilen_kisi.get('odeme_durumu', [])
                if not isinstance(odeme_durumu, list):
                    odeme_durumu = []
                
                found = False
                for o in odeme_durumu:
                    if o.get('aciklama') == aciklama and o.get('tarih') == tarih and o.get('tip') == 'ana':
                        o['is_deleted'] = True
                        found = True
                        break
                
                if not found:
    
                    odeme_durumu.append({
                        "id": f"ana_{aciklama}_{tarih}_{datetime.datetime.now().strftime('%H%M%S')}",
                        "tarih": tarih,
                        "aciklama": aciklama,
                        "odenen": 0,
                        "orijinal_tutar": 0,
                        "tip": "ana",
                        "is_deleted": True
                    })
                
                self.secilen_kisi['odeme_durumu'] = odeme_durumu
                
                # Uygulama genelindeki veriyi de güncelle
                if hasattr(self, 'kisi_listesi'):
                    for i, kisi in enumerate(self.kisi_listesi):
                        if kisi.get('ad_soyad') == self.secilen_kisi.get('ad_soyad'):
                            self.kisi_listesi[i] = self.secilen_kisi
                            break
                        
                self.kaydet_odeme(None)
                
                onay_popup.dismiss()
                popup.dismiss()
                
                self.main_layout.clear_widgets()
                self.create_odeme_girisi_screen()
            
            btn_evet.bind(on_press=taksiti_sil)
            btn_hayir.bind(on_press=onay_popup.dismiss)
            onay_popup.open()
    
        def vazgec(instance):
            popup.dismiss()
            
        btn_kaydet.bind(on_press=kaydet_tutar)
        btn_sil.bind(on_press=silme_onayi_popup)
        btn_vazgec.bind(on_press=vazgec)
        # Çift bind KALDIRILDI (bir tane yeterli)
        popup.open()

    def duzelt_ana_satir_tutari(self, aciklama_turu):
        # aciklama_turu: "peşinat" ya da "taksit X"
        content = BoxLayout(orientation='vertical', padding=20, spacing=10)
        title = Label(text=f"{aciklama_turu} Tutarını Düzenle", size_hint_y=None, height=40, font_size='16sp', bold=True)
        content.add_widget(title)
    
        if aciklama_turu == "peşinat":
            mevcut_tutar = self.secilen_kisi.get('pesinat_tutar', 0)
        else:
            mevcut_tutar = int(float(self.secilen_kisi.get('taksitleme_tutari', 0)))
            if mevcut_tutar == 0:
                mevcut_tutar = int(float(self.secilen_kisi.get('hesaplanan_tutar', 0)))
    
        input_tutar = TextInput(
            text=str(mevcut_tutar),
            multiline=False,
            input_type='number',
            hint_text="Yeni tutar",
            font_size='16sp'
        )
        content.add_widget(input_tutar)
    
        button_layout = BoxLayout(size_hint_y=None, height=50, spacing=10)
        btn_kaydet = RoundedButton(text='Düzenle', size_hint_x=0.5)
        btn_vazgec = RoundedButton(text='Vazgeç', size_hint_x=0.5, background_color=self.danger_color)
        button_layout.add_widget(btn_kaydet)
        button_layout.add_widget(btn_vazgec)
        content.add_widget(button_layout)
    
        popup = Popup(title='Tutar Düzenle', content=content, size_hint=(0.7, 0.55), auto_dismiss=False)
    
        def kaydet_tutar(instance):
            try:
                yeni_tutar = int(input_tutar.text or 0)
                if yeni_tutar < 0:
                    raise ValueError("Tutar negatif olamaz!")
                if aciklama_turu == "peşinat":
                    self.secilen_kisi['pesinat_tutar'] = yeni_tutar
                else:
                    # Tüm taksitler aynı tutara sahip, bu yüzden genel taksit tutarı değişir
                    self.secilen_kisi['taksitleme_tutari'] = yeni_tutar
                self.kaydet_odeme(None)
                self.main_layout.clear_widgets()
                self.create_odeme_girisi_screen()
                popup.dismiss()
            except Exception as e:
                hata = Popup(title='Hata', content=Label(text=str(e)), size_hint=(0.6, 0.3))
                hata.open()
    
        def vazgec(instance):
            popup.dismiss()
    
        btn_kaydet.bind(on_press=kaydet_tutar)
        btn_vazgec.bind(on_press=vazgec)
        popup.open()
    
    def ayar_dosyasi_yolu(self):
        return os.path.join(self.backup_path, "ayarlar.json")
    
    def ayarlari_yukle(self):
        if os.path.exists(self.ayar_dosyasi_yolu()):
            try:
                with open(self.ayar_dosyasi_yolu(), 'r') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Ayarlar yüklenirken hata oluştu: {e}")
        return {"otomatik_yedekleme_araligi_gun": 1, "son_yedekleme_tarihi": None, "backup_path": "backup"}
    
    def ayarlari_kaydet(self, ayarlar):
        try:
            with open(self.ayar_dosyasi_yolu(), 'w') as f:
                json.dump(ayarlar, f)
        except Exception as e:
            print(f"Ayarlar kaydedilirken hata oluştu: {e}")
    
    def otomatik_yedekleme_kontrol_et(self):
        ayarlar = self.ayarlari_yukle()
        aralik_gun = ayarlar.get("otomatik_yedekleme_araligi_gun", 1)
        son_yedek_tarihi_str = ayarlar.get("son_yedekleme_tarihi")
        if aralik_gun <= 0:
            print("Otomatik yedekleme devre dışı.")
            return
        simdi = datetime.datetime.now()
        if son_yedek_tarihi_str:
            try:
                son_yedek_tarihi = datetime.datetime.fromisoformat(son_yedek_tarihi_str)
            except ValueError:
                print("Son yedekleme tarihi okunamadı, yedekleme yapılacak.")
                self.otomatik_yedekle()
                return
        else:
            print("İlk yedekleme yapılacak.")
            self.otomatik_yedekle()
            return
        gecen_sure = simdi - son_yedek_tarihi
        gecen_gun = gecen_sure.days
        if gecen_gun >= aralik_gun:
            print(f"Otomatik yedekleme zamanı geldi ({gecen_gun} gün geçti, aralık: {aralik_gun} gün).")
            self.otomatik_yedekle()
        else:
            print(f"Otomatik yedekleme zamanı değil ({gecen_gun} gün geçti, aralık: {aralik_gun} gün).")
    
    def otomatik_yedekle(self):
        ayarlar = self.ayarlari_yukle()
        backup_dir = ayarlar.get("backup_path", "backup")
        if not os.path.exists(backup_dir):
            try:
                os.makedirs(backup_dir, exist_ok=True)
            except Exception as e:
                print(f"Yedekleme dizini oluşturulamadı: {e}")
                return
        try:
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M')
            backup_file_name = f"backup_{timestamp}.json"
            shutil.copy(self.data_file, os.path.join(backup_dir, backup_file_name))
            print("Otomatik yedekleme tamamlandı.")
            ayarlar["son_yedekleme_tarihi"] = datetime.datetime.now().isoformat()
            self.ayarlari_kaydet(ayarlar)
        except Exception as e:
            print(f"Otomatik yedekleme sırasında hata oluştu: {e}")
    
    def show_delete_all_popup(self, instance):
        content = BoxLayout(orientation='vertical', padding=12, spacing=62)
        title = Label(text="TÜMÜNÜ SİL?", size_hint_y=None, height=60)
        content.add_widget(title)
        btn_yes = RoundedButton(text='Evet', size_hint_y=None, height=80,background_color=self.danger_color)
        btn_no = RoundedButton(text='Hayır', size_hint_y=None, height=250)
        content.add_widget(btn_yes)
        content.add_widget(btn_no)
        popup = Popup(title='Tüm Kişileri Sil', content=content, size_hint=(0.6, 0.4), auto_dismiss=False)
        def on_yes(instance):
            self.delete_all_persons()
            popup.dismiss()
            self.main_layout.clear_widgets()
            self.create_tum_kisiler_screen()
        def on_no(instance):
            popup.dismiss()
        btn_yes.bind(on_press=on_yes)
        btn_no.bind(on_press=on_no)
        popup.open()
    
    def delete_all_persons(self):
        if not os.path.exists(self.data_file):
            return
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data_list = json.load(f)
                if not isinstance(data_list, list):
                    data_list = []
        except Exception as e:
            print(f"Veri okuma hatası: {e}")
            return
        filtered_list = [
            k for k in data_list 
            if k.get('ad_soyad') == 'ÜCRET_VERISI'
        ]
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(filtered_list, f, ensure_ascii=False, indent=4)
        print("Tüm kişiler silindi, sadece ÜCRET_VERISI korundu.")
        popup = Popup(title='Başarılı', content=Label(text='Tüm kişiler silindi.'), size_hint=(0.6, 0.3))
        popup.open()
    
    # ===================== AYARLAR =====================
    APP_VERSIYON = '26.27.hsp.01'
    APP_GELISTIRICI = 'Zeki Durmuş'

    def show_hakkinda_popup(self, instance):
        content = BoxLayout(orientation='vertical', padding=20, spacing=15)
        content.add_widget(Label(
            text=(f'ZD EĞİTİM DANIŞMANI\\n\\n'
                  f'Geliştirici: {self.APP_GELISTIRICI}\\n'
                  f'E-posta: zekidrms@gmail.com\\n'
                  f'Sürüm: {self.APP_VERSIYON}'),
            font_size='18sp',
            color=self.text_light,
            halign='center',
            valign='middle'
        ))
        btn_kapat = RoundedButton(
            text='TAMAM',
            size_hint_y=None,
            height=110,
            background_color=self.success_color,
            color=self.text_light,
            bold=True
        )
        content.add_widget(btn_kapat)
        popup = Popup(title='Hakkında', content=content, size_hint=(0.8, 0.45), auto_dismiss=True)
        btn_kapat.bind(on_press=popup.dismiss)
        popup.open()
    # ===================== AYARLAR SONU =====================

    def create_main_screen(self):
        self.main_layout.clear_widgets()
        label_danisman = Label(
            text='ZD EĞİTİM DANIŞMANI',
            size_hint=(0.9, 0.12),
            pos_hint={'x': 0.05, 'top': 0.95},
            color=self.header_text_color,
            bold=True,
            font_size='16sp',
            halign='center',
            valign='middle'
        )
        label_danisman.bind(size=label_danisman.setter('text_size'))
        with label_danisman.canvas.before:
            Color(*self.header_bg_color)
            self.rect_header = Rectangle(pos=label_danisman.pos, size=label_danisman.size)
        label_danisman.bind(
            pos=lambda instance, value: setattr(self.rect_header, 'pos', value),
            size=lambda instance, value: setattr(self.rect_header, 'size', value)
        )
        self.main_layout.add_widget(label_danisman)
        button_font_size = '18sp'
        btn_ucret = RoundedButton(
            text='Ü c r e t\\nHesabı',
            size_hint=(0.3, 0.1),
            pos_hint={'x': 0.05, 'y': 0.70},
            background_color=self.primary_color,
            color=self.text_light,
            font_size=button_font_size,
            bold=True,
            halign='center'
        )
        btn_ucret.bind(on_press=self.open_ucret_hesaplama)
        self.main_layout.add_widget(btn_ucret)
        btn_ara = RoundedButton(
            text='ÖDEME\\nA L',
            size_hint=(0.3, 0.1),
            pos_hint={'x': 0.35, 'y': 0.70},
            background_color=self.danger_color,
            color=self.text_light,
            halign='center',
            font_size=button_font_size,
            bold=True
        )
        btn_ara.bind(on_press=self.open_ara)
        self.main_layout.add_widget(btn_ara)
        btn_rapor = RoundedButton(
            text='Rapor',
            size_hint=(0.3, 0.1),
            pos_hint={'x': 0.65, 'y': 0.70},
            background_color=self.accent_color,
            color=self.text_light,
            font_size=button_font_size,
            bold=True
        )
        btn_rapor.bind(on_press=self.open_rapor)
        self.main_layout.add_widget(btn_rapor)
        btn_kisi_ekle = RoundedButton(
            text='Kişi\\nE k l e',
            size_hint=(0.3, 0.1),
            halign='center',
            pos_hint={'x': 0.05, 'y': 0.50},
            background_color=self.secondary_color,
            color=self.text_light,
            font_size=button_font_size,
            bold=True
        )
        btn_kisi_ekle.bind(on_press=self.open_kisi_ekle)
        self.main_layout.add_widget(btn_kisi_ekle)
        btn_tum_kisiler = RoundedButton(
            text='Tüm\\nKişiler',
            size_hint=(0.3, 0.1),
            pos_hint={'x': 0.35, 'y': 0.5},
            halign='center',
            background_color=self.primary_color,
            color=self.text_light,
            font_size=button_font_size,
            bold=True
        )
        btn_tum_kisiler.bind(on_press=self.open_tum_kisiler)
        self.main_layout.add_widget(btn_tum_kisiler)
        btn_yedek = RoundedButton(
            text='Ayar',
            size_hint=(0.3, 0.1),
            pos_hint={'x': 0.65, 'y': 0.5},
            background_color=self.secondary_color,
            color=self.text_light,
            font_size=button_font_size,
            bold=True
        )
        btn_yedek.bind(on_press=self.open_yedek)
        self.main_layout.add_widget(btn_yedek)
    
        # YENİ BUTON: Öğrenciler
        btn_ogrenciler = RoundedButton(
            text='Öğrenciler\\nDevam E.',
            size_hint=(0.30, 0.1),
            pos_hint={'x': 0.05, 'y': 0.35},
            background_color=self.accent_color,
            color=self.text_light,
            halign='center',
            font_size=button_font_size,
            bold=True
        )
        btn_ogrenciler.bind(on_press=self.open_ogrenciler_listesi)
        self.main_layout.add_widget(btn_ogrenciler)
    
        # YENİ BUTON: Ayrılan
        btn_ayrilan = RoundedButton(
            text='Ayrılan\\nBorç Biten',
            size_hint=(0.30, 0.1),
            pos_hint={'x': 0.35, 'y': 0.35},
            background_color=self.warning_color,
            color=self.text_light,
            halign='center',
            font_size=button_font_size,
            bold=True
        )
        btn_ayrilan.bind(on_press=self.open_ayrilan_listesi)
        self.main_layout.add_widget(btn_ayrilan)
    
        # === YENİ BUTON: MOD ===
        btn_mod = RoundedButton(
            text='Mod\\nBaşlama',
            size_hint=(0.30, 0.1),
            pos_hint={'x': 0.65, 'y': 0.35},
            background_color=self.primary_color,
            color=self.text_light,
            halign='center',
            font_size=button_font_size,
            bold=True
        )
        btn_mod.bind(on_press=self.open_mod_listesi)
        self.main_layout.add_widget(btn_mod)
        # === YENİ BUTON: FOTO ===
        btn_foto = RoundedButton(
            text='FOTO',
            size_hint=(0.9, 0.08),
            pos_hint={'x': 0.05, 'y': 0.12},
            background_color=self.accent_color,
            color=self.text_light,
            font_size=button_font_size,
            bold=True
        )
        btn_foto.bind(on_press=self.open_foto_galeri)
        self.main_layout.add_widget(btn_foto)
        # === YENİ BUTON SONU ===
        # === YENİ BUTON SONU ===
    
        btn_cikis = RoundedButton(
            text='ÇIKIŞ',
            size_hint=(0.9, 0.08),
            pos_hint={'x': 0.05, 'y': 0.02},
            background_color=self.danger_color,
            color=self.text_light,
            font_size=button_font_size,
            bold=True
        )
        
        # Kısa basma ve uzun basma değişkenleri
        self._cikis_press_timer = [None]
        self._cikis_long_fired = [False]
        
        def _start_long_press_timer(instance):
            self._cikis_long_fired[0] = False
            self._cikis_press_timer[0] = Clock.schedule_once(lambda dt: _trigger_long_press_cikis(instance), 1.0)
        
        def _cancel_long_press_timer(instance):
            if self._cikis_press_timer[0] is not None:
                self._cikis_press_timer[0].cancel()
                self._cikis_press_timer[0] = None
            if not self._cikis_long_fired[0]:
                # Kısa basma: exit popup göster
                self.show_exit_popup()
        
        def _trigger_long_press_cikis(instance):
            self._cikis_long_fired[0] = True
            self._cikis_press_timer[0] = None
            zd_menu()
        
        btn_cikis.bind(on_press=_start_long_press_timer, on_release=_cancel_long_press_timer)
        self.main_layout.add_widget(btn_cikis)

    def build(self):
        varsayilan_ayarlar = {"backup_path": "backup"}
        if os.path.exists("ayarlar.json"):
            try:
                with open("ayarlar.json", "r") as f:
                    varsayilan_ayarlar = json.load(f)
            except:
                pass
        backup_path = varsayilan_ayarlar.get("backup_path", "backup")
        os.makedirs(backup_path, exist_ok=True)
        self.data_file = os.path.join(backup_path, 'ZDhesapYDK.json')
        self.backup_path = backup_path
        self.ayarlari_ = varsayilan_ayarlar
        self.main_layout = FloatLayout()
        Window.bind(on_keyboard=self.on_back_button)
        self.header_bg_color = get_color_from_hex('#3498DB')
        self.header_text_color = get_color_from_hex('#FFFFFF')
        self.primary_color = get_color_from_hex('#2980B9')
        self.secondary_color = get_color_from_hex('#3498DB')
        self.accent_color = get_color_from_hex('#1ABC9C')
        self.text_light = get_color_from_hex('#FFFFFF')
        self.text_dark = get_color_from_hex('#2C3E50')
        self.danger_color = get_color_from_hex('#E74C3C')
        self.success_color = get_color_from_hex('#27AE60')
        self.warning_color = get_color_from_hex('#F39C12')
        # VERİ ÖNBELLEĞİ
        self._cache_data = None
        self.load_data_to_cache()
        self.otomatik_yedekleme_kontrol_et()
        bugun = datetime.datetime.now()
        self.secili_ay = bugun.month
        self.secili_yil = bugun.year % 100
        self.ay_isimleri = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
        self.mod_kisi_listesi = []
        self.create_main_screen()
        return self.main_layout
    
    def load_data_to_cache(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self._cache_data = json.load(f)
                    if not isinstance(self._cache_data, list):
                        self._cache_data = []
            except:
                self._cache_data = []
        else:
            self._cache_data = []
    
    def refresh_cache(self):
        self.load_data_to_cache()
 
    def open_kisi_ekle(self, instance):
        self.main_layout.clear_widgets()
        self.create_kisi_ekle_screen()
    def create_kisi_ekle_screen(self):
        layout = FloatLayout()
        
        title_label = Label(
            text='KİŞİ EKLE',
            size_hint=(0.8, 0.08),
            pos_hint={'x': 0.1, 'top': 0.98},
            color=self.text_dark,
            bold=True,
            font_size='20sp',
            halign='center'
        )
        layout.add_widget(title_label)
        
        # Ad Soyad
        ad_soyad_label = Label(
            text='Ad Soyad:',
            size_hint=(0.2, 0.06),
            pos_hint={'x': 0.06, 'y': 0.85},
            color=self.text_dark,
            halign='right',
            font_size='16sp',
        )
        layout.add_widget(ad_soyad_label)
        self.ad_soyad_input = TextInput(
            multiline=False,
            size_hint=(0.65, 0.06),
            pos_hint={'x': 0.30, 'y': 0.85},
            hint_text='Ad Soyad Gir',
            font_size='16sp',
            halign='center',
            padding=[10, 26, 10, 10]
        )
        layout.add_widget(self.ad_soyad_input)
        
        # Sınıf
        sinif_label = Label(
            text='Sınıf:',
            size_hint=(0.15, 0.06),
            pos_hint={'x': 0.06, 'y': 0.75},
            color=self.text_dark,
            halign='right',
            font_size='16sp'
        )
        layout.add_widget(sinif_label)
        self.sinif_spinner = RoundedSpinner(
            text='5',
            values=['5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT'],
            size_hint=(0.2, 0.06),
            pos_hint={'x': 0.25, 'y': 0.75},
            font_size='16sp'
        )
        layout.add_widget(self.sinif_spinner)
        
        # Grup
        grup_label = Label(
            text='Grup:',
            size_hint=(0.15, 0.06),
            pos_hint={'x': 0.50, 'y': 0.75},
            color=self.text_dark,
            halign='right',
            font_size='16sp'
        )
        layout.add_widget(grup_label)
        self.grup_spinner = RoundedSpinner(
            text='1',
            values=['1', '2', '3', '4', '5', '6'],
            size_hint=(0.2, 0.06),
            pos_hint={'x': 0.65, 'y': 0.75},
            font_size='16sp'
        )
        layout.add_widget(self.grup_spinner)
        
        # Mod
        mod_label = Label(
            text='Mod:',
            size_hint=(0.20, 0.06),
            pos_hint={'x': 0.06, 'y': 0.65},
            color=self.text_dark,
            halign='right',
            font_size='16sp'
        )
        layout.add_widget(mod_label)
        self.mod_spinner = RoundedSpinner(
            text='standart',
            values=['standart', 'performans', 'elite', 'tüm koç'],
            size_hint=(0.28, 0.06),
            pos_hint={'x': 0.25, 'y': 0.65},
            font_size='14sp'
        )
        self.mod_spinner.bind(text=self.update_ucret_from_sinif)
        layout.add_widget(self.mod_spinner)
        
        # Başlama
        baslama_label = Label(
            text='Başlama:',
            size_hint=(0.12, 0.06),
            pos_hint={'x': 0.60, 'y': 0.65},
            color=self.text_dark,
            halign='right',
            font_size='16sp'
        )
        layout.add_widget(baslama_label)
        self.baslama_spinner = RoundedSpinner(
            text='N',
            values=['6', '7', 'N'],
            size_hint=(0.15, 0.06),
            pos_hint={'x': 0.8, 'y': 0.65},
            font_size='14sp'
        )
        self.baslama_spinner.bind(text=self.update_ucret_from_sinif)
        layout.add_widget(self.baslama_spinner)
        
        # Ücret
        ucret_label = Label(
            text='Ücret:',
            size_hint=(0.2, 0.06),
            pos_hint={'x': 0.06, 'y': 0.55},
            color=self.text_dark,
            font_size='16sp'
        )
        layout.add_widget(ucret_label)
        self.ucret_input = TextInput(
            multiline=False,
            input_type='number',
            size_hint=(0.5, 0.06),
            pos_hint={'x': 0.30, 'y': 0.55},
            hint_text='0',
            font_size='16sp',
            halign='center',
            padding=[10, 26, 10, 10]
        )
        layout.add_widget(self.ucret_input)
        
        # Peşinat
        pesinat_label = Label(
            text='Peşinat:\\nGün/Ay/Yıl',
            size_hint=(0.2, 0.06),
            halign='center',
            pos_hint={'x': 0.07, 'y': 0.45},
            color=self.text_dark,
            font_size='16sp'
        )
        layout.add_widget(pesinat_label)
        self.pesinat_gun_spinner = RoundedSpinner(
            text='15',
            values=[str(i) for i in range(1, 32)],
            size_hint=(0.10, 0.06),
            pos_hint={'x': 0.30, 'y': 0.45},
            font_size='16sp'
        )
        layout.add_widget(self.pesinat_gun_spinner)
        self.pesinat_ay_spinner = RoundedSpinner(
            text='8',
            values=[str(i) for i in range(1, 13)],
            size_hint=(0.10, 0.06),
            pos_hint={'x': 0.42, 'y': 0.45},
            font_size='16sp'
        )
        layout.add_widget(self.pesinat_ay_spinner)
        self.pesinat_yil_spinner = RoundedSpinner(
            text='26',
            values=[str(i) for i in range(25, 33)],
            size_hint=(0.10, 0.06),
            pos_hint={'x': 0.54, 'y': 0.45},
            font_size='16sp'
        )
        layout.add_widget(self.pesinat_yil_spinner)
        self.pesinat_tutar_input = TextInput(
            multiline=False,
            input_type='number',
            size_hint=(0.30, 0.06),
            pos_hint={'x': 0.66, 'y': 0.45},
            hint_text='0',
            font_size='16sp',
            halign='center',
            padding=[10, 26, 10, 10]
        )
        layout.add_widget(self.pesinat_tutar_input)
        
        # Taksit
        taksit_label = Label(
            text='Taksit:\\nG/A/Y/A/Y',
            size_hint=(0.2, 0.06),
            halign='center',
            pos_hint={'x': 0.06, 'y': 0.35},
            color=self.text_dark,
            font_size='16sp'
        )
        layout.add_widget(taksit_label)
        self.taksit_gun_spinner = RoundedSpinner(
            text='15',
            values=[str(i) for i in range(1, 32)],
            size_hint=(0.10, 0.06),
            pos_hint={'x': 0.30, 'y': 0.35},
            font_size='16sp'
        )
        layout.add_widget(self.taksit_gun_spinner)
        
        baslangic_ay_yil_label = Label(
            text='Bş',
            size_hint=(0.06, 0.06),
            pos_hint={'x': 0.40, 'y': 0.35},
            color=self.text_dark,
            font_size='14sp'
        )
        layout.add_widget(baslangic_ay_yil_label)
        self.taksit_baslangic_ay_spinner = RoundedSpinner(
            text='8',
            values=[str(i) for i in range(1, 13)],
            size_hint=(0.1, 0.06),
            pos_hint={'x': 0.47, 'y': 0.35},
            font_size='14sp'
        )
        layout.add_widget(self.taksit_baslangic_ay_spinner)
        self.taksit_baslangic_yil_spinner = RoundedSpinner(
            text='26',
            values=[str(i) for i in range(25, 33)],
            size_hint=(0.1, 0.06),
            pos_hint={'x': 0.59, 'y': 0.35},
            font_size='14sp'
        )
        layout.add_widget(self.taksit_baslangic_yil_spinner)
        
        bitis_ay_yil_label = Label(
            text='Bt',
            size_hint=(0.06, 0.06),
            pos_hint={'x': 0.70, 'y': 0.35},
            color=self.text_dark,
            font_size='14sp'
        )
        layout.add_widget(bitis_ay_yil_label)
        self.taksit_bitis_ay_spinner = RoundedSpinner(
            text='5',
            values=[str(i) for i in range(1, 13)],
            size_hint=(0.1, 0.06),
            pos_hint={'x': 0.76, 'y': 0.35},
            font_size='14sp'
        )
        layout.add_widget(self.taksit_bitis_ay_spinner)
        self.taksit_bitis_yil_spinner = RoundedSpinner(
            text='26',
            values=[str(i) for i in range(25, 33)],
            size_hint=(0.1, 0.06),
            pos_hint={'x': 0.88, 'y': 0.35},
            font_size='14sp'
        )
        layout.add_widget(self.taksit_bitis_yil_spinner)
        
        # Hesaplanan Tutar
        hesaplanan_label = Label(
            text='Hesaplanan\\nTutar:',
            size_hint=(0.2, 0.06),
            halign='center',
            pos_hint={'x': 0.1, 'y': 0.25},
            color=(0.9, 0.6, 0.3, 1),
            font_size='16sp',
        )
        layout.add_widget(hesaplanan_label)
        self.hesaplanan_tutar_label = Label(
            text='0',
            size_hint=(0.6, 0.06),
            pos_hint={'x': 0.35, 'y': 0.25},
            color=self.accent_color,
            font_size='20sp',
            halign='center',
            padding=[10, 26, 10, 10]
        )
        layout.add_widget(self.hesaplanan_tutar_label)
              
        # İndirim
        indirim_label = Label(
            text='İndirim:',
            size_hint=(0.2, 0.06),
            pos_hint={'x': 0.1, 'y': 0.18},
            color=self.text_dark,
            font_size='16sp'
        )
        layout.add_widget(indirim_label)
        self.indirim_input = TextInput(
            multiline=False,
            input_type='number',
            size_hint=(0.6, 0.06),
            pos_hint={'x': 0.35, 'y': 0.18},
            hint_text='0',
            font_size='16sp',
            halign='center',
            padding=[10, 26, 10, 10]
        )
        layout.add_widget(self.indirim_input)

        # Taksitleme Tutarı
        taksitleme_tutari_label = Label(
            text='Taksitleme\\nTutarı:',
            size_hint=(0.2, 0.06),
            halign='center',
            pos_hint={'x': 0.1, 'y': 0.1},
            color=(0.9, 0.6, 0.3, 1),
            font_size='16sp',
        )
        layout.add_widget(taksitleme_tutari_label)
        self.taksitleme_tutari_input = TextInput(
            multiline=False,
            input_type='number',
            size_hint=(0.6, 0.06),
            pos_hint={'x': 0.35, 'y': 0.1},
            hint_text='0',
            font_size='20sp',
            halign='center',
            padding=[10, 26, 10, 10]
        )
        layout.add_widget(self.taksitleme_tutari_input)
        
        # Butonlar
        btn_taksitle = RoundedButton(
            text='TAKSİTLE',
            size_hint=(0.27, 0.07),
            pos_hint={'x': 0.05, 'y': 0.01},
            background_color=self.success_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_taksitle.bind(on_press=self.open_taksitle)
        layout.add_widget(btn_taksitle)
        
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.3, 0.07),
            pos_hint={'right': 0.95, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)
        
        # Bindings
        self.ucret_input.bind(text=self.update_hesaplanan_tutar)
        self.indirim_input.bind(text=self.update_hesaplanan_tutar)
        self.pesinat_tutar_input.bind(text=self.update_hesaplanan_tutar)
        self.taksit_baslangic_ay_spinner.bind(text=self.update_hesaplanan_tutar)
        self.taksit_baslangic_yil_spinner.bind(text=self.update_hesaplanan_tutar)
        self.taksit_bitis_ay_spinner.bind(text=self.update_hesaplanan_tutar)
        self.taksit_bitis_yil_spinner.bind(text=self.update_hesaplanan_tutar)
        
        Clock.schedule_once(lambda dt: self.update_ucret_from_sinif(None, None), 0.1)
        self.update_hesaplanan_tutar()

    def update_ucret_from_sinif(self, instance, value):
        """Mod ve Başlama seçimlerine göre ücreti otomatik doldurur."""
        if not os.path.exists(self.data_file):
            return
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            ucret_verisi = None
            for item in reversed(data):
                if item.get('ad_soyad') == 'ÜCRET_VERISI':
                    ucret_verisi = item
                    break
            if ucret_verisi:
                mod = self.mod_spinner.text if hasattr(self, 'mod_spinner') else 'standart'
                baslama = self.baslama_spinner.text if hasattr(self, 'baslama_spinner') else 'N'
                
                mod_key = {
                    'standart': 'standart',
                    'performans': 'performans',
                    'elite': 'elite',
                    'tüm koç': 'tumkoc'
                }.get(mod, 'standart')
                
                baslama_key = {
                    '6': '6ay',
                    '7': '7ay',
                    'N': 'normal'
                }.get(baslama, 'normal')
                
                ucret_key = f'info_{mod_key}_{baslama_key}'
                ucret_degeri = ucret_verisi.get(ucret_key, 0)
                
                self.ucret_input.text = str(int(float(ucret_degeri)))
                
                # === EKLENEN SATIR ===
                self.update_hesaplanan_tutar()
                
        except Exception as e:
            print(f"Ücret yükleme hatası: {e}")
         
    def update_hesaplanan_tutar(self, *args):
        try:
            ucret = max(0, float(self.ucret_input.text or 0))
            indirim = max(0, float(self.indirim_input.text or 0))
            pesinat = max(0, float(self.pesinat_tutar_input.text or 0))
            bas_ay = int(self.taksit_baslangic_ay_spinner.text)
            bas_yil = int(self.taksit_baslangic_yil_spinner.text)
            bit_ay = int(self.taksit_bitis_ay_spinner.text)
            bit_yil = int(self.taksit_bitis_yil_spinner.text)
            # Ay sayısını hesapla
            if bas_yil == bit_yil:
                if bit_ay >= bas_ay:
                    ay_sayisi = bit_ay - bas_ay + 1
                else:
                    ay_sayisi = (12 - bas_ay + 1) + bit_ay
            else:
                ay_sayisi = (12 - bas_ay + 1) + bit_ay + (bit_yil - bas_yil - 1) * 12
            if ay_sayisi <= 0:
                ay_sayisi = 1
            # TOPLAM BORÇ = (ücret * ay_sayisi) - peşinat
            toplam_borc = (ucret * ay_sayisi) - pesinat
            if toplam_borc < 0:
                toplam_borc = 0
            # HESAPLANAN TUTAR = toplam_borç / ay_sayısı
            hesaplanan = toplam_borc / ay_sayisi
            if hesaplanan < 0:
                hesaplanan = 0
            # TAKSİTLEME TUTARI = hesaplanan - indirim
            taksitleme = hesaplanan - indirim
            if taksitleme < 0:
                taksitleme = 0
            self.hesaplanan_tutar_label.text = str(int(hesaplanan))
            self.taksitleme_tutari_input.text = str(int(taksitleme))
        except Exception as e:
            self.hesaplanan_tutar_label.text = '0'
            self.taksitleme_tutari_input.text = '0'
          
    def create_upper_info_grid(self, layout):
        """Ad Soyad, Sınıf, Grup, Mod, Başlama için düzenli grid oluşturur."""
        from kivy.uix.gridlayout import GridLayout
        
        ust_grid = GridLayout(
            cols=4, 
            size_hint=(0.95, None), 
            height=250, 
            pos_hint={'x': 0.025, 'y': 0.70}, 
            spacing=10, 
            row_force_default=True, 
            row_default_height=50
        )
        
        # Ad Soyad
        ust_grid.add_widget(Label(text='Ad Soyad:', color=self.text_dark, size_hint_x=0.2, halign='right'))
        self.ad_soyad_input = TextInput(multiline=False, hint_text='Ad Soyad Gir', font_size='16sp', size_hint_x=0.3)
        ust_grid.add_widget(self.ad_soyad_input)
        
        # Sınıf
        ust_grid.add_widget(Label(text='Sınıf:', color=self.text_dark, size_hint_x=0.15, halign='right'))
        self.sinif_spinner = RoundedSpinner(text='9', values=['5','6','7','8','9','10','11','12','M1','M2','M3','M4','MT','G1','G2','G3','GT'], font_size='16sp', size_hint_x=0.2)
        ust_grid.add_widget(self.sinif_spinner)
        
        # Grup
        ust_grid.add_widget(Label(text='Grup:', color=self.text_dark, size_hint_x=0.2, halign='right'))
        self.grup_spinner = RoundedSpinner(text='1', values=['1','2','3','4','5','6'], font_size='16sp', size_hint_x=0.3)
        ust_grid.add_widget(self.grup_spinner)
        
        # Mod
        ust_grid.add_widget(Label(text='Mod:', color=self.text_dark, size_hint_x=0.15, halign='right'))
        self.mod_spinner = RoundedSpinner(text='performans', values=['standart','performans','elite','tüm koç'], font_size='14sp', size_hint_x=0.2)
        self.mod_spinner.bind(text=self.update_ucret_from_sinif)
        ust_grid.add_widget(self.mod_spinner)
        
        # Başlama
        ust_grid.add_widget(Label(text='Başlama:', color=self.text_dark, size_hint_x=0.2, halign='right'))
        self.baslama_spinner = RoundedSpinner(text='7', values=['6','7','N'], font_size='14sp', size_hint_x=0.3)
        self.baslama_spinner.bind(text=self.update_ucret_from_sinif)
        ust_grid.add_widget(self.baslama_spinner)
        
        layout.add_widget(ust_grid)

    def open_taksitle(self, instance):
        self.save_kisi_data_for_edit()
        self.main_layout.clear_widgets()
        self.create_taksitle_screen()

    def create_taksitle_screen(self):
        layout = FloatLayout()
        title_label = Label(text='TAKSİTLER', size_hint=(0.1, 0.08), pos_hint={'x': 0.11, 'y': 0.93}, color=self.text_dark, bold=True, font_size='16sp', halign='center')
        layout.add_widget(title_label)
        current_date = datetime.datetime.now().strftime("%d/%m/%Y")
        date_label = Label(text=f'Bugün: {current_date}', size_hint=(0.7, 0.08), pos_hint={'x': 0.20, 'y': 0.93}, color=self.text_dark, font_size='16sp', halign='left')
        layout.add_widget(date_label)
        mod_baslama_label = Label(text=f'Mod: {self.mod_spinner.text} | Başlama: {self.baslama_spinner.text}', size_hint=(0.92, 0.05), pos_hint={'x': 0.1, 'y': 0.87}, color=self.accent_color, halign='center', font_size='14sp', bold=True)
        layout.add_widget(mod_baslama_label)
        ad_soyad_label = Label(text=f'Ögrenci:  {self.ad_soyad_input.text}', size_hint=(0.92, 0.06), pos_hint={'x': 0.1, 'y': 0.83}, color=self.text_dark, halign='center', font_size='16sp')
        layout.add_widget(ad_soyad_label)
        sinif_grup_label = Label(text=f'Sınıf: {self.sinif_spinner.text} | Grup: {self.grup_spinner.text}', size_hint=(1, 0.08), pos_hint={'x': 0.1, 'y': 0.77}, color=self.text_dark, halign='center', font_size='16sp')
        layout.add_widget(sinif_grup_label)
        headers = ['Tarih', 'İzah', 'Ödenen', 'Ö.cek', 'Kalan']
        x_positions = [0.05, 0.23, 0.45, 0.61, 0.77]
        widths = [0.18, 0.22, 0.16, 0.16, 0.18]
        for i, header in enumerate(headers):
            label = Label(text=header, size_hint=(widths[i], 0.05), pos_hint={'x': x_positions[i], 'y': 0.73}, color=self.text_dark, font_size='14sp', bold=True, halign='center')
            layout.add_widget(label)
        scroll_view = ScrollView(size_hint=(1, 0.60), pos_hint={'x': 0, 'y': 0.13})
        content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=15, padding=[0, 20, 0, 20])
        content_layout.bind(minimum_height=content_layout.setter('height'))
        scroll_view.add_widget(content_layout)
        layout.add_widget(scroll_view)
        # PEŞİNAT SATIRI
        pesinat_tarih = f"{self.pesinat_gun_spinner.text}.{self.pesinat_ay_spinner.text}.{self.pesinat_yil_spinner.text}"
        pesinat_aciklama = "peşinat"
        pesinat_odenen = "0"
        pesinat_odenecek = self.pesinat_tutar_input.text or "0"
        pesinat_kalan = pesinat_odenecek
        pesinat_row = FloatLayout(size_hint_y=None, height=65)
        self.create_row(pesinat_row, pesinat_tarih, pesinat_aciklama, pesinat_odenen, pesinat_odenecek, pesinat_kalan, 0, is_pesinat=True)
        ayirac_ekle(pesinat_row)
        content_layout.add_widget(pesinat_row)
        # TAKSİTLER - DÜZELTİLMİŞ HESAPLAMA
        try:
            baslangic_ay = int(self.taksit_baslangic_ay_spinner.text)
            baslangic_yil = int(self.taksit_baslangic_yil_spinner.text)
            bitis_ay = int(self.taksit_bitis_ay_spinner.text)
            bitis_yil = int(self.taksit_bitis_yil_spinner.text)
            taksit_tutari = float(self.taksitleme_tutari_input.text or 0)
            if taksit_tutari == 0:
                taksit_tutari = float(self.hesaplanan_tutar_label.text or 0)
            # DÜZELTİLMİŞ TAKSİT SAYISI HESABI
            if baslangic_yil == bitis_yil:
                taksit_sayisi = bitis_ay - baslangic_ay + 1
                if taksit_sayisi < 0:
                    taksit_sayisi = 0
            else:
                yil_farki = bitis_yil - baslangic_yil
                if yil_farki == 1:
                    taksit_sayisi = (12 - baslangic_ay + 1) + bitis_ay
                else:
                    taksit_sayisi = (12 - baslangic_ay + 1) + bitis_ay + ((yil_farki - 1) * 12)
            if taksit_sayisi <= 0:
                hata = Popup(title='Hata', content=Label(text='Taksit bitiş tarihi başlangıçtan önce olamaz!'), size_hint=(0.7, 0.3))
                hata.open()
                return
        except Exception as e:
            taksit_tutari = 0
            taksit_sayisi = 0
        current_ay = baslangic_ay
        current_yil = baslangic_yil
        for i in range(taksit_sayisi):
            tarih = f"{self.taksit_gun_spinner.text}.{current_ay}.{current_yil}"
            aciklama = f"taksit {i+1}"
            odenen = "0"
            odenecek = str(int(taksit_tutari))
            kalan = odenecek
            taksit_row = FloatLayout(size_hint_y=None, height=65)
            self.create_row(taksit_row, tarih, aciklama, odenen, odenecek, kalan, 0, taksit_index=i+1)
            ayirac_ekle(taksit_row)
            content_layout.add_widget(taksit_row)
            current_ay += 1
            if current_ay > 12:
                current_ay = 1
                current_yil += 1
        # TÜMÜNÜ KAYDET BUTONU
        btn_kaydet_foto = RoundedButton(text='TÜMÜNÜ\\nKAYDET', size_hint=(0.20, 0.08), pos_hint={'right': 0.98, 'top': 0.99}, background_color=self.success_color, color=self.text_light, font_size='12sp', bold=True, halign='center')
        def save_with_temp_kisi(instance):
            old_kisi = getattr(self, 'secilen_kisi', None)
            self.secilen_kisi = None
            try:
                toplam_pesinat = float(self.pesinat_tutar_input.text or 0)
                taksit_tutari = float(self.taksitleme_tutari_input.text or 0)
                if taksit_tutari == 0:
                    taksit_tutari = float(self.hesaplanan_tutar_label.text or 0)
                bas_ay = int(self.taksit_baslangic_ay_spinner.text)
                bas_yil = int(self.taksit_baslangic_yil_spinner.text)
                bit_ay = int(self.taksit_bitis_ay_spinner.text)
                bit_yil = int(self.taksit_bitis_yil_spinner.text)
                # AYNI HESAPLAMA BURADA DA YAPILMALI
                if bas_yil == bit_yil:
                    t_sayisi = bit_ay - bas_ay + 1
                    if t_sayisi < 0:
                        t_sayisi = 0
                else:
                    yil_farki = bit_yil - bas_yil
                    if yil_farki == 1:
                        t_sayisi = (12 - bas_ay + 1) + bit_ay
                    else:
                        t_sayisi = (12 - bas_ay + 1) + bit_ay + ((yil_farki - 1) * 12)
                toplam_taksit = taksit_tutari * t_sayisi
                toplam_odenecek = toplam_pesinat + toplam_taksit
                toplam_odenen = 0
                toplam_kalan = toplam_odenecek
            except:
                toplam_odenen = toplam_odenecek = toplam_kalan = 0
            self.capture_scroll_content(content_layout, title_label.text, t_odenen=toplam_odenen, t_odenecek=toplam_odenecek, t_kalan=toplam_kalan)
            self.secilen_kisi = old_kisi
        btn_kaydet_foto.bind(on_press=save_with_temp_kisi)
        layout.add_widget(btn_kaydet_foto)
        # ALT TOPLAM ETİKETLERİ
        try:
            toplam_pesinat = float(self.pesinat_tutar_input.text or 0)
            toplam_taksit = taksit_tutari * taksit_sayisi
            toplam_odenen = 0
            toplam_odenecek = toplam_pesinat + toplam_taksit
        except:
            toplam_odenen = toplam_odenecek = 0
        toplam_label = Label(text='TOPLAM', size_hint=(0.18, 0.05), pos_hint={'x': 0.05, 'y': 0.08}, color=self.text_dark, font_size='16sp', bold=True, halign='left')
        layout.add_widget(toplam_label)
        toplam_odenen_label = Label(text=str(int(toplam_odenen)), size_hint=(0.16, 0.05), pos_hint={'x': 0.45, 'y': 0.08}, color=self.success_color, font_size='16sp', bold=True, halign='center')
        layout.add_widget(toplam_odenen_label)
        toplam_odenecek_label = Label(text=str(int(toplam_odenecek)), size_hint=(0.16, 0.05), pos_hint={'x': 0.61, 'y': 0.08}, color=self.danger_color, font_size='16sp', bold=True, halign='center')
        layout.add_widget(toplam_odenecek_label)
        toplam_kalan_label = Label(text=str(int(toplam_odenecek)), size_hint=(0.18, 0.05), pos_hint={'x': 0.77, 'y': 0.08}, color=self.warning_color, font_size='16sp', bold=True, halign='center')
        layout.add_widget(toplam_kalan_label)
        # ALT BUTONLAR
        btn_kaydet = RoundedButton(text='KAYDET', size_hint=(0.27, 0.07), pos_hint={'x': 0.05, 'y': 0.01}, background_color=self.danger_color, color=self.text_light, font_size='16sp', bold=True)
        btn_kaydet.bind(on_press=self.save_taksit_data)
        layout.add_widget(btn_kaydet)
        btn_duzelt = RoundedButton(text='DÜZELT', size_hint=(0.27, 0.07), pos_hint={'x': 0.37, 'y': 0.01}, background_color=self.warning_color, color=self.text_light, font_size='16sp', bold=True)
        btn_duzelt.bind(on_press=self.go_back_to_kisi_ekle_with_data)
        layout.add_widget(btn_duzelt)
        btn_geri = RoundedButton(text='GERİ', size_hint=(0.26, 0.07), pos_hint={'x': 0.69, 'y': 0.01}, background_color=self.danger_color, color=self.text_light, font_size='16sp', bold=True)
        btn_geri.bind(on_press=self.go_back_to_kisi_ekle_with_data)
        layout.add_widget(btn_geri)
        self.main_layout.add_widget(layout)

    def create_row(self, layout, tarih, aciklama, odenen, odenecek, kalan, y_pos, taksit_index=None, is_pesinat=False):
        y_val = y_pos if y_pos != 0 else 0
        tarih_label = Label(
            text=tarih,
            size_hint=(0.18, 1 if y_pos == 0 else 0.05),
            pos_hint={'x': 0.05, 'y': y_val},
            color=self.text_dark,
            font_size='18sp',
            halign='center'
        )
        layout.add_widget(tarih_label)
    
        aciklama_label = Label(
            text=aciklama,
            size_hint=(0.22, 1 if y_pos == 0 else 0.05),
            pos_hint={'x': 0.23, 'y': y_val},
            color=self.text_dark,
            font_size='18sp',
            halign='center'
        )
        layout.add_widget(aciklama_label)
    
        odenen_label = Label(
            text=odenen,
            size_hint=(0.16, 1 if y_pos == 0 else 0.05),
            pos_hint={'x': 0.45, 'y': y_val},
            color=self.success_color,
            font_size='18sp',
            halign='center'
        )
        layout.add_widget(odenen_label)
    
        odenecek_label = Label(
            text=odenecek,
            size_hint=(0.16, 1 if y_pos == 0 else 0.05),
            pos_hint={'x': 0.61, 'y': y_val},
            color=self.danger_color,
            font_size='18sp',
            halign='center'
        )
        layout.add_widget(odenecek_label)
    
        kalan_label = Label(
            text=kalan,
            size_hint=(0.18, 1 if y_pos == 0 else 0.05),
            pos_hint={'x': 0.77, 'y': y_val},
            color=self.warning_color,
            font_size='18sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(kalan_label)

    def save_taksit_data(self, instance):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data_list = json.load(f)
                    if not isinstance(data_list, list):
                        data_list = []
            except:
                data_list = []
        else:
            data_list = []
        odeme_durumu_listesi = []
        pesinat_tarih = f"{self.pesinat_gun_spinner.text}.{self.pesinat_ay_spinner.text}.{self.pesinat_yil_spinner.text}"
        pesinat_id = datetime.datetime.now().strftime("%Y%m%d%H%M%S%f") + "_pesinat"
        odeme_durumu_listesi.append({
            "id": pesinat_id,
            "tarih": pesinat_tarih,
            "aciklama": "peşinat",
            "odenen": 0,
            "tip": "ana",
            "orijinal_tutar": int(float(self.pesinat_tutar_input.text or 0)),
            "tarih_kaydi": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        baslangic_ay = int(self.taksit_baslangic_ay_spinner.text)
        baslangic_yil = int(self.taksit_baslangic_yil_spinner.text)
        bitis_ay = int(self.taksit_bitis_ay_spinner.text)
        bitis_yil = int(self.taksit_bitis_yil_spinner.text)
        taksit_gun = int(self.taksit_gun_spinner.text)
        current_ay = baslangic_ay
        current_yil = baslangic_yil
        # DÜZELTİLMİŞ TAKSİT SAYISI HESABI
        if baslangic_yil == bitis_yil:
            taksit_sayisi = bitis_ay - baslangic_ay + 1
            if taksit_sayisi < 0:
                taksit_sayisi = 0
        else:
            yil_farki = bitis_yil - baslangic_yil
            if yil_farki == 1:
                taksit_sayisi = (12 - baslangic_ay + 1) + bitis_ay
            else:
                taksit_sayisi = (12 - baslangic_ay + 1) + bitis_ay + ((yil_farki - 1) * 12)
        if taksit_sayisi <= 0:
            hata = Popup(title='Hata', content=Label(text='Taksit bitiş tarihi başlangıçtan önce olamaz!'), size_hint=(0.7, 0.3))
            hata.open()
            return
        for i in range(taksit_sayisi):
            tarih = f"{taksit_gun}.{current_ay}.{current_yil}"
            aciklama = f"taksit {i+1}"
            taksit_id = datetime.datetime.now().strftime("%Y%m%d%H%M%S%f") + f"_taksit{i+1}"
            _taksit_tutar_raw = int(float(self.taksitleme_tutari_input.text or 0))
            if _taksit_tutar_raw == 0:
                _taksit_tutar_raw = int(float(self.hesaplanan_tutar_label.text or 0))
            odeme_durumu_listesi.append({
                "id": taksit_id,
                "tarih": tarih,
                "aciklama": aciklama,
                "odenen": 0,
                "tip": "ana",
                "orijinal_tutar": _taksit_tutar_raw,
                "tarih_kaydi": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            current_ay += 1
            if current_ay > 12:
                current_ay = 1
                current_yil += 1
        # AYNI KİŞİ KONTROLÜ
        for existing in data_list:
            if (existing.get('ad_soyad') == self.ad_soyad_input.text and 
                existing.get('sinif') == self.sinif_spinner.text and 
                existing.get('grup') == self.grup_spinner.text):
                hata = Popup(title='Hata', content=Label(text='Bu kişi zaten kayıtlı!'), size_hint=(0.6, 0.3))
                hata.open()
                return
        new_person = {
            'ad_soyad': self.ad_soyad_input.text,
            'sinif': self.sinif_spinner.text,
            'grup': self.grup_spinner.text,
            'mod': self.mod_spinner.text,
            'baslama': self.baslama_spinner.text,
            'ucret': int(float(self.ucret_input.text or 0)),
            'indirim': int(float(self.indirim_input.text or 0)),
            'pesinat_gun': int(self.pesinat_gun_spinner.text),
            'pesinat_ay': int(self.pesinat_ay_spinner.text),
            'pesinat_yil': int(self.pesinat_yil_spinner.text),
            'pesinat_tutar': int(float(self.pesinat_tutar_input.text or 0)),
            'taksit_gun': int(self.taksit_gun_spinner.text),
            'taksit_baslangic_ay': int(self.taksit_baslangic_ay_spinner.text),
            'taksit_baslangic_yil': int(self.taksit_baslangic_yil_spinner.text),
            'taksit_bitis_ay': int(self.taksit_bitis_ay_spinner.text),
            'taksit_bitis_yil': int(self.taksit_bitis_yil_spinner.text),
            'hesaplanan_tutar': int(float(self.hesaplanan_tutar_label.text or 0)),
            'taksitleme_tutari': int(float(self.taksitleme_tutari_input.text or 0)) or int(float(self.hesaplanan_tutar_label.text or 0)),
            'odeme_durumu': odeme_durumu_listesi
        }
        data_list.append(new_person)
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(data_list, f, ensure_ascii=False, indent=4)
        popup = Popup(title='Bilgi', content=Label(text='Kişi-taksit kaydedildi.'), size_hint=(0.7, 0.3))
        popup.open()

    def go_back_to_kisi_ekle_with_data(self, instance):
        self.main_layout.clear_widgets()
        self.create_kisi_ekle_screen()
        if hasattr(self, 'saved_kisi_data'):
            self.ad_soyad_input.text = self.saved_kisi_data.get('ad_soyad', '')
            self.sinif_spinner.text = self.saved_kisi_data.get('sinif', '5')
            self.grup_spinner.text = self.saved_kisi_data.get('grup', '1')
            # === YENİ ALANLAR ===
            self.mod_spinner.text = self.saved_kisi_data.get('mod', 'standart')
            self.baslama_spinner.text = self.saved_kisi_data.get('baslama', 'N')
            # === YENİ ALANLAR SONU ===
            self.ucret_input.text = str(self.saved_kisi_data.get('ucret', 0))
            self.indirim_input.text = str(self.saved_kisi_data.get('indirim', 0))
            self.pesinat_gun_spinner.text = str(self.saved_kisi_data.get('pesinat_gun', 1))
            self.pesinat_ay_spinner.text = str(self.saved_kisi_data.get('pesinat_ay', 1))
            self.pesinat_yil_spinner.text = str(self.saved_kisi_data.get('pesinat_yil', 25))
            self.pesinat_tutar_input.text = str(self.saved_kisi_data.get('pesinat_tutar', 0))
            self.taksit_gun_spinner.text = str(self.saved_kisi_data.get('taksit_gun', 1))
            self.taksit_baslangic_ay_spinner.text = str(self.saved_kisi_data.get('taksit_baslangic_ay', 1))
            self.taksit_baslangic_yil_spinner.text = str(self.saved_kisi_data.get('taksit_baslangic_yil', 25))
            self.taksit_bitis_ay_spinner.text = str(self.saved_kisi_data.get('taksit_bitis_ay', 12))
            self.taksit_bitis_yil_spinner.text = str(self.saved_kisi_data.get('taksit_bitis_yil', 25))
            self.update_hesaplanan_tutar()
    
    def save_kisi_data_for_edit(self):
        self.saved_kisi_data = {
            'ad_soyad': self.ad_soyad_input.text,
            'sinif': self.sinif_spinner.text,
            'grup': self.grup_spinner.text,
            # === YENİ ALANLAR ===
            'mod': self.mod_spinner.text,
            'baslama': self.baslama_spinner.text,
            # === YENİ ALANLAR SONU ===
            'ucret': int(float(self.ucret_input.text or 0)),
            'indirim': int(float(self.indirim_input.text or 0)),
            'pesinat_gun': int(self.pesinat_gun_spinner.text),
            'pesinat_ay': int(self.pesinat_ay_spinner.text),
            'pesinat_yil': int(self.pesinat_yil_spinner.text),
            'pesinat_tutar': int(float(self.pesinat_tutar_input.text or 0)),
            'taksit_gun': int(self.taksit_gun_spinner.text),
            'taksit_baslangic_ay': int(self.taksit_baslangic_ay_spinner.text),
            'taksit_baslangic_yil': int(self.taksit_baslangic_yil_spinner.text),
            'taksit_bitis_ay': int(self.taksit_bitis_ay_spinner.text),
            'taksit_bitis_yil': int(self.taksit_bitis_yil_spinner.text)
        }
    
    def go_back(self, instance):
        self.main_layout.clear_widgets()
        self.create_main_screen()

    def open_ucret_hesaplama(self, instance):
        self.main_layout.clear_widgets()
        self.create_ucret_hesaplama_screen()
    
    def create_ucret_hesaplama_screen(self):
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.boxlayout import BoxLayout
    
        root = BoxLayout(orientation='vertical', padding=5, spacing=5)
    
        # ===== HEADER =====
        header = Label(
            text='ÜCRET HESABI',
            size_hint=(1, 0.08),
            font_size='20sp',
            bold=True,
            halign='center',
            color=self.text_dark
        )
        root.add_widget(header)
    
        # ===== BİRİM ÜCRET =====
        unit = GridLayout(cols=2, size_hint=(1, 0.04), spacing=5)
    
        unit.add_widget(Label(text='BİRİM ÜCRET:', color=self.text_dark))
    
        self.unit_price_input = TextInput(
            multiline=False,
            input_type='number',
            halign='center',
            text='0'
        )
        self.unit_price_input.bind(text=self.update_fee)
    
        unit.add_widget(self.unit_price_input)
        root.add_widget(unit)
    
        # ===== ANA ALAN =====
        main = GridLayout(
            cols=1,
            size_hint=(1, 0.72),
            spacing=8
        )
    
        # ===== SINIF GRID =====
        def class_row(classes):
            grid = GridLayout(
                cols=len(classes),
                spacing=5
            )
    
            for cls in classes:
                box = GridLayout(rows=3, spacing=2)
    
                box.add_widget(Label(
                    text=cls,
                    font_size='13sp',
                    bold=True,
                    color=self.text_dark
                ))
    
                inp = TextInput(
                    multiline=False,
                    input_type='number',
                    halign='center',
                    text='0'
                )
                inp.bind(text=self.update_fee)
                setattr(self, f'input_{cls}', inp)
                box.add_widget(inp)
    
                fee = Label(
                    text='0',
                    font_size='13sp',
                    color=self.accent_color
                )
                setattr(self, f'fee_{cls}', fee)
                box.add_widget(fee)
    
                grid.add_widget(box)
    
            return grid
    
        main.add_widget(class_row(['5','6','7','8']))
        main.add_widget(class_row(['9','10','11','12']))
        main.add_widget(class_row(['M1','M2','M3','M4']))
        main.add_widget(class_row(['MT','G1','G2','G3','GT']))
    
        # ===== ALT TABLO =====
        info = GridLayout(cols=5, spacing=5)
    
        headers = ['', 'Standart', 'Performans', 'Elite', 'Tüm Koç']
        for h in headers:
            info.add_widget(Label(
                text=h,
                font_size='12sp',
                bold=True,
                halign='center',
                color=self.text_dark
            ))
    
        rows = ['6.Ay','7.Ay','Normal']
        keys = ['standart','performans','elite','tumkoc']
    
        for i, r in enumerate(rows):
            info.add_widget(Label(text=r, font_size='12sp', color=self.text_dark))
    
            for key in keys:
                inp = TextInput(multiline=False, input_type='number', text='0',halign='center')
                setattr(self, f'info_input_{key}_{["6ay","7ay","normal"][i]}', inp)
                info.add_widget(inp)
    
        main.add_widget(info)
    
        root.add_widget(main)
    
        # ===== BUTONLAR =====
        btns = BoxLayout(size_hint=(1, 0.1), spacing=5)
    
        btn_kaydet = RoundedButton(text='KAYDET', background_color=self.success_color)
        btn_kaydet.bind(on_press=self.save_ucret_data)
    
        btn_duzelt = RoundedButton(text='DÜZELT', background_color=self.warning_color)
        btn_duzelt.bind(on_press=self.reset_ucret_values)
    
        btn_geri = RoundedButton(text='GERİ', background_color=self.danger_color)
        btn_geri.bind(on_press=self.go_back)
    
        btns.add_widget(btn_kaydet)
        btns.add_widget(btn_duzelt)
        btns.add_widget(btn_geri)
    
        root.add_widget(btns)
    
        self.main_layout.add_widget(root)
        self.load_ucret_saved_data()
    
    def load_ucret_saved_data(self):
        if not os.path.exists(self.data_file):
            return
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            if not isinstance(data, list) or len(data) == 0:
                return
            ucret_verisi = None
            for item in reversed(data):
                if item.get('ad_soyad') == 'ÜCRET_VERISI':
                    ucret_verisi = item
                    break
            if ucret_verisi:
                self.unit_price_input.text = str(ucret_verisi.get('ucret', 0))
    
                classes = ['5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT']
                for cls in classes:
                  #  count = ucret_verisi.get(f'sinif_{cls}', 0)
                  #  input_field = getattr(self, f'input_{cls}', None)
                  #  if input_field:
                  #      input_field.text #= str(count)
#
                    count = ucret_verisi.get(f'sinif_{cls}', 0)
                    input_field = getattr(self, f'input_{cls}', None)
                    if input_field:
                        if isinstance(count, float) and count.is_integer():
                            count = int(count)
                        input_field.text = str(count)
    #
                info_keys = ['standart', 'performans', 'elite', 'tumkoc']
                for key in info_keys:
                    # 6.Ay
                    val_6ay = ucret_verisi.get(f'info_{key}_6ay', '0')
                    input_6ay = getattr(self, f'info_input_{key}_6ay', None)
                    if input_6ay:
                        input_6ay.text = str(val_6ay)
                    
                    # 7.Ay
                    val_7ay = ucret_verisi.get(f'info_{key}_7ay', '0')
                    input_7ay = getattr(self, f'info_input_{key}_7ay', None)
                    if input_7ay:
                        input_7ay.text = str(val_7ay)
                    
                    # NORMAL için
                    val_normal = ucret_verisi.get(f'info_{key}_normal', '0')
                    input_normal = getattr(self, f'info_input_{key}_normal', None)
                    if input_normal:
                        input_normal.text = str(val_normal)
    
                self.update_fee(None, "")
        except Exception as e:
            print(f"Veri yükleme hatası: {e}")
    
    def update_fee(self, instance, value):
        try:
            unit_price_text = self.unit_price_input.text or "0"
            unit_price = float(unit_price_text)
            
            # Üstteki sınıfların hesaplanması
            classes = ['5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT']
            for cls in classes:
                input_field = getattr(self, f'input_{cls}', None)
                fee_label = getattr(self, f'fee_{cls}', None)
                if input_field and fee_label:
                    try:
                        quantity = float(input_field.text or 0)
                        fee = quantity * unit_price
                        fee_label.text = str(int(fee))
                    except ValueError:
                        fee_label.text = '0'

            # Standart, Performans, Elite, Tüm Koç tablosunun hesaplanması
            # ks = birim_ücret * 7.5
            ks = unit_price * 7.5
            
            # Yüzde oranları tablosu
            # [6ay, 7ay, normal]
            oranlar = {
                'standart': [0.69, 0.77, 0.86],
                'performans': [0.74, 0.82, 0.93],
                'elite': [0.80, 0.89, 1.00],
                'tumkoc': [0.75, 0.87, 1.06]
            }
            
            period_keys = ["6ay", "7ay", "normal"]
            
            for key, p_list in oranlar.items():
                for i, period in enumerate(period_keys):
                    input_widget = getattr(self, f'info_input_{key}_{period}', None)
                    if input_widget:
                        raw_val = ks * p_list[i]
                        # yuvarlama
                        # Örn: 5220.30 -> ceil(5220.30 / 50) * 50 = 105 * 50 = 5250
                        rounded_val = math.ceil(raw_val / 100.0) * 100
                        input_widget.text = str(int(rounded_val))

        except ValueError:
            pass
    
    def update_student_monthly_avg(self):
        if not os.path.exists(self.data_file):
            self.avg_student_label.text = "Öğr. Aylık Ort: 0"
            return
            
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data_list = json.load(f)
            
            total_monthly_fee = 0
            student_count = 0
            
            for item in data_list:
                # 'ÜCRET_VERISI' olmayan her kayıt bir öğrencidir
                if item.get('ad_soyad') != 'ÜCRET_VERISI':
                    # Öğrencinin aylık taksit tutarını al (Önce manuel girilen taksitleme tutarı, yoksa hesaplanan tutar)
                    aylik_tutar = float(item.get('taksitleme_tutari', 0))
                    if aylik_tutar == 0:
                        aylik_tutar = float(item.get('hesaplanan_tutar', 0))
                    
                    if aylik_tutar > 0:
                        total_monthly_fee += aylik_tutar
                        student_count += 1
            
            if student_count > 0:
                monthly_avg = total_monthly_fee / student_count
                self.avg_student_label.text = f"Öğr.Aylık Ort: {int(monthly_avg)}"
            else:
                self.avg_student_label.text = "Öğr.Aylık Ort: 0"
        except Exception as e:
            print(f"Öğrenci ortalaması hesaplama hatası: {e}")
            self.avg_student_label.text = "Öğr. Aylık Ort: 0"
    
    def save_ucret_data(self, instance):
        try:
           # unit_price = float(self.unit_price_input.text or 0)
           #
            unit_price = float((self.unit_price_input.text or '0').replace(',', '.'))
            if unit_price.is_integer():
                unit_price = int(unit_price) 
           #
            if os.path.exists(self.data_file):
                try:
                    with open(self.data_file, 'r', encoding='utf-8') as f:
                        data_list = json.load(f)
                        if not isinstance(data_list, list):
                            data_list = []
                except:
                    data_list = []
            else:
                data_list = []
    
            ucret_verisi = {
                'ad_soyad': 'ÜCRET_VERISI',
                'ucret': unit_price,
                'tarih': datetime.datetime.now().strftime("%d.%m.%Y %H:%M")
            }
    
            classes = ['5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT']
            for cls in classes:
                input_field = getattr(self, f'input_{cls}', None)
                if input_field:
                    try:
                        metin = (input_field.text or '0').replace(',', '.')
                        ucret_verisi[f'sinif_{cls}'] = float(metin)
                    except Exception:
                        ucret_verisi[f'sinif_{cls}'] = 0

            info_keys = ['standart', 'performans', 'elite', 'tumkoc']
            for key in info_keys:
                # 6.Ay için
                input_6ay = getattr(self, f'info_input_{key}_6ay', None)
                if input_6ay:
                    ucret_verisi[f'info_{key}_6ay'] = input_6ay.text or "0"
                
                # 7.Ay için
                input_7ay = getattr(self, f'info_input_{key}_7ay', None)
                if input_7ay:
                    ucret_verisi[f'info_{key}_7ay'] = input_7ay.text or "0"
                
                # NORMAL için
                input_normal = getattr(self, f'info_input_{key}_normal', None)
                if input_normal:
                    ucret_verisi[f'info_{key}_normal'] = input_normal.text or "0"
    
            found = False
            for i in range(len(data_list) - 1, -1, -1):
                if data_list[i].get('ad_soyad') == 'ÜCRET_VERISI':
                    data_list[i] = ucret_verisi
                    found = True
                    break
            if not found:
                data_list.append(ucret_verisi)
    
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data_list, f, ensure_ascii=False, indent=4)
    
            popup = Popup(title='Başarılı', content=Label(text='Ücret bilgileri kaydedildi.'), size_hint=(0.6, 0.3))
            popup.open()
        except Exception as e:
            popup = Popup(title='Hata', content=Label(text=f'Kayıt hatası: {e}'), size_hint=(0.6, 0.4))
            popup.open()
    
    def reset_ucret_values(self, instance):
        self.unit_price_input.text = ''
        classes = ['5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT']
        for cls in classes:
            input_field = getattr(self, f'input_{cls}', None)
            if input_field:
                input_field.text = '0'
            fee_label = getattr(self, f'fee_{cls}', None)
            if fee_label:
                fee_label.text = '0'
    
        info_keys = ['standart', 'performans', 'elite', 'tumkoc']
        for key in info_keys:
            input_6ay = getattr(self, f'info_input_{key}_6ay', None)
            input_7ay = getattr(self, f'info_input_{key}_7ay', None)
            input_normal = getattr(self, f'info_input_{key}_normal', None)
            if input_6ay:
                input_6ay.text = '0'
            if input_7ay:
                input_7ay.text = '0'
            if input_normal:
                input_normal.text = '0'
    
    def open_tum_kisiler(self, instance):
        self.main_layout.clear_widgets()
        self.create_tum_kisiler_screen()
    
    def create_tum_kisiler_screen(self):
        layout = FloatLayout()
        title_label = Label(
            text='TÜM  KİŞİLER',
            size_hint=(0.8, 0.08),
            pos_hint={'x': 0.30, 'top': 0.97},
            color=self.text_dark,
            bold=True,
            font_size='22sp',
            halign='center'
        )
        layout.add_widget(title_label)
    
        # Arama kutusu - sol üst köşe
        self.arama_input = TextInput(
            multiline=False,
            size_hint=(0.4, 0.04),
            pos_hint={'x': 0.05, 'y': 0.91},
            hint_text='Ad Soyad Girin',
            font_size='16sp',
            halign='left'
        )
        self.arama_input.bind(text=self.filtrele_kisiler)
        layout.add_widget(self.arama_input)
    
        # Sütun başlıkları
        headers = ['Ad Soyad', 'S/G', 'Tarih', 'İzah', 'Ö.nen', 'Ö.cek', 'Kalan']
        col_widths = [0.20, 0.08, 0.14, 0.16, 0.12, 0.12, 0.14]
        start_x = 0.02
        current_x = start_x
        for i, header in enumerate(headers):
            label = Label(
                text=header,
                size_hint=(col_widths[i], 0.05),
                pos_hint={'x': current_x, 'y': 0.85},
                color=self.text_dark,
                font_size='14sp',
                bold=True,
                halign='center'
            )
            layout.add_widget(label)
            current_x += col_widths[i]
    
        # Verileri yükle
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.kisi_listesi = json.load(f)
                    if not isinstance(self.kisi_listesi, list):
                        self.kisi_listesi = []
            except:
                self.kisi_listesi = []
        else:
            self.kisi_listesi = []
    
        # Alfabetik sıralama (ÜCRET_VERISI hariç)
        self.kisi_listesi = sorted(
            [k for k in self.kisi_listesi if k.get('ad_soyad') != 'ÜCRET_VERISI'],
            key=lambda x: x.get('ad_soyad', '').lower()
        )
    
        # ScrollView ve içerik layout'u
        scroll_view = ScrollView(size_hint=(0.98, 0.6), pos_hint={'x': 0, 'y': 0.25})
        self.tum_kisiler_content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        self.tum_kisiler_content_layout.bind(minimum_height=self.tum_kisiler_content_layout.setter('height'))
        scroll_view.add_widget(self.tum_kisiler_content_layout)
        layout.add_widget(scroll_view)
    
        # TOPLAM etiketleri
        self.toplam_label = Label(
            text='TOPLAM',
            size_hint=(0.17, 0.05),
            pos_hint={'x': 0.05, 'y': 0.11},
            color=self.text_dark,
            font_size='16sp',
            bold=True,
            halign='left'
        )
        layout.add_widget(self.toplam_label)
    
        self.toplam_odenen_label = Label(
            text='0',
            size_hint=(0.15, 0.05),
            pos_hint={'x': 0.29, 'y': 0.11},
            color=self.success_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(self.toplam_odenen_label)
    
        self.toplam_odenecek_label = Label(
            text='0',
            size_hint=(0.15, 0.05),
            pos_hint={'x': 0.55, 'y': 0.11},
            color=self.danger_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(self.toplam_odenecek_label)
    
        self.toplam_kalan_label = Label(
            text='0',
            size_hint=(0.15, 0.05),
            pos_hint={'x': 0.81, 'y': 0.11},
            color=self.warning_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(self.toplam_kalan_label)
    
        # Butonlar
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.3, 0.07),
            pos_hint={'x': 0.67, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
    
        btn_tum_sil = RoundedButton(
            text='TÜM SİL',
            size_hint=(0.27, 0.07),
            pos_hint={'x': 0.05, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_tum_sil.bind(on_press=self.show_delete_all_popup)
        layout.add_widget(btn_tum_sil)
    
        self.main_layout.add_widget(layout)
    
        # Başlangıçta tüm listeyi göster
        self.filtrele_kisiler(None, "")

    def filtrele_kisiler(self, instance, value):
        """Arama kutusundaki değere göre kişilere filtre uygular."""
        self.tum_kisiler_content_layout.clear_widgets()
        arama_terimi = tr_lower(value).strip()
        if not arama_terimi:
            filtrelenmis_kisiler = [
                k for k in self.kisi_listesi
                if k.get('ad_soyad') != 'ÜCRET_VERISI'
            ]
        else:
            filtrelenmis_kisiler = [
                k for k in self.kisi_listesi
                if arama_terimi in tr_lower(k.get('ad_soyad', ''))
                and k.get('ad_soyad') != 'ÜCRET_VERISI'
            ]
        total_odenen = 0
        total_odenecek = 0
        for kisi in filtrelenmis_kisiler:
            ad_soyad = kisi.get('ad_soyad', 'Bilinmiyor')
            sinif_grup = f"{kisi.get('sinif', '')}/{kisi.get('grup', '')}"
            odeme_durumu = kisi.get('odeme_durumu', [])
            if not isinstance(odeme_durumu, list):
                odeme_durumu = []
            
            # --- PEŞİNAT ---
            pesinat_tarih = f"{kisi.get('pesinat_gun', 1)}.{kisi.get('pesinat_ay', 1)}.{kisi.get('pesinat_yil', 25)}"
            pesinat_aciklama = "peşinat"
            pesinat_tutar = kisi.get('pesinat_tutar', 0)
            for odeme in odeme_durumu:
                if odeme.get('aciklama') == "peşinat" and odeme.get('tarih') == pesinat_tarih and odeme.get('tip') == 'ana':
                    pesinat_tutar = 0 if odeme.get('is_deleted') else odeme.get('orijinal_tutar', pesinat_tutar)
                    break
            
            pesinat_odemeler = [o for o in odeme_durumu if o.get('aciklama') == pesinat_aciklama and o.get('odenen', 0) > 0]
            toplam_odenen_pesinat = sum(o.get('odenen', 0) for o in pesinat_odemeler)
            kalan_pesinat = pesinat_tutar - toplam_odenen_pesinat

            if pesinat_tutar == 0 and toplam_odenen_pesinat == 0 and kalan_pesinat == 0:
                pass
            else:
                total_odenen += toplam_odenen_pesinat
                total_odenecek += pesinat_tutar
                alt_cizgili_pesinat = (toplam_odenen_pesinat == 0)
                row = FloatLayout(size_hint_y=None, height=90)
                self.create_tum_kisiler_row_with_kalan(row, ad_soyad, sinif_grup, pesinat_tarih, pesinat_aciklama, "0", str(pesinat_tutar), str(pesinat_tutar), alt_cizgili=alt_cizgili_pesinat)
                ayirac_ekle(row)
                self.tum_kisiler_content_layout.add_widget(row)
        
                kalan_guncel = pesinat_tutar
                for odeme in pesinat_odemeler:
                    kalan_guncel -= odeme['odenen']
                    row_alt = FloatLayout(size_hint_y=None, height=70)
                    self.create_tum_kisiler_alt_satir_with_kalan(
                        row_alt, ad_soyad, sinif_grup, odeme['tarih'], odeme['aciklama'],
                        str(odeme['odenen']), "0", str(kalan_guncel)
                    )
                    ayirac_kaldir(row)
                    ayirac_ekle(row_alt)
                    self.tum_kisiler_content_layout.add_widget(row_alt)
    
            # --- TAKSİTLER ---
            taksit_tutari = kisi.get('taksitleme_tutari', kisi.get('hesaplanan_tutar', 0))
            baslangic_ay = kisi.get('taksit_baslangic_ay', 1)
            baslangic_yil = kisi.get('taksit_baslangic_yil', 25)
            bitis_ay = kisi.get('taksit_bitis_ay', 12)
            bitis_yil = kisi.get('taksit_bitis_yil', 25)
            taksit_gun = kisi.get('taksit_gun', 1)
            if baslangic_yil == bitis_yil:
                taksit_sayisi = bitis_ay - baslangic_ay + 1
            else:
                taksit_sayisi = (12 - baslangic_ay + 1) + (bitis_ay)
            current_ay = baslangic_ay
            current_yil = baslangic_yil
            for i in range(taksit_sayisi):
                tarih = f"{taksit_gun}.{current_ay}.{current_yil}"
                aciklama = f"taksit {i+1}"
                if taksit_silindi_mi(odeme_durumu, aciklama):
                    current_ay += 1
                    if current_ay > 12:
                        current_ay = 1
                        current_yil += 1
                    continue
                gercek_tutar = taksit_tutari
                for odeme in odeme_durumu:
                    if odeme.get('aciklama') == aciklama and odeme.get('tarih') == tarih and odeme.get('tip') == 'ana':
                        gercek_tutar = odeme.get('orijinal_tutar', taksit_tutari)
                        break
                
                taksit_odemeler = [o for o in odeme_durumu if o.get('aciklama') == aciklama and o.get('odenen', 0) > 0]
                toplam_odenen_taksit = sum(o.get('odenen', 0) for o in taksit_odemeler)
                kalan_taksit = gercek_tutar - toplam_odenen_taksit

                if gercek_tutar == 0 and toplam_odenen_taksit == 0 and kalan_taksit == 0:
                    pass
                else:
                    total_odenen += toplam_odenen_taksit
                    total_odenecek += gercek_tutar
                    alt_cizgili_taksit = (toplam_odenen_taksit == 0)
                    row = FloatLayout(size_hint_y=None, height=90)
                    self.create_tum_kisiler_row_with_kalan(row, ad_soyad, sinif_grup, tarih, aciklama, "0", str(gercek_tutar), str(gercek_tutar), alt_cizgili=alt_cizgili_taksit)
                    ayirac_ekle(row)
                    self.tum_kisiler_content_layout.add_widget(row)
            
                    kalan_guncel = gercek_tutar
                    for odeme in taksit_odemeler:
                        kalan_guncel -= odeme['odenen']
                        row_alt = FloatLayout(size_hint_y=None, height=70)
                        self.create_tum_kisiler_alt_satir_with_kalan(
                            row_alt, ad_soyad, sinif_grup, odeme['tarih'], odeme['aciklama'],
                            str(odeme['odenen']), "0", str(kalan_guncel)
                        )
                        ayirac_kaldir(row)
                        ayirac_ekle(row_alt)
                        self.tum_kisiler_content_layout.add_widget(row_alt)

                current_ay += 1
                if current_ay > 12:
                    current_ay = 1
                    current_yil += 1
    
        self.toplam_odenen_label.text = str(int(total_odenen))
        self.toplam_odenecek_label.text = str(int(total_odenecek))
        self.toplam_kalan_label.text = str(int(total_odenecek - total_odenen))

    def create_tum_kisiler_row_with_kalan(self, layout, ad_soyad, sinif_grup, tarih, aciklama, odenen, odenecek, kalan, alt_cizgili=False):
        is_odenmemis = (int(odenen) == 0)
        text_color = self.text_dark if is_odenmemis else get_color_from_hex('#666666')
        bold_flag = True if is_odenmemis else False
        ad_soyad_text = f"[u]{ad_soyad}[/u]" if alt_cizgili else ad_soyad
        sinif_grup_text = f"[u]{sinif_grup}[/u]" if alt_cizgili else sinif_grup
        tarih_text = f"[u]{tarih}[/u]" if alt_cizgili else tarih
        aciklama_text = f"[u]{aciklama}[/u]" if alt_cizgili else aciklama
    
        ad_soyad_label = Label(
            text=ad_soyad_text,
            size_hint=(0.14, 1),
            pos_hint={'x': 0.01, 'y': 0},
            color=text_color,
            font_size='14sp',
            halign='left',
            bold=bold_flag,
            markup=True
        )
        layout.add_widget(ad_soyad_label)
        sinif_grup_label = Label(
            text=sinif_grup_text,
            size_hint=(0.12, 1),
            pos_hint={'x': 0.15, 'y': 0},
            color=text_color,
            bold=bold_flag,
            font_size='14sp',
            halign='center',
            markup=True
        )
        layout.add_widget(sinif_grup_label)
        tarih_label = Label(
            text=tarih_text,
            size_hint=(0.12, 1),
            pos_hint={'x': 0.29, 'y': 0},
            color=text_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag,
            markup=True
        )
        layout.add_widget(tarih_label)
        aciklama_label = Label(
            text=aciklama_text,
            size_hint=(0.18, 1),
            pos_hint={'x': 0.45, 'y': 0},
            color=text_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag,
            markup=True
        )
        layout.add_widget(aciklama_label)
        odenen_label = Label(
            text=odenen,
            size_hint=(0.12, 1),
            pos_hint={'x': 0.63, 'y': 0},
            color=self.success_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(odenen_label)
        odenecek_label = Label(
            text=odenecek,
            size_hint=(0.12, 1),
            pos_hint={'x': 0.75, 'y': 0},
            color=self.danger_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(odenecek_label)
        kalan_label = Label(
            text=kalan,
            size_hint=(0.14, 1),
            pos_hint={'x': 0.87, 'y': 0},
            color=self.warning_color,
            font_size='14sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(kalan_label) 

    def create_tum_kisiler_alt_satir_with_kalan(self, layout, ad_soyad, sinif_grup, tarih, aciklama, odenen, odenecek, kalan):
        ad_soyad_label = Label(
            text=ad_soyad,
            size_hint=(0.14, 1),
            pos_hint={'x': 0.01, 'y': 0},
            color=get_color_from_hex('#666666'),
            font_size='13sp',
            halign='left'
        )
        layout.add_widget(ad_soyad_label)

        sinif_grup_label = Label(
            text=sinif_grup,
            size_hint=(0.12, 1),
            bold=True,
            pos_hint={'x': 0.15, 'y': 0},
            color=get_color_from_hex('#666666'),
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(sinif_grup_label)

        tarih_label = Label(
            text=tarih,
            size_hint=(0.12, 1),
            pos_hint={'x': 0.29, 'y': 0},
            color=get_color_from_hex('#666666'),
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(tarih_label)

        aciklama_label = Label(
            text=aciklama,
            size_hint=(0.18, 1),
            pos_hint={'x': 0.45, 'y': 0},
            color=get_color_from_hex('#666666'),
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(aciklama_label)

        odenen_label = Label(
            text=odenen,
            size_hint=(0.12, 1),
            pos_hint={'x': 0.63, 'y': 0},
            color=self.success_color,
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(odenen_label)

        odenecek_label = Label(
            text=odenecek,
            size_hint=(0.12, 1),
            pos_hint={'x': 0.75, 'y': 0},
            color=get_color_from_hex('#999999'),
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(odenecek_label)

        kalan_label = Label(
            text=kalan,
            size_hint=(0.14, 1),
            pos_hint={'x': 0.87, 'y': 0},
            color=self.warning_color,
            font_size='13sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(kalan_label)

    def create_kisi_row_with_kalan(self, layout, ad_soyad, sinif_grup, tarih, odenen, odenecek, kalan, y_pos, kisi_verisi):
        ad_soyad_label = Label(
            text=ad_soyad,
            size_hint=(0.25, 1),
            pos_hint={'x': 0.05, 'y': 0},
            color=self.text_dark,
            font_size='14sp',
            halign='left'
        )
        layout.add_widget(ad_soyad_label)
        sinif_grup_label = Label(
            text=sinif_grup,
            size_hint=(0.20, 1),
            pos_hint={'x': 0.30, 'y': 0},
            color=self.text_dark,
            font_size='14sp',
            halign='center'
        )
        layout.add_widget(sinif_grup_label)
        tarih_label = Label(
            text=tarih,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.50, 'y': 0},
            color=self.text_dark,
            font_size='14sp',
            halign='right'
        )
        layout.add_widget(tarih_label)
        odenen_label = Label(
            text=odenen,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.65, 'y': 0},
            color=self.success_color,
            font_size='14sp',
            halign='right'
        )
        layout.add_widget(odenen_label)
        kalan_label = Label(
            text=kalan,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.80, 'y': 0},
            color=self.warning_color,
            font_size='14sp',
            bold=True,
            halign='right'
        )
        layout.add_widget(kalan_label)
        ad_soyad_label.long_press_clock = None
        def on_touch_down(instance, touch):
            if instance.collide_point(*touch.pos):
                def on_long_press(dt):
                    self.edit_person_popup(kisi_verisi)
                instance.long_press_clock = Clock.schedule_once(on_long_press, 1.5)
                return True
            return False
        def on_touch_up(instance, touch):
            if instance.long_press_clock:
                instance.long_press_clock.cancel()
                instance.long_press_clock = None
            return False
        ad_soyad_label.bind(on_touch_down=on_touch_down, on_touch_up=on_touch_up)

    def create_kisi_alt_satir_with_kalan(self, layout, ad_soyad, sinif_grup, tarih, odenen, odenecek, kalan, y_pos, odeme_verisi):
        ad_soyad_label = Label(
            text=ad_soyad,
            size_hint=(0.25, 1),
            pos_hint={'x': 0.05, 'y': 0},
            color=get_color_from_hex('#666666'),
            font_size='13sp',
            halign='left'
        )
        layout.add_widget(ad_soyad_label)
        sinif_grup_label = Label(
            text=sinif_grup,
            size_hint=(0.20, 1),
            pos_hint={'x': 0.30, 'y': 0},
            color=get_color_from_hex('#666666'),
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(sinif_grup_label)
        tarih_label = Label(
            text=tarih,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.50, 'y': 0},
            color=get_color_from_hex('#666666'),
            font_size='13sp',
            halign='right'
        )
        layout.add_widget(tarih_label)
        odenen_label = Label(
            text=odenen,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.65, 'y': 0},
            color=self.success_color,
            font_size='13sp',
            halign='right'
        )
        layout.add_widget(odenen_label)
        kalan_label = Label(
            text=kalan,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.80, 'y': 0},
            color=self.warning_color,
            font_size='13sp',
            bold=True,
            halign='right'
        )
        layout.add_widget(kalan_label)

    def edit_person_popup(self, kisi_verisi):
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        title = Label(text=f"{kisi_verisi.get('ad_soyad', 'Bilinmiyor')} - Bilgileri Düzenle", size_hint_y=None, height=40)
        content.add_widget(title)
        input_ad_soyad = TextInput(text=kisi_verisi.get('ad_soyad', ''), hint_text='Ad Soyad', font_size='16sp')
        input_sinif = RoundedSpinner(text=kisi_verisi.get('sinif', '5'), values=['5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT'], font_size='16sp')
        input_grup = RoundedSpinner(text=kisi_verisi.get('grup', '1'), values=['1', '2', '3', '4', '5', '6'], font_size='16sp')
        input_mod = RoundedSpinner(text=kisi_verisi.get('mod', 'standart'), values=['standart', 'performans', 'elite', 'tüm koç'], font_size='16sp')
        input_baslama = RoundedSpinner(text=kisi_verisi.get('baslama', 'N'), values=['6', '7', 'N'], font_size='16sp')
        
        content.add_widget(Label(text='Ad Soyad:', size_hint_y=None, height=30))
        content.add_widget(input_ad_soyad)
        
        row1 = BoxLayout(size_hint_y=None, height=60, spacing=10)
        col1 = BoxLayout(orientation='vertical', spacing=2)
        col1.add_widget(Label(text='Sınıf:', size_hint_y=None, height=20))
        col1.add_widget(input_sinif)
        col2 = BoxLayout(orientation='vertical', spacing=2)
        col2.add_widget(Label(text='Grup:', size_hint_y=None, height=20))
        col2.add_widget(input_grup)
        row1.add_widget(col1)
        row1.add_widget(col2)
        content.add_widget(row1)
        
        row2 = BoxLayout(size_hint_y=None, height=60, spacing=10)
        col3 = BoxLayout(orientation='vertical', spacing=2)
        col3.add_widget(Label(text='Mod:', size_hint_y=None, height=20))
        col3.add_widget(input_mod)
        col4 = BoxLayout(orientation='vertical', spacing=2)
        col4.add_widget(Label(text='Başlama:', size_hint_y=None, height=20))
        col4.add_widget(input_baslama)
        row2.add_widget(col3)
        row2.add_widget(col4)
        content.add_widget(row2)
        button_layout = BoxLayout(size_hint_y=None, height=60, spacing=5)
        btn_kaydet = RoundedButton(text='Kaydet', size_hint_x=0.5)
        btn_iptal = RoundedButton(text='Vazgeç', size_hint_x=0.5, background_color=self.danger_color)
        button_layout.add_widget(btn_kaydet)
        button_layout.add_widget(btn_iptal)
        content.add_widget(button_layout)
        popup = Popup(title='Kişi Düzenle',
                      content=content,
                      size_hint=(0.8, 0.8),
                      auto_dismiss=False)
        def kaydet_degisiklikler(instance):
            try:
                if os.path.exists(self.data_file):
                    with open(self.data_file, 'r', encoding='utf-8') as f:
                        data_list = json.load(f)
                        if not isinstance(data_list, list):
                            data_list = []
                else:
                    data_list = []
                for i, kisi in enumerate(data_list):
                    if kisi.get('ad_soyad') == kisi_verisi.get('ad_soyad') and \\
                       kisi.get('sinif') == kisi_verisi.get('sinif') and \\
                       kisi.get('grup') == kisi_verisi.get('grup'):
                        data_list[i]['ad_soyad'] = input_ad_soyad.text
                        data_list[i]['sinif'] = input_sinif.text
                        data_list[i]['grup'] = input_grup.text
                        data_list[i]['mod'] = input_mod.text
                        data_list[i]['baslama'] = input_baslama.text
                        break
                with open(self.data_file, 'w', encoding='utf-8') as f:
                    json.dump(data_list, f, ensure_ascii=False, indent=4)
                popup.dismiss()
                self.main_layout.clear_widgets()
                self.create_tum_kisiler_screen()
            except Exception as e:
                hata_popup = Popup(title='Hata', content=Label(text=f"""Güncelleme hatası:
{e}"""), size_hint=(0.6, 0.4))
                hata_popup.open()
        def iptal_degisiklikler(instance):
            popup.dismiss()
        btn_kaydet.bind(on_press=kaydet_degisiklikler)
        btn_iptal.bind(on_press=iptal_degisiklikler)
        popup.open()

    def show_delete_popup(self, ad_soyad, sinif, grup):
        sinif_grup = f"{sinif}/{grup}"
        content = BoxLayout(orientation='vertical', padding=12, spacing=12)
        title = Label(text=f"{ad_soyad} ({sinif_grup})\\nkişisi SİL?", size_hint_y=None, height=80)
        content.add_widget(title)
        btn_yes = RoundedButton(text='Evet', size_hint_y=None, height=80)
        btn_no = RoundedButton(text='Hayır', size_hint_y=None, height=80)
        content.add_widget(btn_yes)
        content.add_widget(btn_no)
        popup = Popup(title='Silme Onayı', content=content, size_hint=(0.6, 0.4), auto_dismiss=False)
        def on_yes(instance):
            self.delete_person(ad_soyad, sinif, grup)
            popup.dismiss()
            self.main_layout.clear_widgets()
            self.create_tum_kisiler_screen()
        def on_no(instance):
            popup.dismiss()
        btn_yes.bind(on_press=on_yes)
        btn_no.bind(on_press=on_no)
        popup.open()

    def delete_person(self, ad_soyad, sinif, grup):
        if not os.path.exists(self.data_file):
            return
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data_list = json.load(f)
                if not isinstance(data_list, list):
                    data_list = []
        except Exception as e:
            print(f"Veri okuma hatası: {e}")
            return
        filtered_list = [
            k for k in data_list 
            if not (k.get('ad_soyad') == ad_soyad and k.get('sinif') == sinif and k.get('grup') == grup)
        ]
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(filtered_list, f, ensure_ascii=False, indent=4)
        print(f"Kişi silindi: {ad_soyad}, {sinif}/{grup}")

    def open_bu_ay(self, instance):
        self.main_layout.clear_widgets()
        self.create_bu_ay_screen()

    def create_bu_ay_screen(self):
        layout = FloatLayout()
        title_label = Label(
            text='BU AY ÖDEME',
            size_hint=(0.8, 0.08),
            pos_hint={'x': 0.1, 'top': 0.98},
            color=self.text_dark,
            bold=True,
            font_size='20sp',
            halign='center'
        )
        layout.add_widget(title_label)
        headers = ['Ad Soyad', 'S / G', 'Tarih', 'Ödenen', 'Kalan']
        for i, header in enumerate(headers):
            label = Label(
                text=header,
                size_hint=(0.2 if i == 0 else 0.15 if i == 1 else 0.18 if i == 2 else 0.18, 0.05),
                pos_hint={'x': 0.02 + sum(0.2 if j == 0 else 0.15 if j == 1 else 0.18 if j == 2 else 0.18 for j in range(i)), 'y': 0.85},
                color=self.text_dark,
                font_size='14sp',
                bold=True,
                halign='center'
            )
            layout.add_widget(label)
        bu_ay = datetime.datetime.now().month
        bu_yil = datetime.datetime.now().year % 100
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    self.kisi_listesi = json.load(f)
                    if not isinstance(self.kisi_listesi, list):
                        self.kisi_listesi = []
            except:
                self.kisi_listesi = []
        else:
            self.kisi_listesi = []
        scroll_view = ScrollView(size_hint=(0.9, 0.7), pos_hint={'x': 0, 'y': 0.15})
        content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        content_layout.bind(minimum_height=content_layout.setter('height'))
        scroll_view.add_widget(content_layout)
        layout.add_widget(scroll_view)
        total_odenen = 0
        total_odenecek = 0
        total_kalan = 0
        odeme_kayitlari = []
        for kisi in self.kisi_listesi:
            if kisi.get('ad_soyad') == 'ÜCRET_VERISI':
                continue
            ad_soyad = kisi.get('ad_soyad', 'Bilinmiyor')
            sinif_grup = f"{kisi.get('sinif', '')}/{kisi.get('grup', '')}"
            odeme_durumu = kisi.get('odeme_durumu', [])
            if not isinstance(odeme_durumu, list):
                odeme_durumu = []
            # Peşinat kontrolü
            pesinat_tarih_str = f"{kisi.get('pesinat_gun', 1)}.{kisi.get('pesinat_ay', 1)}.{kisi.get('pesinat_yil', 25)}"
            try:
                pesinat_tarih = datetime.datetime.strptime(pesinat_tarih_str, "%d.%m.%y")
                if pesinat_tarih.month == bu_ay and pesinat_tarih.year % 100 == bu_yil:
                    pesinat_tutar = kisi.get('pesinat_tutar', 0)
                    if any(o.get('aciklama') == "peşinat" and o.get('tip') == 'ana' and o.get('is_deleted') for o in odeme_durumu):
                        pesinat_tutar = 0
                    pesinat_odemeler = [
                        o for o in odeme_durumu
                        if o.get('aciklama') == "peşinat" and o.get('tarih') == pesinat_tarih_str
                    ]
                    toplam_odenen = sum(o.get('odenen', 0) for o in pesinat_odemeler)
                    odenecek = pesinat_tutar - toplam_odenen
                    kalan = odenecek
                    total_odenen += toplam_odenen
                    total_odenecek += odenecek
                    total_kalan += kalan
                    odeme_kayitlari.append({
                        'ad_soyad': ad_soyad,
                        'sinif_grup': sinif_grup,
                        'odenen': 0,
                        'odenecek': odenecek,
                        'kalan': kalan,
                        'tarih': pesinat_tarih_str,
                        'aciklama': 'Peşinat',
                        'is_alt_satir': False
                    })
                    kalan_guncel = kalan
                    for odeme in pesinat_odemeler:
                        kalan_guncel -= odeme['odenen']
                        odeme_kayitlari.append({
                            'ad_soyad': ad_soyad,
                            'sinif_grup': sinif_grup,
                            'odenen': odeme['odenen'],
                            'odenecek': 0,
                            'kalan': kalan_guncel,
                            'tarih': odeme['tarih'],
                            'aciklama': 'Ödeme Alındı',
                            'is_alt_satir': True
                        })
            except ValueError:
                pass
            # Taksitler
            taksit_tutari = kisi.get('taksitleme_tutari', kisi.get('hesaplanan_tutar', 0))
            taksit_gun = kisi.get('taksit_gun', 1)
            baslangic_ay = int(kisi.get('taksit_baslangic_ay', 1))
            baslangic_yil = int(kisi.get('taksit_baslangic_yil', 25))
            bitis_ay = int(kisi.get('taksit_bitis_ay', 12))
            bitis_yil = int(kisi.get('taksit_bitis_yil', 25))
            if baslangic_yil == bitis_yil:
                taksit_sayisi = bitis_ay - baslangic_ay + 1
            else:
                taksit_sayisi = (12 - baslangic_ay + 1) + (bitis_ay)
            current_ay = baslangic_ay
            current_yil = baslangic_yil
            for i in range(taksit_sayisi):
                if current_ay == bu_ay and current_yil == bu_yil and not taksit_silindi_mi(odeme_durumu, f"taksit {i+1}"):
                    tarih_str = f"{taksit_gun}.{current_ay}.{current_yil}"
                    aciklama = f"taksit {i+1}"
                    taksit_odemeler = [
                        o for o in odeme_durumu
                        if o.get('aciklama') == aciklama and o.get('tarih') == tarih_str
                    ]
                    toplam_odenen = sum(o.get('odenen', 0) for o in taksit_odemeler)
                    odenecek = taksit_tutari - toplam_odenen
                    kalan = odenecek
                    total_odenen += toplam_odenen
                    total_odenecek += odenecek
                    total_kalan += kalan
                    odeme_kayitlari.append({
                        'ad_soyad': ad_soyad,
                        'sinif_grup': sinif_grup,
                        'odenen': 0,
                        'odenecek': odenecek,
                        'kalan': kalan,
                        'tarih': tarih_str,
                        'aciklama': aciklama,
                        'is_alt_satir': False
                    })
                    kalan_guncel = kalan
                    for odeme in taksit_odemeler:
                        kalan_guncel -= odeme['odenen']
                        odeme_kayitlari.append({
                            'ad_soyad': ad_soyad,
                            'sinif_grup': sinif_grup,
                            'odenen': odeme['odenen'],
                            'odenecek': 0,
                            'kalan': kalan_guncel,
                            'tarih': odeme['tarih'],
                            'aciklama': 'Ödeme Alındı',
                            'is_alt_satir': True
                        })
                current_ay += 1
                if current_ay > 12:
                    current_ay = 1
                    current_yil += 1
        for _idx, kayit in enumerate(odeme_kayitlari):
            row_layout = FloatLayout(size_hint_y=None, height=70 if kayit['is_alt_satir'] else 50)
            font_size = '13sp' if kayit['is_alt_satir'] else '14sp'
            color = get_color_from_hex('#666666') if kayit['is_alt_satir'] else self.text_dark
            ad_soyad_label = Label(
                text=kayit['ad_soyad'],
                size_hint=(0.25, 1),
                pos_hint={'x': 0.05, 'y': 0},
                color=color,
                font_size=font_size,
                halign='left'
            )
            row_layout.add_widget(ad_soyad_label)
            sinif_grup_label = Label(
                text=kayit['sinif_grup'],
                size_hint=(0.20, 1),
                pos_hint={'x': 0.25, 'y': 0},
                color=color,
                font_size=font_size,
                halign='center'
            )
            row_layout.add_widget(sinif_grup_label)
            tarih_label = Label(
                text=kayit['tarih'],
                size_hint=(0.18, 1),
                pos_hint={'x': 0.42, 'y': 0},
                color=color,
                font_size=font_size,
                halign='right'
            )
            row_layout.add_widget(tarih_label)
            odenen_label = Label(
                text=str(int(kayit['odenen'])),
                size_hint=(0.15, 1),
                pos_hint={'x': 0.67, 'y': 0},
                color=self.success_color,
                font_size=font_size,
                halign='center'
            )
            row_layout.add_widget(odenen_label)
            kalan_label = Label(
                text=str(int(kayit['kalan'])),
                size_hint=(0.15, 1),
                pos_hint={'x': 0.85, 'y': 0},
                color=self.warning_color,
                font_size=font_size,
                bold=True,
                halign='center'
            )
            row_layout.add_widget(kalan_label)
            # Ayraç: ana satırdan sonra alt satır geliyorsa çizgi grubun sonuna konur
            _sonraki_alt = (_idx + 1 < len(odeme_kayitlari)) and odeme_kayitlari[_idx + 1]['is_alt_satir']
            if not _sonraki_alt:
                ayirac_ekle(row_layout)
            content_layout.add_widget(row_layout)
        total_kalan = total_odenecek - total_odenen
        toplam_label = Label(
            text='TOPLAM',
            size_hint=(0.17, 0.05),
            pos_hint={'x': 0.05, 'y': 0.11},
            color=self.text_dark,
            font_size='16sp',
            bold=True,
            halign='left'
        )
        layout.add_widget(toplam_label)
        toplam_odenen_label = Label(
            text=str(int(total_odenen)),
            size_hint=(0.15, 0.05),
            pos_hint={'x': 0.29, 'y': 0.11},
            color=self.success_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(toplam_odenen_label)
        toplam_odenecek_label = Label(
            text=str(int(total_odenecek)),
            size_hint=(0.15, 0.05),
            pos_hint={'x': 0.55, 'y': 0.11},
            color=self.danger_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(toplam_odenecek_label)
        toplam_kalan_label = Label(
            text=str(int(total_kalan)),
            size_hint=(0.15, 0.05),
            pos_hint={'x': 0.81, 'y': 0.11},
            color=self.warning_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(toplam_kalan_label)

        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.3, 0.07),
            pos_hint={'x': 0.67, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        self.main_layout.add_widget(layout)

    def open_rapor(self, instance):
        self.main_layout.clear_widgets()
        self.create_rapor_screen()
    
    def create_rapor_screen(self):
        layout = FloatLayout()
        title_label = Label(
            text='RAPOR',
            size_hint=(0.6, 0.05),
            pos_hint={'x': 0.2, 'top': 0.99},
            color=self.text_dark,
            bold=True,
            font_size='20sp',
            halign='center'
        )
        layout.add_widget(title_label)
    
        tarih1_label = Label(
            text='TARİH 1',
            size_hint=(0.2, 0.05),
            pos_hint={'x': 0.1, 'y': 0.92},
            color=self.text_dark,
            font_size='14sp',
            bold=True
        )
        layout.add_widget(tarih1_label)
        self.tarih1_gun_spinner = RoundedSpinner(text='01', values=[f"{i:02d}" for i in range(1, 32)], size_hint=(0.1, 0.06), pos_hint={'x': 0.1, 'y': 0.85}, font_size='14sp')
        self.tarih1_ay_spinner = RoundedSpinner(text='01', values=[f"{i:02d}" for i in range(1, 13)], size_hint=(0.1, 0.06), pos_hint={'x': 0.21, 'y': 0.85}, font_size='14sp')
        self.tarih1_ay_spinner.bind(text=self.update_day_spinners)
        self.tarih1_yil_spinner = RoundedSpinner(text='25', values=[str(i) for i in range(25, 33)], size_hint=(0.15, 0.06), pos_hint={'x': 0.32, 'y': 0.85}, font_size='14sp')
        self.tarih1_yil_spinner.bind(text=self.update_day_spinners)
        layout.add_widget(self.tarih1_gun_spinner)
        layout.add_widget(self.tarih1_ay_spinner)
        layout.add_widget(self.tarih1_yil_spinner)
    
        tarih2_label = Label(
            text='TARİH 2',
            size_hint=(0.2, 0.05),
            pos_hint={'x': 0.70, 'y': 0.92},
            color=self.text_dark,
            halign='right',
            font_size='14sp',
            bold=True
        )
        layout.add_widget(tarih2_label)
        self.tarih2_gun_spinner = RoundedSpinner(text='31', values=[f"{i:02d}" for i in range(1, 32)], size_hint=(0.1, 0.06), pos_hint={'x': 0.55, 'y': 0.85}, font_size='14sp')
        self.tarih2_ay_spinner = RoundedSpinner(text='12', values=[f"{i:02d}" for i in range(1, 13)], size_hint=(0.1, 0.06), pos_hint={'x': 0.66, 'y': 0.85}, font_size='14sp')
        self.tarih2_ay_spinner.bind(text=self.update_day_spinners)
        self.tarih2_yil_spinner = RoundedSpinner(text='25', values=[str(i) for i in range(25, 33)], size_hint=(0.15, 0.06), pos_hint={'x': 0.77, 'y': 0.85}, font_size='14sp')
        self.tarih2_yil_spinner.bind(text=self.update_day_spinners)
        layout.add_widget(self.tarih2_gun_spinner)
        layout.add_widget(self.tarih2_ay_spinner)
        layout.add_widget(self.tarih2_yil_spinner)
    
        # Başlangıçta gün spinner'larını güncelle
        self.update_day_spinners(None, None)
    
        # Sütun başlıkları
        headers = ['Ad', 'S/G', 'Tarih', 'İzah', 'Ö.nen', 'Ö.cek', 'Kalan']
        col_widths = [0.14, 0.11, 0.13, 0.17, 0.15, 0.15, 0.15]
        start_x = 0.01
        current_x = start_x
        for i, header in enumerate(headers):
            label = Label(
                text=header,
                size_hint=(col_widths[i], 0.06),
                pos_hint={'x': current_x, 'y': 0.80},
                color=self.text_dark,
                font_size='14sp',
                bold=True,
                halign='center'
            )
            layout.add_widget(label)
            current_x += col_widths[i]
    
        self.liste_layout = ScrollView(size_hint=(0.98, 0.65), pos_hint={'x': 0.01, 'y': 0.15})
        content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        content_layout.bind(minimum_height=content_layout.setter('height'))
        self.liste_layout.add_widget(content_layout)
        layout.add_widget(self.liste_layout)
    
        # Toplam satırı
        toplam_label = Label(
            text='TOPLAM',
            size_hint=(0.17, 0.05),
            pos_hint={'x': 0.05, 'y': 0.11},
            color=self.text_dark,
            font_size='16sp',
            bold=True,
            halign='left'
        )
        layout.add_widget(toplam_label)
        self.toplam_odenen_label = Label(
            text='0',
            size_hint=(0.15, 0.05),
            pos_hint={'x': 0.29, 'y': 0.11},
            color=self.success_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(self.toplam_odenen_label)
        self.toplam_odenecek_label = Label(
            text='0',
            size_hint=(0.15, 0.05),
            pos_hint={'x': 0.55, 'y': 0.11},
            color=self.danger_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(self.toplam_odenecek_label)
        self.toplam_kalan_label = Label(
            text='0',
            size_hint=(0.15, 0.05),
            pos_hint={'x': 0.81, 'y': 0.11},
            color=self.warning_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(self.toplam_kalan_label)
    
        btn_listele = RoundedButton(
            text='LİSTELE',
            size_hint=(0.27, 0.07),
            pos_hint={'x': 0.05, 'y': 0.01},
            background_color=self.success_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_listele.bind(on_press=self.listele)
        layout.add_widget(btn_listele)
    
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.3, 0.07),
            pos_hint={'x': 0.67, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
    
        self.main_layout.add_widget(layout)
    
    def create_rapor_row_with_kalan(self, layout, ad_soyad, sinif_grup, tarih, aciklama, odenen, odenecek, kalan, odenen_miktar=0, alt_cizgili=False):
        try:
            kalan_tutar = int(float(kalan))
        except:
            kalan_tutar = 0
            
        is_borclu = (kalan_tutar > 0)
        text_color = self.text_dark if is_borclu else get_color_from_hex('#666666')
        bold_flag = True if is_borclu else False
        
        if is_borclu:
            alt_cizgili = True
    
        ad_soyad_text = f"[u]{ad_soyad}[/u]" if alt_cizgili else ad_soyad
        sinif_grup_text = f"[u]{sinif_grup}[/u]" if alt_cizgili else sinif_grup
        tarih_text = f"[u]{tarih}[/u]" if alt_cizgili else tarih
        aciklama_text = f"[u]{aciklama}[/u]" if alt_cizgili else aciklama
    
        ad_soyad_label = Label(
            text=ad_soyad_text,
            size_hint=(0.12, 1),
            pos_hint={'x': 0.01, 'y': 0},
            color=text_color,
            font_size='14sp',
            halign='left',
            bold=bold_flag,
            markup=True
        )
        layout.add_widget(ad_soyad_label)
    
        sinif_grup_label = Label(
            text=sinif_grup_text,
            size_hint=(0.08, 1),
            pos_hint={'x': 0.14, 'y': 0},
            color=text_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag,
            markup=True
        )
        layout.add_widget(sinif_grup_label)
    
        tarih_label = Label(
            text=tarih_text,
            size_hint=(0.13, 1),
            pos_hint={'x': 0.26, 'y': 0},
            color=text_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag,
            markup=True
        )
        layout.add_widget(tarih_label)
    
        aciklama_label = Label(
            text=aciklama_text,
            size_hint=(0.17, 1),
            pos_hint={'x': 0.39, 'y': 0},
            color=text_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag,
            markup=True
        )
        layout.add_widget(aciklama_label)
    
        odenen_label = Label(
            text=odenen,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.56, 'y': 0},
            color=self.success_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(odenen_label)
    
        odenecek_label = Label(
            text=odenecek,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.71, 'y': 0},
            color=self.danger_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(odenecek_label)
    
        kalan_label = Label(
            text=kalan,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.86, 'y': 0},
            color=self.warning_color,
            font_size='14sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(kalan_label)
    
    def create_rapor_alt_satir_with_kalan(self, layout, ad_soyad, sinif_grup, tarih, aciklama, odenen, odenecek, kalan, odenen_miktar=0):
        try:
            kalan_tutar = int(float(kalan))
        except:
            kalan_tutar = 0
            
        is_borclu = (kalan_tutar > 0)
        text_color = self.text_dark if is_borclu else get_color_from_hex('#666666')
        bold_flag = True if is_borclu else False
    
        ad_soyad_label = Label(
            text=ad_soyad,
            size_hint=(0.13, 1),
            pos_hint={'x': 0.01, 'y': 0},
            color=text_color,
            font_size='13sp',
            halign='left',
            bold=bold_flag
        )
        layout.add_widget(ad_soyad_label)
        sinif_grup_label = Label(
            text=sinif_grup,
            size_hint=(0.08, 1),
            pos_hint={'x': 0.15, 'y': 0},
            color=text_color,
            font_size='13sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(sinif_grup_label)
        tarih_label = Label(
            text=tarih,
            size_hint=(0.13, 1),
            pos_hint={'x': 0.26, 'y': 0},
            color=text_color,
            font_size='13sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(tarih_label)
        aciklama_label = Label(
            text=aciklama,
            size_hint=(0.17, 1),
            pos_hint={'x': 0.39, 'y': 0},
            color=text_color,
            font_size='13sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(aciklama_label)
        odenen_label = Label(
            text=odenen,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.56, 'y': 0},
            color=self.success_color,
            font_size='13sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(odenen_label)
        odenecek_label = Label(
            text=odenecek,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.71, 'y': 0},
            color=get_color_from_hex('#999999'),
            font_size='13sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(odenecek_label)
        kalan_label = Label(
            text=kalan,
            size_hint=(0.15, 1),
            pos_hint={'x': 0.86, 'y': 0},
            color=self.warning_color,
            font_size='13sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(kalan_label)
    
    def listele(self, instance):
        self.liste_layout.children[0].clear_widgets()
        total_odenen = 0
        total_odenecek = 0
        try:
            def convert_to_full_year(short_year_str):
                yil = int(short_year_str)
                return 2000 + yil if 0 <= yil <= 99 else yil
            gun1 = self.tarih1_gun_spinner.text
            ay1 = self.tarih1_ay_spinner.text
            yil1 = convert_to_full_year(self.tarih1_yil_spinner.text)
            tarih1 = datetime.datetime.strptime(f"{gun1}.{ay1}.{yil1}", "%d.%m.%Y")
            gun2 = self.tarih2_gun_spinner.text
            ay2 = self.tarih2_ay_spinner.text
            yil2 = convert_to_full_year(self.tarih2_yil_spinner.text)
            tarih2 = datetime.datetime.strptime(f"{gun2}.{ay2}.{yil2}", "%d.%m.%Y")
            if tarih1 > tarih2:
                Popup(title='Hata', content=Label(text='Tarih 1, Tarih 2\\'den büyük olamaz!'), size_hint=(0.6, 0.3)).open()
                return
        except ValueError:
            Popup(title='Hata', content=Label(text='Tarih formatı hatalı. Lütfen seçtiğiniz ayın gün sayısını kontrol edin (Örn: Kasım 30 çeker).'), size_hint=(0.6, 0.3)).open()
            return
        except Exception as e:
            Popup(title='Hata', content=Label(text=f'Beklenmedik bir hata oluştu: {e}'), size_hint=(0.6, 0.3)).open()
            return
    
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    kisi_listesi = json.load(f)
                    if not isinstance(kisi_listesi, list):
                        kisi_listesi = []
            except:
                kisi_listesi = []
        else:
            kisi_listesi = []
    
        for kisi in kisi_listesi:
            if kisi.get('ad_soyad') == 'ÜCRET_VERISI':
                continue
            ad_soyad = kisi.get('ad_soyad', 'Bilinmiyor')
            sinif_grup = f"{kisi.get('sinif', '')}/{kisi.get('grup', '')}"
            odeme_durumu = kisi.get('odeme_durumu', [])
            if not isinstance(odeme_durumu, list):
                odeme_durumu = []
    
            odeme_durumu.sort(key=lambda x: x.get('tarih_kaydi', ''))
    
            # --- PEŞİNAT ---
            pesinat_tarih = f"{kisi.get('pesinat_gun', 1)}.{kisi.get('pesinat_ay', 1)}.{kisi.get('pesinat_yil', 25)}"
            pesinat_aciklama = "peşinat"
            pesinat_tutar = kisi.get('pesinat_tutar', 0)
            for odeme in odeme_durumu:
                if odeme.get('aciklama') == "peşinat" and odeme.get('tarih') == pesinat_tarih and odeme.get('tip') == 'ana':
                    pesinat_tutar = 0 if odeme.get('is_deleted') else odeme.get('orijinal_tutar', pesinat_tutar)
                    break
    
            try:
                pesinat_tarih_obj = datetime.datetime.strptime(pesinat_tarih, "%d.%m.%y")
                if tarih1 <= pesinat_tarih_obj <= tarih2:
                    toplam_odenen_pesinat = sum(o.get('odenen', 0) for o in odeme_durumu if o.get('aciklama') == pesinat_aciklama and o.get('odenen', 0) > 0)
                    kalan_pesinat = pesinat_tutar - toplam_odenen_pesinat
    
                    if pesinat_tutar == 0 and toplam_odenen_pesinat == 0 and kalan_pesinat == 0:
                        pass
                    else:
                        total_odenecek += pesinat_tutar
                        total_odenen += toplam_odenen_pesinat
    
                        pesinat_alt_satir_var = any(
                            o.get('aciklama') == pesinat_aciklama and o.get('odenen', 0) > 0
                            for o in odeme_durumu
                        )
                        alt_cizgili_pesinat = not pesinat_alt_satir_var
    
                        row_layout = FloatLayout(size_hint_y=None, height=90)
                        self.create_rapor_row_with_kalan(
                            row_layout, ad_soyad, sinif_grup, pesinat_tarih, "pşnt",
                            str(int(toplam_odenen_pesinat)), str(int(pesinat_tutar)), str(int(kalan_pesinat)),
                            odenen_miktar=toplam_odenen_pesinat,
                            alt_cizgili=alt_cizgili_pesinat
                        )
                        ayirac_ekle(row_layout)
                        self.liste_layout.children[0].add_widget(row_layout)
    
                        kalan_guncel = pesinat_tutar
                        for odeme in odeme_durumu:
                            if odeme.get('aciklama') == pesinat_aciklama and odeme.get('odenen', 0) > 0:
                                odenen_miktar = odeme['odenen']
                                kalan_guncel -= odenen_miktar
                                row_layout_alt = FloatLayout(size_hint_y=None, height=70)
                                aciklama_kisaltma = "pşnt" if odeme['aciklama'] == "peşinat" else odeme['aciklama']
                                self.create_rapor_alt_satir_with_kalan(
                                    row_layout_alt, ad_soyad, sinif_grup, odeme['tarih'], aciklama_kisaltma,
                                    str(odenen_miktar), "0", str(kalan_guncel), odenen_miktar
                                )
                                ayirac_kaldir(row_layout)
                                ayirac_ekle(row_layout_alt)
                                self.liste_layout.children[0].add_widget(row_layout_alt)
            except ValueError:
                pass
    
            # --- TAKSİTLER ---
            baslangic_ay = int(kisi.get('taksit_baslangic_ay', 1))
            baslangic_yil = int(kisi.get('taksit_baslangic_yil', 25))
            bitis_ay = int(kisi.get('taksit_bitis_ay', 12))
            bitis_yil = int(kisi.get('taksit_bitis_yil', 25))
            taksit_tutari = kisi.get('taksitleme_tutari', kisi.get('hesaplanan_tutar', 0))
            taksit_gun = int(kisi.get('taksit_gun', 1))
    
            if baslangic_yil == bitis_yil:
                taksit_sayisi = bitis_ay - baslangic_ay + 1
            else:
                taksit_sayisi = (12 - baslangic_ay + 1) + (bitis_ay)
    
            current_ay = baslangic_ay
            current_yil = baslangic_yil
    
            for i in range(taksit_sayisi):
                tarih = f"{taksit_gun}.{current_ay}.{current_yil}"
                aciklama = f"taksit {i+1}"
                if taksit_silindi_mi(odeme_durumu, aciklama):
                    current_ay += 1
                    if current_ay > 12:
                        current_ay = 1
                        current_yil += 1
                    continue
                gercek_tutar = taksit_tutari
                for odeme in odeme_durumu:
                    if odeme.get('aciklama') == aciklama and odeme.get('tarih') == tarih and odeme.get('tip') == 'ana':
                        gercek_tutar = odeme.get('orijinal_tutar', taksit_tutari)
                        break
    
                try:
                    taksit_tarih_obj = datetime.datetime.strptime(tarih, "%d.%m.%y")
                    if tarih1 <= taksit_tarih_obj <= tarih2:
                        toplam_odenen_taksit = sum(o.get('odenen', 0) for o in odeme_durumu if o.get('aciklama') == aciklama and o.get('odenen', 0) > 0)
                        kalan_taksit = gercek_tutar - toplam_odenen_taksit
    
                        if gercek_tutar == 0 and toplam_odenen_taksit == 0 and kalan_taksit == 0:
                            current_ay += 1
                            if current_ay > 12:
                                current_ay = 1
                                current_yil += 1
                            continue
    
                        total_odenecek += gercek_tutar
                        total_odenen += toplam_odenen_taksit
    
                        taksit_alt_satir_var = any(
                            o.get('aciklama') == aciklama and o.get('odenen', 0) > 0
                            for o in odeme_durumu
                        )
                        alt_cizgili_taksit = not taksit_alt_satir_var
    
                        row_layout = FloatLayout(size_hint_y=None, height=90)
                        aciklama_kisaltma = f"tks{i+1}"
                        self.create_rapor_row_with_kalan(
                            row_layout, ad_soyad, sinif_grup, tarih, aciklama_kisaltma,
                            str(int(toplam_odenen_taksit)), str(int(gercek_tutar)), str(int(kalan_taksit)),
                            odenen_miktar=toplam_odenen_taksit,
                            alt_cizgili=alt_cizgili_taksit
                        )
                        ayirac_ekle(row_layout)
                        self.liste_layout.children[0].add_widget(row_layout)
    
                        kalan_guncel = gercek_tutar
                        for odeme in odeme_durumu:
                            if odeme.get('aciklama') == aciklama and odeme.get('odenen', 0) > 0:
                                odenen_miktar = odeme['odenen']
                                kalan_guncel -= odenen_miktar
                                row_layout_alt = FloatLayout(size_hint_y=None, height=70)
                                aciklama_text = odeme['aciklama']
                                if aciklama_text.startswith('taksit '):
                                    taksit_no = aciklama_text.replace('taksit ', '')
                                    aciklama_kisaltma = f"tks{taksit_no}"
                                elif aciklama_text == "peşinat":
                                    aciklama_kisaltma = "pşnt"
                                else:
                                    aciklama_kisaltma = aciklama_text
                                self.create_rapor_alt_satir_with_kalan(
                                    row_layout_alt, ad_soyad, sinif_grup, odeme['tarih'], aciklama_kisaltma,
                                    str(odenen_miktar), "0", str(kalan_guncel), odenen_miktar
                                )
                                ayirac_kaldir(row_layout)
                                ayirac_ekle(row_layout_alt)
                                self.liste_layout.children[0].add_widget(row_layout_alt)
                except ValueError:
                    pass
    
                current_ay += 1
                if current_ay > 12:
                    current_ay = 1
                    current_yil += 1
    
        total_kalan = total_odenecek - total_odenen
        self.toplam_odenen_label.text = str(int(total_odenen))
        self.toplam_odenecek_label.text = str(int(total_odenecek))
        self.toplam_kalan_label.text = str(int(total_kalan))
        
    def open_ara(self, instance):
        self.main_layout.clear_widgets()
        self.create_ara_screen()
#**   
    def create_ara_screen(self):
        layout = FloatLayout()
        self.ara_title_label = Label(
            text='Kişi Ara',
            size_hint=(0.8, 0.08),
            pos_hint={'x': 0.1, 'top': 0.98},
            color=self.text_dark,
            bold=True,
            font_size='20sp',
            halign='center',
            markup=True
        )
        layout.add_widget(self.ara_title_label)
        self.arama_input = TextInput(
            multiline=False,
            size_hint=(0.8, 0.04),
            pos_hint={'x': 0.1, 'y': 0.84},
            hint_text='Ad Soyad Girin',
            font_size='16sp',
            halign='center'
        )
        self.arama_input.bind(text=self.ara_kisiler)
        layout.add_widget(self.arama_input)
        scroll_view = ScrollView(size_hint=(1, 0.7), pos_hint={'x': 0, 'y': 0.11})
        content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        content_layout.bind(minimum_height=content_layout.setter('height'))
        scroll_view.add_widget(content_layout)
        layout.add_widget(scroll_view)
    
        # Ay Navigasyonu (Alt kısım)
        bottom_nav = BoxLayout(
            orientation='horizontal',
            size_hint=(0.94, 0.08),
            pos_hint={'x': 0.03, 'y': 0.01},
            spacing=10
        )
        
        # Sol taraf: Ay Navigasyonu
        ay_nav_box = BoxLayout(orientation='horizontal', size_hint=(0.7, 1), spacing=5)
        
        btn_prev_month = RoundedButton(
            text='<',
            size_hint=(0.25, 1),
            background_color=self.primary_color,
            color=self.text_light,
            bold=True,
            font_size='20sp'
        )
        
        self.ay_label = Label(
            text=f"{self.ay_isimleri[self.secili_ay-1]}",
            size_hint=(0.5, 1),
            color=self.text_dark,
            bold=True,
            font_size='18sp'
        )
        
        btn_next_month = RoundedButton(
            text='>',
            size_hint=(0.25, 1),
            background_color=self.primary_color,
            color=self.text_light,
            bold=True,
            font_size='20sp'
        )
        
        def degistir_ay(yon):
            self.secili_ay += yon
            if self.secili_ay > 12:
                self.secili_ay = 1
                self.secili_yil += 1
            elif self.secili_ay < 1:
                self.secili_ay = 12
                self.secili_yil -= 1
            self.ay_label.text = f"{self.ay_isimleri[self.secili_ay-1]}"
            self.ara_kisiler(self.arama_input, self.arama_input.text)
    
        btn_prev_month.bind(on_press=lambda x: degistir_ay(-1))
        btn_next_month.bind(on_press=lambda x: degistir_ay(1))
        
        ay_nav_box.add_widget(btn_prev_month)
        ay_nav_box.add_widget(self.ay_label)
        ay_nav_box.add_widget(btn_next_month)
        
        # Sağ taraf: GERİ butonu
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.3, 1),
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back)
        
        bottom_nav.add_widget(ay_nav_box)
        bottom_nav.add_widget(btn_geri)
        layout.add_widget(bottom_nav)
        
        self.main_layout.add_widget(layout)
        self.ara_kisiler(self.arama_input, "")
#*** 
#**
    def ara_kisiler(self, instance, value):
        # 1. Arayüzü her seferinde temizle
        if not hasattr(self, 'main_layout') or not self.main_layout.children:
            return
        try:
            content_layout = self.main_layout.children[0].children[1].children[0]
            content_layout.clear_widgets()
        except (IndexError, AttributeError):
            return
    
        # 2. Veri dosyasını güvenli bir şekilde oku
        kisi_listesi = []
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    kisi_listesi = json.load(f)
                if not isinstance(kisi_listesi, list):
                    kisi_listesi = []
            except Exception:
                kisi_listesi = []
        
        # 3. Kişileri filtrele ve sırala
        arama_terimi = tr_lower(value).strip()
        filtrelenmis_kisiler = [
            kisi for kisi in kisi_listesi
            if arama_terimi in tr_lower(kisi.get('ad_soyad', ''))
            and kisi.get('ad_soyad') != 'ÜCRET_VERISI'
        ]
        
        # Başlıkta borcu biten/devam eden sayılarını hesapla
        borcu_biten_sayisi = 0
        devam_eden_sayisi = 0
        for k in filtrelenmis_kisiler:
            t_odenecek, t_odenen, k_borc = self._hesapla_kisi_bakiyesi(k)
            if int(k_borc) == 0 and t_odenecek > 0:
                borcu_biten_sayisi += 1
            else:
                devam_eden_sayisi += 1

        if hasattr(self, 'ara_title_label'):
            self.ara_title_label.text = f'Kişi Ara ([color=E74C3C]{borcu_biten_sayisi}[/color] / [color=2C3E50]{devam_eden_sayisi}[/color])'
        
        def sinif_grup_anahtari(k):
            sinif = k.get('sinif', '99'); grup = k.get('grup', '99'); ad_soyad = tr_lower(k.get('ad_soyad', ''))
            try: sinif_sayi = int(sinif)
            except ValueError: sinif_sayi = 99
            try: grup_sayi = int(grup)
            except ValueError: grup_sayi = 99
            return (sinif_sayi, sinif, grup_sayi, grup, ad_soyad)
        filtrelenmis_kisiler.sort(key=sinif_grup_anahtari)
    # 4. Her kişi için döngü ve RENK BELİRLEME
        toplam_liste_borcu = 0
        toplam_liste_gelen = 0
        toplam_bugun_gelen = 0
        
        # Bugünün tarihini farklı formatlarda hazırla
        now = datetime.datetime.now()
        bugun_varyasyonlari = [
            now.strftime("%d.%m.%y"),
            now.strftime("%-d.%-m.%y"),
            f"{now.day}.{now.month}.{now.year % 100}"
        ]
        
        for kisi in filtrelenmis_kisiler:
            # Merkezi fonksiyondan kusursuz bakiyeyi al
            toplam_odenecek, toplam_odenen, kalan_borc = self._hesapla_kisi_bakiyesi(kisi)
            
            # --- RENK KURALLARI ---
            if int(kalan_borc) == 0 and toplam_odenecek > 0:
                isim_rengi = self.danger_color  # Kırmızı
            else:
                isim_rengi = self.text_dark     # Siyah
            
            # Güncel ay borcunu hesapla (T.Kalan için)
            aylik_borc, odeme_yapilmadi = self._get_current_month_debt(kisi, secili_ay=self.secili_ay, secili_yil=self.secili_yil)
            toplam_liste_borcu += aylik_borc
            
            # T.Gelen hesaplaması: Bu ay ödenen toplam miktar
            odeme_durumu = kisi.get('odeme_durumu', [])
            if not isinstance(odeme_durumu, list): odeme_durumu = []
            
            # Bu ayın borç kalemlerini belirle (Peşinat veya Taksit)
            bu_ay_borc_kalemleri = set()
            
            # 1. Peşinat bu ay mı?
            if int(kisi.get('pesinat_ay', 1)) == self.secili_ay and int(kisi.get('pesinat_yil', 25)) == self.secili_yil:
                bu_ay_borc_kalemleri.add("peşinat")
            
            # 2. Taksitler bu ay mı?
            b_ay, b_yil = int(kisi.get('taksit_baslangic_ay', 1)), int(kisi.get('taksit_baslangic_yil', 25))
            bt_ay, bt_yil = int(kisi.get('taksit_bitis_ay', 12)), int(kisi.get('taksit_bitis_yil', 25))
            if b_yil == bt_yil: t_sayisi = bt_ay - b_ay + 1
            else: t_sayisi = (12 - b_ay + 1) + (bt_ay) + (bt_yil - b_yil - 1) * 12
            
            temp_ay, temp_yil = b_ay, b_yil
            for i in range(t_sayisi):
                if temp_ay == self.secili_ay and temp_yil == self.secili_yil:
                    bu_ay_borc_kalemleri.add(f"taksit {i+1}")
                temp_ay += 1
                if temp_ay > 12: temp_ay = 1; temp_yil += 1
        
            # 3. Manuel taksitler bu ay mı?
            for o in odeme_durumu:
                if o.get('tip') == 'ana' and not o.get('is_deleted'):
                    try:
                        t_parca = o.get('tarih', '').split('.')
                        if int(t_parca[1]) == self.secili_ay and int(t_parca[2]) == self.secili_yil:
                            bu_ay_borc_kalemleri.add(o.get('aciklama', ''))
                    except: pass
        
            # Ödemeleri topla
            for o in odeme_durumu:
                try:
                    o_tutar = int(float(o.get('odenen', 0)))
                    if o_tutar <= 0: continue
                    
                    # T.Gelen: Sadece bu ayın borç kalemlerine yapılan ödemeleri say
                    if o.get('tip') != 'ana' and o.get('aciklama') in bu_ay_borc_kalemleri:
                        toplam_liste_gelen += o_tutar
                    
                    # B.Gelen: Sadece bugünün tarihine ait ödemeler (tüm aylardan olabilir)
                    if o.get('tarih', '') in bugun_varyasyonlari:
                        toplam_bugun_gelen += o_tutar
                except: pass
            
            # O ay borcu ödeyenlerin tutarı YEŞİL, ödemeyenlerin KIRMIZI
            borc_rengi = self.danger_color if odeme_yapilmadi else self.success_color
        
            # 5. Arayüz Satırını Oluştur
            row_layout = FloatLayout(size_hint_y=None, height=100)
            ad_soyad = kisi.get('ad_soyad', 'Bilinmiyor')
            sinif_grup = f"{kisi.get('sinif', '')}/{kisi.get('grup', '')}"
            
            kisi_label = Label(
                text=f"{ad_soyad}",
                size_hint=(0.35, 0.6), pos_hint={'x': 0.15, 'y': 0.20},
                color=isim_rengi,
                font_size='14sp', halign='left', valign='middle'
            )
            kisi_label.bind(size=kisi_label.setter('text_size'))
            
            sinif_label = Label(
                text=f"{sinif_grup}",
                size_hint=(0.15, 0.6), pos_hint={'x': 0.50, 'y': 0.20},
                color=isim_rengi,
                font_size='14sp', halign='left', valign='middle'
            )
            sinif_label.bind(size=sinif_label.setter('text_size'))
            row_layout.add_widget(sinif_label)
        
            def make_handlers(kisi_kopya):
                def on_touch_down(instance, touch):
                    if instance.collide_point(*touch.pos):
                        self.edit_person_popup_from_ara(kisi_kopya)
                        return True
                    return False
                def on_touch_up(instance, touch):
                    return False
                return on_touch_down, on_touch_up
        
            on_down, on_up = make_handlers(kisi)
            kisi_label.bind(on_touch_down=on_down, on_touch_up=on_up)
            row_layout.add_widget(kisi_label)
        
            borc_metni = f"{aylik_borc} ₺"
            btn_borc = RoundedButton(
                text=borc_metni, size_hint=(0.25, 0.6), pos_hint={'x': 0.65, 'y': 0.20},
                background_color=(0,0,0,0), # Şeffaf arka plan
                color=borc_rengi, font_size='16sp', bold=True
            )
            btn_borc.bind(on_press=lambda btn, k=kisi: self.kisi_secildi(k))
            row_layout.add_widget(btn_borc)
        
            ayirac_ekle(row_layout)
            content_layout.add_widget(row_layout)
        
        # 6. Listenin en altına TOPLAM TUTAR ekle
        if filtrelenmis_kisiler:
            total_row = BoxLayout(orientation='vertical', size_hint_y=None, height=160, padding=[0, 10, 0, 10], spacing=20)
            
            bg_label = Label(
                text=f"B.Gelen: {int(toplam_bugun_gelen)} ₺",
                size_hint_y=None, height=40,
                color=self.success_color,
                font_size='16sp', bold=True, halign='center', valign='middle'
            )
            bg_label.bind(size=bg_label.setter('text_size'))
            total_row.add_widget(bg_label)
        
            total_label = Label(
                text=f"T.Gelen: {int(toplam_liste_gelen)} ₺  • T.Kalan: {int(toplam_liste_borcu)} ₺",
                size_hint_y=None, height=50,
                color=self.danger_color if toplam_liste_borcu > 0 else self.success_color,
                font_size='18sp', bold=True, halign='center', valign='middle'
            )
            total_label.bind(size=total_label.setter('text_size'))
            total_row.add_widget(total_label)
            content_layout.add_widget(total_row)
#***
    def show_delete_confirmation_popup_for_ara(self, kisi_verisi):
        ad_soyad = kisi_verisi.get('ad_soyad', 'Bilinmiyor')
        sinif = kisi_verisi.get('sinif', '')
        grup = kisi_verisi.get('grup', '')
        content = BoxLayout(orientation='vertical', padding=12, spacing=62)
        title = Label(text=f"{ad_soyad} ({sinif}/{grup}) \\nkişisini SİL!!!?", size_hint_y=None, height=100)
        content.add_widget(title)
        btn_yes = RoundedButton(text='Evet', size_hint_y=None, height=120, background_color=self.danger_color)
        btn_no = RoundedButton(text='Vazgeç', size_hint_y=None, height=120, background_color=get_color_from_hex('#999999'))
        content.add_widget(btn_yes)
        content.add_widget(btn_no)
        popup = Popup(title='Kişiyi Sil', content=content, size_hint=(0.8, 0.5), auto_dismiss=False)
        def on_yes(instance):
            self.delete_person(ad_soyad, sinif, grup)
            popup.dismiss()
            info_popup = Popup(title='Başarılı', content=Label(text='Kişi tamamen silindi.'), size_hint=(0.6, 0.3))
            info_popup.open()
            Clock.schedule_once(lambda dt: self.ara_kisiler(self.arama_input, self.arama_input.text), 0.3)
        def on_no(instance):
            popup.dismiss()
        btn_yes.bind(on_press=on_yes)
        btn_no.bind(on_press=on_no)
        popup.open()
    
    def edit_person_popup_from_ara(self, kisi_verisi):
        content = BoxLayout(orientation='vertical', padding=15, spacing=30)
        title = Label(
            text=f"{kisi_verisi.get('ad_soyad', 'Bilinmiyor')} - Bilgileri Düzenle",
            size_hint_y=None, height=50, font_size='18sp', bold=True, color=(1,1,0.4,1),
        )
        content.add_widget(title)
    
        input_ad_soyad = TextInput(text=str(kisi_verisi.get('ad_soyad', '')), hint_text='Ad Soyad', font_size='30sp', multiline=False, size_hint_y=None, height=160, padding=[10, 20, 10, 10])
        content.add_widget(Label(text='Ad Soyad:', size_hint_y=None, height=35, font_size='15sp'))
        content.add_widget(input_ad_soyad)
    
        row1 = BoxLayout(size_hint_y=None, height=150, spacing=10)
        col1 = BoxLayout(orientation='vertical', spacing=25)
        col1.add_widget(Label(text='Sınıf:', size_hint_y=None, height=30, font_size='15sp'))
        input_sinif = RoundedSpinner(text=str(kisi_verisi.get('sinif', '5')), values=['5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT'], font_size='16sp', size_hint_y=None, height=70)
        col1.add_widget(input_sinif)
        
        col2 = BoxLayout(orientation='vertical', spacing=25)
        col2.add_widget(Label(text='Grup:', size_hint_y=None, height=30, font_size='15sp'))
        input_grup = RoundedSpinner(text=str(kisi_verisi.get('grup', '1')), values=['1', '2', '3', '4', '5', '6'], font_size='16sp', size_hint_y=None, height=70)
        col2.add_widget(input_grup)
        row1.add_widget(col1)
        row1.add_widget(col2)
        content.add_widget(row1)

        row2 = BoxLayout(size_hint_y=None, height=150, spacing=10)
        col3 = BoxLayout(orientation='vertical', spacing=25)
        col3.add_widget(Label(text='Mod:', size_hint_y=None, height=30, font_size='15sp'))
        input_mod = RoundedSpinner(text=str(kisi_verisi.get('mod', 'standart')), values=['standart', 'performans', 'elite', 'tüm koç'], font_size='16sp', size_hint_y=None, height=70)
        col3.add_widget(input_mod)
        
        col4 = BoxLayout(orientation='vertical', spacing=25)
        col4.add_widget(Label(text='Başlama:', size_hint_y=None, height=30, font_size='15sp'))
        input_baslama = RoundedSpinner(text=str(kisi_verisi.get('baslama', 'N')), values=['6', '7', 'N'], font_size='16sp', size_hint_y=None, height=70)
        col4.add_widget(input_baslama)
        row2.add_widget(col3)
        row2.add_widget(col4)
        content.add_widget(row2)   
        button_layout = BoxLayout(size_hint_y=None, height=120, spacing=10)
        btn_kaydet = RoundedButton(text='✅ Kaydet', size_hint_x=0.33, background_color=self.success_color, color=self.text_light)
        btn_sil_menu = RoundedButton(text='🗑 Sil', size_hint_x=0.33, background_color=self.danger_color, color=self.text_light)
        btn_iptal = RoundedButton(text='❌ İptal', size_hint_x=0.33, background_color=get_color_from_hex('#999999'), color=self.text_light)
        button_layout.add_widget(btn_kaydet)
        button_layout.add_widget(btn_sil_menu)
        button_layout.add_widget(btn_iptal)
        content.add_widget(button_layout)
        
        def on_sil_menu_press(instance):
            popup.dismiss()
            self.show_delete_confirmation_popup_for_ara(kisi_verisi)
        btn_sil_menu.bind(on_press=on_sil_menu_press)
    
        popup = Popup(title='✏ Kişi Düzenle', content=content, size_hint=(0.85, 0.5), auto_dismiss=False)
    
        def kaydet_degisiklikler(instance):
            try:
                if os.path.exists(self.data_file):
                    with open(self.data_file, 'r', encoding='utf-8') as f:
                        data_list = json.load(f)
                        if not isinstance(data_list, list): data_list = []
                else: data_list = []
    
                for i, kisi in enumerate(data_list):
                    if (kisi.get('ad_soyad') == kisi_verisi.get('ad_soyad') and
                        kisi.get('sinif') == kisi_verisi.get('sinif') and
                        kisi.get('grup') == kisi_verisi.get('grup')):
                        data_list[i]['ad_soyad'] = input_ad_soyad.text.strip()
                        data_list[i]['sinif'] = input_sinif.text
                        data_list[i]['grup'] = input_grup.text
                        data_list[i]['mod'] = input_mod.text
                        data_list[i]['baslama'] = input_baslama.text
                        break
                else: raise ValueError("Kişi bulunamadı!")
    
                with open(self.data_file, 'w', encoding='utf-8') as f:
                    json.dump(data_list, f, ensure_ascii=False, indent=4)
    
                popup.dismiss()
                self.ara_kisiler(self.arama_input, self.arama_input.text)
                Popup(title='✅ Başarılı', content=Label(text='Kişi bilgileri güncellendi.'), size_hint=(0.6, 0.3)).open()
            except Exception as e:
                Popup(title='❌ Hata', content=Label(text=f"Güncelleme hatası: {e}"), size_hint=(0.7, 0.4)).open()
    
        def iptal_degisiklikler(instance):
            popup.dismiss()
    
        btn_kaydet.bind(on_press=kaydet_degisiklikler)
        btn_iptal.bind(on_press=iptal_degisiklikler)
        popup.open()
    
    def kisi_secildi(self, kisi_verisi):
        found_kisi = None
        if hasattr(self, 'kisi_listesi'):
            for k in self.kisi_listesi:
                if k.get('ad_soyad') == kisi_verisi.get('ad_soyad') and \\
                   k.get('sinif') == kisi_verisi.get('sinif') and \\
                   k.get('grup') == kisi_verisi.get('grup'):
                    found_kisi = k
                    break
        
        if found_kisi:
            self.secilen_kisi = found_kisi
        else:
            self.secilen_kisi = kisi_verisi
            
        self.main_layout.clear_widgets()
        self.create_odeme_girisi_screen()
#**
    def create_odeme_girisi_screen(self):
        layout = FloatLayout()
        title_label = Label(
            text='ÖDEME',
            size_hint=(0.8, 0.06),
            pos_hint={'x': 0.1, 'top': 0.99},
            color=self.text_dark,
            bold=True,
            font_size='16sp',
            halign='center'
        )
        layout.add_widget(title_label)
        
        ad_soyad_sinif_grup_label = Button(
            text=f"{self.secilen_kisi.get('ad_soyad', 'Bilinmiyor')} | {self.secilen_kisi.get('sinif', '')}/{self.secilen_kisi.get('grup', '')}",
            size_hint=(0.92, 0.06),
            pos_hint={'x': 0.05, 'y': 0.90},
            color=self.text_dark,
            background_color=(0,0,0,0),
            font_size='16sp',
            halign='left',
            valign='middle'
        )
        ad_soyad_sinif_grup_label.bind(on_press=lambda btn: self.edit_person_popup_from_ara(self.secilen_kisi))
        layout.add_widget(ad_soyad_sinif_grup_label) 
        headers = ['Tarih', 'İzah', 'Ödenen', 'Ö.cek', 'Kalan']
        x_positions = [0.05, 0.23, 0.45, 0.61, 0.77]
        widths = [0.18, 0.22, 0.16, 0.16, 0.18]
        for i, header in enumerate(headers):
            label = Label(
                text=header,
                size_hint=(widths[i], 0.05),
                pos_hint={'x': x_positions[i], 'y': 0.85},
                color=self.text_dark,
                font_size='14sp',
                bold=True,
                halign='center'
            )
            layout.add_widget(label)
            
        scroll_view = ScrollView(size_hint=(1, 0.7), pos_hint={'x': 0, 'y': 0.15})
        content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        content_layout.bind(minimum_height=content_layout.setter('height'))
        scroll_view.add_widget(content_layout)
        layout.add_widget(scroll_view)
        
        toplam_odenen = 0
        toplam_odenecek = 0
        
        try:
            odeme_durumu = self.secilen_kisi.get('odeme_durumu', [])
            if not isinstance(odeme_durumu, list):
                odeme_durumu = []
    
            # --- PEŞİNAT ---
            p_gun = self.secilen_kisi.get('pesinat_gun', 1)
            p_ay = self.secilen_kisi.get('pesinat_ay', 1)
            p_yil = self.secilen_kisi.get('pesinat_yil', 25)
            pesinat_tarih = f"{p_gun}.{p_ay}.{p_yil}"
            pesinat_aciklama = "peşinat"
            
            pesinat_tutar = 0
            try:
                if 'pesinat_tutar' in self.secilen_kisi:
                    pesinat_tutar = int(float(self.secilen_kisi['pesinat_tutar']))
                elif 'pesinat' in self.secilen_kisi:
                    pesinat_tutar = int(float(self.secilen_kisi['pesinat']))
            except:
                pesinat_tutar = 0
            
            toplam_odenen_pesinat = 0
            for o in odeme_durumu:
                if o.get('aciklama') == "peşinat":
                    try:
                        toplam_odenen_pesinat += int(float(o.get('odenen', 0)))
                    except:
                        pass
            
            gercek_pesinat_tutar = pesinat_tutar
            for o in odeme_durumu:
                if o.get('aciklama') == "peşinat" and o.get('tarih') == pesinat_tarih and o.get('tip') == 'ana':
                    gercek_pesinat_tutar = int(float(o.get('orijinal_tutar', pesinat_tutar)))
                    break
    
            toplam_odenecek += gercek_pesinat_tutar
            toplam_odenen += toplam_odenen_pesinat
            
            row_layout = FloatLayout(size_hint_y=None, height=90)
            self.create_odeme_row(row_layout, pesinat_tarih, "peşinat", "0", str(gercek_pesinat_tutar), str(gercek_pesinat_tutar - toplam_odenen_pesinat), 0, None)
            ayirac_ekle(row_layout)
            content_layout.add_widget(row_layout)
    
            for odeme in odeme_durumu:
                if odeme.get('aciklama') == pesinat_aciklama and int(float(odeme.get('odenen', 0))) > 0:
                    row_layout_alt = FloatLayout(size_hint_y=None, height=70)
                    self.create_odeme_alt_satir(
                        row_layout_alt, odeme['tarih'], odeme['aciklama'],
                        str(int(float(odeme['odenen']))), "0", "0", 0, odeme
                    )
                    ayirac_kaldir(row_layout)
                    ayirac_ekle(row_layout_alt)
                    content_layout.add_widget(row_layout_alt)

            # --- TAKSİTLER ---
            taksit_listesi = []
            
            islenen_aciklamalar = set()
            for o in odeme_durumu:
                if o.get('tip') == 'ana' and o.get('aciklama', '').startswith('taksit'):
                    if not o.get('is_deleted'):
                        taksit_listesi.append({
                            'tarih': o.get('tarih'),
                            'aciklama': o.get('aciklama'),
                            'tutar': int(float(o.get('orijinal_tutar', 0)))
                        })
                    islenen_aciklamalar.add(o.get('aciklama'))
        
            b_ay = int(self.secilen_kisi.get('taksit_baslangic_ay', 1))
            b_yil = int(self.secilen_kisi.get('taksit_baslangic_yil', 25))
            bt_ay = int(self.secilen_kisi.get('taksit_bitis_ay', 12))
            bt_yil = int(self.secilen_kisi.get('taksit_bitis_yil', 25))
            t_gun = int(self.secilen_kisi.get('taksit_gun', 1))
            
            t_tutar = 0
            try:
                t_tutar = int(float(self.secilen_kisi.get('taksitleme_tutari', 0)))
                if t_tutar == 0:
                    t_tutar = int(float(self.secilen_kisi.get('hesaplanan_tutar', 0)))
            except: t_tutar = 0
            
            if b_yil == bt_yil: t_sayisi = bt_ay - b_ay + 1
            else: t_sayisi = (12 - b_ay + 1) + (bt_ay) + (bt_yil - b_yil - 1) * 12
            
            curr_ay, curr_yil = b_ay, b_yil
            for i in range(t_sayisi):
                aciklama_str = f"taksit {i+1}"
                if aciklama_str not in islenen_aciklamalar:
                    tarih_str = f"{t_gun:02d}.{curr_ay:02d}.{curr_yil:02d}"
                    taksit_listesi.append({
                        'tarih': tarih_str,
                        'aciklama': aciklama_str,
                        'tutar': t_tutar
                    })
                
                curr_ay += 1
                if curr_ay > 12:
                    curr_ay = 1
                    curr_yil += 1
        
            def tarih_sirala(x):
                try:
                    p = x['tarih'].split('.')
                    gun = p[0].zfill(2)
                    ay = p[1].zfill(2)
                    yil = p[2]
                    if len(yil) == 2: yil = "20" + yil
                    taksit_no = 0
                    if 'taksit' in x['aciklama']:
                        try: taksit_no = int(x['aciklama'].split(' ')[1])
                        except: taksit_no = 999
                    return (yil, ay, gun, taksit_no)
                except: return ("9999", "99", "99", 999)
            
            taksit_listesi.sort(key=tarih_sirala)
        
            for t in taksit_listesi:
                tarih_str = t['tarih']
                aciklama_str = t['aciklama']
                gercek_t_tutar = t['tutar']
                
                t_odenen = 0
                for o in odeme_durumu:
                    if o.get('aciklama') == aciklama_str:
                        try: t_odenen += int(float(o.get('odenen', 0)))
                        except: pass
                
                toplam_odenecek += gercek_t_tutar
                toplam_odenen += t_odenen
                
                row_layout = FloatLayout(size_hint_y=None, height=90)
                self.create_odeme_row(row_layout, tarih_str, aciklama_str, "0", str(gercek_t_tutar), str(gercek_t_tutar - t_odenen), 0, None)
                ayirac_ekle(row_layout)
                content_layout.add_widget(row_layout)
                
                for o in odeme_durumu:
                    if o.get('aciklama') == aciklama_str and int(float(o.get('odenen', 0))) > 0:
                        row_layout_alt = FloatLayout(size_hint_y=None, height=70)
                        self.create_odeme_alt_satir(
                            row_layout_alt, o['tarih'], o['aciklama'],
                            str(int(float(o['odenen']))), "0", "0", 0, o
                        )
                        ayirac_kaldir(row_layout)
                        ayirac_ekle(row_layout_alt)
                        content_layout.add_widget(row_layout_alt)
        except Exception as e:
            error_label = Label(
                text=f"Hata: {str(e)}",
                size_hint=(1, 0.1),
                pos_hint={'x': 0, 'y': 0.5},
                color=self.danger_color,
                font_size='16sp',
                halign='center'
            )
            content_layout.add_widget(error_label)
            
        toplam_kalan = toplam_odenecek - toplam_odenen
        
        toplam_label = Label(
            text='TOPLAM',
            size_hint=(0.18, 0.05),
            pos_hint={'x': 0.05, 'y': 0.11},
            color=self.text_dark,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(toplam_label)
        
        toplam_odenen_label = Label(
            text=str(int(toplam_odenen)),
            size_hint=(0.16, 0.05),
            pos_hint={'x': 0.42, 'y': 0.11},
            color=self.success_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(toplam_odenen_label)
        
        toplam_odenecek_label = Label(
            text=str(int(toplam_odenecek)),
            size_hint=(0.16, 0.05),
            pos_hint={'x': 0.60, 'y': 0.11},
            color=self.danger_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(toplam_odenecek_label)
        
        toplam_kalan_label = Label(
            text=str(int(toplam_kalan)),
            size_hint=(0.18, 0.05),
            pos_hint={'x': 0.77, 'y': 0.11},
            color=self.warning_color,
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(toplam_kalan_label)
    
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.27, 0.07),
            pos_hint={'x': 0.69, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back_to_ara_sonuclari)
        layout.add_widget(btn_geri)
    
        btn_taksit_ekle = RoundedButton(
            text='TAKSİT EKLE',
            size_hint=(0.36, 0.07),
            pos_hint={'x': 0.30, 'y': 0.01},
            background_color=self.success_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_taksit_ekle.bind(on_press=self.taksit_ekle_popup)
        layout.add_widget(btn_taksit_ekle)
    
        btn_kaydet_foto = RoundedButton(
            text='TÜMÜNÜ\\nKAYDET',
            size_hint=(0.20, 0.07),
            pos_hint={'right': 0.98, 'top': 0.99},
            background_color=self.success_color,
            color=self.text_light,
            font_size='12sp',
            bold=True,
            halign='center'
        )
        def capture_all(instance):
            self.capture_scroll_content(content_layout, title_label.text, toplam_odenen, toplam_odenecek, toplam_kalan)
    
        btn_kaydet_foto.bind(on_press=capture_all)
        layout.add_widget(btn_kaydet_foto)
    
        self.main_layout.add_widget(layout)
#***  
    def taksit_ekle_popup(self, instance):
        content = BoxLayout(orientation='vertical', padding=20, spacing=10)
        title = Label(text="Yeni Taksit Ekle", size_hint_y=None, height=90, font_size='16sp', bold=True)
        content.add_widget(title)
    
        tarih_layout = BoxLayout(size_hint_y=None, height=90, spacing=5)
        bugun = datetime.datetime.now()
        gun_spinner = RoundedSpinner(text=f"{bugun.day:02d}", values=[f"{i:02d}" for i in range(1, 32)], size_hint_x=0.3)
        ay_spinner = RoundedSpinner(text=f"{bugun.month:02d}", values=[f"{i:02d}" for i in range(1, 13)], size_hint_x=0.3)
        yil_spinner = RoundedSpinner(text=f"{bugun.year % 100:02d}", values=[f"{i:02d}" for i in range(25, 35)], size_hint_x=0.4)
        tarih_layout.add_widget(gun_spinner)
        tarih_layout.add_widget(ay_spinner)
        tarih_layout.add_widget(yil_spinner)
        content.add_widget(Label(text="Tarih (G/A/Y):", size_hint_y=None, height=90))
        content.add_widget(tarih_layout)
    
        input_tutar = TextInput(
            multiline=False,
            input_type='number',
            hint_text="Taksit Tutarı",
            font_size='20sp',
            size_hint_y=None,
            height=120
        )
        content.add_widget(Label(text="Tutar:", size_hint_y=None, height=90))
        content.add_widget(input_tutar)
    
        button_layout = BoxLayout(size_hint_y=None, height=150, spacing=10)
        btn_onay = RoundedButton(text='Onayla', size_hint_x=0.5)
        btn_vazgec = RoundedButton(text='Vazgeç', size_hint_x=0.5, background_color=self.danger_color)
        button_layout.add_widget(btn_onay)
        button_layout.add_widget(btn_vazgec)
        content.add_widget(button_layout)
    
        popup = Popup(title='Taksit Ekle', content=content, size_hint=(0.8, 0.6), auto_dismiss=False)
    
        def onayla_taksit(instance):
            try:
                tutar = int(input_tutar.text or 0)
                if tutar <= 0:
                    raise ValueError("Tutar 0'dan büyük olmalıdır!")
                
                tarih = f"{gun_spinner.text}.{ay_spinner.text}.{yil_spinner.text}"
                
                odeme_durumu = self.secilen_kisi.get('odeme_durumu', [])
                if not isinstance(odeme_durumu, list):
                    odeme_durumu = []
                
                taksit_sayisi = 0
                for o in odeme_durumu:
                    if o.get('aciklama', '').startswith('taksit'):
                        try:
                            num = int(o.get('aciklama').split(' ')[1])
                            if num > taksit_sayisi:
                                taksit_sayisi = num
                        except:
                            pass
                
                yeni_aciklama = f"taksit {taksit_sayisi + 1}"
                
                yeni_ana_kayit = {
                    "id": datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"),
                    "tarih": tarih,
                    "aciklama": yeni_aciklama,
                    "orijinal_tutar": tutar,
                    "tip": "ana",
                    "tarih_kaydi": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                
                odeme_durumu.append(yeni_ana_kayit)
                
                self.secilen_kisi['odeme_durumu'] = odeme_durumu
                self.kaydet_odeme(None)
                popup.dismiss()
                
                self.main_layout.clear_widgets()
                self.create_odeme_girisi_screen()
                
                success_popup = Popup(title='Başarılı', content=Label(text='Taksit başarıyla eklendi.'), size_hint=(0.6, 0.3))
                success_popup.open()
                
            except Exception as e:
                error_popup = Popup(title='Hata', content=Label(text=str(e)), size_hint=(0.6, 0.3))
                error_popup.open()
    
        def vazgec_taksit(instance):
            popup.dismiss()
    
        btn_onay.bind(on_press=onayla_taksit)
        btn_vazgec.bind(on_press=vazgec_taksit)
        popup.open()

    def create_odeme_row(self, layout, tarih, aciklama, odenen, odenecek, kalan, y_pos, odeme_verisi, alt_cizgili=False):
        try:
            if int(float(odenecek)) == 0 and int(float(kalan)) == 0:
                if aciklama == "peşinat":
                    odenecek = str(int(float(self.secilen_kisi.get('pesinat_tutar', 0))))
                else:
                    _fb_tutar = int(float(self.secilen_kisi.get('taksitleme_tutari', 0)))
                    if _fb_tutar == 0:
                        _fb_tutar = int(float(self.secilen_kisi.get('hesaplanan_tutar', 0)))
                    odenecek = str(_fb_tutar)
                kalan = odenecek
    
            is_odenmemis = (int(float(odenen)) == 0)
        except:
            is_odenmemis = True
        text_color = self.text_dark if is_odenmemis else get_color_from_hex('#666666')
        bold_flag = True if is_odenmemis else False
        tarih_text = f"[u]{tarih}[/u]" if alt_cizgili else tarih
        aciklama_text = f"[u]{aciklama}[/u]" if alt_cizgili else aciklama
    
        tarih_label = Label(
            text=tarih_text,
            size_hint=(0.18, 1),
            pos_hint={'x': 0.05, 'y': 0},
            color=text_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag,
            markup=True
        )
        layout.add_widget(tarih_label)
        aciklama_label = Label(
            text=aciklama_text,
            size_hint=(0.22, 1),
            pos_hint={'x': 0.23, 'y': 0},
            color=text_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag,
            markup=True
        )
        layout.add_widget(aciklama_label)
        
        def on_aciklama_touch_down(instance, touch):
            if instance.collide_point(*touch.pos):
                if aciklama == "peşinat":
                    top_tutar = int(self.secilen_kisi.get('pesinat_tutar', 0))
                else:
                    top_tutar = int(float(self.secilen_kisi.get('taksitleme_tutari', 0)))
                    if top_tutar == 0:
                        top_tutar = int(float(self.secilen_kisi.get('hesaplanan_tutar', 0)))
                self.odeme_girisi_yap(aciklama, tarih, top_tutar, odenen_label, odenecek_label, kalan_label, tarih_label)
                return True
            return False
        aciklama_label.bind(on_touch_down=on_aciklama_touch_down)
        odenen_label = Label(
            text=odenen,
            size_hint=(0.16, 1),
            pos_hint={'x': 0.45, 'y': 0},
            color=self.success_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(odenen_label)
        odenecek_label = Label(
            text=odenecek,
            size_hint=(0.16, 1),
            pos_hint={'x': 0.61, 'y': 0},
            color=self.danger_color,
            font_size='14sp',
            halign='center',
            bold=bold_flag
        )
        layout.add_widget(odenecek_label)
        kalan_label = Label(
            text=kalan,
            size_hint=(0.18, 1),
            pos_hint={'x': 0.77, 'y': 0},
            color=self.warning_color,
            font_size='14sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(kalan_label)
    
        def on_odenecek_touch_down(instance, touch):
            if instance.collide_point(*touch.pos):
                self.duzelt_tek_satir_tutari(aciklama, tarih)
                return True
            return False
        odenecek_label.bind(on_touch_down=on_odenecek_touch_down)
    
    def create_odeme_alt_satir(self, layout, tarih, aciklama, odenen, odenecek, kalan, y_pos, odeme_verisi):
        tarih_label = Label(
            text=tarih,
            size_hint=(0.18, 1),
            pos_hint={'x': 0.05, 'y': 0},
            color=get_color_from_hex('#666666'),
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(tarih_label)
        aciklama_label = Label(
            text=aciklama,
            size_hint=(0.22, 1),
            pos_hint={'x': 0.23, 'y': 0},
            color=get_color_from_hex('#666666'),
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(aciklama_label)
        
        def on_alt_aciklama_touch_down(instance, touch):
            if instance.collide_point(*touch.pos):
                self.show_edit_delete_popup(
                    aciklama, tarih, int(odenen), int(odenecek),
                    odenen_label, odenecek_label, kalan_label, tarih_label,
                    odeme_verisi.get('id')
                )
                return True
            return False
        aciklama_label.bind(on_touch_down=on_alt_aciklama_touch_down)
        odenen_label = Label(
            text=odenen,
            size_hint=(0.16, 1),
            pos_hint={'x': 0.45, 'y': 0},
            color=self.success_color,
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(odenen_label)
        odenecek_label = Label(
            text=odenecek,
            size_hint=(0.16, 1),
            pos_hint={'x': 0.61, 'y': 0},
            color=get_color_from_hex('#999999'),
            font_size='13sp',
            halign='center'
        )
        layout.add_widget(odenecek_label)
        kalan_label = Label(
            text=kalan,
            size_hint=(0.18, 1),
            pos_hint={'x': 0.77, 'y': 0},
            color=self.warning_color,
            font_size='13sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(kalan_label)
    
    def odeme_girisi_yap(self, aciklama, tarih, maksimum_tutar, odenen_label_widget, odenecek_label_widget, kalan_label_widget, tarih_label_widget):
        content = BoxLayout(orientation='vertical', padding=20, spacing=8)
        title = Label(text=f"Ödeme Gir ({aciklama})", size_hint_y=None, height=60, font_size='16sp', bold=True)
        content.add_widget(title)
    
        tarih_layout = BoxLayout(size_hint_y=None, height=80, spacing=5)
        bugun = datetime.datetime.now()
        gun_spinner = RoundedSpinner(text=f"{bugun.day:02d}", values=[f"{i:02d}" for i in range(1,32)], size_hint_x=0.3)
        ay_spinner = RoundedSpinner(text=f"{bugun.month:02d}", values=[f"{i:02d}" for i in range(1,13)], size_hint_x=0.3)
        yil_spinner = RoundedSpinner(text=f"{bugun.year % 100:02d}", values=[f"{i:02d}" for i in range(25,33)], size_hint_x=0.4)
        tarih_layout.add_widget(gun_spinner)
        tarih_layout.add_widget(ay_spinner)
        tarih_layout.add_widget(yil_spinner)
        content.add_widget(Label(text="Tarih (G/A/Y):", size_hint_y=None, height=60))
        content.add_widget(tarih_layout)
    
        input_tutar = TextInput(
            multiline=False,
            input_type='number',
            hint_text="Tutar (negatif olmaz)",
            font_size='56sp'
        )
        content.add_widget(input_tutar)
    
        button_layout = BoxLayout(orientation='horizontal', size_hint_y=None, height=90, spacing=5)
        btn_kaydet_popup = RoundedButton(text='Kaydet', size_hint_x=0.5)
        btn_iptal_popup = RoundedButton(text='İptal', size_hint_x=0.5, background_color=self.danger_color)
        button_layout.add_widget(btn_kaydet_popup)
        button_layout.add_widget(btn_iptal_popup)
        content.add_widget(button_layout)
    
        popup = Popup(title='Ödeme Al', content=content, size_hint=(0.8, 0.45), auto_dismiss=False)
    
        def kaydet_popup(instance):
            try:
                girilen_tutar = int(input_tutar.text or 0)
                if girilen_tutar < 0:
                    raise ValueError("Tutar negatif olamaz!")
                girilen_tarih = f"{gun_spinner.text}.{ay_spinner.text}.{yil_spinner.text}"
    
                yeni_odeme = {
                    "id": datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"),
                    "tarih": girilen_tarih,
                    "aciklama": aciklama,
                    "odenen": girilen_tutar,
                    "tarih_kaydi": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                eski_odemeler = self.secilen_kisi.get('odeme_durumu', [])
                if not isinstance(eski_odemeler, list):
                    eski_odemeler = []
                yeni_odemeler = eski_odemeler + [yeni_odeme]
                self.secilen_kisi['odeme_durumu'] = yeni_odemeler
    
                popup.dismiss()
                self.main_layout.clear_widgets()
                self.create_odeme_girisi_screen()
                self.kaydet_odeme(None)
    
                popup_bilgi = Popup(
                    title='Başarılı',
                    content=Label(text=f'{girilen_tutar} ₺, {girilen_tarih} tarihinde ödendi.'),
                    size_hint=(0.6, 0.3)
                )
                popup_bilgi.open()
            except Exception as e:
                popup_hata = Popup(title='Hata', content=Label(text=str(e)), size_hint=(0.6, 0.3))
                popup_hata.open()
    
        def iptal_popup(instance):
            popup.dismiss()
    
        btn_kaydet_popup.bind(on_press=kaydet_popup)
        btn_iptal_popup.bind(on_press=iptal_popup)
        popup.open()
#*
    def show_edit_delete_popup(self, aciklama, tarih, mevcut_odenen, mevcut_odenecek, odenen_label_widget, odenecek_label_widget, kalan_label_widget, tarih_label_widget, odeme_id):
        orijinal_tutar = None
        for odeme in self.secilen_kisi.get('odeme_durumu', []):
            if odeme.get('aciklama') == aciklama and odeme.get('tarih') == tarih and odeme.get('tip') == 'ana':
                orijinal_tutar = odeme.get('orijinal_tutar')
                break
        if orijinal_tutar is None:
            if aciklama == "peşinat":
                orijinal_tutar = int(self.secilen_kisi.get('pesinat_tutar', 0))
            else:
                orijinal_tutar = int(float(self.secilen_kisi.get('taksitleme_tutari', 0)))
                if orijinal_tutar == 0:
                    orijinal_tutar = int(float(self.secilen_kisi.get('hesaplanan_tutar', 0)))
    
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        title = Label(text=f"{aciklama} Düzenle/Sil", size_hint_y=None, height=80, font_size='16sp', bold=True)
        content.add_widget(title)
    
        tarih_layout = BoxLayout(size_hint_y=None, height=40, spacing=5)
        try:
            gun, ay, yil = tarih.split('.')
            gun = gun.zfill(2)
            ay = ay.zfill(2)
            yil = yil.zfill(2)
        except:
            gun, ay, yil = "01", "01", "25"
        gun_spinner = RoundedSpinner(text=gun, values=[f"{i:02d}" for i in range(1,32)], size_hint_x=0.3)
        ay_spinner = RoundedSpinner(text=ay, values=[f"{i:02d}" for i in range(1,13)], size_hint_x=0.3)
        yil_spinner = RoundedSpinner(text=yil, values=[f"{i:02d}" for i in range(25,33)], size_hint_x=0.4)
        tarih_layout.add_widget(gun_spinner)
        tarih_layout.add_widget(ay_spinner)
        tarih_layout.add_widget(yil_spinner)
        content.add_widget(Label(text="Tarih (G/A/Y):", size_hint_y=None, height=30))
        content.add_widget(tarih_layout)
    
        content.add_widget(Label(text="Açıklama:", size_hint_y=None, height=60, font_size='14sp'))
        aciklama_input = TextInput(text=aciklama, multiline=False, hint_text="taksit 1 / peşinat", font_size='16sp')
        content.add_widget(aciklama_input)
    
        content.add_widget(Label(text="Ödenen Tutar:", size_hint_y=None, height=60, font_size='14sp'))
        odenen_input = TextInput(text=str(mevcut_odenen), multiline=False, input_type='number', hint_text=f"0-{orijinal_tutar}", font_size='50sp')
        content.add_widget(odenen_input)
    
        content.add_widget(Label(text="Ödenecek Tutar:", size_hint_y=None, height=60, font_size='14sp'))
        odenecek_display = Label(text=str(mevcut_odenecek), size_hint_y=None, height=40, color=self.danger_color, font_size='16sp', bold=True)
        content.add_widget(odenecek_display)
    
        button_layout = BoxLayout(size_hint_y=None, height=90, spacing=10)
        btn_duzelt = RoundedButton(text='DÜZELT', size_hint_x=0.33, background_color=self.success_color)
        btn_sil = RoundedButton(text='SİL', size_hint_x=0.33, background_color=self.danger_color)
        btn_vazgec = RoundedButton(text='VAZGEÇ', size_hint_x=0.33, background_color=get_color_from_hex('#95A5A6'))
        button_layout.add_widget(btn_duzelt)
        button_layout.add_widget(btn_sil)
        button_layout.add_widget(btn_vazgec)
        content.add_widget(button_layout)
    
        popup = Popup(title='Düzenle/Sil', content=content, size_hint=(0.9, 0.6), auto_dismiss=False)
    
        def update_odenecek(*args):
            try:
                yeni_odenen = int(odenen_input.text or 0)
                yeni_odenecek = orijinal_tutar - yeni_odenen
                if yeni_odenecek < 0:
                    yeni_odenecek = 0
                    yeni_odenen = orijinal_tutar
                    odenen_input.text = str(yeni_odenen)
                odenecek_display.text = str(yeni_odenecek)
            except ValueError:
                odenecek_display.text = "Hata"
        odenen_input.bind(text=update_odenecek)
        update_odenecek()
    
        def duzelt(instance):
            try:
                yeni_tarih = f"{gun_spinner.text}.{ay_spinner.text}.{yil_spinner.text}"
                yeni_aciklama = aciklama_input.text.strip()
                yeni_odenen = int(odenen_input.text or 0)
                
                # Yeni kalanı hesapla
                yeni_kalan = orijinal_tutar - yeni_odenen
                if yeni_kalan < 0:
                    yeni_kalan = 0
                
                yeni_odemeler = []
                for odeme in self.secilen_kisi.get('odeme_durumu', []):
                    if odeme.get('id') == odeme_id:
                        yeni_odemeler.append({
                            "id": odeme_id,
                            "tarih": yeni_tarih,
                            "aciklama": yeni_aciklama,
                            "odenen": yeni_odenen,
                            "tarih_kaydi": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        })
                    else:
                        yeni_odemeler.append(odeme)
    
                self.secilen_kisi['odeme_durumu'] = yeni_odemeler
                tarih_label_widget.text = yeni_tarih
                odenen_label_widget.text = str(yeni_odenen)
                kalan_label_widget.text = str(yeni_kalan)  # Kalan etiketini güncelle
                
                self.kaydet_odeme(None)
                popup.dismiss()
                
                # Ekranı yenile
                self.main_layout.clear_widgets()
                self.create_odeme_girisi_screen()
                
                popup_bilgi = Popup(title='Başarılı', content=Label(text=f'Düzenleme kaydedildi: {yeni_aciklama} - {yeni_tarih}'), size_hint=(0.6, 0.3))
                popup_bilgi.open()
            except Exception as e:
                popup_hata = Popup(title='Hata', content=Label(text=str(e)), size_hint=(0.6, 0.3))
                popup_hata.open()
    
        def sil(instance):
            yeni_odemeler = [odeme for odeme in self.secilen_kisi.get('odeme_durumu', []) if odeme.get('id') != odeme_id]
            self.secilen_kisi['odeme_durumu'] = yeni_odemeler
            self.kaydet_odeme(None)
            popup.dismiss()
            self.main_layout.clear_widgets()
            self.create_odeme_girisi_screen()
            Popup(title='Başarılı', content=Label(text='Kayıt silindi.'), size_hint=(0.6, 0.3)).open()
    
        def vazgec(instance):
            popup.dismiss()
    
        btn_duzelt.bind(on_press=duzelt)
        btn_sil.bind(on_press=sil)
        btn_vazgec.bind(on_press=vazgec)
        popup.open()
#**    
    def kaydet_odeme(self, instance):
        if not hasattr(self, 'secilen_kisi'):
            return
        
        if not hasattr(self, 'kisi_listesi') or not self.kisi_listesi:
            if os.path.exists(self.data_file):
                try:
                    with open(self.data_file, 'r', encoding='utf-8') as f:
                        self.kisi_listesi = json.load(f)
                except:
                    self.kisi_listesi = []
            else:
                self.kisi_listesi = []
    
        found_in_list = False
        for i, kisi in enumerate(self.kisi_listesi):
            if kisi.get('ad_soyad') == self.secilen_kisi.get('ad_soyad') and \\
               kisi.get('sinif') == self.secilen_kisi.get('sinif') and \\
               kisi.get('grup') == self.secilen_kisi.get('grup'):
                self.kisi_listesi[i] = self.secilen_kisi
                found_in_list = True
                break
        if not found_in_list:
            self.kisi_listesi.append(self.secilen_kisi)
    
        try:
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(self.kisi_listesi, f, ensure_ascii=False, indent=4)
            print(f"BAŞARILI: {self.secilen_kisi.get('ad_soyad')} verisi kaydedildi.")
        except Exception as e:
            print(f"Dosya kaydetme hatası: {e}")
    
    def go_back_to_ara_sonuclari(self, instance):
        self.open_ara(None)

    def open_yedek(self, instance):
        self.main_layout.clear_widgets()
        self.create_yedek_screen()
    
    def create_yedek_screen(self):
        layout = FloatLayout()
        title_label = Label(
            text='AYAR',
            size_hint=(0.8, 0.08),
            pos_hint={'x': 0.1, 'top': 0.98},
            color=self.text_dark,
            bold=True,
            font_size='20sp',
            halign='center'
        )
        layout.add_widget(title_label)
        ayarlar = self.ayarlari_yukle()
        mevcut_aralik = str(ayarlar.get("otomatik_yedekleme_araligi_gun", 1))
        aralik_label = Label(
            text='Otomatik Yedekleme (gün):',
            size_hint=(0.5, 0.05),
            pos_hint={'x': 0.05, 'y': 0.85},
            color=self.text_dark,
            font_size='14sp',
            halign='left'
        )
        layout.add_widget(aralik_label)
        self.aralik_spinner = RoundedSpinner(
            text=mevcut_aralik,
            values=[str(i) for i in range(0, 31)],
            size_hint=(0.2, 0.06),
            pos_hint={'x': 0.65, 'y': 0.85},
            font_size='14sp'
        )
        layout.add_widget(self.aralik_spinner)
        son_yedek_label_metni = "Son Oto.Yedek Tarihi: "
        son_yedek_tarihi_str = ayarlar.get("son_yedekleme_tarihi")
        if son_yedek_tarihi_str:
            try:
                son_yedek_label_metni += datetime.datetime.fromisoformat(son_yedek_tarihi_str).strftime('%d.%m.%Y %H:%M')
            except:
                son_yedek_label_metni += "Okunamadı"
        else:
            son_yedek_label_metni += "Yok"
        son_yedek_info_label = Label(
            text=son_yedek_label_metni,
            size_hint=(0.9, 0.05),
            pos_hint={'x': 0.05, 'y': 0.80},
            color=self.text_dark,
            font_size='12sp',
            halign='left'
        )
        layout.add_widget(son_yedek_info_label)

        btn_yedekle = RoundedButton(
            text='M.YEDEKLE',
            size_hint=(0.35, 0.15),
            pos_hint={'x': 0.1, 'y': 0.60},
            background_color=self.success_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_yedekle.bind(on_press=self.yedekle)
        layout.add_widget(btn_yedekle)
        
        btn_konum = RoundedButton(
            text='YEDEK\\nKONUMU',
            size_hint=(0.35, 0.15),
            pos_hint={'x': 0.60, 'y': 0.40},
            background_color=self.primary_color,
            color=self.text_light,
            font_size='14sp',
            bold=True,
            halign='center'
        )
        btn_konum.bind(on_press=self.set_backup_path)
        layout.add_widget(btn_konum)
        
        btn_otomatik_ayar_kaydet = RoundedButton(
            text='OTOMATİK\\nKAYDET',
            size_hint=(0.35, 0.15),
            pos_hint={'x': 0.1, 'y': 0.20},
            background_color=self.warning_color,
            color=self.text_light,
            font_size='14sp',
            bold=True,
            halign='center'
        )
        btn_otomatik_ayar_kaydet.bind(on_press=self.otomatik_ayar_kaydet)
        layout.add_widget(btn_otomatik_ayar_kaydet)
        
        btn_geri_don = RoundedButton(
            text='YEDEKTEN\\nGERİ DÖN',
            size_hint=(0.35, 0.15),
            pos_hint={'x': 0.60, 'y': 0.60},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri_don.bind(on_press=self.restore_from_backup)
        layout.add_widget(btn_geri_don)
        
        btn_excel = RoundedButton(
            text='EXCEL\\nTÜM LİSTE',
            size_hint=(0.35, 0.15),
            pos_hint={'x': 0.1, 'y': 0.40},
            background_color=self.accent_color,
            color=self.text_light,
            font_size='14sp',
            bold=True,
            halign='center'
        )
        btn_excel.bind(on_press=self.export_to_excel)
        layout.add_widget(btn_excel)
        
        btn_sifirla = RoundedButton(
            text='SIFIRLA',
            size_hint=(0.35, 0.15),
            pos_hint={'x': 0.60, 'y': 0.20},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_sifirla.bind(on_press=self.show_reset_popup)
        layout.add_widget(btn_sifirla)
        
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.35, 0.08),
            pos_hint={'x': 0.60, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        btn_yedek_sil = RoundedButton(
            text='YEDEK SİL (TARİHE GÖRE)',
            size_hint=(0.85, 0.08),
            pos_hint={'x': 0.10, 'y': 0.105},
            background_color=self.warning_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_yedek_sil.bind(on_press=self.show_yedek_sil_popup)
        layout.add_widget(btn_yedek_sil)
        
        btn_hakkinda = RoundedButton(
            text='HAKKINDA',
            size_hint=(0.35, 0.08),
            pos_hint={'x': 0.10, 'y': 0.01},
            background_color=self.accent_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_hakkinda.bind(on_press=self.show_hakkinda_popup)
        layout.add_widget(btn_hakkinda)
        
        self.main_layout.add_widget(layout)

    # ===================== YEDEK SİLME =====================
    def show_yedek_sil_popup(self, instance):
        from kivy.uix.checkbox import CheckBox
        from kivy.uix.gridlayout import GridLayout
        klasor = self.backup_path
        dosyalar = sorted(glob.glob(os.path.join(klasor, 'backup_*.json')), reverse=True)

        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        if not dosyalar:
            content.add_widget(Label(text='Silinecek yedek bulunamadı.', color=self.text_light))
            btn_tamam = RoundedButton(text='TAMAM', size_hint_y=None, height=110,
                                      background_color=self.secondary_color, color=self.text_light, bold=True)
            content.add_widget(btn_tamam)
            popup = Popup(title='Yedek Sil', content=content, size_hint=(0.8, 0.4))
            btn_tamam.bind(on_press=popup.dismiss)
            popup.open()
            return

        content.add_widget(Label(
            text=f'Silinecek yedekleri seçin ({len(dosyalar)} yedek):',
            size_hint_y=None, height=50, color=self.text_light, font_size='15sp'))

        scroll = ScrollView()
        grid = GridLayout(cols=1, spacing=6, size_hint_y=None)
        grid.bind(minimum_height=grid.setter('height'))
        secimler = []  # (checkbox, dosya_yolu)
        for yol in dosyalar:
            ad = os.path.basename(yol)
            try:
                tarih = datetime.datetime.strptime(ad[7:20], '%Y%m%d_%H%M').strftime('%d.%m.%Y  %H:%M')
            except Exception:
                tarih = ad
            try:
                boyut = f"{os.path.getsize(yol) // 1024} kB"
            except Exception:
                boyut = ''
            satir = BoxLayout(orientation='horizontal', size_hint_y=None, height=90, spacing=10)
            cb = CheckBox(size_hint_x=None, width=90)
            lbl = Label(text=f'{tarih}   ({boyut})', color=self.text_light, font_size='16sp',
                        halign='left', valign='middle')
            lbl.bind(size=lambda inst, val: setattr(inst, 'text_size', val))
            satir.add_widget(cb)
            satir.add_widget(lbl)
            grid.add_widget(satir)
            secimler.append((cb, yol))
        scroll.add_widget(grid)
        content.add_widget(scroll)

        butonlar = BoxLayout(size_hint_y=None, height=110, spacing=10)
        btn_hepsi = RoundedButton(text='HEPSİNİ\\nSEÇ', halign='center', background_color=self.warning_color,
                                  color=self.text_light, font_size='14sp', bold=True)
        btn_sil = RoundedButton(text='SİL', background_color=self.danger_color,
                                color=self.text_light, font_size='16sp', bold=True)
        btn_iptal = RoundedButton(text='İPTAL', background_color=self.secondary_color,
                                  color=self.text_light, font_size='16sp', bold=True)
        butonlar.add_widget(btn_hepsi)
        butonlar.add_widget(btn_sil)
        butonlar.add_widget(btn_iptal)
        content.add_widget(butonlar)

        popup = Popup(title='Yedek Sil', content=content, size_hint=(0.95, 0.9), auto_dismiss=False)

        def hepsini_sec(inst):
            hepsi_secili = all(cb.active for cb, _ in secimler)
            for cb, _ in secimler:
                cb.active = not hepsi_secili

        def sil_basildi(inst):
            secili = [yol for cb, yol in secimler if cb.active]
            if not secili:
                p = Popup(title='Bilgi', content=Label(text='Hiç yedek seçilmedi.'), size_hint=(0.7, 0.3))
                p.open()
                return
            onay = BoxLayout(orientation='vertical', padding=12, spacing=15)
            onay.add_widget(Label(text=f'{len(secili)} yedek kalıcı olarak silinsin mi?', color=self.text_light))
            satir2 = BoxLayout(size_hint_y=None, height=110, spacing=10)
            btn_hayir = RoundedButton(text='Hayır', background_color=self.success_color, color=self.text_light, bold=True)
            btn_evet = RoundedButton(text='Evet, SİL', background_color=self.danger_color, color=self.text_light, bold=True)
            satir2.add_widget(btn_hayir)
            satir2.add_widget(btn_evet)
            onay.add_widget(satir2)
            onay_popup = Popup(title='Silme Onayı', content=onay, size_hint=(0.8, 0.35), auto_dismiss=False)

            def evet(i2):
                silinen, hata = 0, 0
                for yol in secili:
                    try:
                        os.remove(yol)
                        silinen += 1
                    except Exception as e:
                        print(f"Yedek silinemedi {yol}: {e}")
                        hata += 1
                onay_popup.dismiss()
                popup.dismiss()
                mesaj = f'{silinen} yedek silindi.'
                if hata:
                    mesaj += f'\\n{hata} yedek silinemedi.'
                Popup(title='Tamamlandı', content=Label(text=mesaj), size_hint=(0.7, 0.3)).open()

            btn_evet.bind(on_press=evet)
            btn_hayir.bind(on_press=onay_popup.dismiss)
            onay_popup.open()

        btn_hepsi.bind(on_press=hepsini_sec)
        btn_sil.bind(on_press=sil_basildi)
        btn_iptal.bind(on_press=popup.dismiss)
        popup.open()
    # ===================== YEDEK SİLME SONU =====================

    def show_reset_popup(self, instance):
        content = BoxLayout(orientation='vertical', padding=12, spacing=62)
        title = Label(text="TÜMÜNÜ SİL!!!?", size_hint_y=None, height=60)
        content.add_widget(title)
        btn_yes = RoundedButton(text='Evet', size_hint_y=None, height=80, background_color=self.danger_color)
        btn_no = RoundedButton(text='Hayır', size_hint_y=None, height=250)
        content.add_widget(btn_yes)
        content.add_widget(btn_no)
        popup = Popup(title='Sıfırlama Onayı', content=content, size_hint=(0.6, 0.4), auto_dismiss=False)
        def on_yes(instance):
            self.reset_all_data()
            popup.dismiss()
        def on_no(instance):
            popup.dismiss()
        btn_yes.bind(on_press=on_yes)
        btn_no.bind(on_press=on_no)
        popup.open()
    
    def reset_all_data(self):
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data_list = json.load(f)
                    if not isinstance(data_list, list):
                        data_list = []
            except Exception as e:
                print(f"Veri okuma hatası: {e}")
                return
            filtered_list = [
                k for k in data_list 
                if k.get('ad_soyad') == 'ÜCRET_VERISI'
            ]
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(filtered_list, f, ensure_ascii=False, indent=4)
            print("Tüm veriler sıfırlandı, sadece ÜCRET_VERISI korundu.")
            popup = Popup(title='Başarılı', content=Label(text='Tüm veriler sıfırlandı.'), size_hint=(0.6, 0.3))
            popup.open()
        else:
            popup = Popup(title='Bilgi', content=Label(text='Veri dosyası bulunamadı.'), size_hint=(0.6, 0.3))
            popup.open()
    
    def yedekle(self, instance):
        self.otomatik_yedekle()
        popup = Popup(title='Başarılı', content=Label(text='Manüel yedekleme tamamlandı.'), size_hint=(0.6, 0.3))
        popup.open()
    
    def set_backup_path(self, instance):
        popup = KlasorSecimPopup(self.set_backup_path_callback)
        popup.open()
    
    def set_backup_path_callback(self, path):
        eski_path = self.backup_path
        os.makedirs(path, exist_ok=True)
        ayarlar = self.ayarlari_yukle()
        ayarlar["backup_path"] = path
        self.ayarlari_kaydet(ayarlar)
        dosyalar = ['ZDhesapYDK.json', 'ayarlar.json']
        for dosya in dosyalar:
            eski_dosya = os.path.join(eski_path, dosya)
            yeni_dosya = os.path.join(path, dosya)
            if os.path.exists(eski_dosya):
                shutil.move(eski_dosya, yeni_dosya)
        self.backup_path = path
        self.data_file = os.path.join(path, 'ZDhesapYDK.json')
        popup = Popup(title='Başarılı', content=Label(text=f"Yedekleme dizini güncellendi:\\n{path}\\n\\nTüm dosyalar taşındı."), size_hint=(0.8, 0.4))
        popup.open()
    
    def otomatik_ayar_kaydet(self, instance):
        try:
            aralik = int(self.aralik_spinner.text)
            ayarlar = self.ayarlari_yukle()
            ayarlar["otomatik_yedekleme_araligi_gun"] = aralik
            self.ayarlari_kaydet(ayarlar)
            popup = Popup(title='Başarılı', content=Label(text=f'Otomatik yedekleme aralığı {aralik} gün olarak kaydedildi.'), size_hint=(0.8, 0.4))
            popup.open()
        except ValueError:
            popup = Popup(title='Hata', content=Label(text='Geçersiz bir değer girdiniz.'), size_hint=(0.6, 0.3))
            popup.open()
    
    def restore_from_backup(self, instance):
        popup = KlasorSecimPopup(self.restore_from_backup_callback)
        popup.open()
    
    def restore_from_backup_callback(self, path):
        try:
            backup_files = glob.glob(os.path.join(path, "backup_*.json"))
            if not backup_files:
                popup = Popup(title='Hata', content=Label(text='Bu klasörde yedek dosyası bulunamadı.'), size_hint=(0.6, 0.3))
                popup.open()
                return
            backup_files.sort(key=os.path.getmtime, reverse=True)
            latest_backup = backup_files[0]
            shutil.copy(latest_backup, self.data_file)
            popup = Popup(title='Başarılı', content=Label(text=f"Yedekten geri yükleme tamamlandı: {os.path.basename(latest_backup)}"), size_hint=(0.8, 0.4))
            popup.open()
        except Exception as e:
            popup = Popup(title='Hata', content=Label(text=f"Geri yükleme sırasında hata oluştu: {e}"), size_hint=(0.8, 0.4))
            popup.open()
    
    def export_to_excel(self, instance):
        try:
            if os.path.exists(self.data_file):
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    data_list = json.load(f)
                    if not isinstance(data_list, list):
                        data_list = []
            else:
                data_list = []
    
            ogrenci_verileri = [k for k in data_list if k.get('ad_soyad') != 'ÜCRET_VERISI']
            df = pd.DataFrame(ogrenci_verileri)
            excel_path = os.path.join(self.backup_path, "ZD_Ogrenci_Listesi.xlsx")
            df.to_excel(excel_path, index=False)
            popup = Popup(title='Başarılı', content=Label(text=f"Excel dosyası oluşturuldu:\\n{excel_path}"), size_hint=(0.8, 0.4))
            popup.open()
        except Exception as e:
            popup = Popup(title='Hata', content=Label(text=f"Excel aktarımı sırasında hata:\\n{e}"), size_hint=(0.8, 0.4))
            popup.open()

    def open_ogrenciler_listesi(self, instance):
        """'Öğrenciler' butonuna basıldığında yeni ekranı oluşturur ve açar."""
        self.main_layout.clear_widgets()
        self.create_ogrenciler_listesi_screen()
    
    def create_ogrenciler_listesi_screen(self):
        """Tüm öğrencileri ve aylık taksitlerini listeleyen ekranı oluşturur."""
        layout = FloatLayout()
    
        kisi_listesi = []
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    kisi_listesi = json.load(f)
                if not isinstance(kisi_listesi, list):
                    kisi_listesi = []
            except Exception:
                kisi_listesi = []
    
        ogrenciler = []
        for k in kisi_listesi:
            if k.get('ad_soyad') == 'ÜCRET_VERISI':
                continue
            _, _, kalan = self._hesapla_kisi_bakiyesi(k)
            if kalan > 0:
                ogrenciler.append(k)
    
        def sinif_grup_anahtari(k):
            sinif = k.get('sinif', '99')
            grup = k.get('grup', '99')
            try:
                sinif_sayi = int(sinif)
            except ValueError:
                sinif_sayi = 99
            return (sinif_sayi, sinif, grup)
    
        ogrenciler.sort(key=sinif_grup_anahtari)
    
        toplam_ogrenci = len(ogrenciler)
        title_label = Label(
            text=f'ÖĞRENCİLER ( {toplam_ogrenci} kişi)',
            size_hint=(0.9, 0.08),
            pos_hint={'x': 0.05, 'top': 0.98},
            color=self.text_dark,
            bold=True,
            font_size='20sp',
            halign='center'
        )
        layout.add_widget(title_label)
    
        headers = ['#', 'Ad Soyad', 'S/G', 'Taksit']
        col_widths = [0.10, 0.45, 0.20, 0.25]
        start_x = 0.01
        current_x = start_x
        for i, header in enumerate(headers):
            label = Label(
                text=header,
                size_hint=(col_widths[i], 0.05),
                pos_hint={'x': current_x, 'y': 0.88},
                color=self.text_dark,
                font_size='16sp',
                bold=True,
                halign='center'
            )
            layout.add_widget(label)
            current_x += col_widths[i]
    
        scroll_view = ScrollView(size_hint=(0.98, 0.75), pos_hint={'x': 0.01, 'y': 0.12})
        content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=10, padding=[10, 10])
        content_layout.bind(minimum_height=content_layout.setter('height'))
        scroll_view.add_widget(content_layout)
        layout.add_widget(scroll_view)

        toplam_aylik_tutar = 0
        for i, ogrenci in enumerate(ogrenciler):
            row = BoxLayout(orientation='horizontal', size_hint_y=None, height=60)
        
            aylik_tutar = ogrenci.get('taksitleme_tutari', 0)
            if not aylik_tutar or aylik_tutar == 0:
                aylik_tutar = ogrenci.get('hesaplanan_tutar', 0)
            toplam_aylik_tutar += aylik_tutar
        
            row.add_widget(Label(text=str(i + 1), size_hint_x=0.10, color=self.text_dark, font_size='14sp'))
            row.add_widget(Label(text=ogrenci.get('ad_soyad', ''), size_hint_x=0.45, color=self.text_dark, font_size='14sp', halign='left'))
            row.add_widget(Label(text=f"{ogrenci.get('sinif', '')}/{ogrenci.get('grup', '')}", size_hint_x=0.20, color=self.text_dark, font_size='14sp'))
            row.add_widget(Label(text=f"{int(aylik_tutar)} ₺", size_hint_x=0.25, color=self.success_color, font_size='14sp', bold=True))
        
            ayirac_ekle(row)
            content_layout.add_widget(row)
        
        aylik_ortalama = toplam_aylik_tutar / toplam_ogrenci if toplam_ogrenci > 0 else 0
        toplam_tutar_label = Label(
            text=f'Aylık Tak.Top: {int(toplam_aylik_tutar)} ₺ | Ay-Ort: {int(aylik_ortalama)} ₺',
            size_hint=(0.9, 0.05),
            pos_hint={'x': 0.05, 'y': 0.07},
            color=(0.8, 0.4, 0.2, 1),
            font_size='16sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(toplam_tutar_label)
        
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.44, 0.07),
            pos_hint={'x': 0.51, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        btn_ss_al = RoundedButton(
            text='SS AL',
            size_hint=(0.44, 0.07),
            pos_hint={'x': 0.05, 'y': 0.01},
            background_color=self.success_color,
            color=self.text_light,
            font_size='15sp',
            bold=True
        )
        def capture_ogrenciler(instance):
            self.capture_scroll_content(content_layout, 'ÖĞRENCİ LİSTESİ', t_odenen=toplam_aylik_tutar, t_odenecek=0, t_kalan=0)
        btn_ss_al.bind(on_press=capture_ogrenciler)
        layout.add_widget(btn_ss_al)
        
        self.main_layout.add_widget(layout)
 
    def open_ayrilan_listesi(self, instance):
        """'Ayrılan' butonuna basıldığında ayrılan öğrenciler ekranını açar."""
        self.main_layout.clear_widgets()
        self.create_ayrilan_listesi_screen()
#**  
    def create_ayrilan_listesi_screen(self):
        """Toplam kalan borcu = 0 olan (ayrılan) öğrencileri listeleyen ekranı oluşturur."""
        layout = FloatLayout()
    
        kisi_listesi = []
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    kisi_listesi = json.load(f)
                if not isinstance(kisi_listesi, list):
                    kisi_listesi = []
            except Exception:
                kisi_listesi = []
    
        ayrilan_ogrenciler = []
        for k in kisi_listesi:
            if k.get('ad_soyad') == 'ÜCRET_VERISI':
                continue
            toplam_odenecek, toplam_odenen, kalan = self._hesapla_kisi_bakiyesi(k)
            if int(kalan) == 0 and toplam_odenecek > 0:
                ayrilan_ogrenciler.append((k, toplam_odenen))
    
        def sinif_grup_anahtari(item):
            k = item[0]
            sinif = k.get('sinif', '99')
            grup = k.get('grup', '99')
            try:
                sinif_sayi = int(sinif)
            except ValueError:
                sinif_sayi = 99
            try:
                grup_sayi = int(grup)
            except ValueError:
                grup_sayi = 99
            return (sinif_sayi, sinif, grup_sayi, grup)
    
        ayrilan_ogrenciler.sort(key=sinif_grup_anahtari)
    
        toplam_kisi = len(ayrilan_ogrenciler)
    
        title_label = Label(
            text=f'AYRILAN ÖĞRENCİLER ({toplam_kisi} kişi)',
            size_hint=(0.9, 0.08),
            pos_hint={'x': 0.05, 'top': 0.98},
            color=self.danger_color,
            bold=True,
            font_size='18sp',
            halign='center'
        )
        layout.add_widget(title_label)
    
        headers = ['#', 'Ad Soyad', 'S/G', 'Top. Ödenen']
        col_widths = [0.08, 0.46, 0.16, 0.28]
        start_x = 0.01
        current_x = start_x
        for i, header in enumerate(headers):
            label = Label(
                text=header,
                size_hint=(col_widths[i], 0.05),
                pos_hint={'x': current_x, 'y': 0.88},
                color=self.text_dark,
                font_size='15sp',
                bold=True,
                halign='center'
            )
            layout.add_widget(label)
            current_x += col_widths[i]
    
        scroll_view = ScrollView(size_hint=(0.98, 0.73), pos_hint={'x': 0.01, 'y': 0.14})
        content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=8, padding=[5, 5])
        content_layout.bind(minimum_height=content_layout.setter('height'))
        scroll_view.add_widget(content_layout)
        layout.add_widget(scroll_view)
    
        toplam_odenen_genel = 0
        for i, (ogrenci, odenen_toplam) in enumerate(ayrilan_ogrenciler):
            row = BoxLayout(orientation='horizontal', size_hint_y=None, height=55)
            toplam_odenen_genel += odenen_toplam
    
            row.add_widget(Label(text=str(i + 1), size_hint_x=0.08, color=self.text_dark, font_size='14sp', halign='center'))
            row.add_widget(Label(text=ogrenci.get('ad_soyad', ''), size_hint_x=0.46, color=self.danger_color, font_size='14sp', halign='left', bold=True))
            row.add_widget(Label(text=f"{ogrenci.get('sinif', '')}/{ogrenci.get('grup', '')}", size_hint_x=0.18, color=self.text_dark, font_size='14sp', halign='center'))
            row.add_widget(Label(text=f"{int(odenen_toplam)} ₺", size_hint_x=0.28, color=self.success_color, font_size='14sp', bold=True, halign='center'))
    
            ayirac_ekle(row)
            content_layout.add_widget(row)
    
        toplam_label = Label(
            text=f'TOPLAM Ödenen Taksitler: {int(toplam_odenen_genel)} ₺',
            size_hint=(0.9, 0.05),
            pos_hint={'x': 0.05, 'y': 0.08},
            color=(0.8, 0.4, 0.2, 1),
            font_size='15sp',
            bold=True,
            halign='center'
        )
        layout.add_widget(toplam_label)
    
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.9, 0.07),
            pos_hint={'x': 0.05, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='16sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
    
        self.main_layout.add_widget(layout)
#***
    def open_mod_listesi(self, instance):
        """'Mod' butonuna basıldığında mod listesi ekranını açar."""
        self.main_layout.clear_widgets()
        self.create_mod_listesi_screen()

    def create_mod_listesi_screen(self):
        """Mod listesi ekranını oluşturur - tüm öğrencilerin mod bilgilerini listeler."""
        layout = FloatLayout()
    
        # Veri dosyasını oku
        kisi_listesi = []
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    kisi_listesi = json.load(f)
                if not isinstance(kisi_listesi, list):
                    kisi_listesi = []
            except Exception:
                kisi_listesi = []
    
        # ÜCRET_VERISI hariç tüm öğrencileri al
        self.mod_kisi_listesi = [
            k for k in kisi_listesi 
            if k.get('ad_soyad') != 'ÜCRET_VERISI'
        ]
    
        # Sınıf sırasına göre sırala
        def sinif_sirala(k):
            sinif = k.get('sinif', '99')
            try:
                sinif_sayi = int(sinif)
            except ValueError:
                sinif_sayi = 99
            grup = k.get('grup', '99')
            try:
                grup_sayi = int(grup)
            except ValueError:
                grup_sayi = 99
            return (sinif_sayi, sinif, grup_sayi, grup)
        
        self.mod_kisi_listesi.sort(key=sinif_sirala)
        self.mod_ayrilan_gizle = False
    
        toplam_kisi = len(self.mod_kisi_listesi)
    
        # Başlık
        title_label = Label(
            text=f'MOD LİSTESİ (Toplam: {toplam_kisi} öğrenci)',
            size_hint=(0.9, 0.08),
            pos_hint={'x': 0.05, 'top': 0.98},
            color=self.text_dark,
            bold=True,
            font_size='20sp',
            halign='center'
        )
        layout.add_widget(title_label)
    
        # ARAMA KUTUSU
        self.mod_arama_input = TextInput(
            multiline=False,
            size_hint=(0.9, 0.05),
            pos_hint={'x': 0.05, 'y': 0.86},
            hint_text='S,P,E,T,s,p,e,t,standart,performans,elite,tüm koç',
            font_size='14sp',
            halign='left'
        )
        self.mod_arama_input.bind(text=self.filtrele_mod_listesi)
        layout.add_widget(self.mod_arama_input)
    
        # === TÜM İÇERİK TEK BİR ScrollView İÇİNDE ===
        scroll_view = ScrollView(size_hint=(0.98, 0.75), pos_hint={'x': 0.01, 'y': 0.12})
        
        # Ana container (başlıklar + listeyi içerecek)
        self.mod_main_container = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        self.mod_main_container.bind(minimum_height=self.mod_main_container.setter('height'))
        
        # === SÜTUN BAŞLIKLARI ===
        header_row = BoxLayout(size_hint_y=None, height=50, spacing=5)
        
        # Arka plan rengi
        with header_row.canvas.before:
            Color(0.85, 0.85, 0.85, 1)
            self.header_bg_rect = Rectangle(size=header_row.size, pos=header_row.pos)
        
        def update_header_bg(instance, value):
            if hasattr(self, 'header_bg_rect'):
                self.header_bg_rect.pos = instance.pos
                self.header_bg_rect.size = instance.size
        header_row.bind(pos=update_header_bg, size=update_header_bg)
        
        headers = ['#', 'Ad Soyad', 'Sınıf', 'Grup', 'Mod', 'Başlama']
        genislikler = [0.08, 0.40, 0.12, 0.10, 0.13, 0.17]  # TOPLAM = 1.0
        
        for i, (header, genislik) in enumerate(zip(headers, genislikler)):
            lbl = Label(
                text=header,
                size_hint_x=genislik,
                color=self.text_dark,
                font_size='13sp',
                bold=True,
                halign='center',
                valign='middle'
            )
            lbl.bind(size=lbl.setter('text_size'))
            header_row.add_widget(lbl)
        
        self.mod_main_container.add_widget(header_row)
        
        # === LİSTE İÇERİĞİ ===
        self.mod_content_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=3)
        self.mod_content_layout.bind(minimum_height=self.mod_content_layout.setter('height'))
        
        self.mod_main_container.add_widget(self.mod_content_layout)
        
        scroll_view.add_widget(self.mod_main_container)
        layout.add_widget(scroll_view)
    
        # BUTONLAR
        btn_ss_al = RoundedButton(
            text='SS AL',
            size_hint=(0.29, 0.07),
            pos_hint={'x': 0.03, 'y': 0.01},
            background_color=self.success_color,
            color=self.text_light,
            font_size='15sp',
            bold=True
        )
        btn_ss_al.bind(on_press=self.capture_mod_listesi_ss)
        layout.add_widget(btn_ss_al)

        self.btn_ayrilan_gizle = RoundedButton(
            text='AYRILAN\\nGİZLE',
            size_hint=(0.34, 0.07),
            pos_hint={'x': 0.33, 'y': 0.01},
            background_color=self.warning_color,
            color=self.text_light,
            font_size='14sp',
            bold=True,
            halign='center'
        )
        self.btn_ayrilan_gizle.bind(on_press=self.toggle_ayrilan_gizle)
        layout.add_widget(self.btn_ayrilan_gizle)

        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.29, 0.07),
            pos_hint={'x': 0.68, 'y': 0.01},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='15sp',
            bold=True
        )
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)

        self.main_layout.add_widget(layout)
    
        # Başlangıçta tüm listeyi göster
        self.filtrele_mod_listesi(None, "")

    def toggle_ayrilan_gizle(self, instance):
        """Borcu biten (ayrılan) öğrencileri gizler / tekrar gösterir."""
        self.mod_ayrilan_gizle = not getattr(self, 'mod_ayrilan_gizle', False)
        self.btn_ayrilan_gizle.text = 'AYRILAN\\nGÖSTER' if self.mod_ayrilan_gizle else 'AYRILAN\\nGİZLE'
        self.filtrele_mod_listesi(None, self.mod_arama_input.text)

    def filtrele_mod_listesi(self, instance, value):
        """Mod listesinde arama yapar (S,P,E,T veya mod isimleri ile)."""
        self.mod_content_layout.clear_widgets()
        
        arama_terimi = tr_lower(value).strip()
        
        kaynak = self.mod_kisi_listesi
        if getattr(self, 'mod_ayrilan_gizle', False):
            def ayrilan_mi(k):
                try:
                    t_odenecek, t_odenen, kalan = self._hesapla_kisi_bakiyesi(k)
                    return int(kalan) == 0 and t_odenecek > 0
                except Exception:
                    return False
            kaynak = [k for k in kaynak if not ayrilan_mi(k)]
        
        if not arama_terimi:
            filtrelenmis = kaynak[:]
        else:
            mod_esle = {
                's': 'standart',
                'p': 'performans', 
                'e': 'elite',
                't': 'tüm koç'
            }
            aranan_mod = mod_esle.get(arama_terimi, arama_terimi)
            filtrelenmis = [
                k for k in kaynak
                if aranan_mod in tr_lower(k.get('mod', ''))
            ]
        
        # SÜTUN GENİŞLİKLERİ (header ile aynı)
        genislikler = [0.08, 0.44, 0.12, 0.10, 0.13, 0.13]
        
        for i, kisi in enumerate(filtrelenmis):
            row = BoxLayout(orientation='horizontal', size_hint_y=None, height=40, spacing=2)
            
            mod_text = kisi.get('mod', 'standart')
            mod_kisaltma = {
                'standart': 'S',
                'performans': 'P',
                'elite': 'E',
                'tüm koç': 'T'
            }.get(mod_text, mod_text[:1].upper())
            
            baslama_text = kisi.get('baslama', 'N')
            
            # Zebra deseni (arka plan)
            if i % 2 == 1:
                with row.canvas.before:
                    Color(0.96, 0.96, 0.96, 1)
                    rect = Rectangle(size=row.size, pos=row.pos)
                row.bind(pos=lambda inst, pos: setattr(inst.canvas.before.children[-1], 'pos', pos) if inst.canvas.before.children else None,
                        size=lambda inst, size: setattr(inst.canvas.before.children[-1], 'size', size) if inst.canvas.before.children else None)
            
            # # sütunu
            lbl_no = Label(text=str(i + 1), size_hint_x=genislikler[0], color=self.text_dark, font_size='12sp', halign='center', valign='middle')
            lbl_no.bind(size=lbl_no.setter('text_size'))
            row.add_widget(lbl_no)
            
            # Ad Soyad sütunu
            lbl_ad = Label(text=kisi.get('ad_soyad', ''), size_hint_x=genislikler[1], color=self.text_dark, font_size='12sp', halign='left', valign='middle')
            lbl_ad.bind(size=lbl_ad.setter('text_size'))
            row.add_widget(lbl_ad)
            
            # Sınıf sütunu
            lbl_sinif = Label(text=kisi.get('sinif', ''), size_hint_x=genislikler[2], color=self.text_dark, font_size='12sp', halign='center', valign='middle')
            lbl_sinif.bind(size=lbl_sinif.setter('text_size'))
            row.add_widget(lbl_sinif)
            
            # Grup sütunu
            lbl_grup = Label(text=kisi.get('grup', ''), size_hint_x=genislikler[3], color=self.text_dark, font_size='12sp', halign='center', valign='middle')
            lbl_grup.bind(size=lbl_grup.setter('text_size'))
            row.add_widget(lbl_grup)
            
            # Mod sütunu
            lbl_mod = Label(text=mod_kisaltma, size_hint_x=genislikler[4], color=self.accent_color if mod_text != 'standart' else self.text_dark, font_size='13sp', bold=(mod_text != 'standart'), halign='center', valign='middle')
            lbl_mod.bind(size=lbl_mod.setter('text_size'))
            row.add_widget(lbl_mod)
            
            # Başlama sütunu
            lbl_baslama = Label(text=baslama_text, size_hint_x=genislikler[5], color=self.warning_color if baslama_text != 'N' else self.text_dark, font_size='12sp', bold=(baslama_text != 'N'), halign='center', valign='middle')
            lbl_baslama.bind(size=lbl_baslama.setter('text_size'))
            row.add_widget(lbl_baslama)
            
            ayirac_ekle(row)
            self.mod_content_layout.add_widget(row)
        
        if not filtrelenmis and arama_terimi:
            empty_row = BoxLayout(orientation='horizontal', size_hint_y=None, height=60)
            empty_row.add_widget(Label(
                text=f'"{value}" için kayıt bulunamadı.',
                size_hint_x=1,
                color=self.danger_color,
                font_size='14sp',
                halign='center',
                valign='middle'
            ))
            self.mod_content_layout.add_widget(empty_row)
#*  
    def capture_mod_listesi_ss(self, instance):
        """Mod listesi ekran görüntüsü - Ödeme al'daki gibi export_to_png ile"""
        try:
            from kivy.graphics import Color, Rectangle
            
            # İçerik layout'unu bul
            if not hasattr(self, 'mod_main_container'):
                raise Exception("Mod listesi içeriği bulunamadı!")
            
            content_widget = self.mod_main_container
            
            # Layout boyutlarını güncelle
            content_widget.do_layout()
            
            # BEYAZ ARKA PLAN EKLE (zorunlu)
            with content_widget.canvas.before:
                Color(1, 1, 1, 1)
                bg_rect = Rectangle(size=content_widget.size, pos=content_widget.pos)
            
            def update_bg(instance, value):
                if content_widget.canvas.before.children:
                    content_widget.canvas.before.children[-1].pos = instance.pos
                    content_widget.canvas.before.children[-1].size = instance.size
            content_widget.bind(pos=update_bg, size=update_bg)
            
            # Kayıt klasörü
            mod_klasoru = os.path.join(self.backup_path, "modlar")
            if not os.path.exists(mod_klasoru):
                os.makedirs(mod_klasoru, exist_ok=True)
            
            # Dosya adı
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M')
            filename = f"mod_listesi_{timestamp}.png"
            save_path = os.path.join(mod_klasoru, filename)
            
            # PNG OLARAK KAYDET (ödeme al'da çalışan yöntem)
            content_widget.export_to_png(save_path)
            
            # Geçici arka planı temizle
            content_widget.unbind(pos=update_bg, size=update_bg)
            content_widget.canvas.before.clear()
            
            # Android medya taraması
            if platform == 'android':
                try:
                    from jnius import autoclass
                    PythonActivity = autoclass('org.kivy.android.PythonActivity')
                    Intent = autoclass('android.content.Intent')
                    Uri = autoclass('android.net.Uri')
                    File = autoclass('java.io.File')
                    file = File(save_path)
                    intent = Intent(Intent.ACTION_MEDIA_SCANNER_SCAN_FILE)
                    intent.setData(Uri.fromFile(file))
                    PythonActivity.mActivity.sendBroadcast(intent)
                except:
                    pass
            
            popup = Popup(
                title='BAŞARILI',
                content=Label(text=f"Dosya kaydedildi:\\n{filename}\\n\\nKonum: {mod_klasoru}", halign='center'),
                size_hint=(0.9, 0.5)
            )
            popup.open()
            
        except Exception as e:
            import traceback
            print(traceback.format_exc())
            popup = Popup(title='HATA', content=Label(text=f"SS alınamadı:\\n{str(e)}"), size_hint=(0.8, 0.4))
            popup.open()
#**
    def is_valid_date_format(self, date_str):
        if len(date_str) != 8:
            return False
        if date_str[2] != '.' or date_str[5] != '.':
            return False
        day = date_str[0:2]
        month = date_str[3:5]
        year = date_str[6:8]
        if not (day.isdigit() and month.isdigit() and year.isdigit()):
            return False
        day = int(day)
        month = int(month)
        year = int(year)
        if not (1 <= day <= 31 and 1 <= month <= 12 and 0 <= year <= 99):
            return False
        return True
    

    
    def duzelt_ana_satir_tutari(self, aciklama_turu):
        content = BoxLayout(orientation='vertical', padding=20, spacing=10)
        title = Label(text=f"{aciklama_turu} Tutarını Düzenle", size_hint_y=None, height=40, font_size='16sp', bold=True)
        content.add_widget(title)
    
        if aciklama_turu == "peşinat":
            mevcut_tutar = self.secilen_kisi.get('pesinat_tutar', 0)
        else:
            mevcut_tutar = int(float(self.secilen_kisi.get('taksitleme_tutari', 0)))
            if mevcut_tutar == 0:
                mevcut_tutar = int(float(self.secilen_kisi.get('hesaplanan_tutar', 0)))
    
        input_tutar = TextInput(
            text=str(mevcut_tutar),
            multiline=False,
            input_type='number',
            hint_text="Yeni tutar",
            font_size='16sp'
        )
        content.add_widget(input_tutar)
    
        button_layout = BoxLayout(size_hint_y=None, height=50, spacing=10)
        btn_kaydet = RoundedButton(text='Düzenle', size_hint_x=0.5)
        btn_vazgec = RoundedButton(text='Vazgeç', size_hint_x=0.5, background_color=self.danger_color)
        button_layout.add_widget(btn_kaydet)
        button_layout.add_widget(btn_vazgec)
        content.add_widget(button_layout)
    
        popup = Popup(title='Tutar Düzenle', content=content, size_hint=(0.7, 0.55), auto_dismiss=False)
    
        def kaydet_tutar(instance):
            try:
                yeni_tutar = int(input_tutar.text or 0)
                if yeni_tutar < 0:
                    raise ValueError("Tutar negatif olamaz!")
                if aciklama_turu == "peşinat":
                    self.secilen_kisi['pesinat_tutar'] = yeni_tutar
                else:
                    self.secilen_kisi['taksitleme_tutari'] = yeni_tutar
                self.kaydet_odeme(None)
                self.main_layout.clear_widgets()
                self.create_odeme_girisi_screen()
                popup.dismiss()
            except Exception as e:
                hata = Popup(title='Hata', content=Label(text=str(e)), size_hint=(0.6, 0.3))
                hata.open()
    
        def vazgec(instance):
            popup.dismiss()
    
        btn_kaydet.bind(on_press=kaydet_tutar)
        btn_vazgec.bind(on_press=vazgec)
        popup.open()


    def open_foto_galeri(self, instance):
        self.main_layout.clear_widgets()
        layout = FloatLayout()
        
        title_label = Label(
            text='FOTOĞRAF GALERİSİ',
            size_hint=(0.8, 0.08),
            pos_hint={'x': 0.1, 'top': 0.98},
            color=self.text_dark,
            bold=True,
            font_size='20sp',
            halign='center'
        )
        layout.add_widget(title_label)
        
        btn_odeme_fotolar = RoundedButton(
            text='ÖDEMELER',
            size_hint=(0.4, 0.15),
            pos_hint={'x': 0.05, 'y': 0.6},
            background_color=self.primary_color,
            color=self.text_light,
            font_size='18sp',
            bold=True
        )
        btn_odeme_fotolar.bind(on_release=lambda x: self.listele_fotolar("ödemeler"))
        layout.add_widget(btn_odeme_fotolar)
        
        btn_mod_fotolar = RoundedButton(
            text='MODLAR',
            size_hint=(0.4, 0.15),
            pos_hint={'x': 0.55, 'y': 0.6},
            background_color=self.accent_color,
            color=self.text_light,
            font_size='18sp',
            bold=True
        )
        btn_mod_fotolar.bind(on_release=lambda x: self.listele_fotolar("modlar"))
        layout.add_widget(btn_mod_fotolar)
        
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.9, 0.08),
            pos_hint={'x': 0.05, 'y': 0.1},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='18sp',
            bold=True
        )
        btn_geri.bind(on_release=lambda x: self.create_main_screen())
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)

    def listele_fotolar(self, klasor_adi, arama_metni=""):
        self.main_layout.clear_widgets()
        layout = FloatLayout()
        
        # Başlık
        title_label = Label(
            text=f'{klasor_adi.upper()} FOTOĞRAFLARI',
            size_hint=(0.8, 0.08),
            pos_hint={'x': 0.1, 'top': 0.98},
            color=self.text_dark,
            bold=True,
            font_size='20sp',
            halign='center'
        )
        layout.add_widget(title_label)
        
        # Arama Kutusu (TextInput)
        search_input = TextInput(
            text=arama_metni,
            hint_text='Kişi Ara...',
            size_hint=(0.9, 0.07),
            pos_hint={'x': 0.05, 'top': 0.90},
            multiline=False,
            font_size='16sp',
            background_color=[1, 1, 1, 1],
            foreground_color=[0, 0, 0, 1],
            padding=[10, 10]
        )
        # Her harf yazıldığında listeyi güncelle
        search_input.bind(text=lambda instance, value: self.filtrele_fotolar(klasor_adi, value))
        layout.add_widget(search_input)
        
        # ScrollView ve Grid
        scroll = ScrollView(size_hint=(0.9, 0.65), pos_hint={'x': 0.05, 'y': 0.15})
        grid = BoxLayout(orientation='vertical', size_hint_y=None, spacing=10, padding=10)
        grid.bind(minimum_height=grid.setter('height'))
        
        path = os.path.join(self.backup_path, klasor_adi)
        if os.path.exists(path):
            import glob
            # Dosyaları önce isme (A-Z), sonra tarihe göre sırala
            # Dosya isimleri formatı: Odeme_Kisi_Adi_YilAyGun_SaatDakika.png veya mod_listesi_YilAyGun_SaatDakika.png
            files = sorted(glob.glob(os.path.join(path, "*.png")), key=lambda x: (os.path.basename(x).lower(), os.path.getmtime(x)))
            
            # Filtreleme mantığı
            bulundu = False
            for f in files:
                fname = os.path.basename(f)
                # Arama metni boşsa veya dosya adında geçiyorsa göster
                if not arama_metni or tr_lower(arama_metni) in tr_lower(fname):
                    bulundu = True
                    btn = RoundedButton(
                        text=fname,
                        size_hint_y=None,
                        height=100,
                        background_color=self.secondary_color,
                        color=self.text_light
                    )
                    
                    # Tıklama durumunu takip etmek için değişkenler
                    btn.long_press_triggered = False
                    btn.long_press_event = None
                    
                    def on_btn_touch_down(instance, touch, p=f, k=klasor_adi, b=btn):
                        if instance.collide_point(*touch.pos):
                            b.long_press_triggered = False
                            # Uzun tıklama tetiklendiğinde bayrağı işaretle
                            def trigger_long_press(dt):
                                b.long_press_triggered = True
                                self.silme_onayi_popup(p, k)
                            
                            b.long_press_event = Clock.schedule_once(trigger_long_press, 1.0)
                            return True
                        return False

                    def on_btn_touch_up(instance, touch, p=f, k=klasor_adi, b=btn):
                        if instance.collide_point(*touch.pos):
                            if b.long_press_event:
                                Clock.unschedule(b.long_press_event)
                                b.long_press_event = None
                            
                            # Eğer uzun tıklama tetiklenmediyse normal tıklama (görüntüleme) yap
                            if not b.long_press_triggered:
                                self.goster_foto(p, k)
                            
                            return True
                        return False

                    btn.bind(on_touch_down=on_btn_touch_down, on_touch_up=on_btn_touch_up)
                    # on_press'i iptal ediyoruz çünkü touch_up içinde manuel kontrol ediyoruz
                    grid.add_widget(btn)
            
            if not bulundu:
                grid.add_widget(Label(text="Eşleşen kayıt bulunamadı", color=self.text_dark, size_hint_y=None, height=100))
        else:
            grid.add_widget(Label(text="Henüz fotoğraf yok", color=self.text_dark, size_hint_y=None, height=100))
            
        scroll.add_widget(grid)
        layout.add_widget(scroll)
        
        # Geri Butonu
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.9, 0.07),
            pos_hint={'x': 0.05, 'y': 0.05},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='18sp',
            bold=True
        )
        btn_geri.bind(on_release=lambda x: self.open_foto_galeri(None))
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)

    def filtrele_fotolar(self, klasor_adi, value):
        self.listele_fotolar(klasor_adi, value)

    def silme_onayi_popup(self, path, klasor_adi):
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        fname = os.path.basename(path)
        content.add_widget(Label(text=f"Bu fotoğrafı silmek istediğinize\\nemin misiniz?\\n\\n{fname}", halign='center'))
        
        btn_layout = BoxLayout(size_hint_y=None, height=110, spacing=10)
        btn_evet = RoundedButton(text='SİL', background_color=self.danger_color)
        btn_hayir = RoundedButton(text='İPTAL', background_color=self.secondary_color)
        
        btn_layout.add_widget(btn_evet)
        btn_layout.add_widget(btn_hayir)
        content.add_widget(btn_layout)
        
        popup = Popup(title='Fotoğraf Sil', content=content, size_hint=(0.8, 0.4))
        
        def sil(instance):
            try:
                if os.path.exists(path):
                    os.remove(path)
                popup.dismiss()
                self.listele_fotolar(klasor_adi)
            except Exception as e:
                hata = Popup(title='Hata', content=Label(text=str(e)), size_hint=(0.7, 0.3))
                hata.open()
                
        btn_evet.bind(on_press=sil)
        btn_hayir.bind(on_press=popup.dismiss)
        popup.open()

    def goster_foto(self, path, klasor_adi):
        from kivy.uix.image import Image
        self.main_layout.clear_widgets()
        layout = FloatLayout()
        
        img = Image(source=path, size_hint=(0.9, 0.7), pos_hint={'x': 0.05, 'y': 0.25}, allow_stretch=True)
        layout.add_widget(img)
        
        btn_whatsapp = RoundedButton(
            text='WHATSAPP GÖNDER',
            size_hint=(0.4, 0.1),
            pos_hint={'x': 0.05, 'y': 0.15},
            background_color=self.success_color,
            color=self.text_light,
            font_size='14sp',
            bold=True
        )
        btn_whatsapp.bind(on_release=lambda x: self.whatsapp_paylas_v3(path))
        layout.add_widget(btn_whatsapp)
        
        btn_geri = RoundedButton(
            text='GERİ',
            size_hint=(0.4, 0.1),
            pos_hint={'x': 0.55, 'y': 0.15},
            background_color=self.danger_color,
            color=self.text_light,
            font_size='14sp',
            bold=True
        )
        btn_geri.bind(on_release=lambda x: self.listele_fotolar(klasor_adi))
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)

    def whatsapp_paylas_v3(self, image_path):
        if platform == 'android':
            try:
                from jnius import autoclass, cast
                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                Intent = autoclass('android.content.Intent')
                Uri = autoclass('android.net.Uri')
                File = autoclass('java.io.File')
                Parcelable = autoclass('android.os.Parcelable')
                StrictMode = autoclass('android.os.StrictMode')
                VmPolicyBuilder = autoclass('android.os.StrictMode$VmPolicy$Builder')
                
                policy = VmPolicyBuilder().build()
                StrictMode.setVmPolicy(policy)
                
                file_obj = File(image_path)
                if not file_obj.exists():
                    p = Popup(title='Hata', content=Label(text="Dosya bulunamadı!"), size_hint=(0.8, 0.4))
                    p.open()
                    return

                uri = Uri.fromFile(file_obj)
                intent = Intent(Intent.ACTION_SEND)
                intent.setType("image/png")
                intent.putExtra(Intent.EXTRA_STREAM, cast(Parcelable, uri))
                intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                intent.setPackage("com.whatsapp")
                
                try:
                    PythonActivity.mActivity.startActivity(intent)
                except Exception:
                    intent.setPackage(None)
                    String = autoclass('java.lang.String')
                    CharSequence = autoclass('java.lang.CharSequence')
                    title = cast(CharSequence, String("Fotoğrafı Paylaş"))
                    chooser = Intent.createChooser(intent, title)
                    PythonActivity.mActivity.startActivity(chooser)
            except Exception as e:
                import traceback
                print(f"DEBUG PAYLASIM HATASI: {traceback.format_exc()}")
                p = Popup(title='Hata', content=Label(text=f"Paylaşım başlatılamadı."), size_hint=(0.9, 0.4))
                p.open()
        else:
            p = Popup(title='Bilgi', content=Label(text="Sadece Android"), size_hint=(0.8, 0.4))
            p.open()

if __name__ == '__main__':
    app = MainApp()
    app.run()'''

SOURCES['zdtakip27.py'] = '''#ZDTAKİP UYGULAMASIDIR
import json
import os
import shutil
from datetime import datetime
try:
    import pandas as pd
except ImportError:
    import openpyxl
    # APK'de pandas yoksa: ZD Takip'in kullandığı kadarını openpyxl ile yapar
    class _Col(list):
        def tolist(self):
            return list(self)

    class _Frame:
        def __init__(self, data):
            if isinstance(data, dict):
                self.columns = list(data)
                self.rows = [list(r) for r in zip(*data.values())]
            else:
                self.columns = []
                for d in data:
                    self.columns += [k for k in d if k not in self.columns]
                self.rows = [[d.get(k) for k in self.columns] for d in data]
        def __getitem__(self, name):
            i = self.columns.index(name)
            return _Col(r[i] for r in self.rows)
        def iterrows(self):
            for n, r in enumerate(self.rows):
                yield n, dict(zip(self.columns, r))
        def to_excel(self, writer, sheet_name, index=False):
            ws = writer.book.create_sheet(sheet_name)
            ws.append(self.columns)
            for r in self.rows:
                ws.append([None if v == '' else v for v in r])

    class _Writer:
        def __init__(self, path, engine=None):
            self.path = path
            self.book = openpyxl.Workbook()
            self.book.remove(self.book.active)
        def close(self):
            self.book.save(self.path)
        def __enter__(self):
            return self
        def __exit__(self, *a):
            self.close()

    class _Reader:
        def __init__(self, path):
            self.book = openpyxl.load_workbook(path, data_only=True)
            self.sheet_names = self.book.sheetnames

    def _read(xls, name):
        rows = list(xls.book[name].iter_rows(values_only=True))
        frame = _Frame([])
        if rows:
            frame.columns = list(rows[0])
            frame.rows = [list(r) for r in rows[1:]]
        return frame

    class pd:
        DataFrame = _Frame
        ExcelWriter = _Writer
        ExcelFile = _Reader
        read_excel = staticmethod(_read)
        isna = staticmethod(lambda v: v is None or v == '')
        notna = staticmethod(lambda v: not (v is None or v == ''))
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.checkbox import CheckBox
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.graphics import Color, RoundedRectangle, Rectangle, Line
from kivy.metrics import dp
from kivy.uix.filechooser import FileChooserListView
from kivy.clock import Clock
from kivy.uix.tabbedpanel import TabbedPanel, TabbedPanelItem
from kivy.utils import platform

# Görsel oluşturma için Pillow kütüphanesi
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    pass

def get_external_storage_path():
    if platform == 'android':
        try:
            from android.storage import primary_external_storage_path
            return primary_external_storage_path()
        except ImportError:
            return os.path.expanduser('~')
    return os.path.expanduser('~')

Builder.load_string(\'\'\'
<YuvarlakButton@Button>:
    background_color: (0,0,0,0)
    canvas.before:
        Color:
            rgba: (0.2, 0.6, 1, 1) if self.state == 'normal' else (0.1, 0.5, 0.9, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [35,]
<YuvarlakSpinner@Spinner>:
    background_color: (0,0,0,0)
    canvas.before:
        Color:
            rgba: (0.9, 0.9, 0.9, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [35,]
<YuvarlakTextInput@TextInput>:
    background_color: (0.3,0.5,0.7,1)
    foreground_color: (0, 0, 0, 1)
    hint_text_color: (0.5, 0.5, 0.5, 1)
    padding: [10, (self.height - self.line_height)/2]
    halign: 'center'
    canvas.before:
        Color:
            rgba: (0.8, 0.8, 0.8, 1)
        Line:
            width: 1
            rounded_rectangle: (self.x, self.y, self.width, self.height, 10)
<BeyazPopup@Popup>:
    background: ''
    background_color: [0.98, 0.98, 0.96, 1]
    separator_height: 0
    canvas.before:
        Color:
            rgba: 0.98, 0.98, 0.96, 1
        Rectangle:
            pos: self.pos
            size: self.size
        Color:
            rgba: 0.8, 0.8, 0.8, 1
        Line:
            width: 1
            rectangle: (self.x, self.y, self.width, self.height)
<TakipKlasorSecimPopup>:
    title: 'Yedek Klasörü Seçin'
    size_hint: (0.9, 0.9)
    BoxLayout:
        orientation: 'vertical'
        FileChooserListView:
            id: file_chooser
            path: '.'
            filters: []
            dirselectable: True
            multiselect: False
        BoxLayout:
            size_hint_y: None
            height: 50
            YuvarlakButton:
                text: 'İptal'
                on_press: root.dismiss()
            YuvarlakButton:
                text: 'Seç'
                on_press: root.select_folder(file_chooser.path)
<DosyaSecimPopup>:
    title: 'Dosya Seçin'
    size_hint: (0.9, 0.9)
    BoxLayout:
        orientation: 'vertical'
        FileChooserListView:
            id: file_chooser
            path: '.'
        BoxLayout:
            size_hint_y: None
            height: 100
            YuvarlakButton:
                text: 'İptal'
                on_press: root.dismiss()
            YuvarlakButton:
                text: 'Seç'
                on_press: root.select_file(file_chooser.selection)
<AnaEkran>:
    orientation: 'vertical'
    padding: 10
    spacing: 10
    canvas.before:
        Color:
            rgba: 0.98,0.98,0.96,1
        Rectangle:
            pos: self.pos
            size: self.size
    BoxLayout:
        orientation: 'horizontal'
        size_hint_y: 0.1
        spacing: 10
        YuvarlakTextInput:
            id: ogrenci_ara
            hint_text: 'Ögrenci Ara'
            multiline: False
            on_text_validate: root.ogrenci_listesi_guncelle()
        YuvarlakSpinner:
            id: sinif_spinner
            text: 'Sınıf'
            values: ['Tümü', '5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT']
            background_color: (0.9, 0.9, 0.9, 1)
            color: (1,1,1,1)
        YuvarlakSpinner:
            id: grup_spinner
            text: 'Grup'
            values: ['Tümü', '1', '2', '3', '4', '5', '6']
            background_color: (0.9,0.9,0.9,1)
            color: (1,1,1,1)
        YuvarlakButton:
            text: ' ara '
            size_hint_x: 0.5
            on_press: root.ogrenci_listesi_guncelle()
    BoxLayout:
        orientation: 'horizontal'
        size_hint_y: 0.05
        spacing: 10
        Label:
            text: 'Seçili: 0'
            id: secili_sayisi
            size_hint_x: 0.3
            color: (0, 0, 0, 1)
            bold: True
        YuvarlakButton:
            text: 'Tüm Seç'
            bold: True
            size_hint_x: 0.35
            on_press: root.tumunu_sec()
        YuvarlakButton:
            text: 'Seç İpt'
            bold: True
            size_hint_x: 0.35
            on_press: root.secimi_temizle()
    ScrollView:
        bar_width: 10
        bar_color: (0, 0, 0, 0.5)
        GridLayout:
            id: ogrenci_listesi
            cols: 1
            size_hint_y: None
            height: self.minimum_height
            spacing: 10
    BoxLayout:
        orientation: 'horizontal'
        size_hint_y: 0.1
        spacing: 10
        YuvarlakButton:
            text: 'Kişi'
            bold: True
            canvas.before:
                Color:
                    rgba: (0.2, 0.8, 0.2, 1) if self.state == 'normal' else (0.1, 0.7, 0.1, 1)
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [35,]
            on_press: root.kisi_yonet_popup()
        YuvarlakButton:
            text: 'Konu'
            bold: True
            canvas.before:
                Color:
                    rgba: (0.82, 0.71, 0.55, 1) if self.state == 'normal' else (0.72, 0.61, 0.45, 1)
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [35,]
            on_press: root.konu_yonet_popup()
        YuvarlakButton:
            text: 'Konu Ata'
            bold: True
            font_size: '14sp'
            canvas.before:
                Color:
                    rgba: (0.2, 0.6, 1, 1) if self.state == 'normal' else (0.1, 0.5, 0.9, 1)
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [35,]
            on_press: root.konu_ata()
        YuvarlakButton:
            text: 'Ayar'
            bold: True
            canvas.before:
                Color:
                    rgba: (0.55, 0.27, 0.07, 1) if self.state == 'normal' else (0.45, 0.17, 0.0, 1)
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [35,]
            on_press: root.yedek_popup()
        YuvarlakButton:
            id: ex_button
            text: 'EX'
            bold: True
            font_size: '18sp'
            color: (1, 1, 1, 1)
            canvas.before:
                Color:
                    rgba: (1, 0, 0, 1) if self.state == 'normal' else (0.8, 0, 0, 1)
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [35,]
            on_press: root.ex_kisa_basma()
            on_release: root.ex_uzun_basma()

<OgrenciDuzenlePopup>:
    title: 'Öğrenci Düzenle'
    size_hint: 0.8, 0.7
    BoxLayout:
        orientation: 'vertical'
        padding: 10
        spacing: 10
        canvas.before:
            Color:
                rgba: 1, 1, 1, 1
            Rectangle:
                pos: self.pos
                size: self.size
        BoxLayout:
            size_hint_y: 0.15
            Label:
                text: 'Ad:'
                bold: True
                color: (0, 0, 0, 1)
            YuvarlakTextInput:
                id: ad_input
        BoxLayout:
            size_hint_y: 0.15
            Label:
                text: 'Soyad:'
                bold: True
                color: (0, 0, 0, 1)
            YuvarlakTextInput:
                id: soyad_input
        BoxLayout:
            size_hint_y: 0.35
            BoxLayout:
                orientation: 'vertical'
                spacing: 5
                Label:
                    text: 'Sınıf/Grup:'
                    bold: True
                    color: (0, 0, 0, 1)
                YuvarlakSpinner:
                    id: sinif_spinner
                    text: '5'
                    values: ['5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT']
                    color: (0, 0, 0, 1)
            BoxLayout:
                orientation: 'vertical'
                spacing: 5
                Label:
                    text: 'Grup:'
                    bold: True
                    color: (0, 0, 0, 1)
                YuvarlakSpinner:
                    id: grup_spinner
                    text: '1'
                    values: ['1', '2', '3', '4', '5', '6']
                    color: (0, 0, 0, 1)
        ScrollView:
            canvas.before:
                Color:
                    rgba: 1, 1, 1, 1
                Rectangle:
                    pos: self.pos
                    size: self.size
            GridLayout:
                id: konular_container
                cols: 1
                size_hint_y: None
                height: self.minimum_height
                spacing: 5
        BoxLayout:
            size_hint_y: 0.15
            spacing: 10
            YuvarlakButton:
                text: 'İptal'
                on_press: root.dismiss()
            YuvarlakButton:
                text: 'Sil'
                on_press: root.sil_onay()
            YuvarlakButton:
                text: 'Kaydet'
                on_press: root.kaydet()
\'\'\')

class TakipKlasorSecimPopup(Popup):
    def __init__(self, callback, **kwargs):
        super().__init__(**kwargs)
        self.callback = callback
        self.ids.file_chooser.path = get_external_storage_path()

    def select_folder(self, path):
        if self.ids.file_chooser.selection:
            selected_path = self.ids.file_chooser.selection[0]
        else:
            selected_path = path
        if os.path.isfile(selected_path):
            selected_path = os.path.dirname(selected_path)
        self.callback(selected_path)
        self.dismiss()

class DosyaSecimPopup(Popup):
    def __init__(self, file_type='json', callback=None, **kwargs):
        super().__init__(**kwargs)
        self.file_type = file_type
        self.callback = callback
        self.ids.file_chooser.path = get_external_storage_path()
        if file_type == 'json':
            self.ids.file_chooser.filters = ['*.json']
        elif file_type == 'excel':
            self.ids.file_chooser.filters = ['*.xlsx']

    def select_file(self, selection):
        if selection:
            self.callback(selection[0])
            self.dismiss()

class DataManager:
    def __init__(self):
        self.data_file = 'ZDtakip_data.json'
        self.backup_dir = 'backups'
        self.load_data()

    def load_data(self):
        if os.path.exists(self.data_file):
            with open(self.data_file, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
        else:
            self.data = {'ogrenciler': {}, 'konular': {}, 'ayarlar': {'backup_dir': 'backups', 'otomatik_yedek': True, 'yedek_sikligi': 7}}
        
        if 'ayarlar' not in self.data:
            self.data['ayarlar'] = {'backup_dir': 'backups', 'otomatik_yedek': True, 'yedek_sikligi': 7}
        self.backup_dir = self.data['ayarlar'].get('backup_dir', 'backups')
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir)

    def save_data(self):
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=4)

    def get_next_ogrenci_id(self):
        ids = [int(i) for i in self.data['ogrenciler'].keys()]
        return str(max(ids, default=0) + 1)

    def yedek_al(self, backup_path):
        try:
            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=4)
            return True
        except: return False

    def yedekten_geri_yukle(self, backup_path):
        try:
            with open(backup_path, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
            self.save_data()
            return True
        except: return False

    def excel_yedek_al(self, backup_path):
        try:
            writer = pd.ExcelWriter(backup_path, engine='openpyxl')
            ogrenci_list = []
            for oid, o in self.data['ogrenciler'].items():
                ogrenci_list.append({
                    'ID': oid, 'Ad': o.get('ad',''), 'Soyad': o.get('soyad',''),
                    'Sınıf': o.get('sinif',''), 'Özel Grup': o.get('ozel_grup',''),
                    'Grup': o.get('grup',''), 'İşlenen Konular': ",".join(o.get('islenen_konular', []))
                })
            pd.DataFrame(ogrenci_list).to_excel(writer, sheet_name='Ogrenciler', index=False)
            konu_list = []
            for sinif, konular in self.data['konular'].items():
                for k in konular:
                    konu_list.append({'Sınıf': sinif, 'Konu ID': k['id'], 'Başlık': k['baslik']})
            pd.DataFrame(konu_list).to_excel(writer, sheet_name='Konular', index=False)
            writer.close()
            return True
        except: return False

    def excel_konu_yedek_al(self, backup_path):
        """Her sınıf için yan yana ID ve Başlık sütunlarıyla konu yedeği oluşturur."""
        try:
            siniflar = list(self.data.get('konular', {}).keys())
            kolonlar = {}
            max_satir = 0
            for sinif in siniflar:
                konular = self.data.get('konular', {}).get(sinif, [])
                ids = [k.get('id', '') for k in konular]
                basliklar = [str(k.get('baslik', '')).strip() for k in konular]
                kolonlar[f'{sinif} - ID'] = ids
                kolonlar[f'{sinif} - Başlık'] = basliklar
                max_satir = max(max_satir, len(konular))

            df = pd.DataFrame({
                ad: degerler + [''] * (max_satir - len(degerler))
                for ad, degerler in kolonlar.items()
            })
            with pd.ExcelWriter(backup_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Konular', index=False)
                aciklama = pd.DataFrame({'Açıklama': [
                    'Her sınıf iki sütundan oluşur: Sınıf - ID ve Sınıf - Başlık.',
                    'Mevcut konuyu değiştirirken ID sütunundaki numarayı koruyun.',
                    'Konu silmek için ilgili ID ve Başlık hücrelerini boş bırakın.',
                    'Yeni konu için Başlık sütununa başlık yazın; ID boş kalırsa program otomatik ID verir.',
                    'İsterseniz yeni konuya ID sütununda benzersiz bir numara verebilirsiniz.'
                ]})
                aciklama.to_excel(writer, sheet_name='Kullanım', index=False)
            return True
        except Exception:
            return False

    def excelden_yukle(self, file_path):
        """Eski üç sütunlu, tek sütunlu ve yeni ID/Başlık çift sütunlu Excel'i yükler."""
        try:
            xls = pd.ExcelFile(file_path)
            if 'Ogrenciler' in xls.sheet_names:
                df = pd.read_excel(xls, 'Ogrenciler')
                gerekli = {'ID', 'Ad', 'Soyad', 'Sınıf', 'Grup', 'İşlenen Konular'}
                if not gerekli.issubset(df.columns):
                    return False, 'Ogrenciler sayfasında gerekli sütunlar eksik.'
                yeni_ogrenciler = {}
                for _, row in df.iterrows():
                    if pd.isna(row['ID']):
                        continue
                    oid = str(row['ID']).strip()
                    yeni_ogrenciler[oid] = {
                        'ad': '' if pd.isna(row['Ad']) else str(row['Ad']).strip(),
                        'soyad': '' if pd.isna(row['Soyad']) else str(row['Soyad']).strip(),
                        'sinif': '' if pd.isna(row['Sınıf']) else str(row['Sınıf']).strip(),
                        'ozel_grup': str(row['Özel Grup']).strip() if 'Özel Grup' in df.columns and pd.notna(row['Özel Grup']) else '',
                        'grup': '' if pd.isna(row['Grup']) else str(row['Grup']).strip(),
                        'islenen_konular': [x.strip() for x in str(row['İşlenen Konular']).split(',') if x.strip()] if pd.notna(row['İşlenen Konular']) else []
                    }
                self.data['ogrenciler'] = yeni_ogrenciler

            if 'Konular' in xls.sheet_names:
                dfk = pd.read_excel(xls, 'Konular')
                sutunlar = [str(c).strip() for c in dfk.columns]
                yeni_konular = {}
                hatalar = []

                # Yeni biçim: "5 - ID" ve "5 - Başlık" çiftleri.
                ciftler = {}
                for c in sutunlar:
                    if c.endswith(' - ID'):
                        sinif = c[:-5].strip()
                        baslik_sutunu = f'{sinif} - Başlık'
                        if baslik_sutunu in sutunlar:
                            ciftler[sinif] = (c, baslik_sutunu)
                if ciftler:
                    for sinif, (id_sutunu, baslik_sutunu) in ciftler.items():
                        kayitlar = []
                        kullanilan_idler = set()
                        sonraki_id = 1
                        for satir_no, (id_degeri, baslik_degeri) in enumerate(zip(dfk[id_sutunu], dfk[baslik_sutunu]), start=2):
                            if pd.isna(baslik_degeri) or not str(baslik_degeri).strip():
                                continue
                            baslik = str(baslik_degeri).strip()
                            konu_id = None
                            if not pd.isna(id_degeri) and str(id_degeri).strip():
                                try:
                                    konu_id = int(float(id_degeri))
                                except (TypeError, ValueError):
                                    hatalar.append(f'{sinif} sütununda {satir_no}. satır ID değeri geçersiz')
                                    continue
                            if konu_id is None:
                                while sonraki_id in kullanilan_idler:
                                    sonraki_id += 1
                                konu_id = sonraki_id
                            if konu_id <= 0 or konu_id in kullanilan_idler:
                                hatalar.append(f'{sinif} sütununda {satir_no}. satır ID değeri tekrar ediyor veya geçersiz')
                                continue
                            kullanilan_idler.add(konu_id)
                            sonraki_id = max(sonraki_id, konu_id + 1)
                            kayitlar.append({'id': konu_id, 'baslik': baslik})
                        if kayitlar:
                            yeni_konular[sinif] = kayitlar
                # Eski biçim: Sınıf | Konu ID | Başlık.
                elif {'Sınıf', 'Konu ID', 'Başlık'}.issubset(set(dfk.columns)):
                    for satir_no, row in dfk.iterrows():
                        if pd.isna(row['Sınıf']) or pd.isna(row['Konu ID']) or pd.isna(row['Başlık']):
                            continue
                        sinif = str(row['Sınıf']).strip()
                        try:
                            konu_id = int(float(row['Konu ID']))
                        except (TypeError, ValueError):
                            hatalar.append(f'{satir_no + 2}. satırdaki Konu ID geçersiz')
                            continue
                        yeni_konular.setdefault(sinif, []).append({'id': konu_id, 'baslik': str(row['Başlık']).strip()})
                # Önceki tek sütunlu biçim: sınıf sütunlarında "ID: Başlık".
                else:
                    for sinif_sutunu in dfk.columns:
                        sinif = str(sinif_sutunu).strip()
                        kayitlar = []
                        kullanilan_idler = set()
                        sonraki_id = 1
                        for deger in dfk[sinif_sutunu].tolist():
                            if pd.isna(deger) or not str(deger).strip():
                                continue
                            metin = str(deger).strip()
                            konu_id, baslik = None, metin
                            if ':' in metin:
                                ilk, kalan = metin.split(':', 1)
                                try:
                                    konu_id, baslik = int(float(ilk.strip())), kalan.strip()
                                except ValueError:
                                    pass
                            if konu_id is None:
                                while sonraki_id in kullanilan_idler:
                                    sonraki_id += 1
                                konu_id = sonraki_id
                            if konu_id > 0 and konu_id not in kullanilan_idler and baslik:
                                kullanilan_idler.add(konu_id)
                                sonraki_id = max(sonraki_id, konu_id + 1)
                                kayitlar.append({'id': konu_id, 'baslik': baslik})
                        if kayitlar:
                            yeni_konular[sinif] = kayitlar

                if hatalar:
                    return False, 'Excel yüklenmedi: ' + '; '.join(hatalar[:3])
                self.data['konular'] = yeni_konular

            self.save_data()
            return True, 'Excel’den son düzenlenmiş konu listesi yüklendi.'
        except Exception as e:
            return False, f'Excel yüklenemedi: {e}'

    def get_istatistikler(self):
        istatistikler = {'toplam_ogrenci': len(self.data['ogrenciler']), 'sinif_bazli': {}, 'toplam_konular': 0, 'tamamlanan_konular': 0}
        for ogrenci in self.data['ogrenciler'].values():
            sinif = ogrenci.get('ozel_grup') or ogrenci.get('sinif', 'Bilinmiyor')
            if sinif not in istatistikler['sinif_bazli']: istatistikler['sinif_bazli'][sinif] = 0
            istatistikler['sinif_bazli'][sinif] += 1
            sinif_konulari = self.data['konular'].get(sinif, [])
            istatistikler['toplam_konular'] += len(sinif_konulari)
            istatistikler['tamamlanan_konular'] += len(ogrenci.get('islenen_konular', []))
        return istatistikler

def make_rounded(widget, radius=[35,], color=None):
    if color is None:
        color = getattr(widget, 'background_color', (0.2, 0.6, 1, 1))
    widget.background_color = (0, 0, 0, 0)
    with widget.canvas.before:
        Color(rgba=color)
        widget.rounded_rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=radius)
    def update_rect(instance, value):
        instance.rounded_rect.pos = instance.pos
        instance.rounded_rect.size = instance.size
    widget.bind(pos=update_rect, size=update_rect)
    return widget

def sinif_grup_key(ogrenci):
    sinif = ogrenci.get('sinif', '0')
    grup = int(ogrenci.get('grup', '0'))
    try: sinif_val = int(sinif)
    except: sinif_val = 999
    return (sinif_val, grup, ogrenci.get('ad',''), ogrenci.get('soyad',''))

class BeyazPopup(Popup):
    pass

class YedekListe(BoxLayout):
    """Yedek dosyalarını tarihe göre (yeni -> eski) listeler; çoklu seçim ve onaylı silme sağlar."""
    def __init__(self, data_manager, kinds, durum_label=None, **kwargs):
        super().__init__(orientation='vertical', spacing=5, **kwargs)
        self.data_manager = data_manager
        self.kinds = kinds              # [(etiket, dosya_oneki, uzanti), ...]
        self.durum_label = durum_label
        self.satirlar = []              # [(CheckBox, yol), ...]
        self._toplu = False

        ust = BoxLayout(size_hint_y=None, height=dp(44), spacing=5)
        self.hepsi_check = CheckBox(size_hint_x=None, width=dp(44))
        self.hepsi_check.bind(active=self.hepsini_sec)
        lbl = Label(text='Tümünü Seç', halign='left', valign='middle', font_size='14sp')
        lbl.bind(size=lambda i, v: setattr(i, 'text_size', v))
        self.btn_sil = Button(text='Seçilenleri Sil', size_hint_x=None, width=dp(165), font_size='14sp')
        make_rounded(self.btn_sil, radius=[20,], color=(0.85, 0.2, 0.2, 1))
        self.btn_sil.bind(on_press=self.sil_onayi)
        ust.add_widget(self.hepsi_check); ust.add_widget(lbl); ust.add_widget(self.btn_sil)

        self.scroll = ScrollView()
        self.grid = GridLayout(cols=1, size_hint_y=None, spacing=3)
        self.grid.bind(minimum_height=self.grid.setter('height'))
        self.scroll.add_widget(self.grid)
        self.add_widget(ust); self.add_widget(self.scroll)
        self.yenile()

    def dosyalari_bul(self):
        klasor = self.data_manager.backup_dir
        sonuc = []
        try: adlar = os.listdir(klasor)
        except Exception: return sonuc
        for ad in adlar:
            for etiket, onek, uzanti in self.kinds:
                if ad.startswith(onek) and ad.lower().endswith(uzanti):
                    yol = os.path.join(klasor, ad)
                    if os.path.isfile(yol):
                        sonuc.append((os.path.getmtime(yol), etiket, yol))
                    break
        sonuc.sort(key=lambda x: x[0], reverse=True)   # en yeni üstte
        return sonuc

    def yenile(self):
        self._toplu = True; self.hepsi_check.active = False; self._toplu = False
        self.grid.clear_widgets(); self.satirlar = []
        kayitlar = self.dosyalari_bul()
        if not kayitlar:
            self.grid.add_widget(Label(text='Bu klasörde yedek bulunamadı.', size_hint_y=None, height=dp(40), color=(0.8, 0.8, 0.8, 1)))
            return
        for mtime, etiket, yol in kayitlar:
            tarih = datetime.fromtimestamp(mtime).strftime('%d.%m.%Y %H:%M')
            satir = BoxLayout(size_hint_y=None, height=dp(54), spacing=5)
            chk = CheckBox(size_hint_x=None, width=dp(44))
            lbl = Label(text=f"[b]{etiket}[/b]  {tarih}\\n{os.path.basename(yol)}", markup=True, font_size='12sp', halign='left', valign='middle')
            lbl.bind(size=lambda i, v: setattr(i, 'text_size', v))
            satir.add_widget(chk); satir.add_widget(lbl)
            self.grid.add_widget(satir)
            self.satirlar.append((chk, yol))

    def hepsini_sec(self, instance, value):
        if self._toplu: return
        for chk, _ in self.satirlar: chk.active = value

    def _durum(self, metin):
        if self.durum_label is not None: self.durum_label.text = metin

    def sil_onayi(self, instance):
        secilen = [yol for chk, yol in self.satirlar if chk.active]
        if not secilen:
            self._durum('Silinecek yedek seçilmedi.'); return
        icerik = BoxLayout(orientation='vertical', padding=10, spacing=10)
        icerik.add_widget(Label(text=f"{len(secilen)} yedek dosyası kalıcı olarak silinecek.\\nEmin misiniz?", halign='center'))
        butonlar = BoxLayout(size_hint_y=None, height=dp(50), spacing=10)
        btn_hayir = Button(text='Hayır'); make_rounded(btn_hayir, color=(0.4, 0.4, 0.4, 1))
        btn_evet = Button(text='Evet, Sil'); make_rounded(btn_evet, color=(0.85, 0.2, 0.2, 1))
        butonlar.add_widget(btn_hayir); butonlar.add_widget(btn_evet)
        icerik.add_widget(butonlar)
        p = Popup(title='Silme Onayı', content=icerik, size_hint=(0.85, 0.4), auto_dismiss=False)
        def sil(x):
            silinen = 0
            for yol in secilen:
                try: os.remove(yol); silinen += 1
                except Exception: pass
            p.dismiss(); self.yenile()
            self._durum(f"{silinen} yedek silindi.")
        btn_hayir.bind(on_press=lambda x: p.dismiss()); btn_evet.bind(on_press=sil); p.open()

class YedekPopup(BeyazPopup):
    def __init__(self, data_manager, **kwargs):
        super().__init__(**kwargs)
        self.data_manager = data_manager; self.title = 'Yedek İşlemleri'; self.size_hint = (0.9,0.8)
        tab_panel = TabbedPanel(do_default_tab=False)
        json_tab = TabbedPanelItem(text='JSON')
        layout_json = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.json_durum = Label(text='Hazır', color=(1,1,1,1), size_hint_y=None, height=dp(30))
        btn_json_yedek = Button(text='JSON Yedek Al', size_hint_y=None, height=dp(56)); make_rounded(btn_json_yedek, color=(0.3,1,1,1))
        btn_json_yedek.bind(on_press=self.json_yedek_al)
        btn_json_geri = Button(text='JSON Geri Yükle', size_hint_y=None, height=dp(56)); make_rounded(btn_json_geri, color=(0.3,1,1,1))
        btn_json_geri.bind(on_press=self.json_geri_yukle)
        self.json_liste = YedekListe(self.data_manager, [('JSON', 'ZDtakip_backup_', '.json')], durum_label=self.json_durum)
        layout_json.add_widget(btn_json_yedek); layout_json.add_widget(btn_json_geri); layout_json.add_widget(self.json_liste); layout_json.add_widget(self.json_durum)
        json_tab.add_widget(layout_json)
        excel_tab = TabbedPanelItem(text='Excel')
        layout_excel = BoxLayout(orientation='vertical', padding=10, spacing=10)
        self.excel_durum = Label(text='Hazır', color=(1,1,1,1), size_hint_y=None, height=dp(30))
        row1 = BoxLayout(spacing=10, size_hint_y=None, height=dp(56))
        btn_konu_yedek = Button(text='Konu Yedek Al'); make_rounded(btn_konu_yedek, color=(0.8, 0.4, 0.8, 1))
        btn_konu_yedek.bind(on_press=self.xlsx_konu_yedek_al)
        btn_konu_geri = Button(text='Konu Geri Yükle'); make_rounded(btn_konu_geri, color=(0.8, 0.4, 0.8, 1))
        btn_konu_geri.bind(on_press=self.xlsx_geri_yukle)
        row1.add_widget(btn_konu_yedek); row1.add_widget(btn_konu_geri)
        row2 = BoxLayout(spacing=10, size_hint_y=None, height=dp(56))
        btn_excel_yedek = Button(text='Excel Yedek Al'); make_rounded(btn_excel_yedek, color=(1, 0.2, 1, 1))
        btn_excel_yedek.bind(on_press=self.xlsx_yedek_al)
        btn_excel_geri = Button(text='Excel Geri Yükle'); make_rounded(btn_excel_geri, color=(1, 0.2, 1, 1))
        btn_excel_geri.bind(on_press=self.xlsx_geri_yukle)
        row2.add_widget(btn_excel_yedek); row2.add_widget(btn_excel_geri)
        self.excel_liste = YedekListe(self.data_manager, [('Konu', 'konular_backup_', '.xlsx'), ('Excel', 'ZDtakip_backup_', '.xlsx')], durum_label=self.excel_durum)
        layout_excel.add_widget(row1); layout_excel.add_widget(row2); layout_excel.add_widget(self.excel_liste); layout_excel.add_widget(self.excel_durum)
        excel_tab.add_widget(layout_excel)
        ayar_tab = TabbedPanelItem(text='Ayar')
        layout_ayar = BoxLayout(orientation='vertical', padding=5, spacing=8, size_hint_y=None, height=dp(620))
        layout_ayar.add_widget(Label(text='Yedek Klasörü:', bold=True, color=(0.9,0.6, 0.3, 1), size_hint_y=None, height=dp(30)))
        self.klasor_label = Label(text=self.data_manager.data['ayarlar'].get('backup_dir', 'backups'), size_hint_y=None, height=dp(60), halign='center', valign='middle', font_size='13sp')
        self.klasor_label.bind(size=lambda i, v: setattr(i, 'text_size', (v[0], None)))
        btn_klasor_sec = Button(text='Klasör Seç', size_hint_y=None, height=dp(50)); make_rounded(btn_klasor_sec, color=(0.3, 0.6, 0.9, 1))
        btn_klasor_sec.bind(on_press=self.klasor_sec)
        layout_ayar.add_widget(self.klasor_label); layout_ayar.add_widget(btn_klasor_sec)
        self.otomatik_check = CheckBox(active=self.data_manager.data['ayarlar'].get('otomatik_yedek', True), size_hint_y=None, height=dp(44))
        layout_ayar.add_widget(Label(text='Otomatik Yedek:', size_hint_y=None, height=dp(30))); layout_ayar.add_widget(self.otomatik_check)
        self.siklik_input = TextInput(text=str(self.data_manager.data['ayarlar'].get('yedek_sikligi', 7)), input_filter='int', multiline=False, size_hint_y=None, height=dp(44), halign='center')
        layout_ayar.add_widget(Label(text='Yedek Sıklığı (Gün):', size_hint_y=None, height=dp(30))); layout_ayar.add_widget(self.siklik_input)
        btn_kaydet = Button(text='Ayarları Kaydet', size_hint_y=None, height=dp(50)); make_rounded(btn_kaydet, color=(0.6,1,1,1))
        btn_kaydet.bind(on_press=self.ayar_kaydet); layout_ayar.add_widget(btn_kaydet)
        layout_ayar.add_widget(Label(text='Hakkında', bold=True, color=(0.9,0.6, 0.3, 1), size_hint_y=None, height=dp(34)))
        layout_ayar.add_widget(Label(text='Zeki Durmuş\\nzekidrms@gmail.com\\nVer: 26.27.tkp.01', halign='center', valign='middle', size_hint_y=None, height=dp(80)))
        scroll_ayar = ScrollView(do_scroll_x=False); scroll_ayar.add_widget(layout_ayar)
        ayar_tab.add_widget(scroll_ayar); tab_panel.add_widget(json_tab); tab_panel.add_widget(excel_tab); tab_panel.add_widget(ayar_tab)
        self.content = tab_panel

    def klasor_sec(self, instance):
        def on_folder_selected(path): self.klasor_label.text = path
        popup = TakipKlasorSecimPopup(callback=on_folder_selected); popup.open()

    def ayar_kaydet(self, instance):
        self.data_manager.data['ayarlar']['backup_dir'] = self.klasor_label.text
        self.data_manager.data['ayarlar']['otomatik_yedek'] = self.otomatik_check.active
        try: self.data_manager.data['ayarlar']['yedek_sikligi'] = int(self.siklik_input.text)
        except: pass
        yeni_dir = self.klasor_label.text
        try:
            if not os.path.exists(yeni_dir): os.makedirs(yeni_dir)
            self.data_manager.backup_dir = yeni_dir
        except Exception: pass
        self.data_manager.save_data(); self.json_durum.text = "Ayarlar kaydedildi."
        self.json_liste.yenile(); self.excel_liste.yenile()

    def json_yedek_al(self, instance):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(self.data_manager.backup_dir, f'ZDtakip_backup_{timestamp}.json')
        if self.data_manager.yedek_al(backup_file): self.json_durum.text = f"Yedek alındı: {os.path.basename(backup_file)}"; self.json_liste.yenile()

    def json_geri_yukle(self, instance):
        def dosya_secildi(path):
            if self.data_manager.yedekten_geri_yukle(path):
                self.json_durum.text = "Geri yüklendi."; App.get_running_app().root.ogrenci_listesi_guncelle()
        popup = DosyaSecimPopup(file_type='json', callback=dosya_secildi); popup.open()

    def xlsx_yedek_al(self, instance):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(self.data_manager.backup_dir, f'ZDtakip_backup_{timestamp}.xlsx')
        if self.data_manager.excel_yedek_al(backup_file): self.excel_durum.text = "Excel yedeği alındı."; self.excel_liste.yenile()

    def xlsx_konu_yedek_al(self, instance):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = os.path.join(self.data_manager.backup_dir, f'konular_backup_{timestamp}.xlsx')
        if self.data_manager.excel_konu_yedek_al(backup_file): self.excel_durum.text = "Konu yedeği alındı."; self.excel_liste.yenile()

    def xlsx_geri_yukle(self, instance):
        def dosya_secildi(path):
            success, msg = self.data_manager.excelden_yukle(path)
            self.excel_durum.text = msg
            if success: App.get_running_app().root.ogrenci_listesi_guncelle()
        popup = DosyaSecimPopup(file_type='excel', callback=dosya_secildi); popup.open()

class KisiYonetPopup(BeyazPopup):
    def __init__(self, data_manager, ana_ekran=None, **kwargs):
        super().__init__(**kwargs)
        self.data_manager = data_manager; self.ana_ekran = ana_ekran; self.title = 'Kişi Yönetimi'; self.size_hint = (1,1)
        layout = BoxLayout(orientation='vertical', spacing=10)
        
        # Üst Bilgi Paneli (Öğrenci Sayısı)
        info_layout = BoxLayout(size_hint_y=0.05, padding=[10, 0])
        self.toplam_label = Label(text=f"Toplam Öğrenci: {len(self.data_manager.data['ogrenciler'])}", color=(0,0,0,1), bold=True, halign='left')
        self.toplam_label.bind(size=self.toplam_label.setter('text_size'))
        info_layout.add_widget(self.toplam_label)
        layout.add_widget(info_layout)
        
        search_layout = BoxLayout(size_hint_y=0.06, spacing=10)
        self.search_input = TextInput(hint_text='Öğrenci Ara', size_hint_x=0.5, halign='center', multiline=False)
        self.search_input.bind(text=self.filter_ogrenciler)
        btn_ekle = Button(text='Yeni Ekle', size_hint_x=0.25); make_rounded(btn_ekle, color=(0.2, 0.8, 0.2, 1))
        btn_ekle.bind(on_press=self.yeni_ogrenci_ekle)
        btn_sirala = Button(text='<--->', size_hint_x=0.25); make_rounded(btn_sirala, color=(0.2, 0.2, 0.6, 1))
        btn_sirala.bind(on_press=self.toggle_siralama)
        search_layout.add_widget(self.search_input); search_layout.add_widget(btn_ekle); search_layout.add_widget(btn_sirala)
        layout.add_widget(search_layout)
        scroll = ScrollView(); self.ogrenci_container = GridLayout(cols=1, spacing=5, size_hint_y=None, padding=10)
        self.ogrenci_container.bind(minimum_height=self.ogrenci_container.setter('height'))
        scroll.add_widget(self.ogrenci_container); layout.add_widget(scroll)
        self.reverse_order = False; self.content = layout; self.filter_ogrenciler()

    def filter_ogrenciler(self, *args):
        self.ogrenci_container.clear_widgets(); search_text = self.search_input.text.lower()
        ogr_list = sorted(self.data_manager.data['ogrenciler'].items(), key=lambda x: sinif_grup_key(x[1]))
        if getattr(self, 'reverse_order', False): ogr_list = list(reversed(ogr_list))
        
        # Filtrelenmiş listeyi oluştururken sayıyı da güncelleyelim
        filtered_count = 0
        for oid, o in ogr_list:
            if search_text in f"{o.get('ad','')} {o.get('soyad','')}".lower():
                filtered_count += 1
                sinif_grup = f"{o.get('ozel_grup') or o.get('sinif')} {o.get('grup')}"
                btn = Button(text=f"{o['ad']} {o['soyad']} {sinif_grup}", size_hint_y=None, height=dp(60)); make_rounded(btn, color=(0.95,0.95,0.95,1))
                btn.ogrenci_id = oid; btn.color = (0,0,0,1); btn.bind(on_press=self.ogrenci_duzenle); self.ogrenci_container.add_widget(btn)
        
        # Etiketi güncelle
        total = len(self.data_manager.data['ogrenciler'])
        if search_text:
            self.toplam_label.text = f"Toplam: {total} | Bulunan: {filtered_count}"
        else:
            self.toplam_label.text = f"Toplam Öğrenci: {total}"

    def toggle_siralama(self, instance): self.reverse_order = not self.reverse_order; self.filter_ogrenciler()
    def yeni_ogrenci_ekle(self, instance):
        popup = OgrenciDuzenlePopup(data_manager=self.data_manager, ana_ekran=self.ana_ekran); popup.bind(on_dismiss=self.filter_ogrenciler); popup.open()
    def ogrenci_duzenle(self, instance):
        popup = OgrenciDuzenlePopup(data_manager=self.data_manager, ogrenci_id=instance.ogrenci_id, ana_ekran=self.ana_ekran); popup.bind(on_dismiss=self.filter_ogrenciler); popup.open()

class KonuYonetPopup(BeyazPopup):
    def __init__(self, data_manager, **kwargs):
        super().__init__(**kwargs)
        self.data_manager = data_manager; self.title = 'Konu Yönetimi'; self.size_hint = (1,1)
        layout = BoxLayout(orientation='vertical', spacing=10)
        yeni_layout = BoxLayout(size_hint_y=0.06, spacing=10)
        self.yeni_input = TextInput(hint_text='Konu adı', size_hint_x=0.6, halign='center')
        self.sira_input = TextInput(hint_text='Sıra', size_hint_x=0.2, input_filter='int', halign='center')
        btn_ekle = Button(text='Ekle', size_hint_x=0.2); make_rounded(btn_ekle, color=(0.2, 0.6, 1, 1))
        btn_ekle.bind(on_press=self.konu_ekle)
        yeni_layout.add_widget(self.yeni_input); yeni_layout.add_widget(self.sira_input); yeni_layout.add_widget(btn_ekle)
        layout.add_widget(yeni_layout)
        self.sinif_spinner = Spinner(text='5', values=['5', '6', '7', '8', '9', '10', '11', '12', 'M1', 'M2', 'M3', 'M4', 'MT', 'G1', 'G2', 'G3', 'GT'], size_hint_y=0.06); make_rounded(self.sinif_spinner, color=(0.9, 0.6, 0.3, 1))
        self.sinif_spinner.bind(text=self.konu_listesi_guncelle); layout.add_widget(self.sinif_spinner)
        scroll = ScrollView(); self.konu_container = GridLayout(cols=1, spacing=5, size_hint_y=None, padding=10)
        self.konu_container.bind(minimum_height=self.konu_container.setter('height'))
        scroll.add_widget(self.konu_container); layout.add_widget(scroll)
        self.reverse_order = False; self.content = layout; self.konu_listesi_guncelle()

    def konu_listesi_guncelle(self, *args):
        self.konu_container.clear_widgets(); sinif = self.sinif_spinner.text
        konular = list(self.data_manager.data['konular'].get(sinif, []))
        if getattr(self, 'reverse_order', False): konular = list(reversed(konular))
        for idx, k in enumerate(konular):
            btn = Button(text=f"{idx+1}. {k['baslik']}", size_hint_y=None, height=dp(50), color=(0,0,0,1)); make_rounded(btn, color=(0.95,0.95,0.95,1))
            btn.konu_idx = idx; btn.bind(on_press=self.konu_duzenle); self.konu_container.add_widget(btn)

    def konu_ekle(self, instance):
        baslik = self.yeni_input.text.strip(); sinif = self.sinif_spinner.text
        if not baslik: return
        if sinif not in self.data_manager.data['konular']: self.data_manager.data['konular'][sinif] = []
        konular = self.data_manager.data['konular'][sinif]
        yid = max([k['id'] for k in konular], default=0) + 1
        try:
            sira = int(self.sira_input.text)
            konular.insert(sira-1, {'id': yid, 'baslik': baslik})
        except: konular.append({'id': yid, 'baslik': baslik})
        self.data_manager.save_data(); self.yeni_input.text = ''; self.konu_listesi_guncelle()

    def konu_duzenle(self, instance):
        idx = instance.konu_idx; sinif = self.sinif_spinner.text; k = self.data_manager.data['konular'][sinif][idx]
        content = BoxLayout(orientation='vertical', spacing=10, padding=10)
        ti = TextInput(text=k['baslik'], multiline=False)
        btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=10)
        b1 = Button(text='İptal'); b2 = Button(text='Sil'); b3 = Button(text='Kaydet')
        btns.add_widget(b1); btns.add_widget(b2); btns.add_widget(b3); content.add_widget(ti); content.add_widget(btns)
        p = BeyazPopup(title='Konu Düzenle', content=content, size_hint=(0.8,0.4))
        def save(x): k['baslik'] = ti.text.strip(); self.data_manager.save_data(); self.konu_listesi_guncelle(); p.dismiss()
        def delete(x): del self.data_manager.data['konular'][sinif][idx]; self.data_manager.save_data(); self.konu_listesi_guncelle(); p.dismiss()
        b1.bind(on_press=lambda x: p.dismiss()); b2.bind(on_press=delete); b3.bind(on_press=save); p.open()

class OgrenciDuzenlePopup(BeyazPopup):
    def __init__(self, data_manager, ogrenci_id=None, ana_ekran=None, **kwargs):
        super().__init__(**kwargs)
        self.data_manager = data_manager; self.ogrenci_id = ogrenci_id; self.ana_ekran = ana_ekran
        if ogrenci_id: self.yukle_ogrenci()
    def yukle_ogrenci(self):
        o = self.data_manager.data['ogrenciler'][self.ogrenci_id]
        self.ids.ad_input.text = o.get('ad',''); self.ids.soyad_input.text = o.get('soyad','')
        self.ids.sinif_spinner.text = o.get('ozel_grup') or str(o.get('sinif','5'))
        self.ids.grup_spinner.text = str(o.get('grup','1'))
        container = self.ids.konular_container; container.clear_widgets()
        sinif = o.get('ozel_grup') or str(o.get('sinif','5'))
        for k in self.data_manager.data['konular'].get(sinif, []):
            row = BoxLayout(size_hint_y=None, height=dp(40)); chk = CheckBox(size_hint_x=0.2); chk.konu_id = k['id']
            chk.active = str(k['id']) in o.get('islenen_konular', [])
            row.add_widget(chk); row.add_widget(Label(text=k['baslik'], color=(0,0,0,1))); container.add_widget(row)
    def kaydet(self):
        ad = self.ids.ad_input.text.strip(); soyad = self.ids.soyad_input.text.strip()
        if not ad: return
        sinif_ozel = self.ids.sinif_spinner.text
        grup = self.ids.grup_spinner.text
        islenen = [str(c.konu_id) for c in self.ids.konular_container.walk() if isinstance(c, CheckBox) and c.active]
        if not self.ogrenci_id: self.ogrenci_id = self.data_manager.get_next_ogrenci_id()
        self.data_manager.data['ogrenciler'][self.ogrenci_id] = {
            'ad': ad, 'soyad': soyad, 'sinif': sinif_ozel if sinif_ozel.isdigit() else '5',
            'ozel_grup': '' if sinif_ozel.isdigit() else sinif_ozel,
            'grup': grup, 'islenen_konular': islenen
        }
        self.data_manager.save_data()
        if self.ana_ekran: self.ana_ekran.ogrenci_listesi_guncelle()
        self.dismiss()
    def sil_onay(self):
        if not self.ogrenci_id: return
        content = BoxLayout(orientation='vertical', padding=10, spacing=10)
        content.add_widget(Label(text='Bu öğrenciyi silmek istediğinize emin misiniz?', color=(0,0,0,1)))
        btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=10)
        b1 = Button(text='İptal'); b2 = Button(text='Sil')
        btns.add_widget(b1); btns.add_widget(b2); content.add_widget(btns)
        p = BeyazPopup(title='Silme Onayı', content=content, size_hint=(0.8, 0.3))
        def sil(x):
            del self.data_manager.data['ogrenciler'][self.ogrenci_id]
            self.data_manager.save_data()
            if self.ana_ekran: self.ana_ekran.ogrenci_listesi_guncelle()
            p.dismiss(); self.dismiss()
        b1.bind(on_press=lambda x: p.dismiss()); b2.bind(on_press=sil); p.open()

class AnaEkran(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.data_manager = DataManager()
        self.secili_ogrenciler = set()
        self._ex_press_time = [None]
        self._ex_long_fired = [False]
        Clock.schedule_once(lambda dt: self.ogrenci_listesi_guncelle())

    def ex_kisa_basma(self):
        """EX butonuna basıldığında timer başlat"""
        self._ex_long_fired[0] = False
        self._ex_press_time[0] = Clock.schedule_once(self._ex_uzun_basma_callback, 1.0)

    def ex_uzun_basma(self):
        """EX butonu bırakıldığında - kısa basma ise timer iptal et ve kapat"""
        if self._ex_press_time[0] is not None:
            self._ex_press_time[0].cancel()
            self._ex_press_time[0] = None
        if not self._ex_long_fired[0]:
            # Kısa basma: programı kapat
            App.get_running_app().stop()

    def _ex_uzun_basma_callback(self, dt):
        self._ex_long_fired[0] = True
        self._ex_press_time[0] = None
        zd_menu()

    def ogrenci_listesi_guncelle(self, *args):
        self.ids.ogrenci_listesi.clear_widgets()
        search_text = self.ids.ogrenci_ara.text.lower()
        sinif_filter = self.ids.sinif_spinner.text
        grup_filter = self.ids.grup_spinner.text
        
        ogr_list = sorted(self.data_manager.data['ogrenciler'].items(), key=lambda x: sinif_grup_key(x[1]))
        
        for oid, o in ogr_list:
            if search_text and search_text not in f"{o.get('ad','')} {o.get('soyad','')}".lower(): continue
            if sinif_filter != 'Tümü':
                o_sinif = o.get('ozel_grup') or o.get('sinif')
                if o_sinif != sinif_filter: continue
            if grup_filter != 'Tümü' and o.get('grup') != grup_filter: continue
            
            row = BoxLayout(size_hint_y=None, height=dp(50), spacing=10)
            chk = CheckBox(size_hint_x=0.1, active=(oid in self.secili_ogrenciler))
            chk.ogrenci_id = oid
            chk.bind(active=self.on_checkbox_active)
            
            btn_text = f"{o['ad']} {o['soyad']} ({o.get('ozel_grup') or o.get('sinif')}-{o.get('grup')})"
            btn = Button(text=btn_text, size_hint_x=0.9, color=(0,0,0,1))
            make_rounded(btn, color=(0.95, 0.95, 0.95, 1))
            btn.ogrenci_id = oid
            btn.bind(on_press=lambda x: self.ogrenci_detay_popup(x.ogrenci_id))
            
            row.add_widget(chk); row.add_widget(btn)
            self.ids.ogrenci_listesi.add_widget(row)

    def on_checkbox_active(self, checkbox, value):
        if value: self.secili_ogrenciler.add(checkbox.ogrenci_id)
        else: self.secili_ogrenciler.discard(checkbox.ogrenci_id)
        self.ids.secili_sayisi.text = f"Seçili: {len(self.secili_ogrenciler)}"

    def tumunu_sec(self):
        for child in self.ids.ogrenci_listesi.children:
            for widget in child.children:
                if isinstance(widget, CheckBox): widget.active = True
    
    def secimi_temizle(self):
        for child in self.ids.ogrenci_listesi.children:
            for widget in child.children:
                if isinstance(widget, CheckBox): widget.active = False
        self.secili_ogrenciler.clear()
        self.ids.secili_sayisi.text = "Seçili: 0"

    def kisi_yonet_popup(self):
        KisiYonetPopup(data_manager=self.data_manager, ana_ekran=self).open()

    def konu_yonet_popup(self):
        KonuYonetPopup(data_manager=self.data_manager).open()

    def yedek_popup(self):
        YedekPopup(data_manager=self.data_manager).open()

    def ogrenci_detay_popup(self, oid):
        popup = OgrenciDuzenlePopup(data_manager=self.data_manager, ogrenci_id=oid, ana_ekran=self)
        popup.open()

    def konu_ata(self):
        if not self.secili_ogrenciler: return
        content = BoxLayout(orientation='vertical', spacing=10, padding=10)
        secili_ogrenciler = [
            self.data_manager.data['ogrenciler'][oid]
            for oid in self.secili_ogrenciler
            if oid in self.data_manager.data['ogrenciler']
        ]
        if not secili_ogrenciler:
            return

        # Ekran, seçilen öğrencilerin gerçek sınıf/özel grup bilgisiyle açılır.
        secili_siniflar = list(dict.fromkeys(
            str(o.get('ozel_grup') or o.get('sinif', '5'))
            for o in secili_ogrenciler
        ))
        ilk_sinif = secili_siniflar[0]
        sinif_spinner = Spinner(
            text=ilk_sinif,
            values=secili_siniflar,
            size_hint_y=None,
            height=dp(50),
            # Tek sınıf seçilse bile alanı disabled yapmıyoruz; Kivy disabled
            # durumunda yazıyı soluklaştırdığı için sınıf adı zor okunuyor.
            color=(1, 1, 1, 1),
            background_color=(0.2, 0.6, 1, 1),
            bold=True
        )
        konu_scroll = ScrollView(); konu_listesi = GridLayout(cols=1, spacing=5, size_hint_y=None); konu_listesi.bind(minimum_height=konu_listesi.setter('height'))
        konu_scroll.add_widget(konu_listesi)
        
        def konulari_yukle(spinner, text):
            konu_listesi.clear_widgets()
            # Seçilen öğrencilerin ilgili sınıfta ortak olarak işaretlediği
            # konular işaretli açılır.
            secili_konular = [
                {str(konu_id) for konu_id in o.get('islenen_konular', [])}
                for o in secili_ogrenciler
                if str(o.get('ozel_grup') or o.get('sinif', '5')) == text
            ]
            ortak_islenenler = set.intersection(*secili_konular) if secili_konular else set()
            for k in self.data_manager.data['konular'].get(text, []):
                row = BoxLayout(size_hint_y=None, height=dp(40)); c = CheckBox(size_hint_x=0.2)
                c.konu_id = k['id']; c.active = str(k['id']) in ortak_islenenler
                row.add_widget(c); row.add_widget(Label(text=k['baslik'], color=(0,0,0,1))); konu_listesi.add_widget(row)
        
        sinif_spinner.bind(text=konulari_yukle); konulari_yukle(None, ilk_sinif)
        content.add_widget(sinif_spinner); content.add_widget(konu_scroll)
        btns = BoxLayout(size_hint_y=None, height=dp(50), spacing=10)
        b1 = Button(text='İptal'); b2 = Button(text='Ata')
        btns.add_widget(b1); btns.add_widget(b2); content.add_widget(btns)
        p = BeyazPopup(title='Konu Ata', content=content, size_hint=(0.9, 0.8))
        
        def ata(x):
            secili_konular = [str(c.konu_id) for c in konu_listesi.walk() if isinstance(c, CheckBox) and c.active]
            for oid in self.secili_ogrenciler:
                o = self.data_manager.data['ogrenciler'][oid]
                # Birden fazla sınıf seçilmişse yalnızca ekranda gösterilen
                # sınıfa ait öğrencileri güncelle.
                ogrenci_sinifi = str(o.get('ozel_grup') or o.get('sinif', '5'))
                if ogrenci_sinifi != sinif_spinner.text:
                    continue
                mevcut = set(o.get('islenen_konular', []))
                mevcut.update(secili_konular)
                o['islenen_konular'] = list(mevcut)
            self.data_manager.save_data(); p.dismiss(); self.secimi_temizle(); self.ogrenci_listesi_guncelle()
        
        b1.bind(on_press=lambda x: p.dismiss()); b2.bind(on_press=ata); p.open()

class ZDTakipApp(App):
    def build(self):
        Window.clearcolor = (0.98, 0.98, 0.96, 1)
        return AnaEkran()

if __name__ == '__main__':
    ZDTakipApp().run()
'''

SOURCES['zdkira.py'] = '''# ZDKIRA UYGULAMASIDIR - STABİL SÜRÜM
import os
import json
import shutil
import glob
import datetime
import traceback

from kivy.uix.widget import Widget
from kivy.logger import Logger
from kivy.uix.filechooser import FileChooserListView
from kivy.utils import platform
from kivy.graphics import Color, RoundedRectangle, Rectangle
from kivy.uix.popup import Popup
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.uix.switch import Switch
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.app import App
from kivy.utils import get_color_from_hex

# --- TAM EKRAN + AÇIK TEMA ---
Window.fullscreen = 'auto'
Window.clearcolor = get_color_from_hex('#F8F9FA')

def get_external_storage_path():
        if platform == 'android':
            try:
                from android.storage import primary_external_storage_path
                return primary_external_storage_path()
            except ImportError:
                return os.path.expanduser('~')
        return os.path.expanduser('~')
        
class ZDKiraApp(App):
    
    def make_rounded(self, widget, color, radius=[20,]):
        widget.background_color = (0, 0, 0, 0)
        widget.background_normal = ''
        with widget.canvas.before:
            Color(*color)
            widget.rect = RoundedRectangle(pos=widget.pos, size=widget.size, radius=radius)
        widget.bind(pos=lambda inst, val: setattr(inst.rect, 'pos', val),
                    size=lambda inst, val: setattr(inst.rect, 'size', val))

    def on_back_button(self, window, key, *args):
        if key == 27:
            self.show_exit_popup()
            return True
        return False

    def show_exit_popup(self):
        if hasattr(self, '_exit_popup') and self._exit_popup.is_open:
            return
        try:
            text_light = self.text_light
            success_color = self.success
            danger_color = self.danger
        except AttributeError:
            text_light = (1, 1, 1, 1)
            success_color = (0.15, 0.68, 0.38, 1)
            danger_color = (0.91, 0.29, 0.24, 1)

        content = BoxLayout(orientation='vertical', padding=20, spacing=20)
        content.add_widget(Label(text='Programdan çıkıyorsunuz?', font_size='18sp', color=text_light))
        
        button_layout = BoxLayout(size_hint_y=None, height=120, spacing=10)
        btn_evet = Button(text='Evet', background_color=danger_color, color=text_light)
        self.make_rounded(btn_evet, danger_color)
        btn_hayir = Button(text='Hayır', background_color=success_color, color=text_light)
        self.make_rounded(btn_hayir, success_color)
        button_layout.add_widget(btn_hayir)
        button_layout.add_widget(btn_evet)
        content.add_widget(button_layout)
        
        self._exit_popup = Popup(title='Çıkış Onayı', content=content, size_hint=(0.7, 0.4), auto_dismiss=False)
        
        def cikis_yap(instance):
            self._exit_popup.dismiss()
            App.get_running_app().stop()

        def iptal_et(instance):
            self._exit_popup.dismiss()
            if hasattr(self, '_exit_popup'):
                del self._exit_popup

        btn_evet.bind(on_press=cikis_yap)
        btn_hayir.bind(on_press=iptal_et)
        
        def on_dismiss(instance):
            if hasattr(self, '_exit_popup'):
                del self._exit_popup
        self._exit_popup.bind(on_dismiss=on_dismiss)
        self._exit_popup.open()

    def load_data(self):
        self.data_file = "ZDkiraYDK.json"
        self.data = {"mulkler": [], "kiracilar": []}
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r', encoding='utf-8') as f:
                    loaded_data = json.load(f)
                    if isinstance(loaded_data, dict):
                        self.data.update(loaded_data)
                        
                        # Eski verilere kisi_id ekle
                        for k in self.data.get("kiracilar", []):
                            if "kisi_id" not in k:
                                k["kisi_id"] = f"{k.get('ad_soyad')}_{k.get('mulk_ad')}"
                        
            except Exception as e:
                Logger.error(f"Veri yükleme hatası: {e}")
        self.auto_backup = self.data.get('auto_backup', False)
        self.backup_interval = self.data.get('backup_interval', 1)
        self.last_backup_date = self.data.get('last_backup_date', '')
        self.backup_path = self.data.get('backup_path', '')

    def save_data(self):
        self.data["backup_path"] = self.backup_path
        self.data['auto_backup'] = self.auto_backup
        self.data['backup_interval'] = self.backup_interval
        self.data['last_backup_date'] = self.last_backup_date
        with open(self.data_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=4)

    def build(self):
        # Kısa basma ve uzun basma değişkenleri
        self._cikis_press_timer = [None]
        self._cikis_long_fired = [False]

        try:
            self.load_data()
            
            self.header_bg = get_color_from_hex('#3498DB')
            self.text_dark = get_color_from_hex('#2C3E50')
            self.text_light = get_color_from_hex('#FFFFFF')
            self.primary = get_color_from_hex('#2980B9')
            self.secondary = get_color_from_hex('#3498DB')
            self.success = get_color_from_hex('#27AE60')
            self.danger = get_color_from_hex('#E74C3C')
            self.warning = get_color_from_hex('#F39C12')
            self.accent_color = get_color_from_hex('#1ABC9C')
            
            Window.bind(on_keyboard=self.on_back_button)
            
            self.main_layout = FloatLayout()
            self.create_main_screen()
            
            Clock.schedule_once(self.check_auto_backup, 5)
            return self.main_layout
        except Exception as e:
            Logger.error(f"Build hatası: {e}")
            Logger.error(traceback.format_exc())
            return Label(text=f"HATA: {str(e)}", color=(1,0,0,1))

    def go_back(self, instance):
        self.main_layout.clear_widgets()
        self.create_main_screen()

    def _start_long_press_timer(self, instance):
        self._cikis_long_fired[0] = False
        self._cikis_press_timer[0] = Clock.schedule_once(lambda dt: self._trigger_long_press_exit(instance), 1.0)

    def _cancel_long_press_timer(self, instance):
        if self._cikis_press_timer[0] is not None:
            self._cikis_press_timer[0].cancel()
            self._cikis_press_timer[0] = None
        if not self._cikis_long_fired[0]:
            App.get_running_app().stop()

    def _trigger_long_press_exit(self, instance):
        self._cikis_long_fired[0] = True
        self._cikis_press_timer[0] = None
        zd_menu()

#3
    def create_main_screen(self):
        self.main_layout.clear_widgets()
        
        header = Label(text='ZD KİRA TAKİP', size_hint=(0.9, 0.12), pos_hint={'x': 0.05, 'top': 0.95},
                       color=self.text_light, bold=True, font_size='20sp', halign='center')
        with header.canvas.before:
            Color(*self.header_bg)
            self.header_rect = RoundedRectangle(pos=header.pos, size=header.size, radius=[20,])
        header.bind(pos=lambda inst, val: setattr(self.header_rect, 'pos', val),
                    size=lambda inst, val: setattr(self.header_rect, 'size', val))
        self.main_layout.add_widget(header)
    
        buttons = [
            ("KİRALANAN\\nEkle-Sil", self.open_mulk_ekle, self.primary),
            ("KİRACI\\nEkle-Sil", self.open_kiraci_ekle, self.secondary),
            ("KİRA\\nAl", self.open_kira_al, self.success),
            ("KİRA\\nARTIŞ", self.open_artis_hesapla, self.accent_color),
            ("ÖDEMELER", self.open_odemeler, self.primary),
            ("AYARLAR", self.open_yedek, self.warning),
            ("ÇIKIŞ", None, self.danger),
            ("KİRACILAR", self.open_kiraci_liste, self.secondary)
        ]
    
        for i, (text, callback, color) in enumerate(buttons):
            row = i // 2
            col = i % 2
            x = 0.05 if col == 0 else 0.55
            y = 0.70 - row * 0.15
            btn = Button(text=text, size_hint=(0.4, 0.12), pos_hint={'x': x, 'y': y},
                         color=self.text_light, font_size='18sp', bold=True, halign='center',
                         background_color=(0,0,0,0), background_normal='')
            with btn.canvas.before:
                Color(*color)
                btn.rect = RoundedRectangle(pos=btn.pos, size=btn.size, radius=[20,])
            btn.bind(pos=lambda inst, val: setattr(inst.rect, 'pos', val),
                     size=lambda inst, val: setattr(inst.rect, 'size', val))
            if text == "ÇIKIŞ":
                btn.bind(on_press=self._start_long_press_timer, on_release=self._cancel_long_press_timer)
            else:
                btn.bind(on_press=callback)
            self.main_layout.add_widget(btn)
    
    def ay_farki_hesapla(self, bas_ay, bas_yil, bit_ay, bit_yil):
        try:
            if bas_yil == bit_yil:
                return bit_ay - bas_ay + 1
            else:
                return (12 - bas_ay + 1) + bit_ay + (12 * (bit_yil - bas_yil - 1))
        except:
            return 0
    
    def kira_durumu_renk(self, bitis_tarihi_str):
        try:
            gun, ay, yil = map(int, bitis_tarihi_str.split('.'))
            yil += 2000 if yil < 50 else 1900
            bitis = datetime.date(yil, ay, gun)
            bugun = datetime.date.today()
            fark = (bitis - bugun).days
            if fark <= 30:
                return self.danger
            elif fark <= 60:
                return self.success
            else:
                return None
        except:
            return None
#4
    def open_artis_hesapla(self, instance):
        self.main_layout.clear_widgets()
        self.create_artis_hesapla_screen()
    
    def create_artis_hesapla_screen(self):
        layout = FloatLayout()
        
        # Başlık
        title = Label(text='KİRA ARTİŞ HESAPLAMA', size_hint=(0.9, 0.08), pos_hint={'x': 0.05, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        # Eski Kira
        layout.add_widget(Label(text='Eski Kira (TL):', size_hint=(0.35, 0.06), pos_hint={'x': 0.05, 'y': 0.82},
                                color=self.text_dark, font_size='16sp', halign='left'))
        self.eski_kira_input = TextInput(multiline=False, input_filter='float', size_hint=(0.55, 0.06),
                                         pos_hint={'x': 0.40, 'y': 0.82}, hint_text='0', font_size='20sp',
                                         halign='center', padding=[10,20,10,10])
        layout.add_widget(self.eski_kira_input)
        
        # Artış Yüzdesi
        layout.add_widget(Label(text='Artış Yüzdesi (%):', size_hint=(0.35, 0.06), pos_hint={'x': 0.05, 'y': 0.72},
                                color=self.text_dark, font_size='16sp', halign='left'))
        self.artis_yuzde_input = TextInput(multiline=False, input_filter='float', size_hint=(0.55, 0.06),
                                           pos_hint={'x': 0.40, 'y': 0.72}, hint_text='0', font_size='20sp',
                                           halign='center', padding=[10,20,10,10])
        layout.add_widget(self.artis_yuzde_input)
        
        # Yeni Kira
        layout.add_widget(Label(text='Yeni Kira (TL):', size_hint=(0.35, 0.06), pos_hint={'x': 0.05, 'y': 0.62},
                                color=self.text_dark, font_size='16sp', halign='left'))
        self.yeni_kira_input = TextInput(multiline=False, input_filter='float', size_hint=(0.55, 0.06),
                                         pos_hint={'x': 0.40, 'y': 0.62}, hint_text='0', font_size='20sp',
                                         halign='center', padding=[10,20,10,10])
        layout.add_widget(self.yeni_kira_input)
        
        # Bilgi etiketi
        self.bilgi_label = Label(text='İki alanı doldurun, üçüncüsü otomatik hesaplanır', 
                                 size_hint=(0.9, 0.05), pos_hint={'x': 0.05, 'y': 0.53},
                                 color=self.accent_color, font_size='14sp', halign='center')
        layout.add_widget(self.bilgi_label)
        
        # Hesapla Butonu
        btn_hesapla = Button(text='HESAPLA', size_hint=(0.4, 0.10), pos_hint={'x': 0.05, 'y': 0.40},
                             color=self.text_light, font_size='20sp', bold=True, background_color=self.success)
        self.make_rounded(btn_hesapla, self.success)
        btn_hesapla.bind(on_press=self.artis_hesapla)
        layout.add_widget(btn_hesapla)
        
        # Temizle Butonu
        btn_temizle = Button(text='TEMİZLE', size_hint=(0.4, 0.10), pos_hint={'x': 0.55, 'y': 0.40},
                             color=self.text_light, font_size='20sp', bold=True, background_color=self.warning)
        self.make_rounded(btn_temizle, self.warning)
        btn_temizle.bind(on_press=self.artis_temizle)
        layout.add_widget(btn_temizle)
        
        # Geri Butonu
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)
    
    def artis_hesapla(self, instance):
        try:
            eski_text = self.eski_kira_input.text.strip()
            yuzde_text = self.artis_yuzde_input.text.strip()
            yeni_text = self.yeni_kira_input.text.strip()
            
            # Eski Kira ve Yüzde girilmişse Yeni Kira'yı hesapla
            if eski_text and yuzde_text:
                eski = float(eski_text)
                yuzde = float(yuzde_text)
                yeni = eski * (1 + yuzde / 100)
                self.yeni_kira_input.text = f"{yeni:.2f}"
                self.bilgi_label.text = f"Hesaplandı: {eski:.2f} + %{yuzde:.2f} = {yeni:.2f}"
                self.bilgi_label.color = self.success
            
            # Eski Kira ve Yeni Kira girilmişse Yüzde'yi hesapla
            elif eski_text and yeni_text:
                eski = float(eski_text)
                yeni = float(yeni_text)
                if eski > 0:
                    yuzde = ((yeni - eski) / eski) * 100
                    self.artis_yuzde_input.text = f"{yuzde:.2f}"
                    self.bilgi_label.text = f"Hesaplandı: {eski:.2f} -> {yeni:.2f} (%{yuzde:.2f})"
                    self.bilgi_label.color = self.success
                else:
                    self.bilgi_label.text = "Eski kira 0 olamaz!"
                    self.bilgi_label.color = self.danger
            
            # Yüzde ve Yeni Kira girilmişse Eski Kira'yı hesapla
            elif yuzde_text and yeni_text:
                yuzde = float(yuzde_text)
                yeni = float(yeni_text)
                if yuzde != -100:
                    eski = yeni / (1 + yuzde / 100)
                    self.eski_kira_input.text = f"{eski:.2f}"
                    self.bilgi_label.text = f"Hesaplandı: {eski:.2f} + %{yuzde:.2f} = {yeni:.2f}"
                    self.bilgi_label.color = self.success
                else:
                    self.bilgi_label.text = "Yüzde -100 olamaz!"
                    self.bilgi_label.color = self.danger
            else:
                self.bilgi_label.text = "Lütfen en az iki alanı doldurun!"
                self.bilgi_label.color = self.danger
                
        except ValueError:
            self.bilgi_label.text = "Geçerli sayılar girin!"
            self.bilgi_label.color = self.danger
        except Exception as e:
            self.bilgi_label.text = f"Hata: {str(e)}"
            self.bilgi_label.color = self.danger
    
    def artis_temizle(self, instance):
        self.eski_kira_input.text = ""
        self.artis_yuzde_input.text = ""
        self.yeni_kira_input.text = ""
        self.bilgi_label.text = "İki alanı doldurun, üçüncüsü otomatik hesaplanır"
        self.bilgi_label.color = self.accent_color
#5
    def open_odemeler(self, instance):
        self.main_layout.clear_widgets()
        self.create_odemeler_screen()
    
    def create_odemeler_screen(self):
        layout = FloatLayout()
        
        # Başlık
        title = Label(text='ÖDEME DOSYALARI', size_hint=(0.9, 0.08), pos_hint={'x': 0.05, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        # Klasör yolu gösterimi
        odeme_dir = self.get_odeme_dizini()
        self.odeme_path_label = Label(text=f'Klasör: {odeme_dir}', size_hint=(0.9, 0.04), 
                                      pos_hint={'x': 0.05, 'y': 0.90},
                                      color=self.accent_color, font_size='12sp', halign='center')
        layout.add_widget(self.odeme_path_label)
        
        # FileChooser
        filechooser = FileChooserListView(
            path=odeme_dir,
            size_hint=(0.9, 0.68),
            pos_hint={'x': 0.05, 'y': 0.18}
        )

        # Liste yazılarını koyu renge boya (Name/Size başlığı, ../ ve dosya adları)
        import re
        boyut_deseni = re.compile(r'^\\d+([.,]\\d+)?\\s*(B|KB|MB|GB|TB|bytes?)$', re.IGNORECASE)

        def listeyi_boya(*args):
            for w in filechooser.walk():
                if isinstance(w, Button):
                    continue
                if isinstance(w, Label):
                    # "Size" başlığını ve dosya boyutu sütununu gizle
                    if w.text == 'Size':
                        w.text = ''
                        w.size_hint_x = None
                        w.width = 0
                        w.opacity = 0
                        continue
                    w.color = self.text_dark
                    # Dosya satırlarındaki boyut etiketini ("247 KB") gizle
                    if boyut_deseni.match((w.text or '').strip()):
                        w.text = ''
                        w.size_hint_x = None
                        w.width = 0
                        w.opacity = 0
            # Alt butonların yazı rengini sabit beyaz tut
            for b in (btn_whatsapp, btn_geri):
                b.color = self.text_light

        def boya_planla(*args):
            Clock.schedule_once(listeyi_boya, 0)

        filechooser.bind(
            path=boya_planla,
            on_entry_added=boya_planla,
            on_subentry_to_entry=boya_planla,
            on_entries_cleared=boya_planla
        )
        Clock.schedule_once(listeyi_boya, 0)
        Clock.schedule_once(listeyi_boya, 0.3)

        # Ekran açıkken yazıları düzenli kontrol et, ekrandan çıkılınca dur
        def periyodik_boya(dt):
            if filechooser.get_root_window() is None:
                return False
            listeyi_boya()
        Clock.schedule_interval(periyodik_boya, 0.5)

        layout.add_widget(filechooser)
        
        # Butonlar
        btn_layout = BoxLayout(size_hint=(0.9, 0.08), pos_hint={'x': 0.05, 'y': 0.05}, spacing=10)
        
        btn_whatsapp = Button(text='WhatsApp', color=self.text_light, font_size='16sp', 
                              bold=True, background_color=self.success)
        self.make_rounded(btn_whatsapp, self.success)
        
        btn_geri = Button(text='GERİ', color=self.text_light, font_size='16sp', 
                          bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        
        btn_layout.add_widget(btn_whatsapp)
        btn_layout.add_widget(btn_geri)
        layout.add_widget(btn_layout)
        
        # WhatsApp gönderme fonksiyonu
        def whatsapp_gonder(instance):
            if filechooser.selection:
                dosya = filechooser.selection[0]
                if os.path.isfile(dosya):
                    self.android_paylas(dosya)
                else:
                    self.goster_mesaj("Lütfen bir dosya seçin!")
            else:
                self.goster_mesaj("Lütfen bir dosya seçin!")
        
        btn_whatsapp.bind(on_press=whatsapp_gonder)
        btn_geri.bind(on_press=self.go_back)

        # --- DOSYA SEÇİLİNCE İÇERİĞİ GÖSTER ---
        def dosya_onizle(dosya):
            # Açık bir önizleme varsa tekrar açma
            if getattr(self, '_onizleme_popup', None) is not None:
                return
            ad = os.path.basename(dosya)
            uzanti = ad.lower().rsplit('.', 1)[-1] if '.' in ad else ''
            icerik = BoxLayout(orientation='vertical', padding=10, spacing=10)

            if uzanti in ('png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp'):
                # Resim dosyası
                from kivy.uix.image import Image
                if hasattr(Image, 'fit_mode'):
                    img = Image(source=dosya, fit_mode='contain')
                else:
                    img = Image(source=dosya, allow_stretch=True, keep_ratio=True)
                try:
                    img.reload()
                except Exception:
                    pass
                icerik.add_widget(img)
            else:
                # Metin dosyası (txt, json, vb.)
                try:
                    with open(dosya, 'r', encoding='utf-8', errors='replace') as f:
                        metin = f.read(20000)
                except Exception as e:
                    metin = f'Dosya okunamadı:\\n{e}'
                sv = ScrollView()
                lbl = Label(text=metin, size_hint_y=None, halign='left', valign='top',
                            font_size='14sp', color=(1, 1, 1, 1))
                lbl.bind(width=lambda inst, w: setattr(inst, 'text_size', (w, None)))
                lbl.bind(texture_size=lambda inst, ts: setattr(inst, 'height', ts[1]))
                sv.add_widget(lbl)
                icerik.add_widget(sv)

            alt = BoxLayout(size_hint_y=None, height=120, spacing=10)
            btn_wp = Button(text='WhatsApp', color=self.text_light, bold=True,
                            font_size='16sp', background_color=self.success)
            self.make_rounded(btn_wp, self.success)
            btn_kapat = Button(text='KAPAT', color=self.text_light, bold=True,
                               font_size='16sp', background_color=self.danger)
            self.make_rounded(btn_kapat, self.danger)
            alt.add_widget(btn_wp)
            alt.add_widget(btn_kapat)
            icerik.add_widget(alt)

            popup = Popup(title=ad, content=icerik, size_hint=(0.95, 0.9), auto_dismiss=False)
            self._onizleme_popup = popup

            def kapaninca(*a):
                self._onizleme_popup = None
                # Aynı dosyaya tekrar dokununca yeniden açılabilsin
                filechooser.selection = []
            popup.bind(on_dismiss=kapaninca)

            btn_kapat.bind(on_press=popup.dismiss)
            btn_wp.bind(on_press=lambda x: self.android_paylas(dosya))
            popup.open()

        def secim_degisti(instance, secim):
            if secim and os.path.isfile(secim[0]):
                dosya_onizle(secim[0])

        filechooser.bind(selection=secim_degisti)

        self.main_layout.add_widget(layout)
    
    def get_odeme_dizini(self):
        # Önce backup_path'i kontrol et
        b_path = self.backup_path
        if b_path and os.path.exists(b_path):
            odeme_dir = os.path.join(b_path, "ödemeler")
        else:
            # Uygulama klasörü içinde
            odeme_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ödemeler")
        
        # Dizin yoksa oluştur
        if not os.path.exists(odeme_dir):
            try:
                os.makedirs(odeme_dir, exist_ok=True)
            except:
                pass
        return odeme_dir
    
    def goster_mesaj(self, mesaj):
        popup = Popup(title='Bilgi', content=Label(text=mesaj), size_hint=(0.7, 0.3))
        popup.open()
    
    def android_paylas(self, dosya_yolu):
        try:
            from jnius import autoclass, cast
            # Android güvenlik politikasını devre dışı bırakan kritik kısım
            StrictMode = autoclass('android.os.StrictMode')
            VmPolicyBuilder = autoclass('android.os.StrictMode$VmPolicy$Builder')
            policy = VmPolicyBuilder().build()
            StrictMode.setVmPolicy(policy)
            
            # Paylaşım Intent'i
            Intent = autoclass('android.content.Intent')
            Uri = autoclass('android.net.Uri')
            File = autoclass('java.io.File')
            Parcelable = autoclass('android.os.Parcelable')
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
    
            uri = Uri.fromFile(File(dosya_yolu))
            intent = Intent(Intent.ACTION_SEND)
            
            # Dosya türünü belirle
            if dosya_yolu.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.bmp')):
                intent.setType("image/*")
            else:
                intent.setType("*/*")
            
            intent.putExtra(Intent.EXTRA_STREAM, cast(Parcelable, uri))
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            
            # WhatsApp öncelikli gönderim
            intent.setPackage("com.whatsapp")
            try:
                PythonActivity.mActivity.startActivity(intent)
            except:
                # WhatsApp yoksa seçiciyi aç
                intent.setPackage(None)
                chooser = Intent.createChooser(intent, cast('java.lang.CharSequence', 
                                            autoclass('java.lang.String')("Paylaş")))
                PythonActivity.mActivity.startActivity(chooser)
                
        except Exception as e:
            Logger.error(f"WhatsApp paylaşım hatası: {e}")
            self.goster_mesaj(f"Paylaşım hatası:\\n{str(e)[:100]}")
#6
    def open_mulk_ekle(self, instance):
        self.main_layout.clear_widgets()
        self.create_mulk_ekle_screen()
    
    def create_mulk_ekle_screen(self):
        layout = FloatLayout()
        title = Label(text='KİRALANAN EKLE', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        layout.add_widget(Label(text='Mülk Adı:', size_hint=(0.25, 0.08), pos_hint={'x': 0.05, 'y': 0.85},
                                color=self.text_dark, font_size='20sp', halign='right'))
        self.mulk_ad_input = TextInput(multiline=False, size_hint=(0.6, 0.06), pos_hint={'x': 0.35, 'y': 0.85},
                                       hint_text='Örn: Ev-1', font_size='16sp', halign='center', padding=[10,26,10,10])
        layout.add_widget(self.mulk_ad_input)
        
        layout.add_widget(Label(text='Kira Miktarı:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.75},
                                color=self.text_dark, font_size='16sp', halign='right'))
        self.kira_miktar_input = TextInput(multiline=False, input_type='number', size_hint=(0.6, 0.06),
                                           pos_hint={'x': 0.35, 'y': 0.75}, hint_text='0', font_size='16sp',
                                           halign='center', padding=[10,26,10,10])
        layout.add_widget(self.kira_miktar_input)
        
        btn_kaydet = Button(text='KAYDET', size_hint=(0.3, 0.08), pos_hint={'x': 0.1, 'y': 0.60},
                            color=self.text_light, font_size='18sp', bold=True, background_color=self.success)
        self.make_rounded(btn_kaydet, self.success)
        btn_kaydet.bind(on_press=self.save_mulk)
        layout.add_widget(btn_kaydet)
        
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.6, 'y': 0.60},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        scroll_view = ScrollView(size_hint=(0.9, 0.5), pos_hint={'x': 0.05, 'y': 0.05})
        self.mulk_list_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=50)
        self.mulk_list_layout.bind(minimum_height=self.mulk_list_layout.setter('height'))
        scroll_view.add_widget(self.mulk_list_layout)
        layout.add_widget(scroll_view)
        
        self.main_layout.add_widget(layout)
        self.refresh_mulk_list()
    
    def save_mulk(self, instance):
        ad = self.mulk_ad_input.text.strip()
        miktar = self.kira_miktar_input.text.strip()
        if not ad or not miktar:
            Popup(title='Hata', content=Label(text='Mülk adı ve kira miktarı zorunludur!'), size_hint=(0.7, 0.3)).open()
            return
        try:
            miktar = int(miktar)
            if miktar <= 0: raise ValueError
        except:
            Popup(title='Hata', content=Label(text='Geçerli bir kira miktarı girin!'), size_hint=(0.7, 0.3)).open()
            return
        for m in self.data["mulkler"]:
            if m["ad"].lower() == ad.lower():
                Popup(title='Uyarı', content=Label(text='Bu mülk zaten kayıtlı!'), size_hint=(0.7, 0.3)).open()
                return
        self.data["mulkler"].append({"ad": ad, "kira": miktar})
        self.data["mulkler"] = sorted(self.data["mulkler"], key=lambda x: x["ad"].lower())
        self.save_data()
        self.mulk_ad_input.text = ""
        self.kira_miktar_input.text = ""
        self.refresh_mulk_list()
    
    def refresh_mulk_list(self):
        self.mulk_list_layout.clear_widgets()
        for mulk in self.data["mulkler"]:
            row = FloatLayout(size_hint_y=None, height=60)
            ad_label = Label(text=mulk["ad"], size_hint=(0.7, 1), pos_hint={'x': 0, 'y': 0},
                             color=self.text_dark, font_size='16sp', halign='left')
            row.add_widget(ad_label)
            kira_label = Label(text=str(mulk["kira"]), size_hint=(0.3, 1), pos_hint={'x': 0.7, 'y': 0},
                               color=self.accent_color, font_size='16sp', bold=True, halign='right')
            row.add_widget(kira_label)
            def on_mulk_touch(label, touch, m=mulk):
                if label.collide_point(*touch.pos):
                    self.delete_mulk_popup(m)
                    return True
                return False
            ad_label.bind(on_touch_down=on_mulk_touch)
            self.mulk_list_layout.add_widget(row)
    
    def delete_mulk_popup(self, mulk):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=f'Silinsin mi?\\nMülk: {mulk["ad"]}', halign='center', font_size='16sp'))
        btn_sil = Button(text='SİL', size_hint_y=None, height=200, background_color=self.danger)
        self.make_rounded(btn_sil, self.danger)
        btn_vazgec = Button(text='VAZGEÇ', size_hint_y=None, height=200)
        self.make_rounded(btn_vazgec, self.primary)
        content.add_widget(btn_sil)
        content.add_widget(btn_vazgec)
        popup = Popup(title='Mülk Sil', content=content, size_hint=(0.7, 0.4), auto_dismiss=False)
        def confirm_delete(instance):
            self.data["mulkler"] = [m for m in self.data["mulkler"] if m["ad"] != mulk["ad"]]
            self.save_data()
            self.refresh_mulk_list()
            popup.dismiss()
        def cancel_delete(instance):
            popup.dismiss()
        btn_sil.bind(on_press=confirm_delete)
        btn_vazgec.bind(on_press=cancel_delete)
        popup.open()
#7
    def open_kiraci_ekle(self, instance):
        self.main_layout.clear_widgets()
        self.create_kiraci_ekle_screen()
    
    def create_kiraci_ekle_screen(self):
        layout = FloatLayout()
        title = Label(text='KİRACI EKLE', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        layout.add_widget(Label(text='Ad Soyad:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.85},
                                color=self.text_dark, font_size='16sp', halign='right'))
        self.kiraci_ad_input = TextInput(multiline=False, size_hint=(0.6, 0.06), pos_hint={'x': 0.35, 'y': 0.85},
                                         hint_text='Ali Veli', font_size='16sp', halign='center', padding=[10,26,10,10])
        layout.add_widget(self.kiraci_ad_input)
        
        layout.add_widget(Label(text='Mülk Adı:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.75},
                                color=self.text_dark, font_size='16sp', halign='right'))
        mulkler = [m["ad"] for m in self.data.get("mulkler", [])]
        if not mulkler:
            mulkler = ["(Mülk Yok)"]
        self.mulk_spinner = Spinner(text=mulkler[0], values=mulkler, size_hint=(0.6, 0.06),
                                    pos_hint={'x': 0.35, 'y': 0.75}, font_size='16sp')
        self.make_rounded(self.mulk_spinner, self.secondary)
        layout.add_widget(self.mulk_spinner)
        
        layout.add_widget(Label(text='Depozito Tutarı:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.65},
                                color=self.text_dark, font_size='16sp', halign='right'))
        self.pesinat_tutar_input = TextInput(multiline=False, input_type='number', size_hint=(0.6, 0.06),
                                             pos_hint={'x': 0.35, 'y': 0.65}, hint_text='0', font_size='16sp',
                                             halign='center', padding=[10,26,10,10])
        layout.add_widget(self.pesinat_tutar_input)
        
        layout.add_widget(Label(text='Kira Tutarı:', size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': 0.55},
                                color=self.text_dark, font_size='16sp', halign='right'))
        self.kira_tutar_input = TextInput(multiline=False, input_type='number', size_hint=(0.6, 0.06),
                                          pos_hint={'x': 0.35, 'y': 0.55}, hint_text='0', font_size='16sp',
                                          halign='center', padding=[10,26,10,10])
        layout.add_widget(self.kira_tutar_input)
        
        y_pos = 0.45
        spacing = 0.08
        self._add_tarih_satiri(layout, "Depozito Tarihi:", y_pos, 'pesinat')
        y_pos -= spacing
        self._add_tarih_satiri(layout, "Kira Başlangıç:", y_pos, 'baslangic')
        y_pos -= spacing
        self._add_tarih_satiri(layout, "Kira Bitiş:", y_pos, 'bitis')
        
        btn_kirala = Button(text='KİRALA', size_hint=(0.25, 0.08), pos_hint={'x': 0.05, 'y': 0.01},
                            color=self.text_light, font_size='18sp', bold=True, background_color=self.success)
        self.make_rounded(btn_kirala, self.success)
        btn_kirala.bind(on_press=self.kiraci_kaydet)
        layout.add_widget(btn_kirala)
        
        btn_kiracilar = Button(text='KİRACILAR', size_hint=(0.32, 0.08), pos_hint={'x': 0.34, 'y': 0.01},
                               color=self.text_light, font_size='18sp', bold=True, background_color=self.secondary)
        self.make_rounded(btn_kiracilar, self.secondary)
        btn_kiracilar.bind(on_press=self.open_kiraci_liste)
        layout.add_widget(btn_kiracilar)
        
        btn_geri = Button(text='GERİ', size_hint=(0.25, 0.08), pos_hint={'x': 0.7, 'y': 0.01},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)
    
    def _add_tarih_satiri(self, layout, label_text, y_pos, prefix):
        label = Label(text=label_text, size_hint=(0.25, 0.06), pos_hint={'x': 0.05, 'y': y_pos},
                      color=self.text_dark, font_size='16sp', halign='right')
        layout.add_widget(label)
        gun_spinner = Spinner(text='01', values=[f"{i:02}" for i in range(1,32)], 
                              size_hint=(0.12, 0.06), pos_hint={'x': 0.35, 'y': y_pos}, font_size='16sp')
        self.make_rounded(gun_spinner, self.secondary)
        ay_spinner = Spinner(text='01', values=[f"{i:02}" for i in range(1,13)], 
                             size_hint=(0.12, 0.06), pos_hint={'x': 0.48, 'y': y_pos}, font_size='16sp')
        self.make_rounded(ay_spinner, self.secondary)
        yil_spinner = Spinner(text='25', values=[f"{i:02}" for i in range(24,35)], 
                              size_hint=(0.12, 0.06), pos_hint={'x': 0.61, 'y': y_pos}, font_size='16sp')
        self.make_rounded(yil_spinner, self.secondary)
        setattr(self, f'{prefix}_gun', gun_spinner)
        setattr(self, f'{prefix}_ay', ay_spinner)
        setattr(self, f'{prefix}_yil', yil_spinner)
        layout.add_widget(gun_spinner)
        layout.add_widget(ay_spinner)
        layout.add_widget(yil_spinner)
    
    def kiraci_kaydet(self, instance):
        ad = self.kiraci_ad_input.text.strip()
        mulk = self.mulk_spinner.text
        if mulk == "(Mülk Yok)":
            Popup(title='Hata', content=Label(text='Önce bir mülk ekleyin!'), size_hint=(0.7, 0.3)).open()
            return
        try:
            pesinat = int(self.pesinat_tutar_input.text or 0)
            kira = int(self.kira_tutar_input.text or 0)
            if not ad or kira <= 0: raise ValueError
        except:
            Popup(title='Hata', content=Label(text='Geçerli veri girin!'), size_hint=(0.7, 0.3)).open()
            return
    
        pes_tarih = f"{self.pesinat_gun.text}.{self.pesinat_ay.text}.{self.pesinat_yil.text}"
        bas_tarih = f"{self.baslangic_gun.text}.{self.baslangic_ay.text}.{self.baslangic_yil.text}"
        bit_tarih = f"{self.bitis_gun.text}.{self.bitis_ay.text}.{self.bitis_yil.text}"
    
        odeme_planı = [{"tip": "ana", "aciklama": "Depozito", "tarih": pes_tarih, "tutar": pesinat, "odenen": 0}]
        ay_sayisi = self.ay_farki_hesapla(int(self.baslangic_ay.text), int(self.baslangic_yil.text),
                                          int(self.bitis_ay.text), int(self.bitis_yil.text))
        current_ay = int(self.baslangic_ay.text)
        current_yil = int(self.baslangic_yil.text)
        for i in range(ay_sayisi):
            tarih = f"{self.baslangic_gun.text}.{current_ay:02}.{current_yil:02}"
            odeme_planı.append({"tip": "ana", "aciklama": f"Kira {i+1:02}", "tarih": tarih, "tutar": kira, "odenen": 0, "id": f"ana_{i+1}_{tarih}"})
            current_ay += 1
            if current_ay > 12:
                current_ay = 1
                current_yil += 1
    
        yeni_kiraci = {
            "ad_soyad": ad, "mulk_ad": mulk, "pesinat": pesinat, "kira_tutari": kira,
            "pesinat_tarihi": pes_tarih, "baslangic": bas_tarih, "bitis": bit_tarih,
            "odeme_planı": odeme_planı
        }
        self.data["kiracilar"].append(yeni_kiraci)
        self.save_data()
    
        self.secilen_kiraci = yeni_kiraci
        self.show_odeme_plani_ekrani()
    
        self.kiraci_ad_input.text = ""
        self.pesinat_tutar_input.text = ""
        self.kira_tutar_input.text = ""
    
    def show_odeme_plani_ekrani(self):
        self.main_layout.clear_widgets()
        layout = FloatLayout()
    
        baslik = f"{self.secilen_kiraci['mulk_ad']} - {self.secilen_kiraci['ad_soyad']}"
        title = Label(text=baslik, size_hint=(0.9, 0.06), pos_hint={'x': 0.05, 'top': 0.99},
                      color=self.text_dark, bold=True, font_size='18sp', halign='center')
        layout.add_widget(title)
    
        headers = [('İzah', 0.05, 0.20), ('Tarih', 0.25, 0.20), ('Ödenen', 0.45, 0.20),
                   ('Ödenecek', 0.65, 0.20), ('Kalan', 0.85, 0.15)]
        for text, x_pos, w_hint in headers:
            lbl = Label(text=text, size_hint=(w_hint, 0.05), pos_hint={'x': x_pos, 'y': 0.85},
                        color=self.text_dark, font_size='14sp', bold=True, halign='center')
            layout.add_widget(lbl)
    
        scroll_view = ScrollView(size_hint=(0.9, 0.65), pos_hint={'x': 0.05, 'y': 0.15})
        self.odeme_detay_content = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        self.odeme_detay_content.bind(minimum_height=self.odeme_detay_content.setter('height'))
        scroll_view.add_widget(self.odeme_detay_content)
        layout.add_widget(scroll_view)
    
        self._odeme_listesini_yenile()
    
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=lambda x: self.open_kiraci_liste(None))
        layout.add_widget(btn_geri)
    
        self.main_layout.add_widget(layout)
#8
    def open_kiraci_liste(self, instance):
        self.main_layout.clear_widgets()
        self.create_kiraci_liste_screen()
    
    def create_kiraci_liste_screen(self):
        layout = FloatLayout()
        title = Label(text='KİRACILAR', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        scroll_view = ScrollView(size_hint=(0.9, 0.75), pos_hint={'x': 0.05, 'y': 0.15})
        self.kiraci_list_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=50)
        self.kiraci_list_layout.bind(minimum_height=self.kiraci_list_layout.setter('height'))
        scroll_view.add_widget(self.kiraci_list_layout)
        layout.add_widget(scroll_view)
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        self.main_layout.add_widget(layout)
        self.refresh_kiraci_list()
    
    def refresh_kiraci_list(self):
        self.kiraci_list_layout.clear_widgets()
        header_row = FloatLayout(size_hint_y=None, height=50)
        header_row.add_widget(Label(text='Kiralanan', size_hint=(0.25, 1), pos_hint={'x': 0, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='left'))
        header_row.add_widget(Label(text='Kiracı', size_hint=(0.25, 1), pos_hint={'x': 0.25, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='left'))
        header_row.add_widget(Label(text='Kira Bitiş', size_hint=(0.2, 1), pos_hint={'x': 0.5, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='center'))
        header_row.add_widget(Label(text='Kira', size_hint=(0.2, 1), pos_hint={'x': 0.8, 'y': 0},
                                    color=self.accent_color, font_size='14sp', bold=True, halign='right'))
        self.kiraci_list_layout.add_widget(header_row)
    
        for kiraci in self.data.get("kiracilar", []):
            mulk_ad = kiraci.get("mulk_ad", "Bilinmiyor")
            ad_soyad = kiraci.get("ad_soyad", "Bilinmiyor")
            bitis_tarihi = kiraci.get("bitis", "01.01.25")
            kira_bedeli = kiraci.get("kira_tutari", 0)
            renk = self.kira_durumu_renk(bitis_tarihi)
            row = FloatLayout(size_hint_y=None, height=60)
            mulk_label = Label(text=mulk_ad, size_hint=(0.25, 1), pos_hint={'x': 0, 'y': 0},
                               color=renk if renk else self.text_dark, font_size='16sp', halign='left',
                               bold=True if renk else False)
            row.add_widget(mulk_label)
            ad_label = Label(text=ad_soyad, size_hint=(0.25, 1), pos_hint={'x': 0.25, 'y': 0},
                             color=renk if renk else self.text_dark, font_size='16sp', halign='left')
            row.add_widget(ad_label)
            bitis_label = Label(text=bitis_tarihi, size_hint=(0.2, 1), pos_hint={'x': 0.5, 'y': 0},
                                color=self.text_light if renk else self.text_dark, font_size='16sp', halign='center')
            if renk:
                with bitis_label.canvas.before:
                    Color(*renk)
                    bitis_label.rect = RoundedRectangle(pos=bitis_label.pos, size=bitis_label.size, radius=[20,])
                bitis_label.bind(pos=lambda inst, val: setattr(inst.rect, 'pos', val),
                                 size=lambda inst, val: setattr(inst.rect, 'size', val))
            row.add_widget(bitis_label)
            kira_label = Label(text=str(kira_bedeli), size_hint=(0.2, 1), pos_hint={'x': 0.77, 'y': 0},
                               color=self.accent_color, font_size='16sp', bold=True, halign='right')
            row.add_widget(kira_label)
            
            def on_mulk_touch(label, touch, k=kiraci):
                if label.collide_point(*touch.pos):
                    self.duzelt_kiraci_popup(k)
                    return True
                return False
            mulk_label.bind(on_touch_down=on_mulk_touch)
            self.kiraci_list_layout.add_widget(row)
#9
    def duzelt_kiraci_popup(self, kiraci):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=f'Düzenle: {kiraci["ad_soyad"]}', halign='center', font_size='16sp'))
        
        btn_yenile = Button(text='KİRA YENİLE', size_hint_y=None, height=200, background_color=self.success)
        self.make_rounded(btn_yenile, self.success)
        btn_duzelt = Button(text='DÜZELT', size_hint_y=None, height=200, background_color=self.warning)
        self.make_rounded(btn_duzelt, self.warning)
        btn_sil = Button(text='SİL', size_hint_y=None, height=200, background_color=self.danger)
        self.make_rounded(btn_sil, self.danger)
        btn_vazgec = Button(text='VAZGEÇ', size_hint_y=None, height=200)
        self.make_rounded(btn_vazgec, self.primary)
        
        content.add_widget(btn_yenile)
        content.add_widget(btn_duzelt)
        content.add_widget(btn_sil)
        content.add_widget(btn_vazgec)
        
        popup = Popup(title='Kiracı İşlemleri', content=content, size_hint=(0.7, 0.55), auto_dismiss=False)
    
        def confirm_duzelt(instance):
            popup.dismiss()
            edit_content = BoxLayout(orientation='vertical', padding=15, spacing=10)
            edit_input = TextInput(text=kiraci["ad_soyad"], multiline=False, font_size='40sp', size_hint_y=None, height=200)
            edit_content.add_widget(Label(text='Yeni Ad Soyad:'))
            edit_content.add_widget(edit_input)
            def save_name(btn):
                new_name = edit_input.text.strip()
                if new_name:
                    kiraci["ad_soyad"] = new_name
                    self.save_data()
                    self.refresh_kiraci_list()
                edit_popup.dismiss()
            save_btn = Button(text='KAYDET', size_hint_y=None, height=200, background_color=self.success)
            self.make_rounded(save_btn, self.success)
            cancel_btn = Button(text='VAZGEÇ', size_hint_y=None, height=200)
            self.make_rounded(cancel_btn, self.primary)
            save_btn.bind(on_press=save_name)
            cancel_btn.bind(on_press=lambda x: edit_popup.dismiss())
            edit_content.add_widget(save_btn)
            edit_content.add_widget(cancel_btn)
            edit_popup = Popup(title='Adı Düzenle', content=edit_content, size_hint=(0.7, 0.4))
            edit_popup.open()
    
        def confirm_sil(instance):
            popup.dismiss()
            del_content = BoxLayout(orientation='vertical', padding=15, spacing=10)
            del_content.add_widget(Label(text=f'{kiraci["ad_soyad"]} silinsin mi?', halign='center'))
            yes_btn = Button(text='EVET, SİL', size_hint_y=None, height=200, background_color=self.danger)
            self.make_rounded(yes_btn, self.danger)
            no_btn = Button(text='HAYIR', size_hint_y=None, height=200)
            self.make_rounded(no_btn, self.primary)
            del_content.add_widget(yes_btn)
            del_content.add_widget(no_btn)
            del_popup = Popup(title='Onayla', content=del_content, size_hint=(0.7, 0.4), auto_dismiss=False)
            def delete_kiraci(btn):
                self.data["kiracilar"] = [k for k in self.data["kiracilar"] if k != kiraci]
                self.save_data()
                self.refresh_kiraci_list()
                del_popup.dismiss()
            yes_btn.bind(on_press=delete_kiraci)
            no_btn.bind(on_press=del_popup.dismiss)
            del_popup.open()
    
        def cancel(instance):
            popup.dismiss()
    
        def confirm_yenile(instance):
            popup.dismiss()
            yenile_content = BoxLayout(orientation='vertical', padding=15, spacing=10)
            mulk_ad = kiraci.get("mulk_ad", "Bilinmiyor")
            kiraci_ad = kiraci.get("ad_soyad", "Bilinmiyor")
            yenile_content.add_widget(Label(text=f'[b]{mulk_ad}[/b] - {kiraci_ad}', markup=True, font_size='18sp', color=self.accent_color))
            eski_bitis = kiraci.get("bitis", "01.01.25")
            eb_gun, eb_ay, eb_yil = map(int, eski_bitis.split('.'))
            y_bas_ay = eb_ay + 1
            y_bas_yil = eb_yil
            if y_bas_ay > 12:
                y_bas_ay = 1
                y_bas_yil += 1
            y_bit_ay = y_bas_ay
            y_bit_yil = y_bas_yil + 1
            y_bas_tarih_str = f"{eb_gun:02}.{y_bas_ay:02}.{y_bas_yil:02}"
            y_bit_tarih_str = f"{eb_gun:02}.{y_bit_ay:02}.{y_bit_yil:02}"
            yenile_content.add_widget(Label(text='Yeni Kira Başlangıç (GG.AA.YY):'))
            y_bas_input = TextInput(text=y_bas_tarih_str, multiline=False, font_size='30sp', size_hint_y=None, height=120)
            yenile_content.add_widget(y_bas_input)
            yenile_content.add_widget(Label(text='Yeni Kira Bitiş (GG.AA.YY):'))
            y_bit_input = TextInput(text=y_bit_tarih_str, multiline=False, font_size='30sp', size_hint_y=None, height=120)
            yenile_content.add_widget(y_bit_input)
            yenile_content.add_widget(Label(text='Yeni Kira Bedeli:'))
            yeni_kira_input = TextInput(text=str(kiraci.get("kira_tutari", 0)), multiline=False, input_type='number', font_size='30sp', size_hint_y=None, height=120)
            yenile_content.add_widget(yeni_kira_input)
            
            def save_yenile(btn):
                try:
                    yeni_kira = int(yeni_kira_input.text.strip())
                    y_bas = y_bas_input.text.strip()
                    y_bit = y_bit_input.text.strip()
                    if yeni_kira <= 0: raise ValueError
                    nb_gun, nb_ay, nb_yil = map(int, y_bas.split('.'))
                    nt_gun, nt_ay, nt_yil = map(int, y_bit.split('.'))
                    
                    # Mevcut kiracının kisi_id'sini al
                    eski_kisi_id = kiraci.get("kisi_id")
                    if not eski_kisi_id:
                        eski_kisi_id = f"{kiraci.get('ad_soyad')}_{kiraci.get('mulk_ad')}"
                    
                    ay_sayisi = self.ay_farki_hesapla(nb_ay, nb_yil, nt_ay, nt_yil)
                    yeni_odeme_plani = []
                    eski_plan = kiraci.get("odeme_planı", [])
                    depozito = next((item for item in eski_plan if item.get("aciklama") == "Depozito"), None)
                    if depozito:
                        yeni_odeme_plani.append(depozito)
                    curr_ay, curr_yil = nb_ay, nb_yil
                    for i in range(ay_sayisi):
                        tarih = f"{nb_gun:02}.{curr_ay:02}.{curr_yil:02}"
                        yeni_odeme_plani.append({"tip": "ana", "aciklama": f"Kira {i+1:02}", "tarih": tarih, "tutar": yeni_kira, "odenen": 0, "id": f"ana_{i+1}_{tarih}"})
                        curr_ay += 1
                        if curr_ay > 12:
                            curr_ay = 1
                            curr_yil += 1
                    
                    # Yeni kiracı kaydı oluştur (eskiyi silme)
                    yeni_kayit = {
                        "ad_soyad": kiraci_ad,
                        "mulk_ad": mulk_ad,
                        "pesinat": kiraci.get("pesinat", 0),
                        "pesinat_tarihi": kiraci.get("pesinat_tarihi", ""),
                        "kira_tutari": yeni_kira,
                        "baslangic": y_bas,
                        "bitis": y_bit,
                        "odeme_planı": yeni_odeme_plani,
                        "kisi_id": eski_kisi_id
                    }
                    
                    # ESKİ KAYDI SİLME - SADECE YENİ EKLE
                    self.data["kiracilar"].append(yeni_kayit)
                    self.save_data()
                    self.refresh_kiraci_list()
                    yenile_popup.dismiss()
                    
                    # Yeni kaydı göster
                    self.secilen_kiraci = yeni_kayit
                    self.show_odeme_plani_ekrani()
                    
                except Exception as e:
                    Popup(title='Hata', content=Label(text='Verileri kontrol edin (GG.AA.YY)!'), size_hint=(0.7, 0.3)).open()
            
            save_btn = Button(text='YENİLE VE KAYDET', size_hint_y=None, height=150, background_color=self.success)
            self.make_rounded(save_btn, self.success)
            cancel_btn = Button(text='VAZGEÇ', size_hint_y=None, height=150)
            self.make_rounded(cancel_btn, self.primary)
            save_btn.bind(on_press=save_yenile)
            cancel_btn.bind(on_press=lambda x: yenile_popup.dismiss())
            yenile_content.add_widget(save_btn)
            yenile_content.add_widget(cancel_btn)
            yenile_popup = Popup(title='Kira Yenile', content=yenile_content, size_hint=(0.9, 0.85))
            yenile_popup.open()
    
        btn_yenile.bind(on_press=confirm_yenile)
        btn_duzelt.bind(on_press=confirm_duzelt)
        btn_sil.bind(on_press=confirm_sil)
        btn_vazgec.bind(on_press=cancel)
        popup.open()
#10
    def open_kira_al(self, instance):
        self.main_layout.clear_widgets()
        self.create_kira_al_screen()
    
    def create_kira_al_screen(self):
        layout = FloatLayout()
        title = Label(text='KİRA AL', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        scroll_view = ScrollView(size_hint=(0.9, 0.75), pos_hint={'x': 0.05, 'y': 0.15})
        self.kira_al_list_layout = BoxLayout(orientation='vertical', size_hint_y=None, spacing=50)
        self.kira_al_list_layout.bind(minimum_height=self.kira_al_list_layout.setter('height'))
        scroll_view.add_widget(self.kira_al_list_layout)
        layout.add_widget(scroll_view)
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        self.main_layout.add_widget(layout)
        self.refresh_kira_al_list()
#11
    def refresh_kira_al_list(self):
        self.kira_al_list_layout.clear_widgets()
        header_row = FloatLayout(size_hint_y=None, height=50)
        header_row.add_widget(Label(text='Kiralanan', size_hint=(0.3, 1), pos_hint={'x': 0, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='left'))
        header_row.add_widget(Label(text='Kiracı', size_hint=(0.4, 1), pos_hint={'x': 0.3, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='left'))
        header_row.add_widget(Label(text='Son Bitiş', size_hint=(0.3, 1), pos_hint={'x': 0.7, 'y': 0},
                                    color=self.text_dark, font_size='14sp', bold=True, halign='center'))
        self.kira_al_list_layout.add_widget(header_row)
    
        # Aynı kişi_id'ye sahip kiracıları grupla
        kisi_gruplari = {}
        for kiraci in self.data.get("kiracilar", []):
            kisi_id = kiraci.get("kisi_id")
            if not kisi_id:
                # Eski kayıtlara geçici ID ver
                kisi_id = f"{kiraci.get('ad_soyad')}_{kiraci.get('mulk_ad')}"
            
            if kisi_id not in kisi_gruplari:
                kisi_gruplari[kisi_id] = []
            kisi_gruplari[kisi_id].append(kiraci)
        
        # Her kişi için en güncel dönemi bul ve tek satır göster
        for kisi_id, kayitlar in kisi_gruplari.items():
            # Bitiş tarihine göre en güncel olanı bul
            def bitis_tarihi_anahtari(k):
                try:
                    d, m, y = map(int, k.get("bitis", "01.01.25").split('.'))
                    return y * 10000 + m * 100 + d
                except:
                    return 0
            
            en_guncel = max(kayitlar, key=bitis_tarihi_anahtari)
            mulk_ad = en_guncel.get("mulk_ad", "Bilinmiyor")
            ad_soyad = en_guncel.get("ad_soyad", "Bilinmiyor")
            bitis_tarihi = en_guncel.get("bitis", "01.01.25")
            renk = self.kira_durumu_renk(bitis_tarihi)
            
            row = FloatLayout(size_hint_y=None, height=60)
            mulk_label = Label(text=mulk_ad, size_hint=(0.3, 1), pos_hint={'x': 0, 'y': 0},
                               color=renk if renk else self.text_dark, font_size='16sp', halign='left',
                               bold=True if renk else False)
            row.add_widget(mulk_label)
            ad_label = Label(text=ad_soyad, size_hint=(0.4, 1), pos_hint={'x': 0.3, 'y': 0},
                             color=renk if renk else self.text_dark, font_size='16sp', halign='left')
            row.add_widget(ad_label)
            bitis_label = Label(text=bitis_tarihi, size_hint=(0.3, 1), pos_hint={'x': 0.7, 'y': 0},
                                color=renk if renk else self.text_dark, font_size='16sp', halign='right')
            row.add_widget(bitis_label)
            
            # Tüm kayıtları ve kisi_id'yi sakla
            def on_row_touch(label, touch, kid=kisi_id, klist=kayitlar):
                if label.collide_point(*touch.pos):
                    print(f"Tıklandı: {kid}, kayıt sayısı: {len(klist)}")  # DEBUG
                    for k in klist:
                        print(f"  - {k.get('baslangic')} -> {k.get('bitis')}, kisi_id: {k.get('kisi_id')}")
                    
                    # Tüm kayıtları tarihe göre sırala
                    def tarih_anahtari(k):
                        try:
                            d, m, y = map(int, k.get("baslangic", "01.01.25").split('.'))
                            return y * 10000 + m * 100 + d
                        except:
                            return 0
                    sirali = sorted(klist, key=tarih_anahtari)
                    
                    # Önce tüm kayıtların kisi_id'sini aynı yap
                    for k in sirali:
                        if not k.get("kisi_id"):
                            k["kisi_id"] = kid
                    
                    self.save_data()  # ID'leri kaydet
                    
                    # En son dönemi seç
                    self.secilen_kiraci = sirali[-1]
                    self.open_odeme_detay()
                    return True
                return False
            
            mulk_label.bind(on_touch_down=on_row_touch)
            ad_label.bind(on_touch_down=on_row_touch)
            bitis_label.bind(on_touch_down=on_row_touch)
            
            self.kira_al_list_layout.add_widget(row)
#12
    def open_odeme_detay(self):
        self.main_layout.clear_widgets()
        layout = FloatLayout()
        # Başlık
        baslik = f"{self.secilen_kiraci['mulk_ad']} - {self.secilen_kiraci['ad_soyad']}"
        title = Label(
            text=baslik,
            size_hint=(0.9, 0.06),
            pos_hint={'x': 0.05, 'top': 0.99},
            color=self.text_dark,
            bold=True,
            font_size='18sp',
            halign='center'
        )
        layout.add_widget(title)
    
        # --- EKRAN GÖRÜNTÜSÜ ALMA BUTONU ---
        def take_screenshot(instance):
            try:
                # 1. Klasör Hazırlığı
                app = App.get_running_app()
                b_path = getattr(self, 'backup_path', None) or getattr(app, 'backup_path', None)
                if not b_path:
                    Popup(title='Hata', content=Label(text='Önce YEDEK KLASÖRÜ seçin!'), size_hint=(0.7, 0.3)).open()
                    return
                
                odemeler_dir = os.path.join(b_path, "ödemeler")
                os.makedirs(odemeler_dir, exist_ok=True)
                
                # 2. Dosya Adı
                kiraci_ad = self.secilen_kiraci.get("ad_soyad", "Bilinmiyor").replace(" ", "_")
                mulk_ad = self.secilen_kiraci.get("mulk_ad", "Bilinmiyor").replace(" ", "_")
                timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = os.path.join(odemeler_dir, f"{kiraci_ad}_{mulk_ad}_{timestamp}.png")
                
                # 3. Ekran Görüntüsü Al
                old_clearcolor = Window.clearcolor
                Window.clearcolor = (1, 1, 1, 1)
                
                from kivy.uix.boxlayout import BoxLayout
                temp_layout = BoxLayout(orientation='vertical', size_hint_y=None, padding=20)
                temp_layout.width = Window.width
                with temp_layout.canvas.before:
                    Color(1, 1, 1, 1)
                    Rectangle(pos=(0, 0), size=(Window.width, 5000))
                
                # Başlık: Kiracı ve Mülk İsmi
                kiraci_ust = self.secilen_kiraci.get('ad_soyad', '').upper()
                mulk_ust = self.secilen_kiraci.get('mulk_ad', '').upper()
                
                lbl_kiraci = Label(text=kiraci_ust, color=(0.2, 0.6, 0.8, 1), bold=True, font_size='28sp', size_hint_y=None, height=100)
                temp_layout.add_widget(lbl_kiraci)
                lbl_mulk = Label(text=mulk_ust, color=(0.3, 0.3, 0.3, 1), bold=True, font_size='24sp', size_hint_y=None, height=80)
                temp_layout.add_widget(lbl_mulk)
                lbl_liste = Label(text="KİRA ÖDEME LİSTESİ", color=(0, 0, 0, 1), bold=True, font_size='22sp', size_hint_y=None, height=100)
                temp_layout.add_widget(lbl_liste)
                
                # Tablo başlıkları (headers değişkenini kullanıyor)
                header_box = FloatLayout(size_hint_y=None, height=50)
                for text, x_pos, w_hint in headers:
                    header_box.add_widget(Label(text=text, color=(0,0,0,1), bold=True, size_hint=(w_hint, 1), pos_hint={'x': x_pos, 'y': 0}))
                temp_layout.add_widget(header_box)
                
                # İçeriği geçici olarak taşı
                parent = self.odeme_detay_content.parent
                parent.remove_widget(self.odeme_detay_content)
                
                temp_layout.add_widget(self.odeme_detay_content)
                temp_layout.height = 150 + self.odeme_detay_content.height + 100
                
                temp_layout.do_layout()
                for child in temp_layout.children:
                    if hasattr(child, 'do_layout'):
                        child.do_layout()
                
                Clock.schedule_once(lambda dt: temp_layout.export_to_png(filename), 0.1)
                
                def restore_ui(dt):
                    temp_layout.remove_widget(self.odeme_detay_content)
                    parent.add_widget(self.odeme_detay_content)
                    Window.clearcolor = old_clearcolor
                    Popup(title='Başarılı', content=Label(text=f"Görüntü kaydedildi:\\n{os.path.basename(filename)}"), size_hint=(0.7, 0.4)).open()
                
                Clock.schedule_once(restore_ui, 0.5)
            except Exception as e:
                Logger.error(f"SS Hatası: {e}")
                Popup(title='Hata', content=Label(text=f"Kayıt başarısız:\\n{e}"), size_hint=(0.7, 0.4)).open()
    
        btn_ss = Button(
            text='📷',
            size_hint=(0.12, 0.07),
            pos_hint={'right': 0.98, 'top': 0.99},
            background_color=self.primary,
            color=self.text_light,
            font_size='24sp',
            bold=True
        )
        self.make_rounded(btn_ss, self.primary)
        btn_ss.bind(on_press=take_screenshot)
    
        # Tablo başlıkları
        headers= [
            ('İzah', 0.05, 0.20),
            ('Tarih', 0.25, 0.20),
            ('Ödenen', 0.45, 0.20),
            ('Ödenecek', 0.65, 0.20),
            ('Kalan', 0.85, 0.15)
        ]
        for text, x_pos, w_hint in headers:
            lbl = Label(
                text=text,
                size_hint=(w_hint, 0.05),
                pos_hint={'x': x_pos, 'y': 0.85},
                color=self.text_dark,
                font_size='14sp',
                bold=True,
                halign='center'
            )
            layout.add_widget(lbl)
    
        # Scroll View
        scroll_view = ScrollView(size_hint=(1, 0.68), pos_hint={'x': 0, 'y': 0.15})
        self.odeme_detay_content = BoxLayout(orientation='vertical', size_hint_y=None, spacing=7)
        self.odeme_detay_content.bind(minimum_height=self.odeme_detay_content.setter('height'))
        scroll_view.add_widget(self.odeme_detay_content)
        layout.add_widget(scroll_view)
        content = self.odeme_detay_content
    
        # Ödeme listesini doldur
        odeme_planı = self.secilen_kiraci.get("odeme_planı", [])
        toplam_odenen = 0
        toplam_odenecek = 0
        ilk_satir_gecti = False

        for satir in odeme_planı:
            if satir.get("tip") != "ana":
                continue
            aciklama = satir["aciklama"]
            tarih = satir["tarih"]
            orijinal_tutar = satir["tutar"]
            ana_odenen = satir.get("odenen", 0)
            parent_id = satir.get("id", f"ana_{aciklama}_{tarih}")
            alt_odemeler = [o for o in odeme_planı if o.get("parent") == parent_id]
            alt_toplam = sum(o.get("odenen", 0) for o in alt_odemeler)
            gercek_toplam_odenen = ana_odenen + alt_toplam
            kalan = orijinal_tutar - gercek_toplam_odenen
            ana_odenecek = orijinal_tutar - ana_odenen

            toplam_odenecek += orijinal_tutar
            toplam_odenen += gercek_toplam_odenen

            if ilk_satir_gecti:
                content.add_widget(self._ayirac_olustur())
            ilk_satir_gecti = True
            row = FloatLayout(size_hint_y=None, height=90)
            self.create_odeme_ana_satir(row, aciklama, tarih, ana_odenen, ana_odenecek, kalan, satir)
            content.add_widget(row)
    
            for alt in alt_odemeler:
                row_alt = FloatLayout(size_hint_y=None, height=70)
                self.create_odeme_alt_satir(row_alt, alt["tarih"], alt["odenen"], kalan, alt)
                content.add_widget(row_alt)
    
        # Toplam satırı
        toplam_kalan = toplam_odenecek - toplam_odenen
        if ilk_satir_gecti:
            content.add_widget(self._ayirac_olustur())
        toplam_row = FloatLayout(size_hint_y=None, height=70)
        toplam_label = Label(text="TOPLAM", size_hint=(0.20, 1), pos_hint={'x': 0.05, 'y': 0}, color=self.text_dark, font_size='16sp', bold=True, halign='left')
        toplam_row.add_widget(toplam_label)
    
        odenen_toplam = Label(text=str(int(toplam_odenen)), size_hint=(0.20, 1), pos_hint={'x': 0.43, 'y': 0}, color=self.success, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(odenen_toplam)
    
        odenecek_toplam = Label(text=str(int(toplam_odenecek)), size_hint=(0.20, 1), pos_hint={'x': 0.63, 'y': 0}, color=self.danger, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(odenecek_toplam)
    
        kalan_toplam = Label(text=str(int(toplam_kalan)), size_hint=(0.15, 1), pos_hint={'x': 0.84, 'y': 0}, color=self.warning, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(kalan_toplam)
        content.add_widget(toplam_row)
    
        # ÖNCEKİ / SONRAKİ / GERİ BUTONLARI
        btn_layout = FloatLayout(size_hint=(1, 0.1), pos_hint={'x': 0, 'y': 0.02})
        
        btn_onceki = Button(text='ÖNCEKİ', size_hint=(0.28, 0.8), pos_hint={'x': 0.05, 'y': 0.1},
                            color=self.text_light, font_size='16sp', bold=True, background_color=self.primary)
        self.make_rounded(btn_onceki, self.primary)
        
        btn_geri = Button(text='GERİ', size_hint=(0.28, 0.8), pos_hint={'x': 0.36, 'y': 0.1},
                          color=self.text_light, font_size='16sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        
        btn_sonraki = Button(text='SONRAKİ', size_hint=(0.28, 0.8), pos_hint={'x': 0.67, 'y': 0.1},
                             color=self.text_light, font_size='16sp', bold=True, background_color=self.primary)
        self.make_rounded(btn_sonraki, self.primary)
        
        def gecis_yap(yon):
            # Aynı kişi_id'ye sahip tüm kiracıları bul
            kisi_id = self.secilen_kiraci.get("kisi_id")
            if not kisi_id:
                kisi_id = f"{self.secilen_kiraci.get('ad_soyad')}_{self.secilen_kiraci.get('mulk_ad')}"
            
            ayni_kisi_kiracilari = [k for k in self.data.get("kiracilar", []) if k.get("kisi_id") == kisi_id]
            
            if len(ayni_kisi_kiracilari) <= 1:
                mesaj = "Bu kiracının başka dönem kaydı yok!"
                Popup(title='Bilgi', content=Label(text=mesaj), size_hint=(0.6, 0.3)).open()
                return
            
            def tarih_anahtari(k):
                try:
                    d, m, y = map(int, k.get("baslangic", "01.01.25").split('.'))
                    return y * 10000 + m * 100 + d
                except: return 0
            
            sirali_liste = sorted(ayni_kisi_kiracilari, key=tarih_anahtari)
            current_index = -1
            for i, k in enumerate(sirali_liste):
                if k == self.secilen_kiraci:
                    current_index = i
                    break
            
            yeni_index = current_index + yon
            if 0 <= yeni_index < len(sirali_liste):
                self.secilen_kiraci = sirali_liste[yeni_index]
                self.open_odeme_detay()
            else:
                mesaj = "İlk dönemdesiniz!" if yon == -1 else "Son dönemdesiniz!"
                Popup(title='Bilgi', content=Label(text=mesaj), size_hint=(0.6, 0.3)).open()
    
        btn_onceki.bind(on_press=lambda x: gecis_yap(-1))
        btn_sonraki.bind(on_press=lambda x: gecis_yap(1))
        btn_geri.bind(on_press=lambda x: self.open_kira_al(None))
        
        btn_layout.add_widget(btn_onceki)
        btn_layout.add_widget(btn_geri)
        btn_layout.add_widget(btn_sonraki)
        layout.add_widget(btn_layout)
        
        layout.add_widget(btn_ss)
        
        self.main_layout.add_widget(layout)

#13
    def _odeme_listesini_yenile(self):
        if not hasattr(self, 'odeme_detay_content') or self.odeme_detay_content is None:
            return
        self.odeme_detay_content.clear_widgets()
        odeme_planı = self.secilen_kiraci.get("odeme_planı", [])
        toplam_odenen = 0
        toplam_odenecek = 0
        ilk_satir_gecti = False

        for satir in odeme_planı:
            if satir.get("tip") != "ana":
                continue
            aciklama = satir["aciklama"]
            tarih = satir["tarih"]
            orijinal_tutar = satir["tutar"]
            ana_odenen = satir.get("odenen", 0)
            parent_id = satir.get("id", f"ana_{aciklama}_{tarih}")
            alt_odemeler = [o for o in odeme_planı if o.get("parent") == parent_id]
            alt_toplam = sum(o.get("odenen", 0) for o in alt_odemeler)
            gercek_toplam_odenen = ana_odenen + alt_toplam
            kalan = orijinal_tutar - gercek_toplam_odenen
            ana_odenecek = orijinal_tutar - ana_odenen

            toplam_odenecek += orijinal_tutar
            toplam_odenen += gercek_toplam_odenen

            if ilk_satir_gecti:
                self.odeme_detay_content.add_widget(self._ayirac_olustur())
            ilk_satir_gecti = True
            row = FloatLayout(size_hint_y=None, height=90)
            self.create_odeme_ana_satir(row, aciklama, tarih, ana_odenen, ana_odenecek, kalan, satir)
            self.odeme_detay_content.add_widget(row)
    
            for alt in alt_odemeler:
                row_alt = FloatLayout(size_hint_y=None, height=70)
                self.create_odeme_alt_satir(row_alt, alt["tarih"], alt["odenen"], kalan, alt)
                self.odeme_detay_content.add_widget(row_alt)
    
        toplam_kalan = toplam_odenecek - toplam_odenen
        if ilk_satir_gecti:
            self.odeme_detay_content.add_widget(self._ayirac_olustur())
        toplam_row = FloatLayout(size_hint_y=None, height=70)
        toplam_label = Label(text="TOPLAM", size_hint=(0.20, 1), pos_hint={'x': 0.05, 'y': 0},
                             color=self.text_dark, font_size='16sp', bold=True, halign='left')
        toplam_row.add_widget(toplam_label)
        odenen_toplam = Label(text=str(int(toplam_odenen)), size_hint=(0.20, 1), pos_hint={'x': 0.43, 'y': 0},
                              color=self.success, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(odenen_toplam)
        odenecek_toplam = Label(text=str(int(toplam_odenecek)), size_hint=(0.20, 1), pos_hint={'x': 0.63, 'y': 0},
                                color=self.danger, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(odenecek_toplam)
        kalan_toplam = Label(text=str(int(toplam_kalan)), size_hint=(0.15, 1), pos_hint={'x': 0.84, 'y': 0},
                             color=self.warning, font_size='16sp', bold=True, halign='center')
        toplam_row.add_widget(kalan_toplam)
        self.odeme_detay_content.add_widget(toplam_row)
    
    def _ayirac_olustur(self):
        # Kira dönemleri arasına ince yatay çizgi
        sep = Widget(size_hint_y=None, height=6)
        with sep.canvas:
            Color(0.91, 0.29, 0.24, 0.35)
            sep._line = Rectangle(pos=(sep.x, sep.center_y - 1.5), size=(sep.width, 3))
        sep.bind(
            pos=lambda inst, val: setattr(inst._line, 'pos', (inst.x, inst.center_y - 1.5)),
            size=lambda inst, val: (setattr(inst._line, 'pos', (inst.x, inst.center_y - 1.5)),
                                    setattr(inst._line, 'size', (inst.width, 3)))
        )
        return sep

    def create_odeme_ana_satir(self, layout, aciklama, tarih, odenen, odenecek, kalan, satir):
        aciklama_lbl = Label(text=aciklama, size_hint=(0.20, 1), pos_hint={'x': 0.05, 'y': 0},
                             color=self.text_dark, font_size='14sp', bold=True, halign='left')
        def on_izah_touch(label, touch):
            if label.collide_point(*touch.pos):
                self.odeme_girisi_popup(satir)
                return True
            return False
        aciklama_lbl.bind(on_touch_down=on_izah_touch)
        layout.add_widget(aciklama_lbl)
    
        tarih_lbl = Label(text=tarih, size_hint=(0.20, 1), pos_hint={'x': 0.25, 'y': 0},
                          color=self.text_dark, font_size='14sp', bold=True, halign='center')
        layout.add_widget(tarih_lbl)
    
        odenen_lbl = Label(text=str(odenen), size_hint=(0.20, 1), pos_hint={'x': 0.45, 'y': 0},
                           color=self.success, font_size='14sp', bold=True, halign='center')
        layout.add_widget(odenen_lbl)
    
        odenecek_lbl = Label(text=str(odenecek), size_hint=(0.20, 1), pos_hint={'x': 0.65, 'y': 0},
                             color=self.danger, font_size='14sp', bold=True, halign='center')
        def on_odenecek_touch(label, touch):
            if label.collide_point(*touch.pos):
                self.duzelt_odeme_tutari(satir)
                return True
            return False
        odenecek_lbl.bind(on_touch_down=on_odenecek_touch)
        layout.add_widget(odenecek_lbl)
    
        kalan_lbl = Label(text=str(kalan), size_hint=(0.15, 1), pos_hint={'x': 0.85, 'y': 0},
                          color=self.warning, font_size='14sp', bold=True, halign='center')
        layout.add_widget(kalan_lbl)
    
    def create_odeme_alt_satir(self, layout, tarih, odenen, kalan, alt_satir):
        tarih_lbl = Label(text=tarih, size_hint=(0.20, 1), pos_hint={'x': 0.25, 'y': 0},
                          color=get_color_from_hex('#666666'), font_size='13sp', halign='center')
        layout.add_widget(tarih_lbl)
        
        odenen_lbl = Label(text=str(odenen), size_hint=(0.20, 1), pos_hint={'x': 0.45, 'y': 0},
                           color=self.success, font_size='13sp', halign='center')
        layout.add_widget(odenen_lbl)
        
        odenecek_lbl = Label(text="0", size_hint=(0.20, 1), pos_hint={'x': 0.65, 'y': 0},
                             color=self.danger, font_size='13sp', halign='center')
        layout.add_widget(odenecek_lbl)
        
        kalan_lbl = Label(text=str(int(kalan)), size_hint=(0.15, 1), pos_hint={'x': 0.85, 'y': 0},
                          color=self.warning, font_size='13sp', bold=True, halign='center')
        def on_kalan_touch(label, touch):
            if label.collide_point(*touch.pos):
                self.alt_satir_popup(alt_satir)
                return True
            return False
        kalan_lbl.bind(on_touch_down=on_kalan_touch)
        layout.add_widget(kalan_lbl)
#14
    def odeme_girisi_popup(self, ana_satir):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=f"Ödeme Gir: {ana_satir['aciklama']}", font_size='16sp', bold=True))
        
        bugun = datetime.date.today()
        gun_spinner = Spinner(text=f"{bugun.day:02}", values=[f"{i:02}" for i in range(1,32)], size_hint_y=None, height=50)
        self.make_rounded(gun_spinner, self.secondary)
        ay_spinner = Spinner(text=f"{bugun.month:02}", values=[f"{i:02}" for i in range(1,13)], size_hint_y=None, height=50)
        self.make_rounded(ay_spinner, self.secondary)
        yil_spinner = Spinner(text=f"{bugun.year % 100:02}", values=[f"{i:02}" for i in range(24,35)], size_hint_y=None, height=50)
        self.make_rounded(yil_spinner, self.secondary)
        
        tarih_layout = BoxLayout(spacing=5)
        tarih_layout.add_widget(gun_spinner)
        tarih_layout.add_widget(ay_spinner)
        tarih_layout.add_widget(yil_spinner)
        content.add_widget(Label(text="Tarih (Gün/Ay/Yıl):"))
        content.add_widget(tarih_layout)
        
        tutar_input = TextInput(hint_text="Ödenen Tutar", input_type='number', font_size='40sp', multiline=False, size_hint_y=None, height=200)
        content.add_widget(tutar_input)
        
        btn_kaydet = Button(text="KAYDET", size_hint_y=None, height=200, background_color=self.success)
        self.make_rounded(btn_kaydet, self.success)
        btn_iptal = Button(text="VAZGEÇ", size_hint_y=None, height=200, background_color=self.danger)
        self.make_rounded(btn_iptal, self.danger)
        content.add_widget(btn_kaydet)
        content.add_widget(btn_iptal)
        
        popup = Popup(title="Yeni Ödeme", content=content, size_hint=(0.8, 0.6))
        
        def kaydet(instance):
            try:
                tutar = int(tutar_input.text or 0)
                if tutar <= 0:
                    raise ValueError("Tutar 0'dan büyük olmalı")
                tarih = f"{gun_spinner.text}.{ay_spinner.text}.{yil_spinner.text}"
                yeni_odeme = {
                    "id": datetime.datetime.now().strftime("%Y%m%d%H%M%S%f"),
                    "parent": ana_satir.get("id", f"ana_{ana_satir['aciklama']}_{ana_satir['tarih']}"),
                    "tarih": tarih,
                    "odenen": tutar,
                    "tip": "alt"
                }
                self.secilen_kiraci["odeme_planı"].append(yeni_odeme)
                self.save_data()
                popup.dismiss()
                self.open_odeme_detay()
            except Exception as e:
                Popup(title="Hata", content=Label(text=str(e)), size_hint=(0.6, 0.3)).open()
        
        btn_kaydet.bind(on_press=kaydet)
        btn_iptal.bind(on_press=popup.dismiss)
        popup.open()

    def alt_satir_popup(self, alt_satir):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text="İşlem Seçin", font_size='16sp'))
        btn_duzelt = Button(text="DÜZELT", size_hint_y=None, height=200, background_color=self.warning)
        self.make_rounded(btn_duzelt, self.warning)
        btn_sil = Button(text="SİL", size_hint_y=None, height=200, background_color=self.danger)
        self.make_rounded(btn_sil, self.danger)
        btn_vazgec = Button(text="VAZGEÇ", size_hint_y=None, height=200)
        self.make_rounded(btn_vazgec, self.primary)
        content.add_widget(btn_duzelt)
        content.add_widget(btn_sil)
        content.add_widget(btn_vazgec)
        popup = Popup(title="Ödeme İşlemi", content=content, size_hint=(0.7, 0.5))
    
        def sil(instance):
            silinen_tutar = alt_satir["odenen"]
            parent_id = alt_satir.get("parent")
            for satir in self.secilen_kiraci["odeme_planı"]:
                if satir.get("id") == parent_id:
                    satir["odenen"] = max(0, satir.get("odenen", 0) - silinen_tutar)
                    break
            self.secilen_kiraci["odeme_planı"] = [
                o for o in self.secilen_kiraci["odeme_planı"] if o.get("id") != alt_satir.get("id")
            ]
            self.save_data()
            popup.dismiss()
            self.open_odeme_detay()   
    
        def duzelt(instance):
            popup.dismiss()
            content2 = BoxLayout(orientation='vertical', padding=15, spacing=10)
            tutar_input = TextInput(text=str(alt_satir["odenen"]), input_type='number', font_size='40sp', multiline=False, size_hint_y=None, height=200)
            content2.add_widget(Label(text="Yeni Tutar:"))
            content2.add_widget(tutar_input)
            btn_kaydet2 = Button(text="KAYDET", size_hint_y=None, height=200, background_color=self.success)
            self.make_rounded(btn_kaydet2, self.success)
            btn_iptal2 = Button(text="VAZGEÇ", size_hint_y=None, height=200, background_color=self.danger)
            self.make_rounded(btn_iptal2, self.danger)
            content2.add_widget(btn_kaydet2)
            content2.add_widget(btn_iptal2)
            popup2 = Popup(title="Tutar Düzenle", content=content2, size_hint=(0.6, 0.4))
            
            def kaydet2(inst):
                try:
                    yeni_tutar = int(tutar_input.text or 0)
                    if yeni_tutar < 0:
                        raise ValueError
                    alt_satir["odenen"] = yeni_tutar
                    self.save_data()
                    popup2.dismiss()
                    self.open_odeme_detay()
                except:
                    Popup(title="Hata", content=Label(text="Geçersiz tutar"), size_hint=(0.6, 0.3)).open()
            
            btn_kaydet2.bind(on_press=kaydet2)
            btn_iptal2.bind(on_press=popup2.dismiss)
            popup2.open()
        
        btn_duzelt.bind(on_press=duzelt)
        btn_sil.bind(on_press=sil)
        btn_vazgec.bind(on_press=popup.dismiss)
        popup.open()

    def duzelt_odeme_tutari(self, ana_satir):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(text=f"Tutarı Düzenle: {ana_satir['aciklama']}", font_size='16sp'))
        tutar_input = TextInput(text=str(ana_satir["tutar"]), input_type='number', font_size='40sp', multiline=False, size_hint_y=None, height=200)
        content.add_widget(Label(text="Yeni Tutar:"))
        content.add_widget(tutar_input)
        btn_kaydet = Button(text="KAYDET", size_hint_y=None, height=180, background_color=self.success)
        self.make_rounded(btn_kaydet, self.success)
        btn_vazgec = Button(text="VAZGEÇ", size_hint_y=None, height=180, background_color=self.danger)
        self.make_rounded(btn_vazgec, self.danger)
        content.add_widget(btn_kaydet)
        content.add_widget(btn_vazgec)
        popup = Popup(title="Ana Tutar Düzenle", content=content, size_hint=(0.6, 0.4))
        
        def kaydet(instance):
            try:
                yeni_tutar = int(tutar_input.text or 0)
                if yeni_tutar < 0:
                    raise ValueError
                ana_satir["tutar"] = yeni_tutar
                self.save_data()
                popup.dismiss()
                self.open_odeme_detay()
            except:
                Popup(title="Hata", content=Label(text="Geçersiz tutar"), size_hint=(0.6, 0.3)).open()
        
        btn_kaydet.bind(on_press=kaydet)
        btn_vazgec.bind(on_press=popup.dismiss)
        popup.open()
#15
    def open_yedek(self, instance):
        self.main_layout.clear_widgets()
        self.create_yedek_screen()
    
    def create_yedek_screen(self):
        layout = FloatLayout()
        title = Label(text='YEDEK AYARLARI', size_hint=(0.8, 0.08), pos_hint={'x': 0.1, 'top': 0.98},
                      color=self.text_dark, bold=True, font_size='20sp', halign='center')
        layout.add_widget(title)
        
        path_text = self.backup_path if self.backup_path else 'Seçilmedi'
        self.path_label = Label(text=f"Yol: {path_text}", size_hint=(0.9, 0.05), pos_hint={'x': 0.05, 'top': 0.93},
                                color=self.accent_color, font_size='14sp', halign='center', italic=True)
        layout.add_widget(self.path_label)
        
        layout.add_widget(Label(text="Otomatik Yedekleme:", size_hint=(0.4, 0.05), pos_hint={'x': 0.1, 'y': 0.85},
                                color=self.text_dark, halign='left'))
        self.auto_switch = Switch(active=self.auto_backup, size_hint=(0.2, 0.05), pos_hint={'x': 0.6, 'y': 0.85})
        self.auto_switch.bind(active=self.on_auto_backup_change)
        layout.add_widget(self.auto_switch)
    
        layout.add_widget(Label(text="Yedekleme Sıklığı (Gün):", size_hint=(0.4, 0.05), pos_hint={'x': 0.1, 'y': 0.78},
                                color=self.text_dark, halign='left'))
        self.freq_spinner = Spinner(text=str(self.backup_interval), values=('1', '3', '7', '15', '30'),
                                    size_hint=(0.2, 0.05), pos_hint={'x': 0.6, 'y': 0.78})
        self.make_rounded(self.freq_spinner, self.secondary)
        self.freq_spinner.bind(text=self.on_interval_change)
        layout.add_widget(self.freq_spinner)
    
        btn_klasor = Button(text='YEDEK\\nKLASÖRÜ', size_hint=(0.35, 0.12), pos_hint={'x': 0.1, 'y': 0.60},
                            color=self.text_light, font_size='16sp', bold=True, halign='center', background_color=self.primary)
        self.make_rounded(btn_klasor, self.primary)
        btn_klasor.bind(on_press=self.set_backup_path)
        layout.add_widget(btn_klasor)
        
        btn_yedekle = Button(text='YEDEKLE', size_hint=(0.35, 0.12), pos_hint={'x': 0.6, 'y': 0.60},
                             color=self.text_light, font_size='16sp', bold=True, background_color=self.success)
        self.make_rounded(btn_yedekle, self.success)
        btn_yedekle.bind(on_press=self.yedekle)
        layout.add_widget(btn_yedekle)
        
        btn_geri_yukle = Button(text='YEDEKTEN\\nDÖN', size_hint=(0.35, 0.12), pos_hint={'x': 0.1, 'y': 0.42},
                                color=self.text_light, font_size='16sp', bold=True, halign='center', background_color=self.warning)
        self.make_rounded(btn_geri_yukle, self.warning)
        btn_geri_yukle.bind(on_press=self.restore_from_backup)
        layout.add_widget(btn_geri_yukle)
        
        btn_sil = Button(text='YEDEK\\nSİL', size_hint=(0.35, 0.12), pos_hint={'x': 0.6, 'y': 0.42},
                         color=self.text_light, font_size='16sp', bold=True, halign='center', background_color=self.danger)
        self.make_rounded(btn_sil, self.danger)
        btn_sil.bind(on_press=self.yedek_sil_tarih_popup)
        layout.add_widget(btn_sil)
        
        btn_hakkinda = Button(text='HAKKINDA', size_hint=(0.35, 0.12), pos_hint={'x': 0.35, 'y': 0.24},
                              color=self.text_light, font_size='16sp', bold=True, background_color=self.accent_color)
        self.make_rounded(btn_hakkinda, self.accent_color)
        btn_hakkinda.bind(on_press=self.show_hakkinda)
        layout.add_widget(btn_hakkinda)
        
        btn_geri = Button(text='GERİ', size_hint=(0.3, 0.08), pos_hint={'x': 0.35, 'y': 0.02},
                          color=self.text_light, font_size='18sp', bold=True, background_color=self.danger)
        self.make_rounded(btn_geri, self.danger)
        btn_geri.bind(on_press=self.go_back)
        layout.add_widget(btn_geri)
        
        self.main_layout.add_widget(layout)
    
    def yedek_sil_tarih_popup(self, instance):
        from kivy.uix.checkbox import CheckBox
        b_path = self.backup_path
        if not b_path or not os.path.exists(b_path):
            Popup(title='Hata', content=Label(text='Önce YEDEK KLASÖRÜ seçin!'), size_hint=(0.7, 0.3)).open()
            return
        dosyalar = sorted(glob.glob(os.path.join(b_path, "backup_*.json")), reverse=True)
        if not dosyalar:
            Popup(title='Bilgi', content=Label(text='Silinecek yedek yok.'), size_hint=(0.7, 0.3)).open()
            return

        def ad_goster(f):
            ad = os.path.basename(f)
            try:
                d = datetime.datetime.strptime(ad[len("backup_"):len("backup_") + 15], '%Y%m%d_%H%M%S')
                return d.strftime('%d.%m.%Y  %H:%M')
            except ValueError:
                return ad

        content = BoxLayout(orientation='vertical', padding=10, spacing=10)

        hepsi_satir = BoxLayout(size_hint_y=None, height=90, spacing=10)
        hepsi_cb = CheckBox(size_hint_x=None, width=90)
        hepsi_satir.add_widget(hepsi_cb)
        hepsi_satir.add_widget(Label(text='HEPSİNİ SEÇ', bold=True, font_size='18sp',
                                     halign='left', color=self.text_light))
        content.add_widget(hepsi_satir)

        sv = ScrollView()
        liste = BoxLayout(orientation='vertical', size_hint_y=None, spacing=5)
        liste.bind(minimum_height=liste.setter('height'))
        kutular = []
        for f in dosyalar:
            satir = BoxLayout(size_hint_y=None, height=90, spacing=10)
            cb = CheckBox(size_hint_x=None, width=90)
            satir.add_widget(cb)
            satir.add_widget(Label(text=ad_goster(f), font_size='16sp', halign='left', color=self.text_light))
            liste.add_widget(satir)
            kutular.append((cb, f))
        sv.add_widget(liste)
        content.add_widget(sv)

        def hepsi_degisti(cb, value):
            for k, _ in kutular:
                k.active = value
        hepsi_cb.bind(active=hepsi_degisti)

        alt = BoxLayout(size_hint_y=None, height=120, spacing=10)
        btn_sil = Button(text='SİL', color=self.text_light, bold=True)
        self.make_rounded(btn_sil, self.danger)
        btn_vazgec = Button(text='VAZGEÇ', color=self.text_light, bold=True)
        self.make_rounded(btn_vazgec, self.primary)
        btn_hepsi = Button(text='HEPSİNİ\\nSEÇ', color=self.text_light, bold=True, halign='center')
        self.make_rounded(btn_hepsi, self.success)

        def hepsi_butonu(inst):
            hedef = not all(k.active for k, _ in kutular)
            for k, _ in kutular:
                k.active = hedef
            hepsi_cb.active = hedef
            btn_hepsi.text = 'SEÇİMİ\\nKALDIR' if hedef else 'HEPSİNİ\\nSEÇ'
        btn_hepsi.bind(on_press=hepsi_butonu)

        alt.add_widget(btn_vazgec)
        alt.add_widget(btn_hepsi)
        alt.add_widget(btn_sil)
        content.add_widget(alt)

        popup = Popup(title='Silinecek Yedekleri Seçin', content=content, size_hint=(0.95, 0.9), auto_dismiss=False)

        def devam(inst):
            secilen = [f for cb, f in kutular if cb.active]
            if not secilen:
                Popup(title='Bilgi', content=Label(text='Hiç yedek seçilmedi.'), size_hint=(0.7, 0.3)).open()
                return
            self._yedek_sil_onay(secilen, popup)

        btn_sil.bind(on_press=devam)
        btn_vazgec.bind(on_press=popup.dismiss)
        popup.open()

    def _yedek_sil_onay(self, dosyalar, liste_popup):
        content = BoxLayout(orientation='vertical', padding=15, spacing=10)
        content.add_widget(Label(
            text=f"{len(dosyalar)} yedek silinsin mi?\\nBu işlem geri alınamaz!",
            halign='center', font_size='18sp', color=self.text_light))
        btn_evet = Button(text='EVET, SİL', size_hint_y=None, height=120, color=self.text_light, bold=True)
        self.make_rounded(btn_evet, self.danger)
        btn_hayir = Button(text='HAYIR', size_hint_y=None, height=120, color=self.text_light, bold=True)
        self.make_rounded(btn_hayir, self.primary)
        content.add_widget(btn_evet)
        content.add_widget(btn_hayir)
        popup = Popup(title='Onayla', content=content, size_hint=(0.8, 0.5), auto_dismiss=False)

        def sil(inst):
            silinen = 0
            for f in dosyalar:
                try:
                    os.remove(f)
                    silinen += 1
                except Exception as e:
                    Logger.error(f'Yedek silme hatası: {e}')
            popup.dismiss()
            liste_popup.dismiss()
            Popup(title='Tamam', content=Label(text=f'{silinen} yedek silindi.'), size_hint=(0.6, 0.3)).open()

        btn_evet.bind(on_press=sil)
        btn_hayir.bind(on_press=popup.dismiss)
        popup.open()

    def show_hakkinda(self, instance):
        content = BoxLayout(orientation='vertical', padding=20, spacing=15)
        content.add_widget(Label(text='ZD KİRA TAKİP', font_size='22sp', bold=True, color=self.text_light))
        content.add_widget(Label(text='Zeki Durmuş', font_size='18sp', color=self.text_light))
        content.add_widget(Label(text='zekidrms@gmail.com', font_size='16sp', color=self.accent_color))
        content.add_widget(Label(text='ver: 26.27.kr.01', font_size='16sp', color=self.text_light))
        btn_kapat = Button(text='KAPAT', size_hint_y=None, height=120, color=self.text_light, bold=True)
        self.make_rounded(btn_kapat, self.danger)
        content.add_widget(btn_kapat)
        popup = Popup(title='Hakkında', content=content, size_hint=(0.85, 0.55))
        btn_kapat.bind(on_press=popup.dismiss)
        popup.open()
    
    def set_backup_path(self, instance):
        try:
            popup = KlasorSecimPopup(self.set_backup_path_callback, app=self)
            popup.open()
        except Exception as e:
            Logger.error(f'Klasör seçim popup hatası: {e}')
            Popup(title='Hata', content=Label(text=f'Klasör seçimi başarısız:\\n{e}'), size_hint=(0.7, 0.4)).open()
    
    def set_backup_path_callback(self, path):
        try:
            if not path or path.strip() == '':
                raise ValueError('Geçerli bir klasör yolu seçilmedi!')
            self.backup_path = path
            os.makedirs(path, exist_ok=True)
            Logger.info(f'Yedek klasörü ayarlandı: {path}')
            if hasattr(self, 'path_label'):
                self.path_label.text = f"Yol: {path}"
            self.save_data()
            Popup(title='Başarılı', content=Label(text=f"Yedek klasörü ayarlandı:\\n{path}"), size_hint=(0.7, 0.4)).open()
        except Exception as e:
            Logger.error(f'Yedek klasörü ayarlama hatası: {e}')
            Popup(title='Hata', content=Label(text=f'Klasör oluşturma başarısız:\\n{e}'), size_hint=(0.7, 0.4)).open()
    
    def yedekle(self, instance, auto=False):
        b_path = self.backup_path
        if not b_path:
            if not auto:
                Popup(title='Hata', content=Label(text='Önce YEDEK KLASÖRÜ seçin!'), size_hint=(0.7, 0.3)).open()
            return
        try:
            if not os.path.exists(self.data_file):
                raise FileNotFoundError(f'Veri dosyası bulunamadı: {self.data_file}')
            if not os.path.exists(b_path):
                os.makedirs(b_path, exist_ok=True)
            timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_file = os.path.join(b_path, f"backup_{timestamp}.json")
            shutil.copy(self.data_file, backup_file)
            if not auto:
                Popup(title='Başarılı', content=Label(text=f"Yedek alındı:\\n{os.path.basename(backup_file)}"), size_hint=(0.7, 0.4)).open()
        except Exception as e:
            Logger.error(f'Yedekleme hatası: {e}')
            if not auto:
                Popup(title='Hata', content=Label(text=f"Yedekleme başarısız:\\n{e}"), size_hint=(0.7, 0.4)).open()
    
    def restore_from_backup(self, instance, auto=False):
        b_path = self.backup_path
        if not b_path:
            if not auto:
                Popup(title='Hata', content=Label(text='Önce YEDEK KLASÖRÜ seçin!'), size_hint=(0.7, 0.3)).open()
            return
        try:
            if not os.path.exists(b_path):
                raise FileNotFoundError(f'Yedek klasörü bulunamadı: {b_path}')
            backups = glob.glob(os.path.join(b_path, "backup_*.json"))
            if not backups:
                raise FileNotFoundError(f"Yedek dosyası bulunamadı!\\nKlasör: {b_path}")
            latest = max(backups, key=os.path.getctime)
            if os.path.exists(self.data_file):
                shutil.copy(self.data_file, self.data_file + '.before_restore')
            shutil.copy(latest, self.data_file)
            self.load_data()
            self.auto_backup = self.data.get('auto_backup', False)
            self.backup_interval = self.data.get('backup_interval', 1)
            self.last_backup_date = self.data.get('last_backup_date', '')
            self.backup_path = self.data.get('backup_path', '')
            if not auto:
                Popup(title='Başarılı', content=Label(text=f"Geri yükleme tamamlandı:\\n{os.path.basename(latest)}"), size_hint=(0.7, 0.4)).open()
            self.go_back(None)
        except Exception as e:
            Logger.error(f'Geri yükleme hatası: {e}')
            if not auto:
                Popup(title='Hata', content=Label(text=f"Geri yükleme başarısız:\\n{e}"), size_hint=(0.7, 0.4)).open()
    
    def check_auto_backup(self, dt):
        if not self.auto_backup or not self.backup_path:
            return
        today = datetime.date.today()
        try:
            if self.last_backup_date:
                last_date = datetime.datetime.strptime(self.last_backup_date, '%Y-%m-%d').date()
                if (today - last_date).days >= self.backup_interval:
                    self.yedekle(None, auto=True)
                    self.last_backup_date = today.strftime('%Y-%m-%d')
                    self.save_data()
            else:
                self.yedekle(None, auto=True)
                self.last_backup_date = today.strftime('%Y-%m-%d')
                self.save_data()
        except Exception as e:
            Logger.error(f"Otomatik yedekleme kontrol hatası: {e}")
    
    def on_auto_backup_change(self, switch, value):
        self.auto_backup = value
        self.save_data()
    
    def on_interval_change(self, spinner, text):
        self.backup_interval = int(text)
        self.save_data()
#16
class KlasorSecimPopup(Popup):
    def __init__(self, callback, app=None, **kwargs):
        super().__init__(**kwargs)
        self.callback = callback
        self.app = app
        self.title = 'Yedek Klasörü Seçin'
        self.size_hint = (0.9, 0.9)
        layout = BoxLayout(orientation='vertical')
        self.file_chooser = FileChooserListView(
            path=get_external_storage_path(),
            dirselect=True,
            filters=[]
        )
        layout.add_widget(self.file_chooser)
        button_layout = BoxLayout(size_hint_y=None, height=100)
        btn_iptal = Button(text='İptal')
        btn_sec = Button(text='Seç')
        
        if app:
            app.make_rounded(btn_iptal, app.primary)
            app.make_rounded(btn_sec, app.primary)
        
        btn_iptal.bind(on_press=self.dismiss)
        btn_sec.bind(on_press=self.select_folder)
        button_layout.add_widget(btn_iptal)
        button_layout.add_widget(btn_sec)
        layout.add_widget(button_layout)
        self.content = layout

    def select_folder(self, instance):
        try:
            if self.file_chooser.selection:
                selected_path = self.file_chooser.selection[0]
                if os.path.isdir(selected_path):
                    self.callback(selected_path)
                else:
                    self.callback(os.path.dirname(selected_path))
            else:
                self.callback(self.file_chooser.path)
            self.dismiss()
        except Exception as e:
            Logger.error(f'Klasör seçim hatası: {e}')
            Popup(title='Hata', content=Label(text=f'Klasör seçimi başarısız:\\n{e}'), size_hint=(0.7, 0.4)).open()


if __name__ == '__main__':
    ZDKiraApp().run()'''

SOURCES['zekikalem.py'] = '''# -*- coding: utf-8 -*-
# ZEKİ KALEM - HTML sürümü (Android WebView)
import os, json, time, base64
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.label import Label
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserListView
from kivy.utils import platform

KAYIT_KLASORU = "/storage/emulated/0/Pictures/ZekiKalem"
HTML_B64 = """
PCFkb2N0eXBlIGh0bWw+CjxodG1sIGxhbmc9InRyIj4KPGhlYWQ+CjxtZXRhIGNoYXJzZXQ9InV0
Zi04Ij4KPG1ldGEgbmFtZT0idmlld3BvcnQiIGNvbnRlbnQ9IndpZHRoPWRldmljZS13aWR0aCxp
bml0aWFsLXNjYWxlPTEsbWF4aW11bS1zY2FsZT0xLHVzZXItc2NhbGFibGU9bm8sdmlld3BvcnQt
Zml0PWNvdmVyIj4KPHRpdGxlPlpla2kgS2FsZW08L3RpdGxlPgo8c2NyaXB0IHNyYz0iaHR0cHM6
Ly9jZG5qcy5jbG91ZGZsYXJlLmNvbS9hamF4L2xpYnMvcGRmLmpzLzMuMTEuMTc0L3BkZi5taW4u
anMiPjwvc2NyaXB0Pgo8c3R5bGU+Cjpyb290e2NvbG9yLXNjaGVtZTpsaWdodDstLXplbWluOiNl
OWViZTY7LS1wYW5lbDojZmZmOy0teWF6aTojMmIzMDNiOy0tY2VyY2V2ZTojZTg3NjFjOy0tc2Vj
OiNjZmUwZmZ9Cmh0bWwsYm9keXttYXJnaW46MDtoZWlnaHQ6MTAwJTtvdmVyZmxvdzpoaWRkZW47
YmFja2dyb3VuZDp2YXIoLS16ZW1pbik7Y29sb3I6dmFyKC0teWF6aSk7Zm9udDoxNXB4IHN5c3Rl
bS11aSxzYW5zLXNlcmlmfQojY3twb3NpdGlvbjpmaXhlZDtpbnNldDowO3dpZHRoOjEwMCU7aGVp
Z2h0OjEwMCU7dG91Y2gtYWN0aW9uOm5vbmV9Ci5we3Bvc2l0aW9uOmZpeGVkO2JhY2tncm91bmQ6
dmFyKC0tcGFuZWwpO2JvcmRlcjoycHggc29saWQgdmFyKC0tY2VyY2V2ZSk7Ym9yZGVyLXJhZGl1
czoxMnB4O3BhZGRpbmc6NnB4fQojYXJhY3tsZWZ0OjhweDt0b3A6Y2FsYyg4cHggKyBlbnYoc2Fm
ZS1hcmVhLWluc2V0LXRvcCkpO2Rpc3BsYXk6Z3JpZDtncmlkLXRlbXBsYXRlLWNvbHVtbnM6NDRw
eCA0NHB4O2dhcDo0cHh9CiNhcmFjIGJ7Z3JpZC1jb2x1bW46MS8zO3RleHQtYWxpZ246Y2VudGVy
O2ZvbnQtc2l6ZToxM3B4fQpidXR0b257aGVpZ2h0OjQ0cHg7bWluLXdpZHRoOjQ0cHg7Ym9yZGVy
OjFweCBzb2xpZCAjODg4Njtib3JkZXItcmFkaXVzOjhweDtiYWNrZ3JvdW5kOnRyYW5zcGFyZW50
O2NvbG9yOmluaGVyaXQ7Zm9udC1zaXplOjIwcHh9CmJ1dHRvbi5vbntiYWNrZ3JvdW5kOnZhcigt
LXNlYyl9CiNhbHR7bGVmdDo4cHg7cmlnaHQ6OHB4O2JvdHRvbTpjYWxjKDhweCArIGVudihzYWZl
LWFyZWEtaW5zZXQtYm90dG9tKSk7ZGlzcGxheTpmbGV4O2dhcDo4cHg7YWxpZ24taXRlbXM6Y2Vu
dGVyO2p1c3RpZnktY29udGVudDpjZW50ZXI7ZmxleC13cmFwOndyYXB9CiNzYXlmYVtoaWRkZW5d
LCNhbHQ6aGFzKCNzYXlmYVtoaWRkZW5dKTpoYXMoI2JpbGdpOmVtcHR5KXtkaXNwbGF5Om5vbmV9
CiNtZW51e2xlZnQ6MTI4cHg7dG9wOmNhbGMoOHB4ICsgZW52KHNhZmUtYXJlYS1pbnNldC10b3Ap
KTt3aWR0aDptaW4oMjI4cHgsY2FsYygxMDB2dyAtIDE0OHB4KSk7ZGlzcGxheTpmbGV4O2ZsZXgt
ZGlyZWN0aW9uOmNvbHVtbjtnYXA6NnB4O2ZvbnQtc2l6ZToxM3B4fQojbWVudVtoaWRkZW5de2Rp
c3BsYXk6bm9uZX0KLnNpcmF7ZGlzcGxheTpmbGV4O2dhcDo0cHg7YWxpZ24taXRlbXM6Y2VudGVy
fQouc2lyYT5idXR0b257ZmxleDoxO2hlaWdodDozNHB4O21pbi13aWR0aDowO3BhZGRpbmc6MDtm
b250LXNpemU6MTJweH0KLnJlbmtsZXJ7ZGlzcGxheTpncmlkO2dyaWQtdGVtcGxhdGUtY29sdW1u
czpyZXBlYXQoOCwxZnIpO2dhcDozcHh9Ci5yZW5rbGVyIGJ1dHRvbntoZWlnaHQ6YXV0bzttaW4t
d2lkdGg6MDthc3BlY3QtcmF0aW86MTtib3JkZXItcmFkaXVzOjUwJTtwYWRkaW5nOjB9Ci5yZW5r
bGVyIGJ1dHRvbi5vbntvdXRsaW5lOjNweCBzb2xpZCAjMmY3ZGUxfQouc2lyYSBpbnB1dHtmbGV4
OjE7bWluLXdpZHRoOjB9CiNvbntiYWNrZ3JvdW5kOiNlZWU7Ym9yZGVyLXJhZGl1czo2cHh9CiNh
cmFjICNtaW5pe2dyaWQtY29sdW1uOjEvMztoZWlnaHQ6MzBweDtib3JkZXI6MDtwYWRkaW5nOjA7
Zm9udC1zaXplOjEzcHg7Zm9udC13ZWlnaHQ6Ym9sZH0KI2FyYWMubWluaXtncmlkLXRlbXBsYXRl
LWNvbHVtbnM6NDRweH0KI2FyYWMubWluaSAjbWluaXtncmlkLWNvbHVtbjoxO2hlaWdodDo0NHB4
O2ZvbnQtc2l6ZToyMHB4fQojYXJhYy5taW5pPjpub3QoI21pbmkpe2Rpc3BsYXk6bm9uZX0KPC9z
dHlsZT4KPC9oZWFkPgo8Ym9keT4KPGNhbnZhcyBpZD0iYyI+PC9jYW52YXM+CjxkaXYgaWQ9ImFy
YWMiIGNsYXNzPSJwIj4KPGJ1dHRvbiBpZD0ibWluaSIgYXJpYS1sYWJlbD0iQmFyxLEga8O8w6fD
vGx0IHZleWEgYcOnIj56ZWtpIEthbGVtIOKWtDwvYnV0dG9uPgo8YnV0dG9uIGRhdGEtdD0iZWwi
IHRpdGxlPSJCw7x5w7x0IHZlIGtheWTEsXIiPuKepDwvYnV0dG9uPgo8YnV0dG9uIGRhdGEtdD0i
a2FsZW0iIHRpdGxlPSJLYWxlbSI+4pyP77iPPC9idXR0b24+CjxidXR0b24gZGF0YS10PSJzaWxn
aSIgdGl0bGU9IlNpbGdpIj7wn6e9PC9idXR0b24+CjxidXR0b24gZGF0YS10PSJzZWtpbCIgdGl0
bGU9IsWeZWtpbCI+4qybPC9idXR0b24+CjxidXR0b24gaWQ9ImdlcmkiIHRpdGxlPSJHZXJpIGFs
Ij7ihrY8L2J1dHRvbj4KPGJ1dHRvbiBpZD0ic2lsIiB0aXRsZT0iVGVtaXpsZSI+8J+Xke+4jzwv
YnV0dG9uPgo8YnV0dG9uIGlkPSJhYyIgdGl0bGU9IlJlc2ltIHZleWEgUERGIGHDpyI+8J+Tgjwv
YnV0dG9uPgo8YnV0dG9uIGlkPSJrYXlkZXQiIHRpdGxlPSJLYXlkZXQiPvCfkr48L2J1dHRvbj4K
PGJ1dHRvbiBpZD0iYXlhciIgdGl0bGU9IkF5YXIiPuKame+4jzwvYnV0dG9uPgo8YnV0dG9uIGlk
PSJjaWsiIHRpdGxlPSLDh8Sxa8SxxZ8iIGFyaWEtbGFiZWw9IsOHxLFrxLHFnyIgc3R5bGU9ImNv
bG9yOiNjMDIzMWMiPuKcljwvYnV0dG9uPgo8YnV0dG9uIGlkPSJ1c3QiIHN0eWxlPSJncmlkLWNv
bHVtbjoxLzM7Zm9udC1zaXplOjE0cHgiPvCfjJAgSGVyIHllcmRlPC9idXR0b24+CjwvZGl2Pgo8
ZGl2IGlkPSJhbHQiIGNsYXNzPSJwIj4KPHNwYW4gaWQ9InNheWZhIiBoaWRkZW4+PGJ1dHRvbiBp
ZD0ib25jZSI+4oC5PC9idXR0b24+IDxzcGFuIGlkPSJubyI+PC9zcGFuPiA8YnV0dG9uIGlkPSJz
b25yYSI+4oC6PC9idXR0b24+PC9zcGFuPgo8c3BhbiBpZD0iYmlsZ2kiPjwvc3Bhbj4KPC9kaXY+
CjxkaXYgaWQ9Im1lbnUiIGNsYXNzPSJwIiBoaWRkZW4+PC9kaXY+CjxpbnB1dCB0eXBlPSJmaWxl
IiBpZD0iZG9zeWEiIGFjY2VwdD0iaW1hZ2UvKixhcHBsaWNhdGlvbi9wZGYiIGhpZGRlbj4KPHNj
cmlwdD4KY29uc3QgJD1pZD0+ZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoaWQpLCBjPSQoJ2MnKSwg
Zz1jLmdldENvbnRleHQoJzJkJyk7CmNvbnN0IGluaz1kb2N1bWVudC5jcmVhdGVFbGVtZW50KCdj
YW52YXMnKSwgaWc9aW5rLmdldENvbnRleHQoJzJkJyk7CmxldCBhcmFjPSdrYWxlbScsIHNheWZh
PW51bGwsIEc9e3M6MSx4OjAseTowfSwgY2l6Z2lsZXI9W10sIGdlY21pcz1bXSwgc2F5ZmFsYXI9
e30sIHBkZj1udWxsLCBuPTEsIHNpbWRpa2k9bnVsbDsKY29uc3QgcGFybWFrPW5ldyBNYXAoKTsK
CmNvbnN0IFJFTks9WycjZDkxYTFhJywnIzFhNGRkOScsJyMxYThjMzMnLCcjZmY4YzAwJywnIzAw
MDAwMCcsJyNmZmZmZmYnLCcjOTkzM2NjJywnI2ZmZTYxYSddOwpjb25zdCBBUkFMSUs9e2thbGVt
OlsxLDE0XSxkb2xtYTpbMiwxNl0sZm9zZm9yOlszLDMwXSxzaWxnaTpbOCw5MF19Owpjb25zdCBB
PXtrYWxlbTp7YjozLHI6UkVOS1s0XX0sZG9sbWE6e2I6NSxyOlJFTktbMV0sYWNpOjQ1fSxmb3Nm
b3I6e2I6OCxyOlJFTktbN119LHNpbGdpOntiOjI4fX07CmxldCB1Yz0na2FsZW0nLCBzZWtpbD0n
Y2l6Z2knLCB0YWh0YT0nI2ZmZmZmZicsIGFjaWs9bnVsbCwgYm9zU2F5ZmE9ZmFsc2U7CmNvbnN0
IGR1Zz0obWV0aW4sc2VjaWxpLHZlcmkpPT5gPGJ1dHRvbiAke3Zlcml9IGNsYXNzPSIke3NlY2ls
aT8nb24nOicnfSI+JHttZXRpbn08L2J1dHRvbj5gOwpmdW5jdGlvbiBtZW51KGFkKXsKICBhY2lr
PWFkOyBjb25zdCBtPSQoJ21lbnUnKTsgbS5oaWRkZW49IWFkOyBpZighYWQpcmV0dXJuOwogIGxl
dCBoPScnOwogIGNvbnN0IGFuYWh0YXI9YWQ9PT0na2FsZW0nP3VjOmFkPT09J3NpbGdpJz8nc2ls
Z2knOm51bGw7CiAgaWYoYWQ9PT0na2FsZW0nKSBoKz0nPGRpdiBjbGFzcz0ic2lyYSI+JytbWydr
YWxlbScsJ0tlw6dlbGknXSxbJ2RvbG1hJywnRG9sbWEnXSxbJ2Zvc2ZvcicsJ0Zvc2Zvcmx1J11d
Lm1hcCgoW2ssdF0pPT5kdWcodCxrPT09dWMsYGRhdGEtdWM9IiR7a30iYCkpLmpvaW4oJycpKyc8
L2Rpdj4nCiAgICArJzxkaXYgY2xhc3M9InJlbmtsZXIiPicrUkVOSy5tYXAocj0+ZHVnKCcnLHI9
PT1BW3VjXS5yLGBkYXRhLXI9IiR7cn0iIHN0eWxlPSJiYWNrZ3JvdW5kOiR7cn0iIGFyaWEtbGFi
ZWw9IlJlbmsiYCkpLmpvaW4oJycpKyc8L2Rpdj4nOwogIGlmKGFuYWh0YXIpewogICAgY29uc3Qg
bz1BW2FuYWh0YXJdLFtheixjb2tdPUFSQUxJS1thbmFodGFyXTsKICAgIGgrPWA8ZGl2IGNsYXNz
PSJzaXJhIj48c3BhbiBpZD0iZGVnZXIiPiR7by5ifTwvc3Bhbj48aW5wdXQgaWQ9ImJveSIgdHlw
ZT0icmFuZ2UiIG1pbj0iJHthen0iIG1heD0iJHtjb2t9IiB2YWx1ZT0iJHtvLmJ9IiBhcmlhLWxh
YmVsPSJLYWzEsW5sxLFrIj48Y2FudmFzIGlkPSJvbiIgd2lkdGg9Ijg4IiBoZWlnaHQ9IjY4IiBz
dHlsZT0id2lkdGg6NDRweDtoZWlnaHQ6MzRweCI+PC9jYW52YXM+PC9kaXY+YDsKICAgIGlmKGFu
YWh0YXI9PT0nZG9sbWEnKSBoKz1gPGRpdiBjbGFzcz0ic2lyYSI+PHNwYW4gaWQ9ImFjaW0iPkHD
p8SxOiAke28uYWNpfcKwPC9zcGFuPjxpbnB1dCBpZD0iYWNpIiB0eXBlPSJyYW5nZSIgbWluPSIw
IiBtYXg9IjE4MCIgdmFsdWU9IiR7by5hY2l9Ij48L2Rpdj5gOwogIH0KICBpZihhZD09PSdzZWtp
bCcpIGgrPSc8ZGl2IGNsYXNzPSJzaXJhIj4nK1tbJ2NpemdpJywn4pWxJ10sWydvaycsJ+KGlydd
LFsna3V0dScsJ+KWrSddLFsnb3ZhbCcsJ+KXryddXS5tYXAoKFtrLHRdKT0+ZHVnKHQsaz09PXNl
a2lsLGBkYXRhLXM9IiR7a30iYCkpLmpvaW4oJycpKyc8L2Rpdj48c21hbGw+UmVuayB2ZSBrYWzE
sW5sxLFrOiBLZcOnZWxpIGthbGVtPC9zbWFsbD4nOwogIGlmKGFkPT09J2F5YXInKSBoKz0nPHNt
YWxsPlRhaHRhIHJlbmdpPC9zbWFsbD48ZGl2IGNsYXNzPSJzaXJhIj4nK1tbJyNmZmZmZmYnLCdC
ZXlheiddLFsnIzBkMGQwZCcsJ1NpeWFoJ10sWycjMTQ0ZDMzJywnWWXFn2lsJ11dLm1hcCgoW3Is
dF0pPT5kdWcodCxyPT09dGFodGEsYGRhdGEtdGg9IiR7cn0iYCkpLmpvaW4oJycpKyc8L2Rpdj48
ZGl2IGNsYXNzPSJzaXJhIj48YnV0dG9uIGRhdGEtYm9zPSIxIj5Cb8WfIHRhaHRhIGHDpzwvYnV0
dG9uPjwvZGl2PjxzbWFsbD5IYWtrxLFuZGE8L3NtYWxsPjxkaXYgc3R5bGU9InRleHQtYWxpZ246
Y2VudGVyIj5aZWtpIER1cm11xZ88YnI+dmVyLiAyNi4yNy4wMTwvZGl2Pic7CiAgbS5pbm5lckhU
TUw9aDsgb25pemxlKCk7Cn0KZnVuY3Rpb24gb25pemxlKCl7CiAgY29uc3Qgaz0kKCdvbicpOyBp
ZighaylyZXR1cm47CiAgY29uc3QgYWQ9YWNpaz09PSdzaWxnaSc/J3NpbGdpJzp1Yywgbz1BW2Fk
XSwgeD1rLmdldENvbnRleHQoJzJkJyk7CiAgeC5jbGVhclJlY3QoMCwwLDg4LDY4KTsgeC5maWxs
U3R5bGU9eC5zdHJva2VTdHlsZT1vLnJ8fCcjZmZmJzsKICBpZihhZD09PSdzaWxnaScpeyB4LmJl
Z2luUGF0aCgpOyB4LmFyYyg0NCwzNCxNYXRoLm1pbihvLmIsMzIpLDAsNyk7IHguZmlsbCgpOyB4
LnN0cm9rZVN0eWxlPScjODg4JzsgeC5zdHJva2UoKTsgcmV0dXJuOyB9CiAgaWYoYWQ9PT0nZG9s
bWEnKXsgY29uc3QgdT1vLmFjaSpNYXRoLlBJLzE4MDsgZG9sZ3UoeCxbMTYsMzRdLFs3MiwzNF0s
by5iKjIqTWF0aC5jb3ModSksLW8uYioyKk1hdGguc2luKHUpKTsgcmV0dXJuOyB9CiAgeC5nbG9i
YWxBbHBoYT1hZD09PSdmb3Nmb3InPy4zNToxOyB4LmxpbmVXaWR0aD1NYXRoLm1pbihvLmIqNCw2
Nik7IHgubGluZUNhcD1hZD09PSdmb3Nmb3InPydidXR0Jzoncm91bmQnOwogIHguYmVnaW5QYXRo
KCk7IHgubW92ZVRvKDE2LDM0KTsgeC5saW5lVG8oNzIsMzQpOyB4LnN0cm9rZSgpOyB4Lmdsb2Jh
bEFscGhhPTE7Cn0KZnVuY3Rpb24gZG9sZ3UoeCxhLGIsbngsbnkpewogIHguYmVnaW5QYXRoKCk7
IHgubW92ZVRvKGFbMF0tbngsYVsxXS1ueSk7IHgubGluZVRvKGFbMF0rbngsYVsxXStueSk7IHgu
bGluZVRvKGJbMF0rbngsYlsxXStueSk7IHgubGluZVRvKGJbMF0tbngsYlsxXS1ueSk7IHguZmls
bCgpOwp9CiQoJ21lbnUnKS5vbmNsaWNrPWU9PnsKICBjb25zdCBkPWUudGFyZ2V0LmRhdGFzZXQ7
CiAgaWYoZC51Yyl1Yz1kLnVjOyBlbHNlIGlmKGQucilBW3VjXS5yPWQucjsgZWxzZSBpZihkLnMp
c2VraWw9ZC5zOwogIGVsc2UgaWYoZC5ib3MpeyBib3NUYWh0YSgpOyByZXR1cm47IH0KICBlbHNl
IGlmKGQudGgpeyB0YWh0YT1kLnRoOyBjLnN0eWxlLmJhY2tncm91bmQ9dGFodGE7IGlmKGJvc1Nh
eWZhKXtjb25zdCB4PXNheWZhLmdldENvbnRleHQoJzJkJyk7eC5maWxsU3R5bGU9dGFodGE7eC5m
aWxsUmVjdCgwLDAsc2F5ZmEud2lkdGgsc2F5ZmEuaGVpZ2h0KTtnb3N0ZXIoKTt9IH0KICBlbHNl
IHJldHVybjsKICBtZW51KGFjaWspOwp9OwokKCdtZW51Jykub25pbnB1dD1lPT57CiAgY29uc3Qg
bz1BW2FjaWs9PT0nc2lsZ2knPydzaWxnaSc6dWNdOwogIGlmKGUudGFyZ2V0LmlkPT09J2JveScp
e28uYj0rZS50YXJnZXQudmFsdWU7JCgnZGVnZXInKS50ZXh0Q29udGVudD1vLmI7fQogIGVsc2V7
by5hY2k9K2UudGFyZ2V0LnZhbHVlOyQoJ2FjaW0nKS50ZXh0Q29udGVudD0nQcOnxLE6ICcrby5h
Y2krJ8KwJzt9CiAgb25pemxlKCk7Cn07CmZ1bmN0aW9uIGJvc1RhaHRhKCl7CiAgaWYoY2l6Z2ls
ZXIubGVuZ3RoJiYhY29uZmlybSgnS2F5ZGVkaWxtZW1pxZ8geWF6xLFsYXIgc2lsaW5zaW4gbWk/
JykpcmV0dXJuOwogIHBkZj1udWxsOyBjaXpnaWxlcj1bXTsgZ2VjbWlzPVtdOyBzYXlmYWxhcj17
fTsgJCgnc2F5ZmEnKS5oaWRkZW49dHJ1ZTsgJCgnYmlsZ2knKS50ZXh0Q29udGVudD0nJzsgYm9z
KCk7IG1lbnUobnVsbCk7IHNlYygna2FsZW0nKTsKfQpmdW5jdGlvbiB5ZW5pU2F5ZmEoaW1nLHcs
aCl7CiAgc2F5ZmE9aW1nOyBpbmsud2lkdGg9dzsgaW5rLmhlaWdodD1oOwogIGNvbnN0IHM9TWF0
aC5taW4oaW5uZXJXaWR0aC93LGlubmVySGVpZ2h0L2gpOwogIEc9e3MseDooaW5uZXJXaWR0aC13
KnMpLzIseTooaW5uZXJIZWlnaHQtaCpzKS8yfTsKICBtdXJla2tlcCgpOyAKfQpmdW5jdGlvbiBi
b3MoKXsKICBjb25zdCBrPWRvY3VtZW50LmNyZWF0ZUVsZW1lbnQoJ2NhbnZhcycpOyBrLndpZHRo
PWlubmVyV2lkdGgqMjsgay5oZWlnaHQ9aW5uZXJIZWlnaHQqMjsKICBjb25zdCB4PWsuZ2V0Q29u
dGV4dCgnMmQnKTsgeC5maWxsU3R5bGU9dGFodGE7IHguZmlsbFJlY3QoMCwwLGsud2lkdGgsay5o
ZWlnaHQpOwogIHllbmlTYXlmYShrLGsud2lkdGgsay5oZWlnaHQpOyBib3NTYXlmYT10cnVlOwp9
CmZ1bmN0aW9uIGNpeihvKXsKICBpZy5nbG9iYWxDb21wb3NpdGVPcGVyYXRpb249by50PT09J3Np
bGdpJz8nZGVzdGluYXRpb24tb3V0Jzonc291cmNlLW92ZXInOwogIGlnLnN0cm9rZVN0eWxlPWln
LmZpbGxTdHlsZT1vLnI7IGlnLmxpbmVXaWR0aD1vLncqMjsgaWcubGluZUNhcD1pZy5saW5lSm9p
bj0ncm91bmQnOwogIGlmKG8udD09PSdkb2xtYScpewogICAgY29uc3QgdT1vLmFjaSpNYXRoLlBJ
LzE4MDsKICAgIGZvcihsZXQgaT0xO2k8by5wLmxlbmd0aDtpKyspZG9sZ3UoaWcsby5wW2ktMV0s
by5wW2ldLG8udypNYXRoLmNvcyh1KSwtby53Kk1hdGguc2luKHUpKTsKICAgIHJldHVybjsKICB9
CiAgaWcuZ2xvYmFsQWxwaGE9by50PT09J2Zvc2Zvcic/LjM1OjE7IGlmKG8udD09PSdmb3Nmb3In
KXtpZy5saW5lQ2FwPSdidXR0JztpZy5saW5lSm9pbj0nYmV2ZWwnO30KICBjb25zdCBhPW8ucFsw
XSwgYj1vLnBbby5wLmxlbmd0aC0xXTsKICBpZy5iZWdpblBhdGgoKTsKICBpZihvLnQhPT0nc2Vr
aWwnKXsgaWcubW92ZVRvKC4uLmEpOyBvLnAuZm9yRWFjaChxPT5pZy5saW5lVG8oLi4ucSkpOyB9
CiAgZWxzZSBpZihvLms9PT0na3V0dScpIGlnLnJlY3QoYVswXSxhWzFdLGJbMF0tYVswXSxiWzFd
LWFbMV0pOwogIGVsc2UgaWYoby5rPT09J292YWwnKSBpZy5lbGxpcHNlKChhWzBdK2JbMF0pLzIs
KGFbMV0rYlsxXSkvMixNYXRoLmFicyhiWzBdLWFbMF0pLzIsTWF0aC5hYnMoYlsxXS1hWzFdKS8y
LDAsMCw3KTsKICBlbHNlewogICAgaWcubW92ZVRvKC4uLmEpOyBpZy5saW5lVG8oLi4uYik7CiAg
ICBpZihvLms9PT0nb2snKXsKICAgICAgY29uc3QgdT1NYXRoLmF0YW4yKGJbMV0tYVsxXSxiWzBd
LWFbMF0pLCBsPW8udyo1OwogICAgICBmb3IoY29uc3QgZCBvZiBbMi42LC0yLjZdKXsgaWcubW92
ZVRvKC4uLmIpOyBpZy5saW5lVG8oYlswXStsKk1hdGguY29zKHUrZCksYlsxXStsKk1hdGguc2lu
KHUrZCkpOyB9CiAgICB9CiAgfQogIGlnLnN0cm9rZSgpOyBpZy5nbG9iYWxBbHBoYT0xOwp9CmZ1
bmN0aW9uIG11cmVra2VwKCl7IGlnLmNsZWFyUmVjdCgwLDAsaW5rLndpZHRoLGluay5oZWlnaHQp
OyBjaXpnaWxlci5mb3JFYWNoKGNpeik7IGdvc3RlcigpOyB9CmZ1bmN0aW9uIGdvc3Rlcigpewog
IGNvbnN0IGQ9ZGV2aWNlUGl4ZWxSYXRpb3x8MTsKICBpZihjLndpZHRoIT09TWF0aC5yb3VuZChp
bm5lcldpZHRoKmQpfHxjLmhlaWdodCE9PU1hdGgucm91bmQoaW5uZXJIZWlnaHQqZCkpe2Mud2lk
dGg9aW5uZXJXaWR0aCpkO2MuaGVpZ2h0PWlubmVySGVpZ2h0KmQ7fQogIGcuc2V0VHJhbnNmb3Jt
KDEsMCwwLDEsMCwwKTsgZy5jbGVhclJlY3QoMCwwLGMud2lkdGgsYy5oZWlnaHQpOwogIGcuc2V0
VHJhbnNmb3JtKGQqRy5zLDAsMCxkKkcucyxkKkcueCxkKkcueSk7CiAgZy5kcmF3SW1hZ2Uoc2F5
ZmEsMCwwKTsgZy5kcmF3SW1hZ2UoaW5rLDAsMCk7Cn0KY29uc3Qgbm9rdGE9ZT0+WyhlLmNsaWVu
dFgtRy54KS9HLnMsKGUuY2xpZW50WS1HLnkpL0cuc107CmZ1bmN0aW9uIGJ1eXV0KGssY3gsY3kp
ewogIGNvbnN0IHM9TWF0aC5taW4oMTIsTWF0aC5tYXgoLjEsRy5zKmspKTsgaz1zL0cuczsKICBH
PXtzLHg6Y3gtKGN4LUcueCkqayx5OmN5LShjeS1HLnkpKmt9Owp9CmMub25wb2ludGVyZG93bj1l
PT57CiAgYy5zZXRQb2ludGVyQ2FwdHVyZShlLnBvaW50ZXJJZCk7IHBhcm1hay5zZXQoZS5wb2lu
dGVySWQsW2UuY2xpZW50WCxlLmNsaWVudFldKTsKICBpZihwYXJtYWsuc2l6ZT4xKXsgaWYoc2lt
ZGlraSl7c2ltZGlraT1udWxsO2NpemdpbGVyLnBvcCgpO2dlY21pcy5wb3AoKTttdXJla2tlcCgp
O30gcmV0dXJuOyB9CiAgaWYoYXJhYz09PSdlbCcpcmV0dXJuOwogIGdlY21pcy5wdXNoKGNpemdp
bGVyLnNsaWNlKCkpOwogIG1lbnUobnVsbCk7CiAgY29uc3QgYWQ9YXJhYz09PSdrYWxlbSc/dWM6
YXJhYywgbz1hZD09PSdzZWtpbCc/QS5rYWxlbTpBW2FkXTsKICBzaW1kaWtpPXt0OmFkLGs6c2Vr
aWwscjpvLnJ8fCcjMDAwJyxhY2k6by5hY2ksdzpvLmIvRy5zLHA6W25va3RhKGUpLG5va3RhKGUp
XX07CiAgY2l6Z2lsZXIucHVzaChzaW1kaWtpKTsgY2l6KHNpbWRpa2kpOyBnb3N0ZXIoKTsKfTsK
Yy5vbnBvaW50ZXJtb3ZlPWU9PnsKICBjb25zdCBlc2tpPXBhcm1hay5nZXQoZS5wb2ludGVySWQp
OyBpZighZXNraSlyZXR1cm47CiAgaWYocGFybWFrLnNpemU9PT0yKXsKICAgIGNvbnN0IG9ydGE9
KCk9Pntjb25zdCBbYSxiXT1bLi4ucGFybWFrLnZhbHVlcygpXTtyZXR1cm4gWyhhWzBdK2JbMF0p
LzIsKGFbMV0rYlsxXSkvMixNYXRoLmh5cG90KGFbMF0tYlswXSxhWzFdLWJbMV0pXX07CiAgICBj
b25zdCBvPW9ydGEoKTsgcGFybWFrLnNldChlLnBvaW50ZXJJZCxbZS5jbGllbnRYLGUuY2xpZW50
WV0pOyBjb25zdCB5PW9ydGEoKTsKICAgIGJ1eXV0KHlbMl0vKG9bMl18fDEpLG9bMF0sb1sxXSk7
IEcueCs9eVswXS1vWzBdOyBHLnkrPXlbMV0tb1sxXTsgZ29zdGVyKCk7IHJldHVybjsKICB9CiAg
cGFybWFrLnNldChlLnBvaW50ZXJJZCxbZS5jbGllbnRYLGUuY2xpZW50WV0pOwogIGlmKHNpbWRp
a2kpeyBzaW1kaWtpLnAucHVzaChub2t0YShlKSk7IGlmKHNpbWRpa2kudD09PSdzZWtpbCd8fHNp
bWRpa2kudD09PSdmb3Nmb3InKW11cmVra2VwKCk7IGVsc2V7Y2l6KHsuLi5zaW1kaWtpLHA6c2lt
ZGlraS5wLnNsaWNlKC0yKX0pO2dvc3RlcigpO30gfQogIGVsc2UgaWYoYXJhYz09PSdlbCcpeyBH
LngrPWUuY2xpZW50WC1lc2tpWzBdOyBHLnkrPWUuY2xpZW50WS1lc2tpWzFdOyBnb3N0ZXIoKTsg
fQp9OwpjLm9ucG9pbnRlcnVwPWMub25wb2ludGVyY2FuY2VsPWU9PntwYXJtYWsuZGVsZXRlKGUu
cG9pbnRlcklkKTtzaW1kaWtpPW51bGw7fTsKYy5vbndoZWVsPWU9PntlLnByZXZlbnREZWZhdWx0
KCk7YnV5dXQoZS5kZWx0YVk8MD8xLjE1Oi44NyxlLmNsaWVudFgsZS5jbGllbnRZKTtnb3N0ZXIo
KTt9OwoKZnVuY3Rpb24gc2VjKHQpe2FyYWM9dDtkb2N1bWVudC5xdWVyeVNlbGVjdG9yQWxsKCdb
ZGF0YS10XScpLmZvckVhY2goYj0+Yi5jbGFzc0xpc3QudG9nZ2xlKCdvbicsYi5kYXRhc2V0LnQ9
PT10KSk7fQpkb2N1bWVudC5xdWVyeVNlbGVjdG9yQWxsKCdbZGF0YS10XScpLmZvckVhY2goYj0+
Yi5vbmNsaWNrPSgpPT57CiAgY29uc3QgdD1iLmRhdGFzZXQudCwga2FwYXQ9YXJhYz09PXQmJmFj
aWs9PT10OyBzZWModCk7IG1lbnUodD09PSdlbCd8fGthcGF0P251bGw6dCk7Cn0pOwokKCdtaW5p
Jykub25jbGljaz0oKT0+ewogIGNvbnN0IGt1Y3VrPSQoJ2FyYWMnKS5jbGFzc0xpc3QudG9nZ2xl
KCdtaW5pJyk7CiAgJCgnbWluaScpLnRleHRDb250ZW50PWt1Y3VrPyfinI/vuI8nOid6ZWtpIEth
bGVtIOKWtCc7IG1lbnUobnVsbCk7Cn07CiQoJ3VzdCcpLm9uY2xpY2s9KCk9PnttZW51KG51bGwp
OyBpZih3aW5kb3cuX3EpX3EucHVzaChbJ3VzdCddKTt9OwokKCdheWFyJykub25jbGljaz0oKT0+
bWVudShhY2lrPT09J2F5YXInP251bGw6J2F5YXInKTsKJCgnZ2VyaScpLm9uY2xpY2s9KCk9Pntp
ZihnZWNtaXMubGVuZ3RoKXtjaXpnaWxlcj1nZWNtaXMucG9wKCk7bXVyZWtrZXAoKTt9fTsKJCgn
c2lsJykub25jbGljaz0oKT0+e2lmKGNpemdpbGVyLmxlbmd0aCl7Z2VjbWlzLnB1c2goY2l6Z2ls
ZXIpO2NpemdpbGVyPVtdO211cmVra2VwKCk7fX07CiQoJ2NpaycpLm9uY2xpY2s9KCk9PnsKICBp
ZighY29uZmlybSgnw4fEsWvEsWxzxLFuIG3EsT8gS2F5ZGVkaWxtZW1pxZ8geWF6xLFsYXIgc2ls
aW5pci4nKSlyZXR1cm47CiAgaWYod2luZG93LkFuZHJvaWQpQW5kcm9pZC5jaWtpcygpOyBlbHNl
eyB3aW5kb3cuY2xvc2UoKTsgJCgnYmlsZ2knKS50ZXh0Q29udGVudD0nVGFyYXnEsWPEsWRhIHNl
a21leWkga2FwYXRhcmFrIMOnxLFrxLFuLic7IH0KfTsKJCgnYWMnKS5vbmNsaWNrPSgpPT4kKCdk
b3N5YScpLmNsaWNrKCk7CiQoJ2theWRldCcpLm9uY2xpY2s9KCk9PnsKICBjb25zdCBrPWRvY3Vt
ZW50LmNyZWF0ZUVsZW1lbnQoJ2NhbnZhcycpOyBrLndpZHRoPWluay53aWR0aDsgay5oZWlnaHQ9
aW5rLmhlaWdodDsKICBjb25zdCB4PWsuZ2V0Q29udGV4dCgnMmQnKTsgeC5kcmF3SW1hZ2Uoc2F5
ZmEsMCwwKTsgeC5kcmF3SW1hZ2UoaW5rLDAsMCk7CiAgaWYod2luZG93LkFuZHJvaWQpe0FuZHJv
aWQua2F5ZGV0KGsudG9EYXRhVVJMKCdpbWFnZS9wbmcnKSwnemVraWthbGVtXycrRGF0ZS5ub3co
KSsnLnBuZycpO3JldHVybjt9CiAgay50b0Jsb2IoYj0+e2NvbnN0IGE9ZG9jdW1lbnQuY3JlYXRl
RWxlbWVudCgnYScpO2EuaHJlZj1VUkwuY3JlYXRlT2JqZWN0VVJMKGIpO2EuZG93bmxvYWQ9J3pl
a2lrYWxlbV8nK0RhdGUubm93KCkrJy5wbmcnO2EuY2xpY2soKTt9KTsKfTsKYXN5bmMgZnVuY3Rp
b24gcGRmU2F5ZmEoeWVuaSl7CiAgY29uc3Qgcz1hd2FpdCBwZGYuZ2V0UGFnZSh5ZW5pKSwgdjA9
cy5nZXRWaWV3cG9ydCh7c2NhbGU6MX0pOwogIGNvbnN0IHY9cy5nZXRWaWV3cG9ydCh7c2NhbGU6
MTgwMC9NYXRoLm1heCh2MC53aWR0aCx2MC5oZWlnaHQpfSk7CiAgY29uc3Qgaz1kb2N1bWVudC5j
cmVhdGVFbGVtZW50KCdjYW52YXMnKTsgay53aWR0aD12LndpZHRoOyBrLmhlaWdodD12LmhlaWdo
dDsKICBhd2FpdCBzLnJlbmRlcih7Y2FudmFzQ29udGV4dDprLmdldENvbnRleHQoJzJkJyksdmll
d3BvcnQ6dn0pLnByb21pc2U7CiAgc2F5ZmFsYXJbbl09e2NpemdpbGVyLGdlY21pc307CiAgbj15
ZW5pOyAoe2NpemdpbGVyLGdlY21pc309c2F5ZmFsYXJbbl18fHtjaXpnaWxlcjpbXSxnZWNtaXM6
W119KTsKICAkKCdubycpLnRleHRDb250ZW50PW4rJyAvICcrcGRmLm51bVBhZ2VzOyB5ZW5pU2F5
ZmEoayxrLndpZHRoLGsuaGVpZ2h0KTsKfQokKCdvbmNlJykub25jbGljaz0oKT0+e2lmKG4+MSlw
ZGZTYXlmYShuLTEpO307CiQoJ3NvbnJhJykub25jbGljaz0oKT0+e2lmKG48cGRmLm51bVBhZ2Vz
KXBkZlNheWZhKG4rMSk7fTsKJCgnZG9zeWEnKS5vbmNoYW5nZT1hc3luYyBlPT57CiAgY29uc3Qg
Zj1lLnRhcmdldC5maWxlc1swXTsgZS50YXJnZXQudmFsdWU9Jyc7IGlmKCFmKXJldHVybjsKICB0
cnl7CiAgICBpZihmLnR5cGU9PT0nYXBwbGljYXRpb24vcGRmJ3x8L1wucGRmJC9pLnRlc3QoZi5u
YW1lKSl7CiAgICAgIHBkZmpzTGliLkdsb2JhbFdvcmtlck9wdGlvbnMud29ya2VyU3JjPSdodHRw
czovL2NkbmpzLmNsb3VkZmxhcmUuY29tL2FqYXgvbGlicy9wZGYuanMvMy4xMS4xNzQvcGRmLndv
cmtlci5taW4uanMnOwogICAgICBjb25zdCB5ZW5pPWF3YWl0IHBkZmpzTGliLmdldERvY3VtZW50
KHtkYXRhOmF3YWl0IGYuYXJyYXlCdWZmZXIoKSxpc0V2YWxTdXBwb3J0ZWQ6ZmFsc2V9KS5wcm9t
aXNlOwogICAgICBwZGY9eWVuaTsgc2F5ZmFsYXI9e307IGNpemdpbGVyPVtdOyBnZWNtaXM9W107
IG49MTsKICAgICAgYXdhaXQgcGRmU2F5ZmEoMSk7IHNheWZhbGFyPXt9OyBjaXpnaWxlcj1bXTsg
Z2VjbWlzPVtdOyBtdXJla2tlcCgpOyAkKCdzYXlmYScpLmhpZGRlbj1mYWxzZTsKICAgIH1lbHNl
ewogICAgICBjb25zdCBpPW5ldyBJbWFnZSgpOyBpLnNyYz1VUkwuY3JlYXRlT2JqZWN0VVJMKGYp
OyBhd2FpdCBpLmRlY29kZSgpOwogICAgICBwZGY9bnVsbDsgY2l6Z2lsZXI9W107IGdlY21pcz1b
XTsgJCgnc2F5ZmEnKS5oaWRkZW49dHJ1ZTsgeWVuaVNheWZhKGksaS5uYXR1cmFsV2lkdGgsaS5u
YXR1cmFsSGVpZ2h0KTsKICAgIH0KICAgICQoJ2JpbGdpJykudGV4dENvbnRlbnQ9Jyc7IGJvc1Nh
eWZhPWZhbHNlOyBzZWMoJ2VsJyk7IG1lbnUobnVsbCk7CiAgfWNhdGNoKGVycil7JCgnYmlsZ2kn
KS50ZXh0Q29udGVudD0nRG9zeWEgYcOnxLFsYW1hZMSxLiBQREYgacOnaW4gaW50ZXJuZXQgZ2Vy
ZWtpcjsgcmVzaW0geWEgZGEgUERGIHNlw6dpbi4nO30KfTsKb25yZXNpemU9Z29zdGVyOyBjLnN0
eWxlLmJhY2tncm91bmQ9dGFodGE7IHNlYygna2FsZW0nKTsgYm9zKCk7Cjwvc2NyaXB0Pgo8c2Ny
aXB0Pgp3aW5kb3cuX3E9W107CndpbmRvdy5BbmRyb2lkPXtjaWtpcygpe19xLnB1c2goWydjaWsn
XSl9LGtheWRldChkLG4pe19xLnB1c2goWydrYXlkZXQnLGQsbl0pfX07CmZ1bmN0aW9uIGJpbGRp
cihtKXtsZXQgZD1kb2N1bWVudC5nZXRFbGVtZW50QnlJZCgnYmlsZGlyJyk7aWYoIWQpe2Q9ZG9j
dW1lbnQuY3JlYXRlRWxlbWVudCgnZGl2Jyk7ZC5pZD0nYmlsZGlyJzsKZC5zdHlsZS5jc3NUZXh0
PSdwb3NpdGlvbjpmaXhlZDtsZWZ0OjEwJTtyaWdodDoxMCU7dG9wOjQwJTtwYWRkaW5nOjE0cHg7
YmFja2dyb3VuZDojMjIyO2NvbG9yOiNmZmY7Ym9yZGVyLXJhZGl1czoxMHB4O3RleHQtYWxpZ246
Y2VudGVyO3otaW5kZXg6OTk5OTtwb2ludGVyLWV2ZW50czpub25lJztkb2N1bWVudC5ib2R5LmFw
cGVuZENoaWxkKGQpO30KZC50ZXh0Q29udGVudD1tO2QuaGlkZGVuPWZhbHNlO2NsZWFyVGltZW91
dChkLnQpO2QudD1zZXRUaW1lb3V0KCgpPT5kLmhpZGRlbj10cnVlLDMwMDApO30KbGV0IF9zbT0n
Jyxfc3Q9MDsKd2luZG93LmNvbmZpcm09bT0+e2lmKG09PT1fc20mJkRhdGUubm93KCktX3N0PDMw
MDApe19zbT0nJztyZXR1cm4gdHJ1ZTt9X3NtPW07X3N0PURhdGUubm93KCk7YmlsZGlyKG0rJyBP
bmF5IGnDp2luIHRla3JhciBkb2t1bnVuLicpO3JldHVybiBmYWxzZTt9Owpkb2N1bWVudC5nZXRF
bGVtZW50QnlJZCgnYWMnKS5vbmNsaWNrPSgpPT5fcS5wdXNoKFsnYWMnXSk7Cjwvc2NyaXB0Pgo8
L2JvZHk+CjwvaHRtbD4K
"""

ANDROID = platform == "android"
if ANDROID:
    from jnius import autoclass, cast, PythonJavaClass, java_method
    from android.runnable import run_on_ui_thread

    class Cevap(PythonJavaClass):
        __javainterfaces__ = ["android/webkit/ValueCallback"]
        __javacontext__ = "app"

        def __init__(self, islev):
            super().__init__()
            self.islev = islev

        @java_method("(Ljava/lang/Object;)V")
        def onReceiveValue(self, deger):
            metin = str(deger)
            Clock.schedule_once(lambda dt: self.islev(metin), 0)
else:
    def run_on_ui_thread(f):
        return f


class ZekiKalemApp(App):
    title = "Zeki Kalem"
    web = None
    saat = None
    ust = None   # "Her yerde" (diğer programların üzerinde) kalemi

    def build(self):
        metin = "" if ANDROID else "Zeki Kalem yalnızca Android'de çalışır."
        return Label(text=metin, color=(0, 0, 0, 1))

    def on_start(self):
        if ANDROID:
            self.cevap = Cevap(self.gelen)
            self.web_ac()
            self.saat = Clock.schedule_interval(lambda dt: self.sor(), 0.25)

    def on_pause(self):
        return True

    def on_stop(self):
        if self.saat:
            self.saat.cancel()
        if self.ust is not None:
            self.ust.on_stop()
            self.ust.on_resume()
        if ANDROID:
            self.web_kapat()

    @run_on_ui_thread
    def web_ac(self):
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        web = autoclass("android.webkit.WebView")(act)
        ayar = web.getSettings()
        ayar.setJavaScriptEnabled(True)
        ayar.setDomStorageEnabled(True)
        web.setFocusable(False)  # geri tuşu menüye kalsın
        web.setBackgroundColor(-1)
        html = base64.b64decode(HTML_B64).decode("utf-8")
        web.loadDataWithBaseURL("https://zekikalem.local/", html,
                                "text/html", "utf-8", None)
        boyut = autoclass("android.view.ViewGroup$LayoutParams")(-1, -1)
        act.addContentView(web, boyut)
        self.web = web

    @run_on_ui_thread
    def web_kapat(self):
        web, self.web = self.web, None
        if web is not None:
            web.setVisibility(8)  # önce hemen gizle
            # getParent() ViewParent döndürür; removeView ViewGroup'tadır
            cast("android.view.ViewGroup", web.getParent()).removeView(web)
            web.destroy()

    @run_on_ui_thread
    def gorunur(self, evet):
        if self.web is not None:
            self.web.setVisibility(0 if evet else 8)

    @run_on_ui_thread
    def js(self, kod, cevap=None):
        if self.web is not None:
            self.web.evaluateJavascript(kod, cevap)

    def sor(self):
        self.js("JSON.stringify(window._q ? _q.splice(0) : [])", self.cevap)

    def bildir(self, metin):
        self.js("bildir(%s)" % json.dumps(metin))

    def gelen(self, ham):
        try:
            for is_ in json.loads(json.loads(ham) or "[]"):
                if is_[0] == "cik":
                    self.stop()
                elif is_[0] == "ust":
                    self.ustte_ac()
                elif is_[0] == "ac":
                    self.dosya_sec()
                elif is_[0] == "kaydet":
                    self.kaydet(is_[1], is_[2])
        except Exception as e:
            self.bildir("Hata: %s" % e)

    def ustte_ac(self):
        if self.ust is None:
            kod = zd_ust()
            kod["flash"] = lambda root, metin, secs=3.0: self.bildir(metin)
            ust = kod["ZekiKalemApp"]()
            ust.path = os.path.join(ust.user_data_dir, "zeki_kalem_ayar.json")
            ust.settings = ust.load_settings()
            ust.overlay = None
            self.ust = ust
        self.ust.start_overlay()

    def on_resume(self):
        if self.ust is not None:
            self.ust.on_resume()

    def kaydet(self, veri, ad):
        os.makedirs(KAYIT_KLASORU, exist_ok=True)
        with open(os.path.join(KAYIT_KLASORU, ad), "wb") as f:
            f.write(base64.b64decode(veri.split(",", 1)[1]))
        self.bildir("Kaydedildi: Pictures/ZekiKalem/" + ad)

    def dosya_sec(self):
        self.gorunur(False)  # Kivy penceresi görünsün
        kutu = BoxLayout(orientation="vertical")
        liste = FileChooserListView(
            path="/storage/emulated/0",
            filters=["*.[pP][nN][gG]", "*.[jJ][pP][gG]",
                     "*.[jJ][pP][eE][gG]", "*.[pP][dD][fF]"])
        alt = BoxLayout(size_hint_y=0.12)
        iptal = Button(text="İptal")
        tamam = Button(text="Aç")
        alt.add_widget(iptal)
        alt.add_widget(tamam)
        kutu.add_widget(liste)
        kutu.add_widget(alt)
        pencere = Popup(title="Resim veya PDF seç", content=kutu)

        def ac(*a):
            if not liste.selection:
                return
            yol = liste.selection[0]
            pencere.dismiss()
            self.yukle(yol)

        iptal.bind(on_release=pencere.dismiss)
        tamam.bind(on_release=ac)
        pencere.bind(on_dismiss=lambda *a: self.gorunur(True))
        pencere.open()

    def yukle(self, yol):
        try:
            with open(yol, "rb") as f:
                veri = base64.b64encode(f.read()).decode("ascii")
            uz = os.path.splitext(yol)[1].lower()
            tur = "application/pdf" if uz == ".pdf" else (
                "image/png" if uz == ".png" else "image/jpeg")
            self.js(
                "(()=>{const u=Uint8Array.from(atob('%s'),c=>c.charCodeAt(0));"
                "const f=new File([u],%s,{type:'%s'});"
                "document.getElementById('dosya').onchange("
                "{target:{files:[f],value:''}});})()"
                % (veri, json.dumps(os.path.basename(yol)), tur))
        except Exception as e:
            self.bildir("Dosya açılamadı: %s" % e)


if __name__ == "__main__":
    ZekiKalemApp().run()
'''


SOURCES['zekiust.py'] = '''# -*- coding: utf-8 -*-
"""
ZEKİ KALEM  -  Pydroid 3 (Kivy) uygulaması

İki çalışma şekli:
  1) TAHTA MODU  : Uygulamanın kendi tahtasında çizim (eski sürüm gibi).
  2) HER YERDE   : "Her yerde" düğmesi. Diğer uygulamaların (WhatsApp, Word,
                   PDF okuyucu...) ÜZERİNDE yüzen bir kalem açar.
                   - "Dokun" : dokunuşlar alttaki uygulamaya geçer (gezinme).
                   - Kalem/Silgi/Şekil : ekrana yazarsınız.

"zeki Kalem" yazısına (kısa) dokununca o an çizdikleriniz PNG olarak
galeriye kaydedilir (Galeri > ZekiKalem). Yazıyı basılı tutup sürüklerseniz
araç çubuğu taşınır.

Gerekli izin (Her yerde modu için): Ayarlar > Uygulamalar > Pydroid 3 >
"Diğer uygulamaların üzerinde göster" açık olmalı.
"""
import json
import os
import copy
import time
import threading
import traceback
from math import hypot, radians, cos, sin, atan2, pi
from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.core.window import Window
from kivy.utils import platform
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.stencilview import StencilView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.widget import Widget
from kivy.graphics import (Color, Line, Rectangle, RoundedRectangle, Quad,
                           Ellipse, InstructionGroup)
from kivy.metrics import dp

APP_NAME = "Zeki Kalem"
VERSION = "26.27.01"
AUTHOR = "Zeki Durmuş"
PSCALE = (0.85, 1.0, 1.2)   # Her yerde panel boyutu çarpanları

ORANGE = (0.91, 0.31, 0.05, 1)
LIGHT = (0.95, 0.95, 0.95, 1)
ON = (0.76, 0.87, 1, 1)
DARK = (0.1, 0.1, 0.1, 1)
RED = (0.8, 0.1, 0.1, 1)

PALETTE = [
    (0.85, 0.10, 0.10),  # kırmızı
    (0.10, 0.30, 0.85),  # mavi
    (0.10, 0.55, 0.20),  # yeşil
    (1.00, 0.55, 0.00),  # turuncu
    (0.00, 0.00, 0.00),  # siyah
    (1.00, 1.00, 1.00),  # beyaz
    (0.60, 0.20, 0.80),  # mor
    (1.00, 0.90, 0.10),  # sarı
]
SIZE_RANGE = {          # kaydırıcı sınırları (dp)
    "pen":    (1, 14),
    "chisel": (2, 16),
    "hl":     (3, 30),
    "er":     (8, 90),
}
DEFAULTS = {
    "pen":    {"size": 3,  "color": PALETTE[4]},
    "chisel": {"size": 5,  "color": PALETTE[1], "angle": 45},
    "hl":     {"size": 8,  "color": PALETTE[7]},
    "er":     {"size": 28},
    "board":  {"color": (1, 1, 1)},
    # "Her yerde" paneli: psize 0/1/2 = küçük/orta/büyük, alpha = saydamlık,
    # shot = ekran görüntüsü: "app" (alt uygulamayla) | "white" (beyaz zemin)
    "overlay": {"psize": 1, "alpha": 1.0, "shot": "app"},
}
BOARD_COLORS = [("Beyaz", (1, 1, 1), (0, 0, 0, 1)),
                ("Siyah", (0.05, 0.05, 0.05), (1, 1, 1, 1)),
                ("Yeşil", (0.08, 0.30, 0.20), (1, 1, 1, 1))]
PEN_NAMES = {"pen": "Kalem", "chisel": "Dolma", "hl": "Fosforlu"}
SHAPES = [("line", "Çizgi"), ("arrow", "Ok"), ("rect", "Dikdörtgen"),
          ("oval", "Daire")]


# --------------------------------------------------------------------------
#  SİMGELER: yazı tipine bağlı değil, çizgilerle çizilir (boş kare çıkmaz).
#  Koordinatlar 0..1 aralığında, y aşağı doğru.
#  L: açık çizgi   P: kapalı çokgen   O: elips (x, y, genişlik, yükseklik)
# --------------------------------------------------------------------------
def _arc(cx, cy, r, a0, a1, n=16):
    out = []
    for i in range(n + 1):
        a = radians(a0 + (a1 - a0) * i / float(n))
        out.append((cx + r * cos(a), cy + r * sin(a)))
    return out


def _gear_pts():
    pts = []
    for i in range(8):
        c = i * 45.0
        for da, r in ((-15, 0.33), (-8, 0.45), (8, 0.45), (15, 0.33)):
            a = radians(c + da)
            pts.append((0.5 + r * cos(a), 0.5 + r * sin(a)))
    return pts


ICONS = {
    "hand": [("P", [(0.28, 0.10), (0.28, 0.82), (0.45, 0.66), (0.58, 0.92),
                    (0.70, 0.86), (0.57, 0.61), (0.80, 0.59)])],
    "pen": [("P", [(0.14, 0.86), (0.22, 0.60), (0.68, 0.14), (0.86, 0.32),
                   (0.40, 0.78)]),
            ("L", [(0.22, 0.60), (0.40, 0.78)]),
            ("L", [(0.56, 0.26), (0.74, 0.44)])],
    "eraser": [("P", [(0.18, 0.66), (0.61, 0.23), (0.82, 0.44), (0.39, 0.87)]),
               ("L", [(0.34, 0.50), (0.55, 0.71)]),
               ("L", [(0.50, 0.92), (0.90, 0.92)])],
    "shape": [("P", [(0.10, 0.40), (0.56, 0.40), (0.56, 0.86), (0.10, 0.86)]),
              ("O", (0.44, 0.12, 0.44, 0.44))],
    "s_line": [("L", [(0.16, 0.84), (0.84, 0.16)])],
    "s_arrow": [("L", [(0.16, 0.84), (0.84, 0.16)]),
                ("L", [(0.48, 0.16), (0.84, 0.16), (0.84, 0.52)])],
    "s_rect": [("P", [(0.14, 0.26), (0.86, 0.26), (0.86, 0.74), (0.14, 0.74)])],
    "s_oval": [("O", (0.12, 0.24, 0.76, 0.52))],
    "undo": [("L", _arc(0.50, 0.58, 0.30, 30, -180)),
             ("L", [(0.06, 0.46), (0.20, 0.64), (0.36, 0.46)])],
    "trash": [("L", [(0.16, 0.26), (0.84, 0.26)]),
              ("L", [(0.38, 0.26), (0.38, 0.14), (0.62, 0.14), (0.62, 0.26)]),
              ("P", [(0.24, 0.26), (0.30, 0.88), (0.70, 0.88), (0.76, 0.26)]),
              ("L", [(0.42, 0.40), (0.43, 0.74)]),
              ("L", [(0.58, 0.40), (0.57, 0.74)])],
    "globe": [("O", (0.12, 0.12, 0.76, 0.76)),
              ("O", (0.34, 0.12, 0.32, 0.76)),
              ("L", [(0.12, 0.50), (0.88, 0.50)]),
              ("L", [(0.20, 0.30), (0.80, 0.30)]),
              ("L", [(0.20, 0.70), (0.80, 0.70)])],
    "gear": [("P", _gear_pts()), ("O", (0.36, 0.36, 0.28, 0.28))],
    "camera": [("P", [(0.10, 0.32), (0.34, 0.32), (0.40, 0.20), (0.60, 0.20),
                      (0.66, 0.32), (0.90, 0.32), (0.90, 0.80), (0.10, 0.80)]),
               ("O", (0.34, 0.42, 0.32, 0.32))],
    "minus": [("L", [(0.22, 0.50), (0.78, 0.50)])],
    "plus": [("L", [(0.22, 0.50), (0.78, 0.50)]),
             ("L", [(0.50, 0.22), (0.50, 0.78)])],
    "close": [("L", [(0.24, 0.24), (0.76, 0.76)]),
              ("L", [(0.76, 0.24), (0.24, 0.76)])],
}


def draw_icon(name, x, y, w, h, col, lw):
    """Kivy tuvaline simge çizer (Color/Line içe aktarılmış olmalı)."""
    s = min(w, h)
    ox, oy = x + (w - s) / 2.0, y + (h - s) / 2.0
    Color(*col)
    for kind, d in ICONS[name]:
        if kind == "O":
            ex, ey, ew, eh = d
            Line(ellipse=(ox + ex * s, oy + (1 - ey - eh) * s, ew * s, eh * s),
                 width=lw)
        else:
            pts = []
            for px, py in d:
                pts += [ox + px * s, oy + (1 - py) * s]
            Line(points=pts, width=lw, cap="round", joint="round",
                 close=(kind == "P"))



def mkbtn(text, bg=LIGHT, size=12, fg=DARK, **kw):
    return Button(text=text, font_size=dp(size), background_normal="",
                  background_down="", background_color=bg, color=fg, **kw)


def mklabel(text, **kw):
    return Label(text=text, color=DARK, font_size=dp(12), **kw)


def flash(root, text, secs=3.0):
    """Ekranın altında kısa süre görünen bilgi mesajı (Kivy)."""
    try:
        w = min(root.width - dp(30), dp(340))
        lbl = Label(text=text, size_hint=(None, None), halign="center",
                    valign="middle", color=(1, 1, 1, 1), font_size=dp(13),
                    text_size=(w, None))
        lbl.texture_update()
        lbl.size = (w + dp(20), lbl.texture_size[1] + dp(16))
        with lbl.canvas.before:
            Color(0, 0, 0, 0.85)
            bgr = RoundedRectangle(pos=lbl.pos, size=lbl.size, radius=[dp(8)])
        lbl.bind(pos=lambda *a: setattr(bgr, "pos", lbl.pos),
                 size=lambda *a: setattr(bgr, "size", lbl.size))
        lbl.center_x = root.center_x
        lbl.y = dp(48)
        root.add_widget(lbl)
        Clock.schedule_once(lambda dt: root.remove_widget(lbl), secs)
    except Exception:
        traceback.print_exc()


# --------------------------------------------------------------------------
#  ANDROID YARDIMCILARI (pyjnius)  -  Pydroid 3'te Kivy ile birlikte gelir
# --------------------------------------------------------------------------
HAVE_JNIUS = False
if platform == "android":
    try:
        from jnius import autoclass, cast, PythonJavaClass, java_method
        HAVE_JNIUS = True
    except Exception:
        traceback.print_exc()

_KEEP = set()  # Java dinleyicileri çöp toplayıcıdan korumak için


def argb(r, g, b, a=1.0):
    """0-1 aralığındaki renkten Java'nın işaretli int rengine."""
    v = ((int(round(a * 255)) << 24) | (int(round(r * 255)) << 16)
         | (int(round(g * 255)) << 8) | int(round(b * 255)))
    return v - (1 << 32) if v >= (1 << 31) else v


def argb4(r, g, b, a=1.0):
    """setARGB için (a, r, g, b) tamsayıları. Paint.setColor hem int hem
    long (ColorLong) alır; pyjnius negatif int'i long sanıp rengi bozuyordu."""
    return (int(round(a * 255)), int(round(r * 255)),
            int(round(g * 255)), int(round(b * 255)))


ORANGE_I = argb(0.91, 0.31, 0.05)
LIGHT_I = argb(0.95, 0.95, 0.95)
ON_I = argb(0.76, 0.87, 1.0)
DARK_I = argb(0.1, 0.1, 0.1)
GRAY_I = argb(0.6, 0.6, 0.6)
BLUE_I = argb(0.2, 0.45, 1.0)
WHITE_I = argb(1, 1, 1)
PINK_I = argb(1, 0.9, 0.9)
RED_I = argb(0.8, 0.1, 0.1)
EDGE_I = argb(0.82, 0.82, 0.82)
GRAYT_I = argb(0.4, 0.4, 0.4)

if HAVE_JNIUS:
    J = autoclass

    class _Run(PythonJavaClass):
        __javainterfaces__ = ["java/lang/Runnable"]
        __javacontext__ = "app"

        def __init__(self, fn):
            super().__init__()
            self.fn = fn

        @java_method("()I")
        def hashCode(self):
            return id(self) & 0x7FFFFFFF

        @java_method("(Ljava/lang/Object;)Z")
        def equals(self, other):
            try:
                return bool(other is not None and
                            other.hashCode() == id(self) & 0x7FFFFFFF)
            except Exception:
                return False

        @java_method("()Ljava/lang/String;")
        def toString(self):
            return "ZekiKalem"

        @java_method("()V")
        def run(self):
            try:
                self.fn()
            except Exception:
                traceback.print_exc()
            finally:
                _KEEP.discard(self)

    class _Click(PythonJavaClass):
        __javainterfaces__ = ["android/view/View$OnClickListener"]
        __javacontext__ = "app"

        def __init__(self, fn):
            super().__init__()
            self.fn = fn

        @java_method("()I")
        def hashCode(self):
            return id(self) & 0x7FFFFFFF

        @java_method("(Ljava/lang/Object;)Z")
        def equals(self, other):
            try:
                return bool(other is not None and
                            other.hashCode() == id(self) & 0x7FFFFFFF)
            except Exception:
                return False

        @java_method("()Ljava/lang/String;")
        def toString(self):
            return "ZekiKalem"

        @java_method("(Landroid/view/View;)V")
        def onClick(self, v):
            try:
                self.fn()
            except Exception:
                traceback.print_exc()

    class _Touch(PythonJavaClass):
        __javainterfaces__ = ["android/view/View$OnTouchListener"]
        __javacontext__ = "app"

        def __init__(self, fn):
            super().__init__()
            self.fn = fn

        @java_method("()I")
        def hashCode(self):
            return id(self) & 0x7FFFFFFF

        @java_method("(Ljava/lang/Object;)Z")
        def equals(self, other):
            try:
                return bool(other is not None and
                            other.hashCode() == id(self) & 0x7FFFFFFF)
            except Exception:
                return False

        @java_method("()Ljava/lang/String;")
        def toString(self):
            return "ZekiKalem"

        @java_method("(Landroid/view/View;Landroid/view/MotionEvent;)Z")
        def onTouch(self, v, e):
            try:
                return bool(self.fn(e))
            except Exception:
                traceback.print_exc()
                return False

    class _Seek(PythonJavaClass):
        __javainterfaces__ = ["android/widget/SeekBar$OnSeekBarChangeListener"]
        __javacontext__ = "app"

        def __init__(self, change, done=None):
            super().__init__()
            self.change = change
            self.done = done

        @java_method("()I")
        def hashCode(self):
            return id(self) & 0x7FFFFFFF

        @java_method("(Ljava/lang/Object;)Z")
        def equals(self, other):
            try:
                return bool(other is not None and
                            other.hashCode() == id(self) & 0x7FFFFFFF)
            except Exception:
                return False

        @java_method("()Ljava/lang/String;")
        def toString(self):
            return "ZekiKalem"

        @java_method("(Landroid/widget/SeekBar;IZ)V")
        def onProgressChanged(self, sb, p, user):
            try:
                if user:
                    self.change(int(p))
            except Exception:
                traceback.print_exc()

        @java_method("(Landroid/widget/SeekBar;)V")
        def onStartTrackingTouch(self, sb):
            pass

        @java_method("(Landroid/widget/SeekBar;)V")
        def onStopTrackingTouch(self, sb):
            try:
                if self.done:
                    self.done()
            except Exception:
                traceback.print_exc()


def get_activity():
    for n in ("org.kivy.android.PythonActivity",
              "org.renpy.android.PythonActivity"):
        try:
            act = autoclass(n).mActivity
            if act is not None:
                return act
        except Exception:
            pass
    try:
        from android import mActivity
        return mActivity
    except Exception:
        pass
    raise RuntimeError("Android etkinliği bulunamadı")


def cs(text):
    """Python metnini Java CharSequence'e çevirir (setText/makeText için)."""
    return cast("java.lang.CharSequence", J("java.lang.String")(text))


def settext(view, text):
    try:
        view.setText(cs(text))
    except Exception:
        view.setText(text)


def ui(fn):
    """fn'yi Android arayüz iş parçacığında çalıştırır."""
    r = _Run(fn)
    _KEEP.add(r)
    get_activity().runOnUiThread(r)


def toast(text):
    if not HAVE_JNIUS:
        return

    def f():
        T = J("android.widget.Toast")
        T.makeText(get_activity(), cs(text), 1).show()
    try:
        ui(f)
    except Exception:
        traceback.print_exc()


def save_bitmap(bmp, name):
    """Bitmap'i galeriye (Pictures/ZekiKalem) PNG olarak kaydeder.
    Nereye kaydedildiğini anlatan kısa bir metin döndürür."""
    act = get_activity()
    PNG = J("android.graphics.Bitmap$CompressFormat").PNG
    sdk = J("android.os.Build$VERSION").SDK_INT
    if sdk >= 29:  # Android 10+: izin gerektirmeyen MediaStore yolu
        try:
            CV = J("android.content.ContentValues")
            MS = J("android.provider.MediaStore$Images$Media")
            v = CV()
            v.put("_display_name", name)
            v.put("mime_type", "image/png")
            v.put("relative_path", "Pictures/ZekiKalem")
            res = act.getContentResolver()
            uri = res.insert(MS.EXTERNAL_CONTENT_URI, v)
            out = res.openOutputStream(uri)
            bmp.compress(PNG, 100, out)
            out.flush()
            out.close()
            return "Galeri > ZekiKalem"
        except Exception:
            traceback.print_exc()
    try:  # eski Android veya MediaStore olmadı: dosya olarak
        Env = J("android.os.Environment")
        base = Env.getExternalStoragePublicDirectory(
            Env.DIRECTORY_PICTURES).getAbsolutePath()
        d = os.path.join(base, "ZekiKalem")
        os.makedirs(d, exist_ok=True)
        fp = os.path.join(d, name)
        out = J("java.io.FileOutputStream")(fp)
        bmp.compress(PNG, 100, out)
        out.flush()
        out.close()
        try:
            J("android.media.MediaScannerConnection").scanFile(
                act, [fp], None, None)
        except Exception:
            pass
        return fp
    except Exception:
        traceback.print_exc()
    d = act.getExternalFilesDir(None).getAbsolutePath()  # son çare
    fp = os.path.join(d, name)
    out = J("java.io.FileOutputStream")(fp)
    bmp.compress(PNG, 100, out)
    out.flush()
    out.close()
    return fp


def publish_png(path, name):
    """Kivy'nin yazdığı PNG dosyasını galeriye taşır (Android'de)."""
    if HAVE_JNIUS:
        try:
            bmp = J("android.graphics.BitmapFactory").decodeFile(path)
            return save_bitmap(bmp, name)
        except Exception:
            traceback.print_exc()
    return path


def grab_class():
    """Ekran yakalama yardımcısı (Java). Yoksa (ör. Pydroid) None döner."""
    if not HAVE_JNIUS:
        return None
    try:
        return autoclass("com.ornek.zekikalem.ScreenGrab")
    except Exception:
        return None


class Board(StencilView):  # çizim tahta dışına taşmaz
    def __init__(self, settings, **kw):
        super().__init__(**kw)
        self.settings = settings
        self.tool = "pen"
        self.shape = "line"
        self.bg = tuple(settings["board"]["color"])
        self.groups = []
        self.erasers = []
        self.pts = []
        self.sm = None
        self.grp = None
        self.line = None
        self.cur = None
        self.last_pt = None
        self.start = (0, 0)
        self.nx = self.ny = 0
        with self.canvas.before:
            self.bg_color = Color(*self.bg)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._upd, size=self._upd)

    def _upd(self, *a):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size

    def set_bg(self, col):
        self.bg = tuple(col)
        self.bg_color.rgb = self.bg
        for c in self.erasers:  # silgi izleri tahta rengine uysun
            c.rgb = self.bg

    def on_touch_down(self, touch):
        if (self.tool == "hand" or self.cur is not None
                or not self.collide_point(*touch.pos)):
            return False
        key = "pen" if self.tool == "shape" else self.tool
        cfg = self.settings[key]
        w = dp(cfg["size"])
        self.grp = InstructionGroup()
        self.line = None
        start = [touch.x, touch.y, touch.x + 0.01, touch.y]

        if self.tool == "pen":
            self.grp.add(Color(*cfg["color"], 1))
            self.line = Line(points=start, width=w, cap="round", joint="round")
            self.grp.add(self.line)
        elif self.tool == "hl":
            self.grp.add(Color(*cfg["color"], 0.35))
            self.line = Line(points=start, width=w, cap="none", joint="bevel")
            self.grp.add(self.line)
        elif self.tool == "er":
            c = Color(*self.bg, 1)
            self.erasers.append(c)
            self.grp.add(c)
            self.line = Line(points=start, width=w, cap="round", joint="round")
            self.grp.add(self.line)
        elif self.tool == "chisel":
            self.grp.add(Color(*cfg["color"], 1))
            a = radians(cfg["angle"])
            self.nx, self.ny = w * cos(a), w * sin(a)
        elif self.tool == "shape":
            self.start = (touch.x, touch.y)

        self.canvas.add(self.grp)
        self.groups.append(self.grp)
        self.cur = touch
        self.sm = (touch.x, touch.y)
        self.last_pt = self.sm
        self.pts = [self.sm, self.sm]
        return True

    def on_touch_move(self, touch):
        if touch is not self.cur:
            return False
        if self.tool == "shape":
            self._draw_shape(touch.x, touch.y)
            return True
        a = 0.5  # yumuşatma: küçük = daha yumuşak
        sx = self.sm[0] + (touch.x - self.sm[0]) * a
        sy = self.sm[1] + (touch.y - self.sm[1]) * a
        last = self.pts[-1]
        if hypot(sx - last[0], sy - last[1]) < dp(2):
            return True
        self.sm = (sx, sy)
        self._add(self.sm)
        return True

    def on_touch_up(self, touch):
        if touch is not self.cur:
            return False
        if self.tool == "shape":
            self._draw_shape(touch.x, touch.y)
        else:
            self._add(self.sm)
            self._add(self.sm)
        self.cur = None
        self.line = None
        self.grp = None
        return True

    def _draw_shape(self, x, y):
        cfg = self.settings["pen"]
        g = self.grp
        g.clear()
        g.add(Color(*cfg["color"], 1))
        x0, y0 = self.start
        w = dp(cfg["size"])
        k = self.shape
        bx, by = min(x0, x), min(y0, y)
        bw, bh = max(abs(x - x0), 1), max(abs(y - y0), 1)
        if k == "line":
            g.add(Line(points=[x0, y0, x, y], width=w, cap="round"))
        elif k == "arrow":
            g.add(Line(points=[x0, y0, x, y], width=w, cap="round"))
            ang = atan2(y - y0, x - x0)
            hl = dp(14) + w * 2
            a1, a2 = ang + pi - 0.5, ang + pi + 0.5
            g.add(Line(points=[x + hl * cos(a1), y + hl * sin(a1), x, y,
                               x + hl * cos(a2), y + hl * sin(a2)],
                       width=w, cap="round", joint="round"))
        elif k == "rect":
            g.add(Line(rectangle=(bx, by, bw, bh), width=w, joint="miter"))
        elif k == "oval":
            g.add(Line(ellipse=(bx, by, bw, bh), width=w))

    def _chisel_seg(self, p1, p2):
        nx, ny = self.nx, self.ny
        self.grp.add(Quad(points=[p1[0] - nx, p1[1] - ny, p1[0] + nx, p1[1] + ny,
                                  p2[0] + nx, p2[1] + ny, p2[0] - nx, p2[1] - ny]))

    def _add(self, p):
        self.pts.append(p)
        if len(self.pts) < 4:
            return
        p0, p1, p2, p3 = self.pts[-4:]
        out = []
        for i in range(1, 9):
            t = i / 8
            t2, t3 = t * t, t * t * t
            x = 0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
        if self.tool == "chisel":
            for q in out:
                self._chisel_seg(self.last_pt, q)
                self.last_pt = q
        else:
            flat = []
            for q in out:
                flat += [q[0], q[1]]
            self.line.points = self.line.points + flat

    def undo(self):
        if self.groups:
            self.canvas.remove(self.groups.pop())

    def clear(self):
        while self.groups:
            self.undo()
        self.erasers = []


class ColorCell(Button):
    def __init__(self, col, **kw):
        super().__init__(background_normal="", background_down="",
                         background_color=(*col, 1), **kw)
        self.col = col
        self.selected = False
        self.bind(pos=self._draw, size=self._draw)

    def set_selected(self, v):
        self.selected = v
        self._draw()

    def _draw(self, *a):
        self.canvas.after.clear()
        with self.canvas.after:
            if self.selected:
                Color(0.2, 0.45, 1, 1)
                Line(rectangle=(self.x + dp(2), self.y + dp(2),
                                self.width - dp(4), self.height - dp(4)),
                     width=dp(2))
            else:
                Color(0.6, 0.6, 0.6, 1)
                Line(rectangle=(self.x, self.y, self.width, self.height),
                     width=1)


class DragLabel(Label):
    """Başlık: tutup sürükleyince araç çubuğunu taşır,
    kısa dokununca ekran görüntüsü (PNG) alır."""

    def __init__(self, panel, **kw):
        super().__init__(**kw)
        self.panel = panel
        self.moved = 0

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            touch.grab(self)
            self.moved = 0
            return True
        return False

    def on_touch_move(self, touch):
        if touch.grab_current is self:
            self.moved += abs(touch.dx) + abs(touch.dy)
            self.panel.x += touch.dx
            self.panel.y += touch.dy
            self.panel.clamp()
            return True
        return False

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            if self.moved < dp(8):
                self.panel.screenshot()
            return True
        return False


ICON_FG = (0.22, 0.24, 0.30, 1)
ICON_ON = (0.10, 0.35, 0.85, 1)
EDGE = (0.82, 0.82, 0.82, 1)
PRESS = (0.84, 0.87, 0.95, 1)
GRAY_T = (0.4, 0.4, 0.4, 1)


class IconBtn(Widget):
    """Çizgi simgeli küçük düğme (yazı tipine bağlı değildir)."""

    def __init__(self, icon, on_press, fg=None, bg=None, **kw):
        super().__init__(**kw)
        self.icon = icon
        self.cb = on_press
        self.fg = fg
        self.bg = bg or LIGHT
        self.on = False
        self.dot = None
        self.down = False
        self.bind(pos=self._draw, size=self._draw)

    def set_state(self, on, dot=None):
        self.on = on
        self.dot = dot
        self._draw()

    def _draw(self, *a):
        self.canvas.clear()
        x, y, w, h = self.x, self.y, self.width, self.height
        with self.canvas:
            Color(*(PRESS if self.down else (ON if self.on else self.bg)))
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(8)])
            Color(*(ICON_ON if self.on else EDGE))
            Line(rounded_rectangle=(x, y, w, h, dp(8)), width=dp(1))
            pad = min(w, h) * 0.2
            col = self.fg or (ICON_ON if self.on else ICON_FG)
            draw_icon(self.icon, x + pad, y + pad, w - 2 * pad, h - 2 * pad,
                      col, dp(1.6))
            if self.dot is not None:
                Color(*self.dot, 1)
                RoundedRectangle(pos=(x + w * 0.30, y + dp(3)),
                                 size=(w * 0.40, dp(3)), radius=[dp(1.5)])

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            touch.grab(self)
            self.down = True
            self._draw()
            return True
        return False

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            self.down = False
            self._draw()
            if self.collide_point(*touch.pos) and self.cb:
                self.cb()
            return True
        return False


class ColorDot(Widget):
    def __init__(self, col, on_pick, **kw):
        super().__init__(**kw)
        self.col = tuple(col)
        self.on_pick = on_pick
        self.selected = False
        self.bind(pos=self._draw, size=self._draw)

    def set_selected(self, v):
        self.selected = v
        self._draw()

    def _draw(self, *a):
        self.canvas.clear()
        d = min(self.width, self.height)
        cx, cy = self.center_x, self.center_y
        inner = d - (dp(5) if self.selected else dp(2))
        with self.canvas:
            Color(*((0.2, 0.45, 1, 1) if self.selected else (0.6, 0.6, 0.6, 1)))
            Ellipse(pos=(cx - d / 2, cy - d / 2), size=(d, d))
            Color(*self.col, 1)
            Ellipse(pos=(cx - inner / 2, cy - inner / 2), size=(inner, inner))

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self.on_pick(self.col)
            return True
        return False


class SizePreview(Widget):
    """Kalınlık / silgi boyutunun canlı önizlemesi."""

    def __init__(self, key, settings, **kw):
        super().__init__(**kw)
        self.key = key
        self.settings = settings
        self.bind(pos=self.redraw, size=self.redraw)

    def redraw(self, *a):
        self.canvas.clear()
        cfg = self.settings[self.key]
        w = dp(cfg["size"])
        cx, cy = self.center_x, self.center_y
        L = self.width * 0.32
        with self.canvas:
            Color(0.93, 0.93, 0.93, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(6)])
            if self.key == "er":
                d = min(w, self.height - dp(4))
                Color(1, 1, 1, 1)
                Ellipse(pos=(cx - d / 2, cy - d / 2), size=(d, d))
                Color(0.55, 0.55, 0.55, 1)
                Line(ellipse=(cx - d / 2, cy - d / 2, d, d), width=1)
            elif self.key == "chisel":
                a = radians(cfg["angle"])
                nx, ny = w * cos(a), w * sin(a)
                x1, x2 = cx - L, cx + L
                Color(*cfg["color"], 1)
                Quad(points=[x1 - nx, cy - ny, x1 + nx, cy + ny,
                             x2 + nx, cy + ny, x2 - nx, cy - ny])
            elif self.key == "hl":
                Color(*cfg["color"], 0.35)
                Line(points=[cx - L, cy, cx + L, cy], width=w, cap="none")
            else:
                Color(*cfg["color"], 1)
                Line(points=[cx - L, cy, cx + L, cy], width=w, cap="round")


class MiniPanel(BoxLayout):
    """Aracın yanında açılan küçük balon panel (tek satırlık kontroller)."""

    def __init__(self, tb, **kw):
        super().__init__(orientation="vertical", size_hint=(None, None),
                         padding=dp(6), spacing=dp(4), **kw)
        self.tb = tb
        self.width = dp(200)
        self.mode = None
        self.key = None
        self.color_dots = []
        self.size_lbl = None
        self.angle_lbl = None
        self.preview = None
        with self.canvas.before:
            Color(*ORANGE)
            self.bg1 = RoundedRectangle(radius=[dp(10)])
            Color(1, 1, 1, 1)
            self.bg2 = RoundedRectangle(radius=[dp(8.5)])
        self.bind(pos=self._bg, size=self._bg)

    def _bg(self, *a):
        self.bg1.pos = self.pos
        self.bg1.size = self.size
        self.bg2.pos = (self.x + dp(1.5), self.y + dp(1.5))
        self.bg2.size = (self.width - dp(3), self.height - dp(3))

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        return self.collide_point(*touch.pos)

    def hide(self):
        self.mode = None
        if self.parent is not None:
            self.parent.remove_widget(self)

    def place(self, *a):
        p = self.parent
        if p is None:
            return
        tb = self.tb
        x = tb.right + dp(6)
        if x + self.width > p.width:
            x = tb.x - self.width - dp(6)
        self.x = max(0, x)
        y = tb.top - self.height
        self.y = max(0, min(p.height - self.height, y))

    @staticmethod
    def _small(text):
        lbl = Label(text=text, font_size=dp(10), color=GRAY_T,
                    halign="left", valign="middle")
        lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
        return lbl

    def show(self, mode):
        self.mode = mode
        self.clear_widgets()
        self.color_dots = []
        self.size_lbl = None
        self.angle_lbl = None
        self.preview = None
        self.key = None
        tb = self.tb
        st = tb.settings
        items = []

        if mode == "pen":
            tab = tb.pen_tab
            self.key = tab
            tabs = BoxLayout(spacing=dp(3))
            for k, text in (("pen", "Keçeli"), ("chisel", "Dolma"),
                            ("hl", "Fosforlu")):
                b = mkbtn(text, ON if k == tab else LIGHT, size=11)
                b.bind(on_release=lambda x, kk=k: tb.set_tab(kk))
                tabs.add_widget(b)
            items.append((tabs, dp(28)))
            row = BoxLayout(spacing=dp(3))
            cur = tuple(st[tab]["color"])
            for col in PALETTE:
                d = ColorDot(col, self.pick_color)
                d.set_selected(tuple(col) == cur)
                self.color_dots.append(d)
                row.add_widget(d)
            items.append((row, dp(22)))
        elif mode == "er":
            self.key = "er"

        if self.key:
            lo, hi = SIZE_RANGE[self.key]
            cur = st[self.key]["size"]
            row = BoxLayout(spacing=dp(4))
            self.size_lbl = Label(text=str(cur), color=DARK, font_size=dp(12),
                                  size_hint_x=None, width=dp(24))
            sl = Slider(min=lo, max=hi, value=cur, step=1, value_track=True,
                        value_track_color=[0.2, 0.6, 1, 1],
                        cursor_size=(dp(20), dp(20)))
            self.preview = SizePreview(self.key, st, size_hint_x=None,
                                       width=dp(44))
            sl.bind(value=self.size_changed)
            row.add_widget(self.size_lbl)
            row.add_widget(sl)
            row.add_widget(self.preview)
            items.append((row, dp(34)))
            if self.key == "chisel":
                ang = st["chisel"]["angle"]
                arow = BoxLayout(spacing=dp(4))
                self.angle_lbl = mklabel("Açı: %d°" % ang, size_hint_x=None,
                                         width=dp(62))
                asl = Slider(min=0, max=180, value=ang, step=1,
                             value_track=True,
                             value_track_color=[0.2, 0.6, 1, 1],
                             cursor_size=(dp(20), dp(20)))
                asl.bind(value=self.angle_changed)
                arow.add_widget(self.angle_lbl)
                arow.add_widget(asl)
                items.append((arow, dp(30)))

        elif mode == "shape":
            row = BoxLayout(spacing=dp(4))
            for k, ic in (("line", "s_line"), ("arrow", "s_arrow"),
                          ("rect", "s_rect"), ("oval", "s_oval")):
                b = IconBtn(ic, lambda kk=k: self.pick_shape(kk))
                b.set_state(tb.board.shape == k)
                row.add_widget(b)
            items.append((row, dp(38)))
            items.append((self._small("Renk ve kalınlık: Keçeli kalem"),
                          dp(14)))

        elif mode == "settings":
            items.append((self._small("Tahta rengi"), dp(14)))
            chips = BoxLayout(spacing=dp(3))
            cur = tuple(st["board"]["color"])
            for name, col, fg in BOARD_COLORS:
                cell = ColorCell(col, text=name, color=fg, font_size=dp(11))
                cell.set_selected(tuple(col) == cur)
                cell.bind(on_release=lambda x, c=col: self.pick_board(c))
                chips.add_widget(cell)
            items.append((chips, dp(30)))
            items.append((self._small("Hakkında"), dp(14)))
            about = Label(text="Zeki Durmuş\\nver. %s" % VERSION, color=DARK,
                          font_size=dp(11), halign="center", valign="middle")
            items.append((about, dp(32)))

        total = dp(12) + sum(h for _, h in items) + dp(4) * (len(items) - 1)
        for w, h in items:
            w.size_hint_y = None
            w.height = h
            self.add_widget(w)
        self.height = total
        if self.parent is None:
            tb.root_layout.add_widget(self)
        self.place()

    def _save_soon(self):
        Clock.unschedule(self._save)
        Clock.schedule_once(self._save, 0.4)

    def _save(self, dt):
        self.tb.save_cb()

    def size_changed(self, sl, v):
        v = int(round(v))
        self.tb.settings[self.key]["size"] = v
        if self.size_lbl is not None:
            self.size_lbl.text = str(v)
        if self.preview is not None:
            self.preview.redraw()
        self._save_soon()

    def angle_changed(self, sl, v):
        v = int(round(v))
        self.tb.settings["chisel"]["angle"] = v
        self.angle_lbl.text = "Açı: %d°" % v
        if self.preview is not None:
            self.preview.redraw()
        self._save_soon()

    def pick_color(self, col):
        tb = self.tb
        tb.settings[tb.pen_tab]["color"] = tuple(col)
        for c in self.color_dots:
            c.set_selected(tuple(c.col) == tuple(col))
        if self.preview is not None:
            self.preview.redraw()
        tb.refresh()
        tb.save_cb()

    def pick_shape(self, k):
        self.tb.board.shape = k
        self.show("shape")

    def pick_board(self, col):
        tb = self.tb
        tb.settings["board"]["color"] = tuple(col)
        tb.board.set_bg(col)
        tb.save_cb()
        self.show("settings")


# --------------------------------------------------------------------------
#  HER YERDE MODU: diğer uygulamaların üstünde yüzen kalem
#  - Ekran boyunda şeffaf bir "çizim penceresi" + küçük bir "araç çubuğu"
#    penceresi açılır (Android'in TYPE_APPLICATION_OVERLAY penceresi).
#  - "Dokun" modunda çizim penceresi dokunuşları alttaki uygulamaya geçirir.
# --------------------------------------------------------------------------
class Overlay:
    def __init__(self, settings, save_cb):
        self.settings = settings
        self.save_cb = save_cb
        self.active = False
        self.error = ""
        self.stage = ""
        self.fb = 0
        self.tool = "hand"      # hand | pen | chisel | hl | er | shape
        self.mode = "hand"      # araç çubuğunda seçili düğme
        self.pen_tab = "pen"
        self.shape = "line"
        self.opt_mode = None
        self.strokes = []
        self.cur = None
        self.snap = None
        self.btns = {}
        self.keep = []
        self._drag = None
        self._moved = False
        self.wm = None
        self.canvas_view = None
        self.tb_view = None
        self._err_shown = ""
        self._seen = False
        self._dr = None
        self._shooting = False
        self.f = 1.0
        self.opt_view = None
        self.opt_lp = None
        self.opt_box = None
        self.tb_lp = None
        self._tb_pos = (0, 0)
        self._icache = {}
        self._oh = 0
        self._sz_lbl = self._sz_prev = self._ang_lbl = self._al_lbl = None
        self.btns_min = "minus"

    # ---- küçük yardımcılar ------------------------------------------------
    def dp(self, v):
        return int(v * self.den + 0.5)

    def sd(self, v):
        """Panel boyutu ayarına göre ölçeklenen dp."""
        return int(v * self.den * self.f + 0.5)

    def _onclick(self, view, fn):
        l = _Click(fn)
        self.keep.append(l)
        view.setOnClickListener(l)

    def _touch(self, fn):
        l = _Touch(fn)
        self.keep.append(l)
        return l

    def _lp(self, w, h, weight=None, m=0):
        try:
            C = J("android.widget.LinearLayout$LayoutParams")
            p = C(w, h) if weight is None else C(w, h, float(weight))
            if m:
                mm = self.dp(m)
                p.setMargins(mm, mm, mm, mm)
            return p
        except Exception:
            traceback.print_exc()
            return None

    def _av(self, parent, child, lp=None):
        """addView; düzen parametresi başarısızsa parametresiz dener."""
        try:
            if lp is None:
                parent.addView(child)
            else:
                parent.addView(child, lp)
        except Exception:
            traceback.print_exc()
            self.fb += 1
            if self.fb > 4:
                raise
            parent.addView(child)

    def _bg(self, view, fill, stroke=None, r=6, sw=1, oval=False):
        g = J("android.graphics.drawable.GradientDrawable")()
        if oval:
            g.setShape(1)
        g.setColor(fill)
        g.setCornerRadius(float(self.dp(r)))
        if stroke is not None:
            g.setStroke(max(1, self.dp(sw)), stroke)
        view.setBackground(g)

    def _btn(self, text, fn, bg=LIGHT_I, fg=DARK_I, size=10):
        b = J("android.widget.Button")(self.act)
        settext(b, text)
        b.setAllCaps(False)
        b.setTextSize(float(size * self.f))
        b.setTextColor(fg)
        b.setPadding(0, 0, 0, 0)
        b.setMinHeight(0)
        b.setMinimumHeight(0)
        b.setMinWidth(0)
        b.setMinimumWidth(0)
        self._bg(b, bg, EDGE_I, 8)
        self._onclick(b, fn)
        return b

    def _label(self, text, size=10, left=False):
        t = J("android.widget.TextView")(self.act)
        settext(t, text)
        t.setTextSize(float(size))
        t.setTextColor(GRAYT_I if left else DARK_I)
        t.setGravity(19 if left else 17)
        return t

    def _row(self, views, h=30):
        row = J("android.widget.LinearLayout")(self.act)
        row.setOrientation(0)
        for v in views:
            self._av(row, v, self._lp(0, self.sd(h), 1.0, 2))
        return row

    def _dotc(self, col, sel, fn):
        v = J("android.view.View")(self.act)
        self._bg(v, argb(*col), BLUE_I if sel else GRAY_I, 12,
                 2.5 if sel else 1, oval=True)
        self._onclick(v, fn)
        return v

    # ---- ikonlar (kodla çizilir; yazı tipine bağlı değil) --------------------
    def _icon_bmp(self, name, col, dot=None, px=96):
        key = (name, tuple(col), tuple(dot) if dot else None)
        b = self._icache.get(key)
        if b is not None:
            return b
        bmp = J("android.graphics.Bitmap").createBitmap(px, px,
                                                         self.Cfg.ARGB_8888)
        c = J("android.graphics.Canvas")(bmp)
        p = self.Paint()
        p.setAntiAlias(True)
        # yeni Zeki Kalem barıyla aynı simgeler
        yeni = {"hand": "➤", "pen": "✏️", "eraser": "🧽", "shape": "⬛",
                "undo": "↶", "trash": "🗑️", "camera": "💾", "gear": "⚙️",
                "close": "✖", "minus": "▴", "plus": "✏️"}.get(name)
        if yeni:
            p.setARGB(*argb4(*col))
            p.setTextSize(float(px * 0.78))
            p.setTextAlign(J("android.graphics.Paint$Align").CENTER)
            y = px / 2.0 - (p.ascent() + p.descent()) / 2.0
            c.drawText(yeni, float(px / 2.0), float(y), p)
        p.setStyle(self.Style.STROKE)
        p.setStrokeWidth(float(px * 0.085))
        p.setStrokeCap(self.Cap.ROUND)
        p.setStrokeJoin(self.Join.ROUND)
        p.setARGB(*argb4(*col))
        s, off = px * 0.84, px * 0.08

        def X(v):
            return float(off + v * s)

        for kind, d in ([] if yeni else ICONS[name]):
            if kind == "O":
                ex, ey, ew, eh = d
                c.drawOval(X(ex), X(ey), X(ex + ew), X(ey + eh), p)
            else:
                path = self.Path()
                for i, (x, y) in enumerate(d):
                    if i == 0:
                        path.moveTo(X(x), X(y))
                    else:
                        path.lineTo(X(x), X(y))
                if kind == "P":
                    path.close()
                c.drawPath(path, p)
        if dot is not None:
            q = self.Paint()
            q.setAntiAlias(True)
            q.setStyle(self.Style.FILL)
            q.setARGB(*argb4(*dot))
            c.drawRect(float(px * 0.30), float(px * 0.90),
                       float(px * 0.70), float(px * 0.98), q)
        self._icache[key] = bmp
        return bmp

    def _style_ibtn(self, v, name, on=False, bg=None, fg=None, dot=None):
        if fg is None:
            fg = (0.10, 0.35, 0.85) if on else (0.22, 0.24, 0.30)
        if bg is None:
            bg = ON_I if on else WHITE_I
        self._bg(v, bg, BLUE_I if on else EDGE_I, 8, 1)
        v.setImageBitmap(self._icon_bmp(name, fg, dot))

    def _ibtn(self, name, fn, on=False, bg=None, fg=None, pad=8):
        v = J("android.widget.ImageView")(self.act)
        v.setScaleType(J("android.widget.ImageView$ScaleType").FIT_CENTER)
        q = self.sd(pad)
        v.setPadding(q, q, q, q)
        self._style_ibtn(v, name, on, bg, fg)
        self._onclick(v, fn)
        return v

    def _prev_bmp(self, key):
        """Kalınlık / silgi boyutu önizlemesi."""
        pw, ph = self.sd(44), self.sd(32)
        bmp = J("android.graphics.Bitmap").createBitmap(pw, ph,
                                                         self.Cfg.ARGB_8888)
        c = J("android.graphics.Canvas")(bmp)
        P = self.Paint()
        P.setAntiAlias(True)
        P.setStyle(self.Style.FILL)
        P.setARGB(255, 238, 238, 238)
        c.drawRoundRect(0.0, 0.0, float(pw), float(ph), float(self.dp(6)),
                        float(self.dp(6)), P)
        cfg = self.settings[key]
        w = float(self.dp(cfg["size"]))
        cx, cy, L = pw / 2.0, ph / 2.0, pw * 0.32
        if key == "er":
            r = min(w / 2.0, ph / 2.0 - 2)
            P.setARGB(255, 255, 255, 255)
            c.drawCircle(float(cx), float(cy), float(r), P)
            P.setStyle(self.Style.STROKE)
            P.setStrokeWidth(float(max(1, self.dp(1))))
            P.setARGB(255, 140, 140, 140)
            c.drawCircle(float(cx), float(cy), float(r), P)
        elif key == "chisel":
            a = radians(cfg["angle"])
            nx, ny = w * cos(a), w * sin(a)
            x1, x2 = cx - L, cx + L
            P.setARGB(*argb4(*cfg["color"]))
            path = self.Path()
            path.moveTo(float(x1 - nx), float(cy - ny))
            path.lineTo(float(x1 + nx), float(cy + ny))
            path.lineTo(float(x2 + nx), float(cy + ny))
            path.lineTo(float(x2 - nx), float(cy - ny))
            path.close()
            c.drawPath(path, P)
        else:
            P.setStyle(self.Style.STROKE)
            P.setStrokeWidth(w)
            if key == "hl":
                P.setStrokeCap(self.Cap.BUTT)
                P.setARGB(*argb4(*cfg["color"], a=0.35))
            else:
                P.setStrokeCap(self.Cap.ROUND)
                P.setARGB(*argb4(*cfg["color"]))
            c.drawLine(float(cx - L), float(cy), float(cx + L), float(cy), P)
        return bmp

    def _seek(self, vmax, val, on_change, on_done=None):
        sb = J("android.widget.SeekBar")(self.act)
        sb.setMax(int(vmax))
        sb.setProgress(int(max(0, min(vmax, val))))
        l = _Seek(on_change, on_done)
        self.keep.append(l)
        sb.setOnSeekBarChangeListener(l)
        return sb

    # ---- başlat / durdur --------------------------------------------------
    def start(self):
        """'izin' | 'zaten' | 'ok' döndürür."""
        act = get_activity()
        sdk = J("android.os.Build$VERSION").SDK_INT
        S = J("android.provider.Settings")
        if sdk >= 23 and not S.canDrawOverlays(act):
            Uri = J("android.net.Uri")
            Intent = J("android.content.Intent")
            uri = Uri.parse("package:" + act.getPackageName())
            act.startActivity(Intent(S.ACTION_MANAGE_OVERLAY_PERMISSION, uri))
            return "izin"
        if self.active:
            return "zaten"
        self.error = ""
        ui(self._build)
        return "ok"

    def stop(self):
        try:
            SG = grab_class()
            if SG is not None:
                SG.stopService(get_activity())
        except Exception:
            traceback.print_exc()

        def f():
            self._remove_views()
            self.active = False
            toast("Zeki Kalem katmanı kapatıldı")
        try:
            ui(f)
        except Exception:
            traceback.print_exc()

    def _remove_views(self):
        for name in ("opt_view", "tb_view", "canvas_view"):
            v = getattr(self, name, None)
            if v is not None:
                try:
                    self.wm.removeView(v)
                except Exception:
                    pass
                setattr(self, name, None)
        try:
            if getattr(self, "ink", None) is not None:
                self.ink.recycle()
        except Exception:
            pass
        self.ink = None
        self.keep = []

    def _build(self):
        try:
            self._build_inner()
            self.active = True
        except Exception as e:
            traceback.print_exc()
            where = ""
            try:
                fr = [f for f in traceback.extract_tb(e.__traceback__)
                      if os.path.basename(f.filename) in
                      ("main.py", "zekikalem.py")]
                if fr:
                    where = " %s:%d" % (fr[-1].name, fr[-1].lineno)
            except Exception:
                pass
            self.error = "[%s |%s] %s" % (self.stage, where, str(e)[:300])
            self._remove_views()
            toast("Katman açılamadı [%s]" % self.stage)

    def _build_inner(self):
        self.stage = 'ekran bilgisi'
        A = self.act = get_activity()
        sdk = J("android.os.Build$VERSION").SDK_INT
        self.wm = cast("android.view.WindowManager",
                       A.getSystemService("window"))
        dm = J("android.util.DisplayMetrics")()
        self.wm.getDefaultDisplay().getRealMetrics(dm)
        self.W, self.H = int(dm.widthPixels), int(dm.heightPixels)
        self.den = float(A.getResources().getDisplayMetrics().density)

        self.stage = 'bitmap'
        # Çizim bitmap'i (çok büyük ekranlarda hız için biraz küçültülür)
        self.k = min(1.0, 1920.0 / max(self.W, self.H))
        self.bw = max(1, int(self.W * self.k))
        self.bh = max(1, int(self.H * self.k))
        Bmp = J("android.graphics.Bitmap")
        self.Cfg = J("android.graphics.Bitmap$Config")
        self.ink = Bmp.createBitmap(self.bw, self.bh, self.Cfg.ARGB_8888)
        self.cv = J("android.graphics.Canvas")(self.ink)
        self.Paint = J("android.graphics.Paint")
        self.Path = J("android.graphics.Path")
        self.Style = J("android.graphics.Paint$Style")
        self.Cap = J("android.graphics.Paint$Cap")
        self.Join = J("android.graphics.Paint$Join")
        self.PDMode = J("android.graphics.PorterDuff$Mode")
        self.PDXfer = J("android.graphics.PorterDuffXfermode")

        LP = J("android.view.WindowManager$LayoutParams")
        PF = J("android.graphics.PixelFormat")
        ptype = (LP.TYPE_APPLICATION_OVERLAY if sdk >= 26 else LP.TYPE_PHONE)
        base = (LP.FLAG_NOT_FOCUSABLE | LP.FLAG_NOT_TOUCH_MODAL
                | LP.FLAG_LAYOUT_IN_SCREEN | LP.FLAG_LAYOUT_NO_LIMITS)
        self.NT = LP.FLAG_NOT_TOUCHABLE
        self.LP, self.PF = LP, PF
        self.ptype, self.base = ptype, base

        self.stage = 'çizim penceresi'
        # 1) Çizim penceresi (başta "Dokun" modu: dokunuşları geçirir)
        clp = LP(self.W, self.H, ptype, base | self.NT, PF.TRANSLUCENT)
        clp.gravity = 51  # TOP | LEFT
        clp.alpha = 0.8   # Android 12+: geçirgen pencere için en çok 0.8
        try:
            clp.layoutInDisplayCutoutMode = 1
        except Exception:
            pass
        iv = J("android.widget.ImageView")(A)
        iv.setImageBitmap(self.ink)
        iv.setScaleType(J("android.widget.ImageView$ScaleType").FIT_XY)
        try:
            # LAYER_TYPE_SOFTWARE: bitmap'e Canvas ile çizilenler her
            # invalidate'te kesin görünsün.
            iv.setLayerType(1, None)
        except Exception:
            traceback.print_exc()
        iv.setOnTouchListener(self._touch(self.on_ink))
        self.wm.addView(iv, clp)
        self.canvas_view, self.canvas_lp = iv, clp

        self.stage = 'araç çubuğu'
        self.tb_lp = None
        self._tb_pos = (self.dp(8), self.dp(90))
        self._build_toolbar()

    # ---- araç şeridi --------------------------------------------------------
    def _build_toolbar(self):
        A = self.act
        ov = self.settings["overlay"]
        self.f = PSCALE[ov["psize"]]
        self.stage = 'araç çubuğu başlığı'
        root = J("android.widget.LinearLayout")(A)
        root.setOrientation(1)
        p = self.sd(5)
        root.setPadding(p, p, p, p)
        self._bg(root, WHITE_I, argb(0.91, 0.46, 0.11), 12, 2)

        head = J("android.widget.LinearLayout")(A)
        head.setOrientation(0)
        head.setGravity(16)
        title = J("android.widget.TextView")(A)
        title.setGravity(17)
        title.setTextSize(float(11 * self.f))
        try:
            title.setText(J("android.text.Html").fromHtml(
                "<b><font color='#2b303b'>zeki</font></b> "
                "<b><font color='#2b303b'>Kalem</font></b>"))
        except Exception:
            settext(title, "zeki Kalem")
        title.setOnTouchListener(self._touch(self._title_touch))
        self._av(head, title, self._lp(0, self.sd(26), 1.0))
        self.minb = self._ibtn("minus", self.toggle, pad=5)
        self._av(head, self.minb, self._lp(self.sd(24), self.sd(24)))
        self._av(root, head, self._lp(-1, -2))

        self.stage = 'düğme satırları'
        body = J("android.widget.LinearLayout")(A)
        body.setOrientation(1)
        self.body = body

        def mk(key, icon, fn):
            v = self._ibtn(icon, fn)
            self.btns[key] = (v, icon)
            return v

        rows = [
            [mk("hand", "hand", lambda: self.select("hand")),
             mk("pen", "pen", lambda: self.select("pen"))],
            [mk("er", "eraser", lambda: self.select("er")),
             mk("shape", "shape", lambda: self.select("shape"))],
            [mk("undo", "undo", self.undo),
             mk("clear", "trash", self.clear)],
            [mk("shot", "camera", self.screenshot),
             mk("set", "gear", self.open_settings)],
        ]
        for r in rows:
            self._av(body, self._row(r, 40), self._lp(-1, -2))
        close = self._ibtn("close", self.stop, bg=PINK_I, fg=(0.8, 0.1, 0.1),
                           pad=5)
        self._av(body, self._row([close], 28), self._lp(-1, -2))
        self._av(root, body, self._lp(-1, -2))

        self.stage = 'pencereye ekleme'
        width = self.sd(112)
        tlp = self.LP(width, -2, self.ptype, self.base, self.PF.TRANSLUCENT)
        tlp.gravity = 51
        old = self._tb_pos
        tlp.x = int(max(0, min(self.W - width, old[0])))
        tlp.y = int(max(0, min(self.H - self.sd(60), old[1])))
        self.wm.addView(root, tlp)
        self.tb_view, self.tb_lp = root, tlp
        try:
            root.setAlpha(float(ov["alpha"]))
        except Exception:
            traceback.print_exc()
        self._refresh_btns()

    def _rebuild_toolbar(self):
        """Panel boyutu değişince araç şeridini yeniden kurar."""
        self._hide_opts()
        old = self.tb_view
        if old is not None:
            self._tb_pos = (self.tb_lp.x, self.tb_lp.y)
            try:
                self.wm.removeView(old)
            except Exception:
                traceback.print_exc()
            self.tb_view = None
        self.btns = {}
        self._build_toolbar()

    # ---- araç şeridi davranışı ----------------------------------------------
    def _title_touch(self, e):
        a = e.getActionMasked()
        if a == 0:
            self._drag = (e.getRawX(), e.getRawY(), self.tb_lp.x, self.tb_lp.y)
            self._moved = False
        elif a == 2 and self._drag:
            x0, y0, lx, ly = self._drag
            dx, dy = e.getRawX() - x0, e.getRawY() - y0
            if abs(dx) + abs(dy) > self.dp(8):
                self._moved = True
            if self._moved:
                nx = int(max(0, min(self.W - self.tb_view.getWidth(), lx + dx)))
                ny = int(max(0, min(self.H - self.tb_view.getHeight(),
                                    ly + dy)))
                self.tb_lp.x = nx
                self.tb_lp.y = ny
                self.wm.updateViewLayout(self.tb_view, self.tb_lp)
                self._place_opt()
        elif a == 1:
            if not self._moved:
                self.screenshot()
            self._drag = None
        return True

    def toggle(self):
        if self.body.getVisibility() == 0:
            self.body.setVisibility(8)
            self._hide_opts()
            self.btns_min = "plus"
        else:
            self.body.setVisibility(0)
            self.btns_min = "minus"
        self._style_ibtn(self.minb, self.btns_min)
        self._refresh_btns()

    def _set_draw(self, on):
        """on=True: çizim penceresi dokunuşu yakalar. False: alta geçirir."""
        try:
            lp = self.canvas_lp
            if on:
                lp.flags = lp.flags & ~self.NT
                lp.alpha = 1.0
            else:
                lp.flags = lp.flags | self.NT
                lp.alpha = 0.8
            self.wm.updateViewLayout(self.canvas_view, lp)
        except Exception as e:
            traceback.print_exc()
            toast(u"Kalem modu a\\u00e7\\u0131lamad\\u0131: %s" % str(e)[:150])

    def _refresh_btns(self):
        pc = tuple(self.settings[self.pen_tab]["color"])
        for k in ("hand", "pen", "er", "shape"):
            v, ic = self.btns[k]
            self._style_ibtn(v, ic, k == self.mode,
                             dot=pc if k == "pen" else None)
        v, ic = self.btns["set"]
        self._style_ibtn(v, ic, self.opt_mode == "settings")

    def select(self, key):
        if key == "hand":
            self.mode = "hand"
            self.tool = "hand"
            self._set_draw(False)
            self._hide_opts()
        else:
            same = (self.mode == key and self.opt_mode == key)
            self.mode = key
            self.tool = self.pen_tab if key == "pen" else key
            self._set_draw(True)
            if same:
                self._hide_opts()
            else:
                self._show_opts(key)
        self._refresh_btns()

    def set_tab(self, k):
        self.pen_tab = k
        self.mode = "pen"
        self.tool = k
        self._set_draw(True)
        self._show_opts("pen")
        self._refresh_btns()

    def open_settings(self):
        if self.opt_view is not None and self.opt_mode == "settings":
            self._hide_opts()
        else:
            self._show_opts("settings")
        self._refresh_btns()

    # ---- mini paneller (aracın yanında küçük balon pencere) -------------------
    def _hide_opts(self):
        self.opt_mode = None
        v = self.opt_view
        if v is not None:
            try:
                self.wm.removeView(v)
            except Exception:
                pass
            self.opt_view = None
            self.opt_lp = None

    def _opt_xy(self, h):
        tw = self.tb_view.getWidth() or self.sd(112)
        ow = self.sd(204)
        x = self.tb_lp.x + tw + self.dp(6)
        if x + ow > self.W:
            x = self.tb_lp.x - ow - self.dp(6)
        x = max(0, x)
        y = max(0, min(self.H - h, self.tb_lp.y))
        return int(x), int(y)

    def _place_opt(self):
        if self.opt_view is None or self.opt_lp is None:
            return
        try:
            x, y = self._opt_xy(self.opt_lp.height)
            self.opt_lp.x, self.opt_lp.y = x, y
            self.wm.updateViewLayout(self.opt_view, self.opt_lp)
        except Exception:
            traceback.print_exc()

    def _oadd(self, view, h_px):
        self._av(self.opt_box, view, self._lp(-1, h_px))
        self._oh += h_px

    def _orow(self, views, h):
        hp = self.sd(h) + 2 * self.dp(2)
        self._oadd(self._row(views, h), hp)

    def _show_opts(self, mode):
        self.opt_mode = mode
        A = self.act
        pad = self.sd(7)
        box = self.opt_view
        if box is None:
            box = J("android.widget.LinearLayout")(A)
            box.setOrientation(1)
            box.setPadding(pad, pad, pad, pad)
            self._bg(box, WHITE_I, ORANGE_I, 12, 1.5)
        box.removeAllViews()
        self.opt_box = box
        self._oh = 0
        st = self.settings
        key = None
        self._sz_lbl = self._sz_prev = self._ang_lbl = self._al_lbl = None

        if mode == "pen":
            tab = self.pen_tab
            key = tab
            names = (("pen", u"Ke\\u00e7eli"), ("chisel", "Dolma"),
                     ("hl", "Fosforlu"))
            self._orow([
                self._btn(n, lambda kk=k: self.set_tab(kk),
                          bg=ON_I if k == tab else LIGHT_I, size=10)
                for k, n in names], 28)
            cur = tuple(st[tab]["color"])
            self._orow([
                self._dotc(c, tuple(c) == cur, lambda c=c: self.pick_color(c))
                for c in PALETTE], 20)
        elif mode == "er":
            key = "er"
        elif mode == "shape":
            self._orow([
                self._ibtn(ic, lambda kk=k: self.pick_shape(kk),
                           on=(self.shape == k), pad=7)
                for k, ic in (("line", "s_line"), ("arrow", "s_arrow"),
                              ("rect", "s_rect"), ("oval", "s_oval"))], 34)
            self._orow([self._label(
                u"Renk ve kal\\u0131nl\\u0131k: Ke\\u00e7eli kalem", 9, True)], 14)
        elif mode == "settings":
            self._settings_opts()

        if key:
            self._slider_row(key)
            if key == "chisel":
                self._angle_row()

        total = self._oh + 2 * pad
        if self.opt_view is None:
            lp = self.LP(self.sd(204), total, self.ptype, self.base,
                         self.PF.TRANSLUCENT)
            lp.gravity = 51
            lp.x, lp.y = self._opt_xy(total)
            self.opt_view, self.opt_lp = box, lp
            self.wm.addView(box, lp)
            try:
                box.setAlpha(float(st["overlay"]["alpha"]))
            except Exception:
                pass
        else:
            self.opt_lp.height = total
            self._place_opt()

    def _slider_row(self, key):
        A = self.act
        lo, hi = SIZE_RANGE[key]
        cur = self.settings[key]["size"]
        row = J("android.widget.LinearLayout")(A)
        row.setOrientation(0)
        row.setGravity(16)
        self._sz_lbl = self._label(str(cur), 11)
        sb = self._seek(hi - lo, cur - lo,
                        lambda p, kk=key: self._size_changed(kk, p),
                        self.save_cb)
        self._sz_prev = J("android.widget.ImageView")(A)
        self._sz_prev.setImageBitmap(self._prev_bmp(key))
        self._av(row, self._sz_lbl, self._lp(self.sd(26), -1))
        self._av(row, sb, self._lp(0, -1, 1.0))
        self._av(row, self._sz_prev, self._lp(self.sd(44), self.sd(32)))
        self._oadd(row, self.sd(34) + 2 * self.dp(2))

    def _angle_row(self):
        A = self.act
        ang = self.settings["chisel"]["angle"]
        row = J("android.widget.LinearLayout")(A)
        row.setOrientation(0)
        row.setGravity(16)
        self._ang_lbl = self._label(u"A\\u00e7\\u0131: %d\\u00b0" % ang, 10)
        sb = self._seek(180, ang, self._angle_changed, self.save_cb)
        self._av(row, self._ang_lbl, self._lp(self.sd(58), -1))
        self._av(row, sb, self._lp(0, -1, 1.0))
        self._oadd(row, self.sd(30) + 2 * self.dp(2))

    def _settings_opts(self):
        ov = self.settings["overlay"]
        self._orow([self._label("Panel boyutu", 10, True)], 14)
        self._orow([
            self._btn(n, lambda i=i: self.set_psize(i),
                      bg=ON_I if ov["psize"] == i else LIGHT_I, size=10)
            for i, n in enumerate((u"K\\u00fc\\u00e7\\u00fck", "Orta",
                                   u"B\\u00fcy\\u00fck"))], 28)
        self._al_lbl = self._label(
            u"Panel saydaml\\u0131\\u011f\\u0131: %d%%" % int(round(
                ov["alpha"] * 100)), 10, True)
        self._orow([self._al_lbl], 14)
        sb = self._seek(60, int(round(ov["alpha"] * 100)) - 40,
                        self._alpha_changed, self.save_cb)
        self._orow([sb], 28)
        self._orow([self._label(u"Ekran g\\u00f6r\\u00fcnt\\u00fcs\\u00fc", 10, True)], 14)
        self._orow([
            self._btn(n, lambda m=m: self.set_shot(m),
                      bg=ON_I if ov["shot"] == m else LIGHT_I, size=10)
            for m, n in (("app", "Alt uygulamayla"),
                         ("white", "Beyaz zeminde"))], 28)
        self._orow([self._label(u"Hakk\\u0131nda", 10, True)], 14)
        self._orow([self._label(u"Zeki Durmu\\u015f  \\u2022  ver. %s" % VERSION,
                                10)], 20)

    # ---- mini panel olayları ----------------------------------------------------
    def _size_changed(self, key, p):
        v = SIZE_RANGE[key][0] + p
        self.settings[key]["size"] = v
        if self._sz_lbl is not None:
            settext(self._sz_lbl, str(v))
        if self._sz_prev is not None:
            self._sz_prev.setImageBitmap(self._prev_bmp(key))

    def _angle_changed(self, p):
        self.settings["chisel"]["angle"] = int(p)
        if self._ang_lbl is not None:
            settext(self._ang_lbl, u"A\\u00e7\\u0131: %d\\u00b0" % p)
        if self._sz_prev is not None:
            self._sz_prev.setImageBitmap(self._prev_bmp("chisel"))

    def _alpha_changed(self, p):
        a = (p + 40) / 100.0
        self.settings["overlay"]["alpha"] = a
        if self._al_lbl is not None:
            settext(self._al_lbl, u"Panel saydaml\\u0131\\u011f\\u0131: %d%%" %
                    (p + 40))
        for v in (self.tb_view, self.opt_view):
            if v is not None:
                try:
                    v.setAlpha(float(a))
                except Exception:
                    pass

    def set_psize(self, i):
        self.settings["overlay"]["psize"] = i
        self.save_cb()
        self._rebuild_toolbar()
        self._show_opts("settings")
        self._refresh_btns()

    def set_shot(self, m):
        self.settings["overlay"]["shot"] = m
        self.save_cb()
        self._show_opts("settings")

    def pick_color(self, c):
        self.settings[self.pen_tab]["color"] = tuple(c)
        self.save_cb()
        self._show_opts("pen")
        self._refresh_btns()

    def pick_shape(self, k):
        self.shape = k
        self.tool = "shape"
        self._show_opts("shape")

    # ---- çizim motoru ------------------------------------------------------
    def on_ink(self, e):
        try:
            a = e.getActionMasked()
            x, y = e.getX() * self.k, e.getY() * self.k
            if a == 0:
                if not self._seen and self.tool != "hand":
                    self._seen = True
                    toast(u"Kalem dokunu\\u015fu al\\u0131yor")
                self._down(x, y)
            elif a == 2:
                # Android hareketleri gruplar: aradaki noktaları da işle
                if self.tool in ("pen", "er", "chisel"):
                    k = self.k
                    for i in range(e.getHistorySize()):
                        self._move(e.getHistoricalX(i) * k,
                                   e.getHistoricalY(i) * k, False)
                self._move(x, y)
                if self._dr is not None:  # son nokta eşiğin altında kaldıysa
                    self._refresh()
            elif a in (1, 3):
                self._up(x, y)
        except Exception as ex:
            traceback.print_exc()
            self.cur = None
            msg = "[%s] %s" % (self.tool, str(ex)[:200])
            if msg != self._err_shown:  # her farklı hatayı bir kez göster
                self._err_shown = msg
                toast(u"\\u00c7izim hatas\\u0131: %s" % msg)
        return True

    def _pt(self, s):
        P = s.get("paint")
        if P is not None:
            return P
        P = self.Paint()
        P.setAntiAlias(True)
        t = s["tool"]
        if t == "chisel":
            P.setStyle(self.Style.FILL)
            P.setARGB(*argb4(*s["col"]))
        else:
            P.setStyle(self.Style.STROKE)
            P.setStrokeWidth(float(s["w"]))
            P.setStrokeJoin(self.Join.ROUND)
            if t == "hl":
                P.setStrokeCap(self.Cap.BUTT)
                P.setARGB(*argb4(*s["col"], a=0.35))
            elif t == "er":
                P.setStrokeCap(self.Cap.ROUND)
                P.setARGB(255, 0, 0, 0)
                P.setXfermode(self.PDXfer(self.PDMode.CLEAR))
            else:
                P.setStrokeCap(self.Cap.ROUND)
                P.setARGB(*argb4(*s["col"]))
        s["paint"] = P
        return P

    def _down(self, x, y):
        tool = self.tool
        if tool == "hand":
            return
        self.cur = None  # önceki vuruş yarım kaldıysa temizle
        key = "pen" if tool == "shape" else tool
        cfg = self.settings[key]
        w = self.dp(cfg["size"]) * self.k
        s = {"tool": tool, "shape": self.shape, "w": w,
             "col": tuple(cfg.get("color", (0, 0, 0))),
             "pts": [(x, y)], "sm": (x, y), "mid": (x, y)}
        if tool == "chisel":
            a = radians(cfg["angle"])
            s["nx"], s["ny"] = w * cos(a), w * sin(a)
        self.cur = s
        self.strokes.append(s)
        if tool in ("hl", "shape"):
            self.snap = self.ink.copy(self.Cfg.ARGB_8888, True)
        elif tool in ("pen", "er"):
            self.cv.drawPoint(float(x), float(y), self._pt(s))
            self._dirty(x, y, x, y, w)
        self._refresh()

    def _move(self, x, y, refresh=True):
        s = self.cur
        if s is None:
            return
        t = s["tool"]
        if t == "shape":
            s["pts"] = [s["pts"][0], (x, y)]
            self._live_full(s)
        else:
            sx, sy = s["sm"]
            nx, ny = sx + (x - sx) * 0.5, sy + (y - sy) * 0.5  # yumuşatma
            lx, ly = s["pts"][-1]
            if hypot(nx - lx, ny - ly) < self.dp(1) * self.k:
                return
            s["sm"] = (nx, ny)
            s["pts"].append((nx, ny))
            if t in ("pen", "er", "chisel"):
                self._dirty(lx, ly, nx, ny, s["w"])
            if t in ("pen", "er"):
                self._seg_quad(s)
            elif t == "chisel":
                self._seg_chisel(s, s["pts"][-2], s["pts"][-1])
            else:  # hl
                self._live_full(s)
        if refresh:
            self._refresh()

    def _up(self, x, y):
        s = self.cur
        if s is None:
            return
        t = s["tool"]
        if t == "shape":
            s["pts"] = [s["pts"][0], (x, y)]
            self._live_full(s)
        elif t in ("pen", "er") and len(s["pts"]) >= 2:
            path = self.Path()
            path.moveTo(float(s["mid"][0]), float(s["mid"][1]))
            path.lineTo(float(s["pts"][-1][0]), float(s["pts"][-1][1]))
            self.cv.drawPath(path, self._pt(s))
        elif t == "hl":
            self._live_full(s)
        self.cur = None
        if self.snap is not None:
            try:
                self.snap.recycle()
            except Exception:
                pass
            self.snap = None
        self._refresh()

    def _seg_quad(self, s):
        pts = s["pts"]
        if len(pts) < 3:
            return
        c, b = pts[-2], pts[-1]
        end = ((c[0] + b[0]) / 2.0, (c[1] + b[1]) / 2.0)
        path = self.Path()
        path.moveTo(float(s["mid"][0]), float(s["mid"][1]))
        path.quadTo(float(c[0]), float(c[1]), float(end[0]), float(end[1]))
        self.cv.drawPath(path, self._pt(s))
        s["mid"] = end

    def _seg_chisel(self, s, a, b):
        nx, ny = s["nx"], s["ny"]
        path = self.Path()
        path.moveTo(float(a[0] - nx), float(a[1] - ny))
        path.lineTo(float(a[0] + nx), float(a[1] + ny))
        path.lineTo(float(b[0] + nx), float(b[1] + ny))
        path.lineTo(float(b[0] - nx), float(b[1] - ny))
        path.close()
        self.cv.drawPath(path, self._pt(s))

    def _live_full(self, s):
        """Fosforlu ve şekiller: önceki hali geri koyup tamamını yeniden çiz."""
        self.cv.drawColor(0, self.PDMode.CLEAR)
        self.cv.drawBitmap(self.snap, 0.0, 0.0, None)
        self._render(s)

    def _render(self, s):
        cv, P, t, pts = self.cv, self._pt(s), s["tool"], s["pts"]
        if t == "shape":
            if len(pts) < 2:
                return
            (x0, y0), (x1, y1) = pts[0], pts[-1]
            k = s["shape"]
            if k == "line":
                cv.drawLine(float(x0), float(y0), float(x1), float(y1), P)
            elif k == "arrow":
                cv.drawLine(float(x0), float(y0), float(x1), float(y1), P)
                ang = atan2(y1 - y0, x1 - x0)
                hl = (self.dp(14) * self.k) + s["w"] * 2
                path = self.Path()
                a1, a2 = ang + pi - 0.5, ang + pi + 0.5
                path.moveTo(float(x1 + hl * cos(a1)), float(y1 + hl * sin(a1)))
                path.lineTo(float(x1), float(y1))
                path.lineTo(float(x1 + hl * cos(a2)), float(y1 + hl * sin(a2)))
                cv.drawPath(path, P)
            elif k == "rect":
                cv.drawRect(float(min(x0, x1)), float(min(y0, y1)),
                            float(max(x0, x1)), float(max(y0, y1)), P)
            elif k == "oval":
                cv.drawOval(float(min(x0, x1)), float(min(y0, y1)),
                            float(max(x0, x1)), float(max(y0, y1)), P)
        elif t == "chisel":
            for i in range(1, len(pts)):
                self._seg_chisel(s, pts[i - 1], pts[i])
        else:  # pen | hl | er
            if len(pts) < 2:
                cv.drawPoint(float(pts[0][0]), float(pts[0][1]), P)
                return
            path = self.Path()
            path.moveTo(float(pts[0][0]), float(pts[0][1]))
            for i in range(1, len(pts) - 1):
                mx = (pts[i][0] + pts[i + 1][0]) / 2.0
                my = (pts[i][1] + pts[i + 1][1]) / 2.0
                path.quadTo(float(pts[i][0]), float(pts[i][1]),
                            float(mx), float(my))
            path.lineTo(float(pts[-1][0]), float(pts[-1][1]))
            cv.drawPath(path, P)

    def _redraw_all(self):
        self.cv.drawColor(0, self.PDMode.CLEAR)
        for s in self.strokes:
            self._render(s)
        self._refresh()

    def _dirty(self, x0, y0, x1, y1, w):
        pad = w + self.dp(4) * self.k
        r = (min(x0, x1) - pad, min(y0, y1) - pad,
             max(x0, x1) + pad, max(y0, y1) + pad)
        d = self._dr
        self._dr = r if d is None else (min(d[0], r[0]), min(d[1], r[1]),
                                        max(d[2], r[2]), max(d[3], r[3]))

    def _refresh(self):
        d, self._dr = self._dr, None
        try:
            if d is None:
                self.canvas_view.invalidate()
            else:
                f = 1.0 / self.k
                self.canvas_view.invalidate(
                    max(0, int(d[0] * f)), max(0, int(d[1] * f)),
                    int(d[2] * f) + 1, int(d[3] * f) + 1)
        except Exception:
            pass

    def undo(self):
        if self.cur is None and self.strokes:
            self.strokes.pop()
            self._redraw_all()

    def clear(self):
        if self.cur is None:
            self.strokes = []
            self._redraw_all()

    # ---- ekran görüntüsü ----------------------------------------------------
    def _set_visible(self, show):
        """Araç çubuğu ve çizim penceresini gizler/gösterir (UI iş parçacığı)."""
        v = 0 if show else 4  # VISIBLE / INVISIBLE

        def f():
            for name in ("canvas_view", "tb_view", "opt_view"):
                w = getattr(self, name, None)
                if w is not None:
                    try:
                        w.setVisibility(v)
                    except Exception:
                        traceback.print_exc()
        ui(f)

    def screenshot(self):
        """Alttaki uygulama + çizdikleriniz birlikte PNG olarak kaydedilir.
        (Ekran paylaşımı izni verilmediyse: yalnızca çizimler, beyaz zeminde.)"""
        if not self.strokes:
            toast(u"Hen\\u00fcz bir \\u015fey yazmad\\u0131n\\u0131z")
            return
        if self._shooting:
            return
        self._shooting = True
        # Bekleme gerektiği için arayüzü kilitlememek adına ayrı iş parçacığı
        threading.Thread(target=self._shoot, daemon=True).start()

    def _shoot(self):
        try:
            SG = grab_class()
            shot = None
            use_app = self.settings["overlay"].get("shot", "app") == "app"
            if use_app and SG is not None and SG.isActive():
                self._set_visible(False)      # araç çubuğu + mürekkep gizli
                try:
                    time.sleep(0.35)          # alttaki uygulamanın temiz karesi
                    shot = SG.grab()
                finally:
                    self._set_visible(True)

            comp = None
            tag = ""   # dosya adına yazılan teşhis kodu (boşsa her şey tamam)
            if shot is not None:
                sw, sh = int(shot.getWidth()), int(shot.getHeight())
                # Küçük oran farkı sorun değil: compose() yazıyı kareye ölçekler.
                if abs(float(sw) / sh - float(self.bw) / self.bh) < 0.12:
                    comp = SG.compose(shot, self.ink)   # alt uygulama + yazı
                else:
                    tag = "oran%dx%d" % (sw, sh)
                shot.recycle()
            note = ""
            if comp is None:
                comp = J("android.graphics.Bitmap").createBitmap(
                    self.bw, self.bh, self.Cfg.ARGB_8888)
                c = J("android.graphics.Canvas")(comp)
                c.drawARGB(255, 255, 255, 255)
                c.drawBitmap(self.ink, 0.0, 0.0, None)
                import re
                if not use_app:
                    note = ""
                    tag = "ayar-beyaz"
                elif SG is None:
                    note = u" (Java s\\u0131n\\u0131f\\u0131 yok: eski APK?)"
                    tag = "javayok"
                elif not SG.isActive():
                    e = str(SG.lastError() or "izin verilmedi")
                    note = u" (ekran payla\\u015f\\u0131m\\u0131 kapal\\u0131: %s)" % e
                    tag = "paylasimkapali-" + re.sub(r"[^A-Za-z0-9]", "", e)[:30]
                elif not tag:
                    e = str(SG.lastError() or "bos kare")
                    note = u" (kare al\\u0131namad\\u0131: %s)" % e
                    tag = "kareyok-" + re.sub(r"[^A-Za-z0-9]", "", e)[:30]
            # Arka planda uyarı (toast) görünmeyebilir: nedeni dosya adına yaz.
            name = "zekikalem_%s%s.png" % (
                time.strftime("%Y%m%d_%H%M%S"), ("_" + tag) if tag else "")
            where = save_bitmap(comp, name)
            comp.recycle()
            toast(u"Kaydedildi: %s%s" % (where, note))
        except Exception as e:
            traceback.print_exc()
            toast(u"Kaydedilemedi: %s" % e)
        finally:
            self._shooting = False


class Toolbar(BoxLayout):
    """Ana uygulama araç şeridi: ince üst çubuk + 2 sütunlu ikon ızgarası."""

    def __init__(self, board, settings, save_cb, root, **kw):
        super().__init__(orientation="vertical", size_hint=(None, None),
                         padding=dp(6), spacing=dp(4), **kw)
        self.board = board
        self.settings = settings
        self.save_cb = save_cb
        self.root_layout = root
        self.mode = "pen"
        self.pen_tab = "pen"
        self.minimized = False
        self.width = dp(116)
        self.head_h = dp(24)
        self.grid_h = dp(4 * 44 + 3 * 4)
        self.full_h = dp(12) + self.head_h + dp(4) + self.grid_h
        self.mini_h = dp(12) + self.head_h
        self.height = self.full_h

        with self.canvas.before:
            Color(*ORANGE)
            self.bg1 = RoundedRectangle(pos=self.pos, size=self.size,
                                        radius=[dp(12)])
            Color(1, 1, 1, 0.97)
            self.bg2 = RoundedRectangle(pos=self.pos, size=self.size,
                                        radius=[dp(10)])
        self.bind(pos=self._bg, size=self._bg)

        # Üst çubuk: logo (sürükle / dokununca ekran görüntüsü) + küçült + kapat
        head = BoxLayout(size_hint_y=None, height=self.head_h, spacing=dp(2))
        self.title = DragLabel(
            self, markup=True, font_size=dp(10.5), color=DARK,
            text="[b][color=2e7d32]zeki[/color][/b] "
                 "[i][b][color=c0392b]Kalem[/color][/b][/i]")
        self.min_btn = IconBtn("minus", self.toggle, size_hint=(None, 1),
                               width=dp(22))
        self.close_btn = IconBtn("close", lambda: App.get_running_app().stop(),
                                 fg=RED, bg=(1, 0.92, 0.92, 1),
                                 size_hint=(None, 1), width=dp(22))
        head.add_widget(self.title)
        head.add_widget(self.min_btn)
        head.add_widget(self.close_btn)
        self.add_widget(head)

        # Araç şeridi
        self.grid = GridLayout(cols=2, spacing=dp(4), size_hint_y=None,
                               height=self.grid_h)
        self.btns = {}

        def mk(key, icon, fn):
            b = IconBtn(icon, fn)
            self.btns[key] = b
            self.grid.add_widget(b)

        mk("hand", "hand", lambda: self.select("hand"))
        mk("pen", "pen", lambda: self.select("pen"))
        mk("er", "eraser", lambda: self.select("er"))
        mk("shape", "shape", lambda: self.select("shape"))
        mk("undo", "undo", self.undo)
        mk("clear", "trash", self.clear)
        mk("every", "globe", lambda: App.get_running_app().start_overlay())
        mk("set", "gear", self.open_settings)
        self.add_widget(self.grid)

        self.opt = MiniPanel(self)
        self.bind(pos=lambda *a: self.opt.place())
        self.board.tool = "pen"
        self.refresh()

    def _bg(self, *a):
        self.bg1.pos = self.pos
        self.bg1.size = self.size
        self.bg2.pos = (self.x + dp(2), self.y + dp(2))
        self.bg2.size = (self.width - dp(4), self.height - dp(4))

    def on_touch_down(self, touch):
        if super().on_touch_down(touch):
            return True
        return self.collide_point(*touch.pos)

    def clamp(self):
        p = self.parent
        if p:
            self.x = max(0, min(p.width - self.width, self.x))
            self.y = max(0, min(p.height - self.height, self.y))

    def toggle(self):
        top = self.top
        self.opt.hide()
        if self.minimized:
            self.add_widget(self.grid)
            self.height = self.full_h
            self.min_btn.icon = "minus"
        else:
            self.remove_widget(self.grid)
            self.height = self.mini_h
            self.min_btn.icon = "plus"
        self.min_btn._draw()
        self.minimized = not self.minimized
        self.top = top
        self.clamp()
        self.refresh()

    def refresh(self):
        for k in ("hand", "pen", "er", "shape"):
            dot = (tuple(self.settings[self.pen_tab]["color"])
                   if k == "pen" else None)
            self.btns[k].set_state(k == self.mode, dot)
        self.btns["set"].set_state(
            self.opt.parent is not None and self.opt.mode == "settings")

    def select(self, key):
        opt = self.opt
        if key == "hand":
            self.mode = "hand"
            self.board.tool = "hand"
            opt.hide()
        else:
            same = (self.mode == key)
            self.mode = key
            self.board.tool = self.pen_tab if key == "pen" else key
            if same and opt.parent is not None and opt.mode == key:
                opt.hide()
            else:
                opt.show(key)
        self.refresh()

    def set_tab(self, tab):
        self.pen_tab = tab
        self.mode = "pen"
        self.board.tool = tab
        self.opt.show("pen")
        self.refresh()

    def undo(self):
        """Son çizimi ya da son silmeyi geri alır."""
        self.board.undo()

    def clear(self):
        self.board.clear()

    def screenshot(self):
        """'zeki Kalem' yazısına dokununca: tahtadaki çizimi PNG kaydeder."""
        app = App.get_running_app()
        name = "zekikalem_%s.png" % time.strftime("%Y%m%d_%H%M%S")
        tmp = os.path.join(app.user_data_dir, name)
        try:
            self.board.export_to_png(tmp)
        except Exception:
            traceback.print_exc()
            try:
                tmp = Window.screenshot(name=tmp)
            except Exception as e:
                flash(self.root_layout, "Ekran görüntüsü alınamadı: %s" % e)
                return
        where = publish_png(tmp, name)
        flash(self.root_layout, "Kaydedildi: %s" % where)

    def open_settings(self):
        if self.opt.parent is not None and self.opt.mode == "settings":
            self.opt.hide()
        else:
            self.opt.show("settings")
        self.refresh()


ICON_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "icon.png")


class ZekiKalemApp(App):
    title = APP_NAME
    icon = ICON_PATH if os.path.exists(ICON_PATH) else ""

    def build(self):
        self.path = os.path.join(self.user_data_dir, "zeki_kalem_ayar.json")
        self.settings = self.load_settings()
        self.overlay = None
        root = FloatLayout()
        self.board = Board(self.settings)
        root.add_widget(self.board)
        self.tb = Toolbar(self.board, self.settings, self.save_settings, root)
        root.add_widget(self.tb)
        root.bind(size=lambda *a: self.tb.clamp())
        Clock.schedule_once(self.place_tb, 0)
        return root

    def place_tb(self, dt):
        self.tb.x = dp(8)
        self.tb.top = self.root.height - dp(40)
        self.tb.clamp()

    # ---- "Her yerde" modu ------------------------------------------------
    def start_overlay(self):
        if not HAVE_JNIUS:
            flash(self.root, "Bu özellik yalnızca Android'de (Pydroid 3) "
                             "çalışır.")
            return
        # Alttaki uygulamayı da ekran görüntüsüne katmak için ekran paylaşımı
        # izni gerekir. Önce "üzerinde göster" izni tamamlanmış olmalı.
        SG = grab_class()
        try:
            can_draw = bool(J("android.provider.Settings").canDrawOverlays(
                get_activity()))
        except Exception:
            can_draw = False
        if SG is not None and can_draw and not SG.isActive():
            if self._ask_capture(SG):
                return
        self._start_overlay_now()

    def _ask_capture(self, SG):
        """Sistemin 'ekranı yayınla' penceresini açar. True: bekleniyor."""
        try:
            from android import activity as p4a_act
        except Exception:
            traceback.print_exc()
            return False

        def on_result(req, res, data):
            if req != 7311:
                return
            try:
                p4a_act.unbind(on_activity_result=on_result)
            except Exception:
                pass
            ok = (res == -1 and data is not None)
            if ok:
                try:
                    SG.startService(get_activity(), res, data)
                except Exception as e:
                    traceback.print_exc()
                    ok = False
            self._capture_answered(ok)

        try:
            p4a_act.bind(on_activity_result=on_result)
            SG.ask(get_activity())
            return True
        except Exception as e:
            traceback.print_exc()
            return False

    @mainthread
    def _capture_answered(self, ok):
        if not ok:
            flash(self.root, "Ekran paylaşımına izin verilmedi: ekran "
                             "görüntüsünde alttaki uygulama olmaz, yalnızca "
                             "yazdıklarınız kaydedilir.", 5)
        Clock.schedule_once(lambda dt: self._start_overlay_now(), 0.6)

    def _start_overlay_now(self):
        try:
            if self.overlay is None:
                self.overlay = Overlay(self.settings, self.save_settings)
            r = self.overlay.start()
        except Exception as e:
            traceback.print_exc()
            flash(self.root, "Başlatılamadı: %s" % e, 6)
            return
        if r == "izin":
            flash(self.root,
                  "Açılan ekranda Zeki Kalem için 'Diğer uygulamaların "
                  "üzerinde göster' iznini açın, geri dönüp tekrar "
                  "'Her yerde'ye basın.", 8)
            return
        flash(self.root, "Zeki Kalem açılıyor... Önce 'Dokun' modundasınız; "
                         "uygulamanızı açıp Kalem'i seçin.", 4)
        Clock.schedule_once(self._after_overlay, 1.3)

    def _after_overlay(self, dt):
        ov = self.overlay
        self._tries = getattr(self, "_tries", 0) + 1
        if ov is not None and ov.active:
            self._tries = 0
            try:
                Clock._max_fps = 5  # gizli Kivy penceresi işlemciyi/GIL'i yemesin
            except Exception:
                pass
            try:
                get_activity().moveTaskToBack(True)
            except Exception:
                traceback.print_exc()
        elif ov is not None and ov.error:
            self._tries = 0
            flash(self.root, "Katman açılamadı: %s" % ov.error[:420], 20)
        elif self._tries < 12:
            Clock.schedule_once(self._after_overlay, 1.0)
        else:
            self._tries = 0
            flash(self.root, "Katman 12 saniyede açılmadı (takılmış olabilir).",
                  8)

    def on_pause(self):
        return True  # arka plana geçince uygulama kapanmasın

    def on_resume(self):
        try:
            Clock._max_fps = 60
        except Exception:
            pass

    def on_stop(self):
        if self.overlay is not None and self.overlay.active:
            self.overlay.stop()
        else:
            try:
                SG = grab_class()
                if SG is not None:
                    SG.stopService(get_activity())
            except Exception:
                traceback.print_exc()

    # ---- ayarlar ------------------------------------------------------------
    def load_settings(self):
        s = copy.deepcopy(DEFAULTS)
        try:
            with open(self.path) as f:
                data = json.load(f)
            for k, v in data.items():
                if k in s and isinstance(v, dict):
                    for kk, vv in v.items():
                        if kk in s[k]:
                            s[k][kk] = tuple(vv) if kk == "color" else vv
        except Exception:
            pass
        for k, (lo, hi) in SIZE_RANGE.items():  # kayıtlı kalınlığı sınırla
            try:
                s[k]["size"] = int(max(lo, min(hi, round(s[k]["size"]))))
            except Exception:
                s[k]["size"] = DEFAULTS[k]["size"]
        ov = s["overlay"]
        if ov.get("psize") not in (0, 1, 2):
            ov["psize"] = 1
        try:
            ov["alpha"] = float(max(0.4, min(1.0, ov["alpha"])))
        except Exception:
            ov["alpha"] = 1.0
        if ov.get("shot") not in ("app", "white"):
            ov["shot"] = "app"
        return s

    def save_settings(self):
        try:
            with open(self.path, "w") as f:
                json.dump(self.settings, f)
        except Exception:
            pass


if __name__ == "__main__":
    ZekiKalemApp().run()
'''


# dosya adı: (App sınıfı, pencere ayarları)
PROGRAMS = {
    "zdtodo.py":    ("ZDTodoApp", {}),
    "zd2027.py":    ("MainApp", {"fullscreen": "auto", "softinput_mode": "below_target",
                                  "clearcolor": get_color_from_hex("#F8F9FA")}),
    "zdtakip27.py": ("ZDTakipApp", {}),
    "zdkira.py":    ("ZDKiraApp", {"fullscreen": "auto",
                                    "clearcolor": get_color_from_hex("#F8F9FA")}),
    "zekikalem.py": ("ZekiKalemApp", {}),
}
_LOADED = {}


def zd_menu(*args):
    """Açık programdan menüye döner (dokunma olayı bittikten sonra)."""
    host = _HOST[0]
    Clock.schedule_once(lambda dt: host.return_to_menu(), 0)


_HOST = [None]


def load_program(key, path):
    """Programın kodunu bir kez yükler (KV kuralları iki kez eklenmesin)."""
    if key not in _LOADED:
        ns = {"__name__": "zd_" + key[:-3], "__file__": path, "zd_menu": zd_menu,
              "zd_ust": lambda: load_program("zekiust.py", path)}
        saved = (Window.clearcolor[:], Window.fullscreen, Window.softinput_mode)
        try:
            exec(compile(SOURCES[key], key, "exec"), ns)
        finally:
            Window.clearcolor, Window.fullscreen, Window.softinput_mode = saved
        _LOADED[key] = ns
    return _LOADED[key]


# ---------------- APK: depolama izni ----------------
def is_apk():
    """Pydroid değil, paketlenmiş uygulama içinde miyiz?"""
    if platform != "android":
        return False
    try:
        from jnius import autoclass
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        return not act.getPackageName().startswith("ru.iiec")
    except Exception:
        return False


def has_storage():
    if not is_apk():
        return True
    from jnius import autoclass
    if autoclass("android.os.Build$VERSION").SDK_INT >= 30:
        return bool(autoclass("android.os.Environment").isExternalStorageManager())
    from android.permissions import check_permission, Permission
    return check_permission(Permission.WRITE_EXTERNAL_STORAGE)


def ask_storage(*args):
    try:
        from jnius import autoclass
        if autoclass("android.os.Build$VERSION").SDK_INT >= 30:
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            Settings = autoclass("android.provider.Settings")
            act.startActivity(Intent(
                Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION,
                Uri.parse("package:" + act.getPackageName())))
        else:
            from android.permissions import request_permissions, Permission
            request_permissions([Permission.READ_EXTERNAL_STORAGE,
                                 Permission.WRITE_EXTERNAL_STORAGE])
    except Exception:
        traceback.print_exc()


class KivyLauncherApp(App):
    def build(self):
        Window.clearcolor = get_color_from_hex("#F0F0F0")
        self.buttons, self.backups, err = load_store(STORE_PATH)
        if err:
            Clock.schedule_once(lambda dt: show_message(
                "Yedek dosyası okunamadı", f"Varsayılan ayarlar yüklendi.\n{err}"), 1)
        elif not os.path.isfile(STORE_PATH):
            try:
                write_store(STORE_PATH, self.buttons, self.backups)
            except Exception as e:
                Clock.schedule_once(lambda dt: show_message(
                    "Ayarlar kalıcı kaydedilemez", f"Dosya yazılamadı:\n{STORE_PATH}\n{e}"), 1)
        self.menu_dir = os.getcwd()
        self._long_event = None
        self._long_fired = False
        self.shell = BoxLayout()
        self.shell.add_widget(self.create_main_ui())
        self.sub = None
        self.saved_window = None
        _HOST[0] = self
        Window.bind(on_keyboard=self.on_back_key)
        self.had_storage = has_storage()
        if not self.had_storage:
            Clock.schedule_once(ask_storage, 1)
        return self.shell

    def create_main_ui(self):
        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(6))

        root.add_widget(Label(
            text="[b]ZD Kodları Menüsü[/b]",
            font_size="28sp",
            color=get_color_from_hex("#333333"),
            size_hint_y=None,
            height=dp(70),
            markup=True
        ))

        scroll = ScrollView(size_hint=(1, 1))
        self.button_layout = GridLayout(
            cols=2, spacing=dp(15), size_hint_y=None, padding=[dp(10), dp(10)])
        self.button_layout.bind(minimum_height=self.button_layout.setter('height'))

        bottom = BoxLayout(size_hint_y=None, height=dp(80), spacing=dp(15),
                           padding=[dp(10), dp(5)])

        self.button_widgets = []
        for i, btn_data in enumerate(self.buttons):
            is_exit = btn_data["path"] == "exit"
            button = RoundedButton(
                text=btn_data["name"],
                font_size="18sp",
                size_hint_y=None,
                height=dp(70) if is_exit else dp(100),
                bg_color=btn_data.get("color", DEFAULT_COLOR),
                color=get_color_from_hex("#FFFFFF"),
                halign="center",
                valign="middle"
            )
            button.bind(size=button.setter('text_size'))
            button.bind(on_press=lambda btn, idx=i: self.on_button_press(btn, idx))
            button.bind(on_release=lambda btn, idx=i: self.on_button_release(idx))
            self.button_widgets.append(button)
            (bottom if is_exit else self.button_layout).add_widget(button)

        # Çıkış butonunun yanında Ayarlar butonu
        settings_btn = RoundedButton(
            text="Ayarlar", font_size="18sp", size_hint_y=None, height=dp(70),
            bg_color=get_color_from_hex("#5A6B7B"),
            color=get_color_from_hex("#FFFFFF"))
        settings_btn.bind(on_release=lambda *a: SettingsPopup(self).open())
        bottom.add_widget(settings_btn)

        scroll.add_widget(self.button_layout)
        root.add_widget(scroll)
        root.add_widget(bottom)
        return root

    def refresh_ui(self):
        self.shell.clear_widgets()
        self.shell.add_widget(self.create_main_ui())

    # ---------- Uzun basma ----------
    def _cancel_long(self):
        if self._long_event is not None:
            self._long_event.cancel()
            self._long_event = None

    def on_button_press(self, button, index):
        self._long_fired = False
        self._cancel_long()
        if self.buttons[index]["path"] == "exit":   # Çıkış düzenlenemez
            return
        self._long_event = Clock.schedule_once(
            lambda dt: self._long_press(button, index), LONG_PRESS_SECONDS)

    def _long_press(self, button, index):
        self._long_event = None
        if button.state != "down":      # parmak kaydırdıysa/bıraktıysa iptal
            return
        self._long_fired = True
        EditButtonPopup(self, index).open()

    def on_button_release(self, index):
        self._cancel_long()
        if self._long_fired:            # uzun basma sonrası bırakma: çalıştırma
            self._long_fired = False
            return
        data = self.buttons[index]
        if data["path"] == "exit":
            App.get_running_app().stop()
            sys.exit()
        elif data["path"].startswith("builtin:"):
            show_message(
                "Kod dosyası seçilmemiş",
                "Bu buton eski 'builtin' ayarını kullanıyor.\n"
                "Butona 3 sn basılı tutup kod dosyasını seçin.")
        elif data["path"]:
            self.run_python_script(data["path"], data.get("workdir"))

    # ---------- Kalıcı kayıt ----------
    def save_all(self):
        """Önce dış dosyaya (asıl kalıcı kayıt), sonra bu dosyanın içine (yedek amaçlı) yazar."""
        write_store(STORE_PATH, self.buttons, self.backups)   # hata olursa çağıran geri alır
        try:
            save_block_to_self(CFG_BEGIN, CFG_END, "BUTTONS", self.buttons)
        except Exception:
            pass

    # ---------- Ayar güncelleme ----------
    def update_button(self, index, name, path, color=None, reset=False):
        """Belleği + bu dosyanın içindeki ayar bloğunu günceller."""
        if not (0 <= index < len(self.buttons)):
            return False
        old = copy.deepcopy(self.buttons[index])
        data = self.buttons[index]
        data["name"] = name
        data["path"] = path
        if reset:
            data["color"] = list(EMPTY_COLOR)
            data.pop("workdir", None)
        else:
            if color is not None:
                data["color"] = list(color)
            if path and path != "exit":
                data["workdir"] = os.path.dirname(os.path.abspath(path))
            else:
                data.pop("workdir", None)
        try:
            self.save_all()
        except Exception as e:
            self.buttons[index] = old   # kayıt başarısızsa geri al
            show_message("Kaydedilemedi", f"Dosya yazılamadı:\n{e}")
            return False
        self.update_button_ui(index)
        return True

    def update_button_ui(self, index):
        if 0 <= index < len(self.button_widgets):
            data = self.buttons[index]
            self.button_widgets[index].text = data["name"]
            self.button_widgets[index].bg_color = data.get("color", DEFAULT_COLOR)

    # ---------- Yedekleme ----------
    def make_backup(self):
        """Tüm buton ayarlarını (ad, renk, yol, workdir, dosya adı) yedekler."""
        buttons = []
        for b in copy.deepcopy(self.buttons):
            p = b.get("path", "")
            b["file"] = os.path.basename(p) if p and p != "exit" else ""
            buttons.append(b)
        entry = {"date": time.strftime("%d.%m.%Y %H:%M:%S"), "buttons": buttons}
        old = self.backups
        self.backups = ([entry] + self.backups)[:MAX_BACKUPS]
        try:
            self.save_all()
        except Exception as e:
            self.backups = old
            show_message("Yedek alınamadı", f"Dosya yazılamadı:\n{e}")
            return None
        return entry

    def restore_backup(self, idx):
        if not (0 <= idx < len(self.backups)):
            return False
        new = [{k: v for k, v in b.items() if k != "file"}
               for b in copy.deepcopy(self.backups[idx]["buttons"])]
        old = self.buttons
        self.buttons = new
        try:
            self.save_all()
        except Exception as e:
            self.buttons = old
            show_message("Geri yüklenemedi", f"Dosya yazılamadı:\n{e}")
            return False
        self.refresh_ui()
        return True

    # ---------- Kod çalıştırma ----------
    def run_python_script(self, script_path, workdir=None):
        abs_path = os.path.abspath(script_path)
        key = os.path.basename(abs_path).lower()
        script_dir = os.path.dirname(abs_path)
        work_dir = workdir if workdir and os.path.isdir(workdir) else script_dir
        if key in PROGRAMS:
            self.open_program(key, abs_path, work_dir)
        else:
            show_message("Hata", f"Bu program uygulamaya eklenmemiş:\n{key}")

    def open_program(self, key, path, work_dir):
        if self.sub is not None:
            return
        if not has_storage():
            ask_storage()
            return
        if not os.path.isdir(work_dir):
            # Boş kayıt dosyası oluşmasın diye klasör yoksa açma
            show_message("Hata", f"Klasör bulunamadı:\n{work_dir}")
            return
        self.saved_window = (Window.clearcolor[:], Window.fullscreen, Window.softinput_mode)
        try:
            os.chdir(work_dir)
            class_name, window = PROGRAMS[key]
            ns = load_program(key, path)
            for attr, value in window.items():
                setattr(Window, attr, value)
            sub = ns[class_name]()
            sub.stop = zd_menu              # "Çıkış/Kapat" menüye döner
            self.sub = sub
            App._running_app = sub          # get_running_app() bu programı versin
            sub.root = sub.build()
            self.shell.clear_widgets()
            self.shell.add_widget(sub.root)
            sub.dispatch("on_start")
        except Exception as e:
            traceback.print_exc()
            self.return_to_menu()
            show_message("Program açılamadı", f"{key}\n{e}")

    def return_to_menu(self):
        sub, self.sub = self.sub, None
        if sub is not None:
            try:
                sub.dispatch("on_stop")
            except Exception:
                traceback.print_exc()
            if hasattr(sub, "on_back_button"):
                Window.unbind(on_keyboard=sub.on_back_button)
        App._running_app = self
        for w in list(Window.children):
            if w is not self.shell:         # açık kalan pencereleri kapat
                Window.remove_widget(w)
        os.chdir(self.menu_dir)
        if self.saved_window:
            Window.clearcolor, Window.fullscreen, Window.softinput_mode = self.saved_window
        self.refresh_ui()

    def on_back_key(self, window, key, *args):
        if key == 27 and self.sub is not None:
            self.return_to_menu()
            return True
        return False

    def on_pause(self):
        if self.sub is not None:
            self.sub.dispatch("on_pause")
        return True

    def on_resume(self):
        global STORE_PATH
        if not self.had_storage and has_storage():
            self.had_storage = True      # izin yeni verildi: ayarları yeniden oku
            STORE_PATH = find_store_path()
            self.buttons, self.backups, _ = load_store(STORE_PATH)
            self.refresh_ui()
        if self.sub is not None:
            self.sub.dispatch("on_resume")

    def on_stop(self):
        if self.sub is not None:
            self.sub.dispatch("on_stop")


if __name__ == "__main__":
    KivyLauncherApp().run()
