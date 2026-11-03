"""EvaluationLogViewer: GA değerlendirme kayıtlarını (03_cikti/ga/<koşu>.csv) inceleyen masaüstü uygulaması.

Sekmeler:
  Tasarım     : seçilen tasarımın 3B görünüşleri (üstten, önden, eğik; eğik görünüş fareyle döndürülür), istenirse
                Chupito ile karşılaştırma; senaryo değerleri, kısıtlar ve genler
  Amaç uzayı  : seçilebilir iki eksen; geçerliler nesle göre renkli, Pareto cephesi halkalı, Chupito yıldız;
                bir noktaya tıklamak o tasarımı açar
  İlerleme    : nesil başına geçerli oranı, kısıt ihlali ve birikimli en iyi senaryo değerleri
  Genler      : genlerin nesil başına medyanı ve %10–90 bandı (aralığa göre 0–1)
Sol panel: koşu seçimi, süzgeçler (nesil, yalnız geçerli / Pareto), senaryo (PI sütunu), tasarım tablosu (sütun
başlığına tıklayınca sıralanır). Otomatik yenileme açıkken koşan bir GA'nın kaydı 30 s'de bir (--canli ile 5 s'de bir) yeniden okunur.

Kullanım: py -3.12 evaluation_log_viewer.py [--ad kosu1]
"""
import argparse
import os
import tkinter as tk
from tkinter import ttk

import matplotlib
matplotlib.use("TkAgg")
import numpy as np
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

import ga
import ga_izle as gi
import performans_uk as pu
import tasarim_3b as t3

AMACLAR = {"uçuş süresi (dk)": "t_dk", "menzil (km)": "menzil_km", "stall hızı (m/s)": "Vs",
           "dönüş yarıçapı (m)": "Rmin", "kütle (g)": "kutle_g", "alan (m²)": "S_m2", "AR": "AR", "C_nβ": "Cnb",
           "statik marj": "SM", "(L/D)max": "LDmax", "C_L,max": "CLmax", "ok açısı Λo": "Lo", "winglet h": "w_h",
           "uç kıvrımı (°)": "dihedral3", "üst kuyruk h": "u_h", "alt kuyruk h": "a_h", "C_lβ": "Clb"}
SUTUN = [("satir", "#", 46), ("nesil", "nesil", 46), ("gecerli", "geçerli", 56), ("PI", "PI", 60),
         ("t_dk", "süre", 56), ("menzil_km", "menzil", 60), ("Vs", "V_s", 52), ("Rmin", "R_min", 52),
         ("Cnb", "C_nβ", 58), ("SM", "SM %", 50), ("kutle_g", "kütle", 52), ("neden", "neden", 240)]
YENILEME_MS = 30000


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
        elif kosular:
            self.kosu.set(ad if ad in kosular else kosular[-1])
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
        self.suzgec.set("geçerli"); self.suzgec.pack(side="left"); self.suzgec.bind("<<ComboboxSelected>>", lambda e: self.tablo())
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
        for ad in ("Tasarım", "Amaç uzayı", "İlerleme", "Genler"):
            f = ttk.Frame(sag); sag.add(f, text=ad); self.sekme[ad] = f
        # tasarım sekmesi
        f = self.sekme["Tasarım"]
        ust2 = ttk.Frame(f); ust2.pack(fill="x")
        self.karsilastir = tk.BooleanVar(value=True)
        ttk.Checkbutton(ust2, text="Chupito ile karşılaştır", variable=self.karsilastir,
                        command=lambda: self.goster(self.secili)).pack(side="left")
        self.bilgi = tk.Text(f, height=9, font=("Consolas", 9), wrap="word"); self.bilgi.pack(fill="x")
        self.fig_t = Figure(figsize=(9, 6)); self.can_t = FigureCanvasTkAgg(self.fig_t, f)
        self.can_t.get_tk_widget().pack(fill="both", expand=True)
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
        return sorted(f[:-4] for f in os.listdir(gi.KLASOR)
                      if f.endswith(".csv") and not f.endswith(("_dogrulama.csv",)) and "duman" not in f)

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
        for i, r in enumerate(self.R):
            r["satir"] = i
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
        self._kirli |= {"Amaç uzayı", "İlerleme", "Genler"}
        if self.secili is None and V:
            self.goster(max(V, key=lambda r: gi.pi_hesap(r, self.ref, self.SEN[self.senaryo.get()]))["satir"])
        self._ciz_gorunen()

    def _ciz_gorunen(self):
        """Yalnız görünen sekmeyi çizer; diğerleri sekme açılınca çizilir (canlı izlemede arayüz kilitlenmesin)."""
        ad = self.defter.tab(self.defter.select(), "text")
        if ad in self._kirli and self.R:
            self._kirli.discard(ad)
            {"Amaç uzayı": self.amac_ciz, "İlerleme": self.ilerleme_ciz, "Genler": self.genler_ciz}[ad]()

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
            r["PI"] = gi.pi_hesap(r, self.ref, w) if isinstance(r.get("t_dk"), float) else float("-inf")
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
                r["satir"], int(r["nesil"]), "evet" if r["gecerli"] else "hayır", bic(r["PI"], 3), bic(r.get("t_dk"), 1),
                bic(r.get("menzil_km"), 1), bic(r.get("Vs")), bic(r.get("Rmin")), bic(r.get("Cnb"), 3),
                bic(r.get("SM", 0) * 100 if isinstance(r.get("SM"), float) else None, 1), bic(r.get("kutle_g"), 0),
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
               f"C_lβ {bic('Clb', 4)} | spiral {bic('spiral')} | elevon {bic('elevon_seyir')}° | (L/D)max {bic('LDmax')} "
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
        self.bilgi.delete("1.0", "end"); self.bilgi.insert("1.0", "\n".join(sat))
        if self.agac.exists(str(satir)) and self.agac.selection() != (str(satir),):
            self._sessiz = True; self.agac.selection_set(str(satir)); self.agac.see(str(satir))
            self.after_idle(lambda: setattr(self, "_sessiz", False))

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
