"""EvaluationLogViewer: GA değerlendirme kayıtlarını (03_cikti/ga/<koşu>.csv) inceleyen masaüstü uygulaması.

Sekmeler:
  Tasarım     : seçilen tasarımın 3B görünüşleri (üstten, önden, eğik; eğik görünüş fareyle döndürülür), istenirse
                Chupito ile karşılaştırma; senaryo değerleri, kısıtlar ve genler
  Amaç uzayı  : seçilebilir iki eksen; geçerliler nesle göre renkli, Pareto cephesi halkalı, Chupito yıldız;
                bir noktaya tıklamak o tasarımı açar
  İlerleme    : nesil başına geçerli oranı, kısıt ihlali ve birikimli en iyi senaryo değerleri
  Genler      : genlerin nesil başına medyanı ve %10–90 bandı (aralığa göre 0–1)
Sol panel: koşu seçimi, süzgeçler (nesil, yalnız geçerli / Pareto), senaryo (PI sütunu), tasarım tablosu (sütun
başlığına tıklayınca sıralanır). Kısıtlar arasında koşunun kendi ayarından (<koşu>_durum.json) okunan gövde h/w,
dutch roll sönümü ve alt kuyruk yasağı da gösterilir. Otomatik yenileme açıkken koşan bir GA'nın kaydı 30 s'de bir (--canli ile 5 s'de bir) yeniden okunur.

Kullanım: py -3.12 evaluation_log_viewer.py [--ad kosu1]
"""
import argparse
import json
import os
import re
import tkinter as tk
from tkinter import ttk

import matplotlib
matplotlib.use("TkAgg")
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

os.environ.setdefault("GA_CST", "1")      # profil listelerinde CST v1 (cst*) ve v2 (ck*, cu*) profilleri de olsun:
os.environ.setdefault("GA_CST2", "1")     # tt12+ kayıtları ve Chupito karşılaştırması aynı listelerle okunur
import ga
import ga_izle as gi
import performans_uk as pu
import tasarim_3b as t3

AMACLAR = {"uçuş süresi (dk)": "t_dk", "menzil (km)": "menzil_km", "stall hızı (m/s)": "Vs",
           "dönüş yarıçapı (m)": "Rmin", "kütle (g)": "kutle_g", "alan (m²)": "S_m2", "AR": "AR", "C_nβ": "Cnb",
           "statik marj": "SM", "(L/D)max": "LDmax", "C_L,max": "CLmax", "ok açısı Λo": "Lo", "winglet h": "w_h",
           "uç kıvrımı (°)": "dihedral3", "üst kuyruk h": "u_h", "alt kuyruk h": "a_h", "C_lβ": "Clb",
           "gövde h/w": "govde_hw", "dutch roll ζ": "zeta_dr", "dutch roll ωn": "wn_dr"}
SUTUN = [("satir", "#", 46), ("nesil", "nesil", 46), ("gecerli", "geçerli", 56), ("ihlal", "ihlal", 56), ("PI", "PI", 60),
         ("t_dk", "süre", 56), ("menzil_km", "menzil", 60), ("Vs", "V_s", 52), ("Rmin", "R_min", 52),
         ("Cnb", "C_nβ", 58), ("zeta_dr", "ζ_DR", 56), ("govde_hw", "h/w", 46), ("SM", "SM %", 50), ("kutle_g", "kütle", 52), ("neden", "neden", 240)]
YENILEME_MS = 30000


# tasarım özellikleri tablosu: (anahtar ya da hesap, etiket, birim, ondalık, yön: +1 büyük iyi, -1 küçük iyi, 0 nötr)
def _panel(r):
    p1 = r.get("dihedral2", 0.0)
    p2 = float(np.clip(p1 + r.get("dihedral_d2", 0.0), *pu.au.PANEL_DIHEDRAL))
    p3 = float(np.clip(p2 + r.get("dihedral_d3", 0.0), *pu.au.PANEL_DIHEDRAL))
    return p1, p2, p3


OZELLIK = [
    ("Performans", [
        ("t_dk", "uçuş süresi", "dk", 1, +1), ("menzil_km", "menzil", "km", 1, +1), ("Vs", "stall hızı V_s", "m/s", 2, -1),
        ("Rmin", "dönüş yarıçapı R_min", "m", 2, -1), (lambda r: r.get("V_seyir", np.nan) * 3.6, "seyir hızı", "km/h", 0, 0),
        ("P_seyir_W", "seyir gücü", "W", 1, -1), (lambda r: 91.8 / r["menzil_km"] if r.get("menzil_km") else np.nan,
                                                  "tüketim", "Wh/km", 2, -1),
        ("LDmax", "(L/D)max", "", 2, +1), ("CLmax", "C_L,max", "", 3, +1),
        ("RC_max", "en büyük tırmanma hızı", "m/s", 2, +1), ("gamma_max", "tırmanma açısı (RC_max'ta)", "°", 1, +1),
        ("t_1000_s", "1000 m tırmanma süresi", "s", 0, -1), ("E_1000_Wh", "1000 m tırmanma enerjisi", "Wh", 2, -1)]),
    ("Kütle ve denge", [
        ("kutle_g", "kalkış kütlesi", "g", 0, -1), (lambda r: r["kutle_g"] / (r["S_m2"] * 100) if r.get("S_m2") else np.nan,
                                                     "kanat yükü", "g/dm²", 1, -1),
        (lambda r: r.get("SM", np.nan) * 100, "statik marj", "%", 1, 0), ("Xnp_mm", "nötr nokta (burundan)", "mm", 0, 0),
        ("boy_mm", "boy", "mm", 0, 0)]),
    ("Seyir ve kararlılık", [
        ("CL_seyir", "seyir C_L", "", 3, 0), ("elevon_seyir", "seyir elevonu", "°", 2, 0), ("Cnb", "C_nβ", "1/rad", 4, +1),
        ("Clb", "C_lβ", "1/rad", 4, 0), ("spiral", "spiral ölçütü (izlenir)", "", 2, 0),
        ("zeta_dr", "dutch roll sönümü ζ (13 m/s–seyir, en kötü)", "", 3, +1), ("wn_dr", "dutch roll frekansı ω_n", "rad/s", 1, 0),
        ("V_dr", "ζ'nın en kötü olduğu hız", "m/s", 1, 0)]),
    ("Geometri", [
        ("S_m2", "alan S", "m²", 4, 0), ("AR", "açıklık oranı", "", 2, 0), ("MAC_mm", "ortalama aerodinamik veter", "mm", 0, 0),
        ("c0", "kök veteri c_0", "mm", 0, 0), ("yk", "merkez gövde yarı genişliği y_k", "mm", 0, 0),
        ("govde_hw", "gövde yükseklik / genişlik", "", 2, 0),
        ("xk", "burun uzunluğu x_k", "mm", 0, 0), ("ck", "kırılma veteri c_k", "mm", 0, 0),
        ("Lo", "dış kanat ok açısı Λ_o", "°", 1, 0), ("lam", "sivrilme λ", "", 2, 0),
        ("dihedral1", "dihedral: merkez", "°", 1, 0), (lambda r: _panel(r)[0], "dihedral: kırılma–A", "°", 1, 0),
        (lambda r: _panel(r)[1], "dihedral: A–B", "°", 1, 0), (lambda r: _panel(r)[2], "dihedral: B–uç başı", "°", 1, 0),
        ("dihedral3", "uç kıvrımı", "°", 0, 0), ("burulma3", "uç burulması", "°", 1, 0),
        ("u_h", "üst kuyruk yüksekliği", "mm", 0, 0), ("a_h", "alt kuyruk yüksekliği", "mm", 0, 0)]),
]
KISIT = [   # (etiket, değer, eşik metni, sağlanıyor mu)
    ("statik marj %4–15", lambda r: r.get("SM", np.nan) * 100, "4–15 %", lambda v: 4 - 1e-6 <= v <= 15 + 1e-6),
    ("|seyir elevonu| ≤ 8°", lambda r: abs(r.get("elevon_seyir", np.nan)), "≤ 8°", lambda v: v <= 8),
    ("C_nβ ≥ 0.03", lambda r: r.get("Cnb", np.nan), "≥ 0.03", lambda v: v >= 0.03),
    ("−0.15 ≤ C_lβ < 0", lambda r: r.get("Clb", np.nan), "−0.15…0", lambda v: pu.CLB_MIN <= v < 0),
    ("iç hacim ≥ %85", lambda r: 100 * min(r.get("hacim_oran", np.nan), r.get("kalinlik_oran", np.nan)), "≥ 85 %",
     lambda v: v >= 85),
    ("boy ≤ 1.2 × Chupito", lambda r: r.get("boy_mm", np.nan), "≤ 608 mm", lambda v: v <= pu.au.boy_max() + 1e-6),
    ("kuyruk biçimi / pervane", lambda r: r.get("ek_ihlal", 0.0), "ihlal 0", lambda v: v <= 0),
    # koşunun ayarına bağlı kısıtlar (ESIK yukle()'de <koşu>_durum.json'dan; ayar yoksa yalnız izlenir)
    ("gövde h/w (balık gövde değil)", "govde_hw", lambda: f"≤ {ESIK['govde_hw']}" if ESIK["govde_hw"] else "izlenir",
     lambda v: not ESIK["govde_hw"] or v <= ESIK["govde_hw"]),
    ("dutch roll sönümü ζ", "zeta_dr", lambda: f"≥ {ESIK['zeta']}" if ESIK["zeta"] else "izlenir",
     lambda v: not ESIK["zeta"] or v >= ESIK["zeta"]),
    ("alt kuyruk yok (gövde üstü iniş)", "a_h", lambda: f"< {pu.au.H_YOK:.0f} mm" if ESIK["alt_yok"] else "izlenir",
     lambda v: not ESIK["alt_yok"] or v < pu.au.H_YOK),
]
ESIK = {"govde_hw": None, "zeta": None, "alt_yok": False}
_H_CH = []


def _deger(r, k):
    try:
        v = k(r) if callable(k) else r.get(k)
        return float(v) if isinstance(v, (int, float)) and v is not None else np.nan
    except Exception:
        return np.nan


class EvaluationLogViewer(tk.Tk):
    def __init__(self, ad=None, canli=False):
        super().__init__()
        self.title("EvaluationLogViewer")
        self.geometry("1500x900")
        self.ref = gi.ref_degerler()
        self.R, self.secili, self.pareto_set, self.genel_en_iyi = [], None, set(), None
        self._imza = None                 # (koşu, dosya boyu, değişme zamanı): kayıt değişmediyse yeniden çizilmez
        self._kirli = set()               # yeniden çizilmeyi bekleyen sekmeler (yalnız görünen sekme çizilir)
        self._bekleyen = None             # seçim gecikmesi (ok tuşlarıyla gezerken her satırda 3B çizmemek için)
        self._sessiz = False              # tablo yeniden kurulurken seçim olayını yok say
        self._arayuz()
        kosular = self._kosular()
        if canli and ad:                                  # kayıt henüz oluşmamış olabilir: dosya gelince dolar
            global YENILEME_MS
            YENILEME_MS = 5000
            self.kosu.set(ad); self.oto.set(True); self.yukle(); self._oto()
        elif kosular:                                     # ad verilmezse en son yazılan kayıt
            son = max(kosular, key=lambda k: os.path.getmtime(os.path.join(gi.KLASOR, k + ".csv")))
            self.kosu.set(ad if ad in kosular else son)
            self.yukle()

    # ---------- arayüz ----------
    def _arayuz(self):
        ust = ttk.Frame(self, padding=4); ust.pack(fill="x")
        ttk.Label(ust, text="koşu").pack(side="left")
        self.kosu = ttk.Combobox(ust, values=self._kosular(), width=18, state="readonly")
        self.kosu.pack(side="left", padx=4); self.kosu.bind("<<ComboboxSelected>>", lambda e: self.yukle(zorla=True))
        ttk.Button(ust, text="yenile", command=lambda: self.yukle(zorla=True)).pack(side="left")
        self.oto = tk.BooleanVar(value=False)
        ttk.Checkbutton(ust, text="otomatik yenile", variable=self.oto, command=self._oto).pack(side="left", padx=8)
        ttk.Label(ust, text="senaryo").pack(side="left", padx=(16, 2))
        self.SEN = gi.senaryolar()                       # dört görev + genel (dört PI'nın ortalaması)
        self.senaryo = ttk.Combobox(ust, values=list(self.SEN), width=8, state="readonly")
        self.senaryo.set("genel"); self.senaryo.pack(side="left"); self.senaryo.bind("<<ComboboxSelected>>", lambda e: self.tablo())
        ttk.Label(ust, text="göster").pack(side="left", padx=(16, 2))
        self.suzgec = ttk.Combobox(ust, values=["tümü", "geçerli", "Pareto"], width=8, state="readonly")
        self.suzgec.set("tümü"); self.suzgec.pack(side="left"); self.suzgec.bind("<<ComboboxSelected>>", lambda e: self.tablo())
        ttk.Label(ust, text="nesil").pack(side="left", padx=(16, 2))
        self.nesil = ttk.Combobox(ust, values=["tümü"], width=6, state="readonly")
        self.nesil.set("tümü"); self.nesil.pack(side="left"); self.nesil.bind("<<ComboboxSelected>>", lambda e: self.tablo())
        self.durum = ttk.Label(ust, text="", foreground="#555"); self.durum.pack(side="right")

        govde = ttk.PanedWindow(self, orient="horizontal"); govde.pack(fill="both", expand=True)
        sol = ttk.Frame(govde); govde.add(sol, weight=2)
        self.agac = ttk.Treeview(sol, columns=[s[0] for s in SUTUN], show="headings", selectmode="browse")
        for k, et, w in SUTUN:
            self.agac.heading(k, text=et, command=lambda k=k: self._sirala(k))
            self.agac.column(k, width=w, anchor="w" if k == "neden" else "e", stretch=k == "neden")
        kay = ttk.Scrollbar(sol, orient="vertical", command=self.agac.yview)
        self.agac.configure(yscrollcommand=kay.set)
        self.agac.pack(side="left", fill="both", expand=True); kay.pack(side="right", fill="y")
        self.agac.bind("<<TreeviewSelect>>", self._agac_secim)
        self.agac.tag_configure("gecersiz", foreground="#999")
        self.agac.tag_configure("genel", background="#fff3c4")       # genel en iyi

        sag = ttk.Notebook(govde); govde.add(sag, weight=3); self.defter = sag
        sag.bind("<<NotebookTabChanged>>", lambda e: self._ciz_gorunen())
        self.sekme = {}
        for ad in ("Tasarım", "Amaç uzayı", "Nesil gelişimi", "İlerleme", "Genler"):
            f = ttk.Frame(sag); sag.add(f, text=ad); self.sekme[ad] = f
        # tasarım sekmesi
        f = self.sekme["Tasarım"]
        ust2 = ttk.Frame(f); ust2.pack(fill="x")
        self.karsilastir = tk.BooleanVar(value=True)
        ttk.Checkbutton(ust2, text="Chupito ile karşılaştır", variable=self.karsilastir,
                        command=lambda: self.goster(self.secili)).pack(side="left")
        bol = ttk.PanedWindow(f, orient="horizontal"); bol.pack(fill="both", expand=True)
        sol_t = ttk.Frame(bol); bol.add(sol_t, weight=2)
        self.ozellik = ttk.Treeview(sol_t, columns=("deger", "chupito", "fark"), show="tree headings")
        for k, et, w in (("#0", "büyüklük", 210), ("deger", "tasarım", 90), ("chupito", "Chupito", 80),
                         ("fark", "fark", 80)):
            self.ozellik.heading(k, text=et); self.ozellik.column(k, width=w, anchor="w" if k == "#0" else "e")
        ky = ttk.Scrollbar(sol_t, orient="vertical", command=self.ozellik.yview)
        self.ozellik.configure(yscrollcommand=ky.set)
        self.ozellik.pack(side="left", fill="both", expand=True); ky.pack(side="right", fill="y")
        for et, renk in (("iyi", "#1d7a33"), ("kotu", "#b3261e"), ("grup", "#000")):
            self.ozellik.tag_configure(et, foreground=renk)
        self.ozellik.tag_configure("grup", font=("Segoe UI", 9, "bold"))
        sag_t = ttk.Frame(bol); bol.add(sag_t, weight=3)
        self.fig_t = Figure(figsize=(7, 6)); self.can_t = FigureCanvasTkAgg(self.fig_t, sag_t)
        self.can_t.get_tk_widget().pack(fill="both", expand=True)
        # nesil gelişimi: grafik + nesil tablosu
        f = self.sekme["Nesil gelişimi"]
        bol2 = ttk.PanedWindow(f, orient="vertical"); bol2.pack(fill="both", expand=True)
        ust_n = ttk.Frame(bol2); bol2.add(ust_n, weight=3)
        self.fig_n = Figure(figsize=(9, 5)); self.can_n = FigureCanvasTkAgg(self.fig_n, ust_n)
        self.can_n.get_tk_widget().pack(fill="both", expand=True)
        alt_n = ttk.Frame(bol2); bol2.add(alt_n, weight=2)
        NS = [("nesil", "nesil", 46), ("n", "değerl.", 56), ("gec", "geçerli %", 66), ("t", "süre en iyi", 76),
              ("R", "menzil en iyi", 82), ("Vs", "V_s en iyi", 70), ("Rm", "R_min en iyi", 76),
              ("pi", "genel PI en iyi", 92), ("dpi", "Δ genel PI", 76), ("pim", "genel PI medyan", 96),
              ("imin", "ihlal en küçük", 86), ("imed", "ihlal medyan", 80), ("par", "Pareto", 56),
              ("yay", "gen yayılımı", 80)]
        self.nesil_tab = ttk.Treeview(alt_n, columns=[k for k, _, _ in NS], show="headings", height=8)
        for k, et, w in NS:
            self.nesil_tab.heading(k, text=et); self.nesil_tab.column(k, width=w, anchor="e")
        kn = ttk.Scrollbar(alt_n, orient="vertical", command=self.nesil_tab.yview)
        self.nesil_tab.configure(yscrollcommand=kn.set)
        self.nesil_tab.pack(side="left", fill="both", expand=True); kn.pack(side="right", fill="y")
        self.nesil_tab.tag_configure("artti", foreground="#1d7a33"); self.nesil_tab.tag_configure("ayni", foreground="#777")
        # amaç uzayı
        f = self.sekme["Amaç uzayı"]
        ust3 = ttk.Frame(f); ust3.pack(fill="x")
        self.ex = ttk.Combobox(ust3, values=list(AMACLAR), width=18, state="readonly"); self.ex.set("uçuş süresi (dk)")
        self.ey = ttk.Combobox(ust3, values=list(AMACLAR), width=18, state="readonly"); self.ey.set("dönüş yarıçapı (m)")
        for t_, c in (("x", self.ex), ("y", self.ey)):
            ttk.Label(ust3, text=t_).pack(side="left", padx=(8, 2)); c.pack(side="left")
            c.bind("<<ComboboxSelected>>", lambda e: self.amac_ciz())
        ttk.Label(ust3, text="  noktaya tıkla: tasarımı aç", foreground="#555").pack(side="left")
        self.fig_a = Figure(figsize=(9, 6)); self.can_a = FigureCanvasTkAgg(self.fig_a, f)
        NavigationToolbar2Tk(self.can_a, f).update()
        self.can_a.get_tk_widget().pack(fill="both", expand=True)
        self.can_a.mpl_connect("pick_event", self._nokta_secim)
        for ad in ("İlerleme", "Genler"):
            fig = Figure(figsize=(9, 6)); can = FigureCanvasTkAgg(fig, self.sekme[ad])
            can.get_tk_widget().pack(fill="both", expand=True)
            setattr(self, "fig_" + ("i" if ad == "İlerleme" else "g"), fig)
            setattr(self, "can_" + ("i" if ad == "İlerleme" else "g"), can)

    def _kosular(self):
        dogal = lambda s: [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", s)]   # temel_tarama_10, 9'dan sonra
        return sorted((f[:-4] for f in os.listdir(gi.KLASOR)
                       if f.endswith(".csv") and not f.endswith(("_dogrulama.csv",)) and "duman" not in f), key=dogal)

    # ---------- veri ----------
    def yukle(self, zorla=False):
        ad = self.kosu.get()
        if not ad:
            return
        self.kosu["values"] = self._kosular()
        yol = os.path.join(gi.KLASOR, ad + ".csv")
        if not os.path.exists(yol):
            self.durum.config(text=f"{ad}: kayıt bekleniyor…")
            return
        st = os.stat(yol); imza = (ad, st.st_size, st.st_mtime)
        if imza == self._imza and not zorla:
            return
        if self._imza is None or self._imza[0] != ad:
            self.secili = None
        self._imza = imza
        self.R = gi.oku(ad)
        if not self.R:
            return
        self.ref = gi.ref_degerler(self.R)
        try:                                             # koşunun kısıt ayarları (gövde h/w, dutch roll, alt kuyruk)
            ayar = json.load(open(os.path.join(gi.KLASOR, ad + "_durum.json"), encoding="utf-8")).get("ayar", {})
        except (OSError, ValueError):
            ayar = {}
        ESIK.update(govde_hw=ayar.get("govde_hw_max"), zeta=ayar.get("dr_zeta_min"),
                    alt_yok=ayar.get("aralik", {}).get("a_h", [0, 60])[1] < pu.au.H_YOK)
        if not _H_CH:
            _H_CH.append(pu.au.chupito_gereksinim()["h_mm"])
        for i, r in enumerate(self.R):
            r["satir"] = i
            if not isinstance(r.get("govde_hw"), float) and isinstance(r.get("kalinlik_oran"), float) and r.get("yk"):
                r["govde_hw"] = r["kalinlik_oran"] * _H_CH[0] / (2 * r["yk"])     # eski kayıtlar: sonradan hesapla
        V = [r for r in self.R if r["gecerli"]]
        self.pareto_set = set()
        if V:
            F = np.array([[-r["t_dk"], -r["menzil_km"], r["Vs"], r["Rmin"]] for r in V])
            self.pareto_set = {V[i]["satir"] for i in gi.pareto(F)}
        self.genel_en_iyi = (max(V, key=lambda r: gi.pi_hesap(r, self.ref, self.SEN["genel"]))["satir"]
                             if V else None)
        G = sorted({int(r["nesil"]) for r in self.R})
        self.nesil["values"] = ["tümü"] + [str(g) for g in G]
        bitti = os.path.exists(os.path.join(gi.KLASOR, ad + "_son_nufus.json"))
        self.durum.config(text=f"{ad}: {len(self.R)} tasarım, {len(V)} geçerli, Pareto {len(self.pareto_set)}, "
                               f"son nesil {G[-1] if G else '-'}{'' if bitti else ' (sürüyor)'}"
                               + (f" | ★ genel en iyi: satır {self.genel_en_iyi} (PI "
                                  f"{gi.pi_hesap(self.R[self.genel_en_iyi], self.ref, self.SEN['genel']):.3f})"
                                  if self.genel_en_iyi is not None else ""))
        self.tablo()
        self._kirli |= {"Amaç uzayı", "İlerleme", "Genler", "Nesil gelişimi"}
        if self.secili is None and V:
            self.goster(max(V, key=lambda r: gi.pi_hesap(r, self.ref, self.SEN[self.senaryo.get()]))["satir"])
        self._ciz_gorunen()

    def _ciz_gorunen(self):
        """Yalnız görünen sekmeyi çizer; diğerleri sekme açılınca çizilir (canlı izlemede arayüz kilitlenmesin)."""
        ad = self.defter.tab(self.defter.select(), "text")
        if ad in self._kirli and self.R:
            self._kirli.discard(ad)
            {"Amaç uzayı": self.amac_ciz, "İlerleme": self.ilerleme_ciz, "Genler": self.genler_ciz,
             "Nesil gelişimi": self.gelisim_ciz}[ad]()

    def _oto(self):
        if self.oto.get():
            self.after(YENILEME_MS, self._oto_tur)

    def _oto_tur(self):
        if self.oto.get():
            self.yukle(); self.after(YENILEME_MS, self._oto_tur)      # kayıt değişmediyse yukle hemen döner

    def _satirlar(self):
        s = self.suzgec.get(); n = self.nesil.get()
        L = self.R
        if n != "tümü":
            L = [r for r in L if int(r["nesil"]) == int(n)]
        if s == "geçerli":
            L = [r for r in L if r["gecerli"]]
        elif s == "Pareto":
            L = [r for r in L if r["satir"] in self.pareto_set]
        return L

    def tablo(self, anahtar=None, ters=False):
        w = self.SEN[self.senaryo.get()]
        L = self._satirlar()
        for r in L:
            r["PI"] = gi.pi_hesap(r, self.ref, w) if r["gecerli"] and isinstance(r.get("t_dk"), float) else float("-inf")
        anahtar = anahtar or getattr(self, "_sira", ("PI", True))[0]
        ters = ters if anahtar != "PI" or ters else getattr(self, "_sira", ("PI", True))[1]
        L = sorted(L, key=lambda r: (r.get(anahtar) if isinstance(r.get(anahtar), (int, float)) else -1e9), reverse=ters)
        ust = self.agac.yview()[0]
        self._sessiz = True
        self.agac.delete(*self.agac.get_children())
        bic = lambda v, n=2: f"{v:.{n}f}" if isinstance(v, float) and np.isfinite(v) else ""
        for r in L[:3000]:
            et = ("genel",) if r["satir"] == self.genel_en_iyi else (() if r["gecerli"] else ("gecersiz",))
            self.agac.insert("", "end", iid=str(r["satir"]), tags=et, values=(
                r["satir"], int(r["nesil"]), "evet" if r["gecerli"] else "hayır", bic(r.get("ihlal"), 2), bic(r["PI"], 3), bic(r.get("t_dk"), 1),
                bic(r.get("menzil_km"), 1), bic(r.get("Vs")), bic(r.get("Rmin")), bic(r.get("Cnb"), 3),
                bic(r.get("zeta_dr"), 3), bic(r.get("govde_hw"), 2), bic(r.get("SM", 0) * 100 if isinstance(r.get("SM"), float) else None, 1), bic(r.get("kutle_g"), 0),
                r.get("neden", "")))
        if self.secili is not None and self.agac.exists(str(self.secili)):
            self.agac.selection_set(str(self.secili))
        self.agac.yview_moveto(ust)
        self.after_idle(lambda: setattr(self, "_sessiz", False))

    def _sirala(self, k):
        eski = getattr(self, "_sira", (None, True))
        self._sira = (k, not eski[1] if eski[0] == k else True)
        self.tablo(*self._sira)

    def _agac_secim(self, _):
        s = self.agac.selection()
        if self._sessiz or not s or int(s[0]) == self.secili:
            return
        if self._bekleyen:
            self.after_cancel(self._bekleyen)
        self._bekleyen = self.after(250, lambda: self.goster(int(s[0])))

    def _nokta_secim(self, e):
        satirlar = getattr(e.artist, "satirlar", None)
        if satirlar is not None and len(e.ind):
            self.goster(satirlar[e.ind[0]])

    # ---------- çizimler ----------
    def goster(self, satir):
        self._bekleyen = None
        if satir is None or not self.R:
            return
        self.secili = satir
        r = self.R[satir]
        P, K = t3.satirdan(r)
        self.fig_t.clear()
        T = [(t3.yuzeyler(P, K), "#2f6fb0")]                # yüzeyler tasarım başına bir kez
        if self.karsilastir.get():
            if not hasattr(self, "_ch_parca"):
                self._ch_parca = t3.yuzeyler(pu.au.chupito_param(), pu.au.KESIT_CHUPITO)
            T.append((self._ch_parca, "0.75"))
        for j, g in enumerate(t3.GORUNUS):
            ax = self.fig_t.add_subplot(2, 2, j + 1 if j < 2 else 3, projection="3d") if j < 2 else \
                self.fig_t.add_subplot(2, 2, (3, 4), projection="3d")
            for k, (parca, renk) in enumerate(T):
                if k == 0:
                    t3.ciz_eksen(ax, parca, g, renk)
                else:                                         # Chupito: tel kafes, aynı eksenlerde
                    for X, Y, Z, *_ in parca:
                        ax.plot_wireframe(Y, -X, Z + (0 if g != "önden" else 0), color=renk, lw=0.4,
                                          rstride=4, cstride=8)
            ax.set_title(g, fontsize=9)
        self.fig_t.subplots_adjust(left=0.02, right=0.98, bottom=0.02, top=0.95, wspace=0.05, hspace=0.1)
        self.can_t.draw_idle()
        self._kirli |= {"Amaç uzayı", "Genler"}           # seçili tasarım işareti
        self._ciz_gorunen()
        bic = lambda k, n=2: f"{r[k]:.{n}f}" if isinstance(r.get(k), float) else "–"
        sat = [f"satır {satir}, nesil {int(r['nesil'])}, {'GEÇERLİ' if r['gecerli'] else 'GEÇERSİZ: ' + str(r['neden'])}"
               + ("  [Pareto]" if satir in self.pareto_set else ""),
               f"süre {bic('t_dk', 1)} dk (Chupito {self.ref['t_dk']:.1f}) | menzil {bic('menzil_km', 1)} km "
               f"({self.ref['menzil_km']:.1f}) | V_s {bic('Vs')} m/s ({self.ref['Vs']:.2f}) | R_min {bic('Rmin')} m "
               f"({self.ref['Rmin']:.2f})",
               "PI: " + "  ".join(f"{s} {gi.pi_hesap(r, self.ref, w):.3f}" for s, w in self.SEN.items())
               + ("   ★ GENEL EN İYİ" if satir == self.genel_en_iyi else "")
               if isinstance(r.get("t_dk"), float) else "PI: –",
               f"kütle {bic('kutle_g', 0)} g | S {bic('S_m2', 3)} m² | AR {bic('AR')} | MAC {bic('MAC_mm', 0)} mm | "
               f"SM {r['SM']*100 if isinstance(r.get('SM'), float) else float('nan'):.1f} % | C_nβ {bic('Cnb', 4)} | "
               f"C_lβ {bic('Clb', 4)} | ζ_DR {bic('zeta_dr', 3)} | h/w {bic('govde_hw')} | spiral {bic('spiral')} | elevon {bic('elevon_seyir')}° | (L/D)max {bic('LDmax')} "
               f"| C_L,max {bic('CLmax')}",
               "planform: " + "  ".join(f"{k} {r[k]:.3g}" for k in ga.uk.ADLAR + ga.uk.ADLAR_EK),
               "profil: " + " / ".join(str(r.get(k, "–")) for k, _ in ga.KESIKLI)
               + " | burulma " + " ".join(f"{r[f'burulma{i+1}']:+.1f}" for i in range(3))
               + "° | dihedral " + " ".join(f"{r[f'dihedral{i+1}']:+.1f}" for i in range(3))
               + f"° (A'da {r.get('dihedral_d2', 0):+.1f}, B'de {r.get('dihedral_d3', 0):+.1f})",
               ("winglet: " + "  ".join(f"{k} {r['w_' + k]:.3g}" for k in ga.WINGLET_ADLAR if "w_" + k in r))
               if "w_h" in r else
               ("kuyruk üst: " + "  ".join(f"{k} {r['u_' + k]:.3g}" for k in ga.KUYRUK_ADLAR)
                + " | alt: " + "  ".join(f"{k} {r['a_' + k]:.3g}" for k in ga.KUYRUK_ADLAR))]
        self.ozellik_doldur(r)
        if self.agac.exists(str(satir)) and self.agac.selection() != (str(satir),):
            self._sessiz = True; self.agac.selection_set(str(satir)); self.agac.see(str(satir))
            self.after_idle(lambda: setattr(self, "_sessiz", False))

    def _chupito(self):
        """Chupito karşılığının tam kaydı (aynı model ve çözünürlükte; önbellekten)."""
        if not hasattr(self, "_ch_kayit"):
            try:
                x, z = ga.chupito_genleri()
                eski, ga.DR_ZETA_MIN = ga.DR_ZETA_MIN, 1e-9           # önbellekte ζ yoksa bir kez yeniden değerlendir
                try:
                    self._ch_kayit = {**dict(zip([k for k, _ in ga.SUREKLI], x)), **ga._degerlendir((x, z))}
                finally:
                    ga.DR_ZETA_MIN = eski
            except Exception:
                self._ch_kayit = {}
        return self._ch_kayit

    def ozellik_doldur(self, r):
        T = self.ozellik; T.delete(*T.get_children())
        ch = self._chupito()
        bic = lambda v, n: "–" if not np.isfinite(v) else f"{v:.{n}f}"
        for grup, satirlar in OZELLIK:
            g = T.insert("", "end", text=grup, open=True, tags=("grup",))
            for k, et, br, n, yon in satirlar:
                v, c = _deger(r, k), _deger(ch, k)
                fark, tag = "", ()
                if np.isfinite(v) and np.isfinite(c):
                    if yon and abs(c) > 1e-9:
                        fark = f"{(v - c) / abs(c) * 100:+.1f} %"
                        tag = ("iyi",) if (v - c) * yon > 1e-9 else (("kotu",) if (v - c) * yon < -1e-9 else ())
                    elif not yon:
                        fark = f"{v - c:+.{n}f}"
                T.insert(g, "end", text=f"{et} ({br})" if br else et, values=(bic(v, n), bic(c, n), fark), tags=tag)
        g = T.insert("", "end", text="PI (Chupito = referans)", open=True, tags=("grup",))
        for s, w in self.SEN.items():
            if isinstance(r.get("t_dk"), float):
                v = gi.pi_hesap(r, self.ref, w); c = gi.pi_hesap(self.ref, self.ref, w)
                T.insert(g, "end", text=s, values=(f"{v:.3f}", f"{c:.3f}", f"{v - c:+.3f}"),
                         tags=("iyi",) if v > c else ("kotu",))
        g = T.insert("", "end", text="Kısıtlar", open=True, tags=("grup",))
        for et, k, esik, ok in KISIT:
            esik = esik() if callable(esik) else esik
            v = _deger(r, k)
            durum = "–" if not np.isfinite(v) else ("✓" if ok(v) else "✗")
            T.insert(g, "end", text=et, values=(bic(v, 3 if abs(v) < 1 else 1) if np.isfinite(v) else "–", esik, durum),
                     tags=("iyi",) if durum == "✓" else (("kotu",) if durum == "✗" else ()))
        g = T.insert("", "end", text="Profiller", open=False, tags=("grup",))
        for k, _ in ga.KESIKLI:
            T.insert(g, "end", text=k, values=(str(r.get(k, "–")), str(ch.get(k, "")), ""))

    def gelisim_ciz(self):
        """Nesilden nesile iyileşme: birikimli en iyi ve nesil medyanı (Chupito'ya göre), genel PI, geçerli oranı,
        gen yayılımı; altta nesil tablosu."""
        self.fig_n.clear(); T = self.nesil_tab; T.delete(*T.get_children())
        G = sorted({int(r["nesil"]) for r in self.R})
        if not G:
            self.can_n.draw_idle(); return
        wg = self.SEN["genel"]
        sat, en_pi = [], -np.inf
        for g in G:
            bu = [r for r in self.R if int(r["nesil"]) == g]
            Vg = [r for r in bu if r["gecerli"] and isinstance(r.get("t_dk"), float)]
            Vb = [r for r in self.R if int(r["nesil"]) <= g and r["gecerli"] and isinstance(r.get("t_dk"), float)]
            s = {"nesil": g, "n": len(bu), "gec": 100 * len(Vg) / max(len(bu), 1)}
            ih = [r["ihlal"] for r in bu if isinstance(r.get("ihlal"), float)]
            if ih:
                s["imin"], s["imed"] = float(min(ih)), float(np.median(ih))
            U = np.array([[(r[k] - lo) / (hi - lo) for k, (lo, hi) in ga.SUREKLI] for r in bu])
            s["yay"] = float(U.std(0).mean()) if len(U) > 1 else np.nan      # neslin tümünde (geçersizler dahil)
            if Vb:
                s.update({"t": max(r["t_dk"] for r in Vb), "R": max(r["menzil_km"] for r in Vb),
                          "Vs": min(r["Vs"] for r in Vb), "Rm": min(r["Rmin"] for r in Vb),
                          "pi": max(gi.pi_hesap(r, self.ref, wg) for r in Vb)})
            if Vg:
                for k, a in (("t_m", "t_dk"), ("R_m", "menzil_km"), ("Vs_m", "Vs"), ("Rm_m", "Rmin")):
                    s[k] = float(np.median([r[a] for r in Vg]))
                s["pim"] = float(np.median([gi.pi_hesap(r, self.ref, wg) for r in Vg]))
                Fp = np.array([[-r["t_dk"], -r["menzil_km"], r["Vs"], r["Rmin"]] for r in Vb])
                s["par"] = len(gi.pareto(Fp))
            sat.append(s)
        ax = self.fig_n.subplots(2, 3)
        ref = self.ref
        for a, (k, km, et, yon) in zip(ax.flat, (("t", "t_m", "uçuş süresi", 1), ("R", "R_m", "menzil", 1),
                                                 ("Vs", "Vs_m", "stall hızı (küçük iyi)", -1),
                                                 ("Rm", "Rm_m", "dönüş yarıçapı (küçük iyi)", -1))):
            rk = {"t": "t_dk", "R": "menzil_km", "Vs": "Vs", "Rm": "Rmin"}[k]
            a.plot(G, [s.get(k, np.nan) / ref[rk] for s in sat], "o-", label="birikimli en iyi")
            a.plot(G, [s.get(km, np.nan) / ref[rk] for s in sat], "s--", alpha=0.7, label="nesil medyanı")
            a.axhline(1, color="k", lw=0.8, ls=":"); a.set_title(f"{et} / Chupito", fontsize=9)
        ax[0, 0].legend(fontsize=7)
        a = ax.flat[4]
        a.plot(G, [s.get("pi", np.nan) for s in sat], "o-", color="C3", label="en iyi")
        a.plot(G, [s.get("pim", np.nan) for s in sat], "s--", color="C3", alpha=0.6, label="medyan")
        a.axhline(gi.pi_hesap(ref, ref, wg), color="k", lw=0.8, ls=":"); a.set_title("genel PI", fontsize=9)
        a.legend(fontsize=7)
        a = ax.flat[5]
        a.plot(G, [s["gec"] for s in sat], "o-", label="geçerli %")
        a2 = a.twinx()
        a2.plot(G, [s.get("imed", np.nan) for s in sat], "s--", color="C3", label="ihlal medyanı")
        a2.plot(G, [s.get("imin", np.nan) for s in sat], "^:", color="C1", label="en küçük ihlal")
        a2.set_yscale("symlog", linthresh=0.1)
        a.set_ylim(0, 105); a.set_title("geçerli oranı ve kısıt ihlali", fontsize=9)
        a.legend(loc="lower left", fontsize=7); a2.legend(loc="lower right", fontsize=7)
        for a in ax.flat:
            a.grid(alpha=0.3); a.set_xlabel("nesil", fontsize=8); a.tick_params(labelsize=7)
        self.fig_n.subplots_adjust(left=0.06, right=0.95, bottom=0.1, top=0.93, wspace=0.35, hspace=0.45)
        self.can_n.draw_idle()
        f = lambda v, n: "" if v is None or not np.isfinite(v) else f"{v:.{n}f}"
        onceki = None
        for s in reversed(sat):
            pass
        for s in sat:
            d = (s.get("pi", np.nan) - onceki) if onceki is not None and np.isfinite(s.get("pi", np.nan)) else np.nan
            onceki = s.get("pi", onceki)
            tag = ("artti",) if np.isfinite(d) and d > 1e-6 else (("ayni",) if np.isfinite(d) else ())
            T.insert("", 0, values=(s["nesil"], s["n"], f(s["gec"], 0), f(s.get("t"), 1), f(s.get("R"), 1),
                                    f(s.get("Vs"), 2), f(s.get("Rm"), 2), f(s.get("pi"), 3), f(d, 3),
                                    f(s.get("pim"), 3), f(s.get("imin"), 2), f(s.get("imed"), 2), s.get("par", ""),
                                    f(s.get("yay"), 3)), tags=tag)

    def amac_ciz(self):
        self.fig_a.clear()
        ax = self.fig_a.add_subplot(111)
        kx, ky = AMACLAR[self.ex.get()], AMACLAR[self.ey.get()]
        H = [r for r in self.R if isinstance(r.get(kx), float) and isinstance(r.get(ky), float)]
        Gc = [r for r in H if not r["gecerli"]]; V = [r for r in H if r["gecerli"]]
        sc = ax.scatter([r[kx] for r in Gc], [r[ky] for r in Gc], s=8, c="0.82", picker=4, label="geçersiz")
        sc.satirlar = [r["satir"] for r in Gc]
        if V:
            sv = ax.scatter([r[kx] for r in V], [r[ky] for r in V], s=16, c=[r["nesil"] for r in V], cmap="viridis",
                            picker=4, label="geçerli")
            sv.satirlar = [r["satir"] for r in V]
            Pv = [r for r in V if r["satir"] in self.pareto_set]
            ax.scatter([r[kx] for r in Pv], [r[ky] for r in Pv], s=60, facecolor="none", edgecolor="k", lw=1,
                       label="Pareto")
            self.fig_a.colorbar(sv, ax=ax, label="nesil")
        g = self.genel_en_iyi
        if g is not None and isinstance(self.R[g].get(kx), float) and isinstance(self.R[g].get(ky), float):
            ax.plot(self.R[g][kx], self.R[g][ky], "*", ms=18, mfc="#f2c200", mec="k", label="genel en iyi")
        if kx in self.ref and ky in self.ref:
            ax.plot(self.ref[kx], self.ref[ky], "r*", ms=14, label="Chupito")
        if self.secili is not None and isinstance(self.R[self.secili].get(kx), float):
            ax.plot(self.R[self.secili][kx], self.R[self.secili][ky], "o", ms=14, mfc="none", mec="C3", mew=2,
                    label="seçili")
        ax.set_xlabel(self.ex.get()); ax.set_ylabel(self.ey.get()); ax.grid(alpha=0.3); ax.legend(fontsize=8)
        self.can_a.draw_idle()

    def ilerleme_ciz(self):
        self.fig_i.clear()
        G = sorted({int(r["nesil"]) for r in self.R})
        if not G:
            return
        ax = self.fig_i.subplots(2, 2)
        ax[0, 0].plot(G, [100 * np.mean([r["gecerli"] for r in self.R if r["nesil"] == g]) for g in G], "o-")
        ax[0, 0].set_title("geçerli oranı (%)"); ax[0, 0].set_ylim(0, 100)
        ax[0, 1].plot(G, [np.mean([r["ihlal"] for r in self.R if r["nesil"] == g]) for g in G], "o-")
        ax[0, 1].set_title("ortalama kısıt ihlali"); ax[0, 1].set_yscale("symlog", linthresh=0.1)
        for a, (k, et, yon), k2 in ((ax[1, 0], gi.AMAC[0], gi.AMAC[1]), (ax[1, 1], gi.AMAC[2], gi.AMAC[3])):
            for (kk, ee, yy), stil in (((k, et, yon), "o-"), (k2, "s--")):
                en = []
                for g in G:
                    v = [r[kk] for r in self.R if r["nesil"] <= g and r["gecerli"]]
                    en.append((max if yy > 0 else min)(v) / self.ref[kk] if v else np.nan)
                a.plot(G, en, stil, label=ee)
            a.axhline(1, color="k", lw=0.8, ls=":"); a.set_title("en iyi / Chupito"); a.legend(fontsize=8)
        for a in ax.flat:
            a.grid(alpha=0.3); a.set_xlabel("nesil")
        self.fig_i.tight_layout(); self.can_i.draw_idle()

    def genler_ciz(self):
        self.fig_g.clear()
        G = sorted({int(r["nesil"]) for r in self.R})
        if not G:
            return
        n = len(ga.SUREKLI); sut = 5; sat = int(np.ceil(n / sut))
        ax = self.fig_g.subplots(sat, sut, sharex=True)
        for a, (k, (lo, hi)) in zip(ax.flat, ga.SUREKLI):
            M = [[(r[k] - lo) / (hi - lo) for r in self.R if r["nesil"] == g] for g in G]
            a.fill_between(G, [np.percentile(m, 10) for m in M], [np.percentile(m, 90) for m in M], alpha=0.25)
            a.plot(G, [np.median(m) for m in M], lw=1.2)
            if self.secili is not None:
                a.axhline((self.R[self.secili][k] - lo) / (hi - lo), color="C3", lw=0.8)
            a.set_ylim(0, 1); a.set_title(k, fontsize=7); a.tick_params(labelsize=6)
        for a in list(ax.flat)[n:]:
            a.axis("off")
        self.fig_g.suptitle("genler (aralığa göre 0–1; mavi bant nüfusun %10–90'ı, kırmızı çizgi seçili tasarım)",
                            fontsize=9)
        self.fig_g.subplots_adjust(left=0.04, right=0.98, bottom=0.04, top=0.92, wspace=0.3, hspace=0.6)
        self.can_g.draw_idle()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ad")
    ap.add_argument("--canli", action="store_true", help="kayıt yazılırken 5 s'de bir yenile")
    ap.add_argument("--dene", action="store_true", help="arayüzü kurup kapat (test)")
    a = ap.parse_args()
    app = EvaluationLogViewer(a.ad, a.canli)
    if a.dene:
        app.update(); app.after(1500, app.destroy)
    app.mainloop()
