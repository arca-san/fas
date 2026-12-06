# FAS — Tasarım Sistemi ve Yeniden Tasarım Şartnamesi

> Durum: Uygulamaya hazır şartname  
> Kapsam: Tüm repo (`app.py`, `index.py`, `assets/`, `components/`, `pages/`)  
> Hedef: Profesyonel, ciddi, beyaz–mavi ağırlıklı gündüz teması; kusursuz gece teması; erişilebilir ve tutarlı bir ürün dili.  
> Mevcut tasarım skoru: **36/100** — yön yeniden düşünülmeli.  
> Hedef skor: **85+/100** — “güçlü, teslim edilebilir”.

---

## 0. Yönetici özeti

FAS işlevsel bir analiz aracı; ancak arayüz şu anda üç ayrı tasarım dilinin karışımı:

1. **Flatly teması** (teal `#1ABC9C` birincil renk),
2. **Darkly teması** (koyu lacivert gövde),
3. **Zorla beyaza çevrilmiş kartlar** (`!important` ile).

Bu karışım ilk açılışta bozuk bir “yarı karanlık” ekran üretiyor; gece temasında beyaz kartlar, okunamayan tablolar ve görünmez yardımcı metinler var. Gündüz teması ise istenen “beyaz–mavi, kurumsal, ciddi” görünümden uzak: teal aksan, lacivert aktif menü, mavi bilgi kutusu ve yeşil/kırmızı metrik renkleri bir arada.

Yeni yön **“Sessiz Kurumsal Finans”**:

- Beyaz ve açık mavi-gri yüzeyler,
- Lacivert mürekkep (`#0F172A`),
- Tek mavi aksan (`#1D4ED8`),
- Veri odaklı tipografi (Public Sans + IBM Plex Mono),
- Yuvarlatılmış ama abartısız 8 px kartlar,
- Emoji, 3B logo, gradyan ve gereksiz süs yok,
- Aydınlık/karanlık tema aynı token setinden türetilir.

---

## 1. Denetim kanıtları

### 1.1 İlk açılış ve tema

| Bulgu | Kanıt | Etki |
|---|---|---|
| İki Bootstrap teması aynı anda yükleniyor | `app.py:21` → `[dbc.themes.FLATLY, dbc.themes.DARKLY, dmc.styles.ALL]` | İlk açılışta Darkly gövdeyi koyu yapıyor; Flatly’nin açık sidebar’ı ve zorla beyaz kartlar kalıyor. |
| İlk temayı düzelten callback çalışmıyor | `index.py:78-107` → `prevent_initial_call=True` | Kayıtlı tema yoksa hiçbir stil devre dışı bırakılmıyor. |
| İlk açılış scripti hatalı | `app.py:34-37` → `t === 'dark' || t.light` | `t` string olduğu için `t.light` daima `undefined`; kayıtlı `light` temada stiller düzelmiyor. |
| Gövde rengi JS ile inline yazılıyor | `index.py:66-67` → `container.style.backgroundColor = '#1a1a2e'` | Tema değişiminde bileşenler token kullanmıyor; kartlar, tablolar ve grafikler uyumsuz kalıyor. |
| `meta theme-color` gövdeyle uyumsuz | `index.py:52` → `#222`, gövde `#1a1a2e` | Mobil tarayıcı çubuğu ile sayfa rengi tutarsız. |

### 1.2 Gece teması hataları

| Kod | Hata | Kanıt / ölçüm | Düzeltme |
|---|---|---|---|
| D1 | İlk ziyarette yarı karanlık ekran | Açık sidebar + koyu gövde + beyaz kartlar | Tek Bootstrap tabanı + token tabanlı `data-bs-theme`. Bkz. §8. |
| D2 | Kartlar gece temasında beyaz | `assets/style.css:24-35` → `background-color:#fff !important; color:#000 !important` | `!important` kaldır; `.card` `var(--fas-surface)` kullansın. |
| D3 | Tablolar gece temasında okunamıyor | Detaylı Bilgi tablosu: siyah metin `#000` / koyu zemin `#222` = **1.32:1** | Tablo değişkenlerini token’a bağla; `--bs-table-bg: transparent`, `--bs-table-color: var(--fas-ink)`. |
| D4 | Yardımcı metin görünmez | `rgba(222,226,230,.75)` beyaz kart üzerinde = **1.30:1** | Beyaz kart zorlamasını kaldır; `--fas-text-muted` kullan. |
| D5 | Grafikler gece temasında beyaz | `components/charts.py:166` ve `:218` → `template="plotly_white"` | Tema parametreli Plotly şablonu; bkz. §9. |
| D6 | Navbar gece temasında teal kalıyor | `assets/style.css:6-8`; `components/layout.py:34` | Koyu temada `--fas-surface`/`--fas-border`; teal tamamen kaldırılır. |
| D7 | Mix benchmark çizgisi siyah | `components/charts.py:156` → `color="#000000"` | `--fas-chart-mix`: açık `#0F172A`, koyu `#E6EDF7`. |
| D8 | Tema düğmesi belirsiz | “Tema” / “Koyu” / “Acik”; ikon yok (`bi` fontu yüklü değil) | “Karanlık görünüm” + ay/güneş ikonu + `aria-pressed`; “Açık” yazımı. |
| D9 | Sistem teması yok sayılıyor | `prefers-color-scheme` hiç kullanılmıyor | İlk ziyarette sistem tercihini uygula; kullanıcı seçimini sakla. |
| D10 | Renk yalnızca açık tema için sabit | `pages/portfolio.py:529-532` → `#d4edda`, `#f8d7da`; `pages/fon_bulucu.py:396-398` → `#1abc9c` | Tema token’ları + ikon/metin ile renk dışı işaret. |

### 1.3 Gündüz teması ve genel tasarım

| Bulgu | Kanıt | Etki |
|---|---|---|
| Teal aksan beyaz metinle 2.41:1 | `#1ABC9C` / `#FFFFFF` | Navbar, birincil düğme ve bağlantılar WCAG AA’yı geçmiyor. |
| Sidebar bağlantıları 2.31:1 | `#18BC9C` / `#F0FDFA` | Aktif olmayan menü okunmuyor. |
| “En iyi” değerler teal | `pages/fon_bulucu.py:396-398` | Beyaz üzerinde 2.41:1; en iyi değer vurgusu okunaksız. |
| Bilgi kutusu beyaz metin / mavi | Bootstrap `info` ≈ 3.1:1 | Uzun açıklama metni zor okunuyor. |
| Sayfa başlığı yok | `pages/home.py`, `pages/fon_bulucu.py` | H1 yok; ekran okuyucu ve görsel hiyerarşi zayıf. |
| Eşit kart ızgarası | Ana sayfa 4 kart, Fon Bulucu 3 kart, Portföy 3 kart | Birincil eylem belirsiz; sayfalar birbirinin kopyası gibi. |
| Boş alan | 1440×1200 ekranda içerik üstte ~%25 | “Profesyonel analiz aracı” hissi yerine yarım kalmış form hissi. |
| Mobil menü yok | `index.py:21` → `d-none d-md-block`; alternatif yok | 992 px altında Fon Bulucu, Portföy ve Metodoloji’ye erişilemiyor. |
| İkonlar görünmüyor | `components/layout.py:23` → `bi bi-moon-fill`; Bootstrap Icons CSS’i yok | Tema ikonu ve bilgi ikonları 0 px genişlikte. |
| Logo | `assets/logo.png`: 2928×1264, 3B teal + siyah gölge, beyaz zemin | Kurumsal değil; navbar’da beyaz dikdörtgen oluşturuyor. |
| Emoji | `pages/fon_bulucu.py:341,407`; `pages/portfolio.py:541` | `📊`, `⭐`, `☆` ürün diliyle uyumsuz; ekran okuyucuda gürültü. |
| Yardım ikonu “?” | `pages/home.py:728`; `pages/fon_bulucu.py:367`; `pages/portfolio.py:585` | Hover-only; klavye ve dokunmatikte erişilemez. |
| Tablo okunabilirliği | 9–10 sütun, `size="sm"`, ilk sütun sabit değil | Mobilde yatay kaydırma; sayılar hizalı değil; sıralama yok. |
| Sayı/tarih biçimi | `YYYY-MM-DD`; `1.2345`; `%` işareti yok | Türkçe yerel biçimle uyumsuz; finansal tabloda tarama zorluğu. |
| Eksik Türkçe karakter | “Getiri Grafigi”, “aliniyor”, “surebilir”, “Lutfen”, “Acik” | Ciddiyet ve güven kaybı. |
| Boş madde içerikleri | `pages/detayli_bilgi.py:91-94` → `html.Li(html.B(...), " metin")` | Dash 4.1’de ikinci konumsal argüman `id` oluyor; açıklamalar DOM’a girmiyor. |
| Durum tasarımları yok | `style={"display":"none"}`; `f"Hata: {exc}"` | Boş, yükleniyor ve hata durumları tasarlanmamış; ham istisna sızıyor. |
| Veri tazeliği yok | Hiçbir yerde “son güncelleme” / kaynak / yasal uyarı yok | Finansal üründe güven ve şeffaflık eksik. |
| Dokümantasyon tutarsız | `README.md:51` `run.sh` diyor, dosya `run.command`; `README.md:56-58` olmayan `comparison`/`report` sayfaları | Yeni geliştirici için yanıltıcı; bilgi mimarisi ile uyumsuz. |
| Debug açık | `index.py:109` → `debug=True` | Üretimde hata ayıklayıcı riski; tasarım incelemesi dışında ama kritik. |

---

## 2. Tasarım ilkeleri

1. **Veri önce.** Süs değil, metrik ve karşılaştırma. Grafikler ve tablolar ekranın kahramanı.
2. **Tek aksan.** Mavi (`#1D4ED8`) tek marka aksanı. Yeşil/kırmızı/amber yalnızca anlam taşıdığında.
3. **Sakin yüzeyler.** Beyaz kart, ince gri kenar, gölge yok veya çok hafif. Kart içinde kart yok.
4. **Tek H1, tek birincil eylem.** Her sayfada net bir başlık ve net bir CTA.
5. **Erişilebilirlik varsayılan.** WCAG 2.2 AA; renk tek başına anlam taşımaz.
6. **Türkçe ve tutarlı.** Tam Türkçe karakterler, tek terim sözlüğü, `tr-TR` sayı/tarih biçimi.
7. **Aydınlık ve karanlık aynı sistem.** Tema, renkleri ters çevirmez; aynı rollerin koyu karşılıklarını kullanır.

---

## 3. Marka ve logo

Mevcut 3B teal “FAS” logosu kullanımdan kaldırılmalı.

- **Biçim:** Düz (flat) wordmark veya wordmark + basit geometrik işaret. Eğim, bevel, iç gölge, siyah sert gölge yok.
- **Renk:** Açık temada lacivert `#0F2A4A`; koyu temada beyaz `#E6EDF7`. Tek renkli sürüm ve favicon üretilmeli.
- **Zemin:** Şeffaf. Navbar’da beyaz kutu oluşmamalı.
- **Boyut:** Yükseklik 24–28 px; yatay wordmark en fazla 128 px. Minimum 16 px yükseklikte okunmalı.
- **Net alan:** Logo yüksekliğinin en az 0.5 katı.
- **Dosyalar:** `assets/logo-fas.svg`, `assets/logo-fas-white.svg`, `assets/favicon.svg`, `assets/og-image.png` (1200×630).
- **Erişilebilirlik:** `alt="Fon Analiz Sistemi"`; dekoratif kullanımda `alt=""`.
- **Başlıkta kullanım:** Logo tıklanınca ana sayfaya döner (`html.A(html.Img(...), href="/")`).

Önerilen işaret fikri: “FAS” harflerinin solunda 3 yükselen çubuk (veri serisi) veya ince bir mavi trend çizgisi. Abartılı fintech ikonografisinden kaçın.

---

## 4. Renk sistemi

### 4.1 Açık tema token’ları

| Token | Değer | Kullanım |
|---|---|---|
| `--fas-bg` | `#F6F8FB` | Sayfa zemini |
| `--fas-surface` | `#FFFFFF` | Kart, panel, tablo zemini |
| `--fas-surface-2` | `#F1F5F9` | Tablo başlığı, zebra, pasif alan |
| `--fas-border` | `#E2E8F0` | Standart kenarlık |
| `--fas-border-strong` | `#CBD5E1` | Form kenarı, ayırıcı |
| `--fas-ink` | `#0F172A` | Ana metin |
| `--fas-ink-2` | `#475569` | İkincil metin |
| `--fas-text-muted` | `#55657D` | Yardımcı metin (AA) |
| `--fas-primary` | `#1D4ED8` | Tek aksan, birincil düğme, bağlantı |
| `--fas-primary-hover` | `#1E40AF` | Hover |
| `--fas-primary-active` | `#1E3A8A` | Basılı |
| `--fas-primary-soft` | `#DBEAFE` | Aktif menü, seçili satır |
| `--fas-on-primary` | `#FFFFFF` | Mavi üzerinde metin |
| `--fas-success` | `#15803D` | Pozitif getiri |
| `--fas-success-soft` | `#F0FDF4` | Pozitif hücre |
| `--fas-danger` | `#B91C1C` | Negatif getiri |
| `--fas-danger-soft` | `#FEF2F2` | Negatif hücre |
| `--fas-warning` | `#B45309` | Uyarı |
| `--fas-warning-soft` | `#FFFBEB` | Uyarı zemini |
| `--fas-info` | `#1D4ED8` | Bilgi |
| `--fas-info-soft` | `#EFF6FF` | Bilgi zemini |
| `--fas-focus` | `#2563EB` | Focus halkası |
| `--fas-chart-grid` | `#E2E8F0` | Grafik ızgarası |
| `--fas-chart-mix` | `#0F172A` | Mix benchmark çizgisi |
| `--fas-shadow` | `0 1px 2px rgba(15,23,42,.06), 0 8px 24px rgba(15,23,42,.05)` | Yalnızca yükselen paneller |

### 4.2 Koyu tema token’ları

| Token | Değer | Kullanım |
|---|---|---|
| `--fas-bg` | `#0B1220` | Sayfa zemini |
| `--fas-surface` | `#111A2C` | Kart, panel |
| `--fas-surface-2` | `#16223A` | Tablo başlığı, zebra |
| `--fas-border` | `#22304A` | Kenarlık |
| `--fas-border-strong` | `#33415C` | Form kenarı |
| `--fas-ink` | `#E6EDF7` | Ana metin |
| `--fas-ink-2` | `#B6C2D6` | İkincil metin |
| `--fas-text-muted` | `#94A3B8` | Yardımcı metin |
| `--fas-primary` | `#60A5FA` | Aksan |
| `--fas-primary-hover` | `#93C5FD` | Hover |
| `--fas-primary-active` | `#BFDBFE` | Basılı |
| `--fas-primary-soft` | `#1E3A5F` | Aktif menü |
| `--fas-on-primary` | `#0B1220` | Açık mavi üzerinde metin |
| `--fas-success` | `#4ADE80` | Pozitif |
| `--fas-success-soft` | `#12351F` | Pozitif hücre |
| `--fas-danger` | `#F87171` | Negatif |
| `--fas-danger-soft` | `#3A1414` | Negatif hücre |
| `--fas-warning` | `#FBBF24` | Uyarı |
| `--fas-warning-soft` | `#3A2A0A` | Uyarı zemini |
| `--fas-info` | `#60A5FA` | Bilgi |
| `--fas-info-soft` | `#12243D` | Bilgi zemini |
| `--fas-focus` | `#93C5FD` | Focus halkası |
| `--fas-chart-grid` | `#22304A` | Grafik ızgarası |
| `--fas-chart-mix` | `#E6EDF7` | Mix çizgisi |
| `--fas-shadow` | `0 1px 2px rgba(0,0,0,.40), 0 12px 32px rgba(0,0,0,.35)` | Yükselen paneller |

### 4.3 Kontrast doğrulaması

| Ön plan / arka plan | Oran | Sonuç |
|---|---|---|
| `#0F172A` / `#FFFFFF` | 17.85:1 | AAA |
| `#0F172A` / `#F6F8FB` | 16.78:1 | AAA |
| `#475569` / `#FFFFFF` | 7.58:1 | AAA |
| `#55657D` / `#F6F8FB` | 5.57:1 | AA |
| `#1D4ED8` / `#FFFFFF` | 6.70:1 | AA |
| `#FFFFFF` / `#1D4ED8` | 6.70:1 | AA |
| `#15803D` / `#F0FDF4` | 4.79:1 | AA |
| `#B91C1C` / `#FEF2F2` | 5.91:1 | AA |
| `#E6EDF7` / `#0B1220` | 15.89:1 | AAA |
| `#B6C2D6` / `#111A2C` | 9.67:1 | AAA |
| `#94A3B8` / `#111A2C` | 6.78:1 | AA |
| `#60A5FA` / `#0B1220` | 7.36:1 | AA |
| `#0B1220` / `#60A5FA` | 7.36:1 | AA |
| `#60A5FA` / `#1E3A5F` | 4.52:1 | AA |

Kural: Metin ve anlamlı ikonlar 4.5:1’in altına düşmez. 3:1 yalnızca büyük metin ve grafik öğeleri için kabul edilir.

### 4.4 Grafik renk paleti

Kategorik seriler için Okabe–Ito tabanlı, renk körlüğü güvenli palet:

```
Açık: #1D4ED8, #0891B2, #B45309, #15803D, #7C3AED, #64748B
Koyu: #60A5FA, #22D3EE, #FBBF24, #4ADE80, #C084FC, #94A3B8
```

Pozitif/negatif getiri çubukları: `--fas-success` / `--fas-danger`. “En iyi fon” için rengi değiştirmek yerine kalın çizgi + etiket kullan.

---

## 5. Tipografi

### 5.1 Fontlar

- **UI / metin:** Public Sans (400, 500, 600, 700). Kurumsal, nötr, Türkçe Latin Extended desteği tam.
- **Sayı / veri:** IBM Plex Mono (400, 500, 600). Tablo ve metriklerde hizalı rakamlar.
- İki fonttan fazlası yok. Inter/Roboto/Poppins varsayılanı yok.

Yükleme:

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500;600&family=Public+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
```

Alternatif (offline/self-host): `assets/fonts/` altında `.woff2` dosyaları ve `@font-face`.

### 5.2 Tip ölçeği

| Rol | Boyut / satır yüksekliği | Ağırlık | Kullanım |
|---|---|---|---|
| Display | 32 / 40 px | 600 | Pazarlama/rapor başlığı (nadiren) |
| H1 | 28 / 36 px | 600 | Her sayfada tek |
| H2 | 22 / 30 px | 600 | Bölüm başlığı |
| H3 | 18 / 26 px | 600 | Kart/alt bölüm başlığı |
| Body | 15 / 24 px | 400 | Ana metin |
| Body strong | 15 / 24 px | 600 | Vurgu |
| Small | 13 / 20 px | 400 | Yardımcı metin |
| Caption | 12 / 16 px | 500 | Etiket, tablo başlığı |
| Data | 14 / 22 px | 500 | Tablo hücresi, metrik |
| Data large | 24 / 32 px | 600 | Özet metrik |

Kurallar:

- Gövde metni sola hizalı; ortalanmış paragraf yok.
- Uzun metinlerde ölçü 65–75 karakter (`max-width: 72ch`).
- Tablolarda `font-variant-numeric: tabular-nums`.
- Başlıklarda negatif letter-spacing yok; en fazla `-0.01em`.
- Türkçe büyük harf dönüşümünde `i → İ` sorunu için CSS `text-transform: uppercase` kullanma; metni doğru yaz.

---

## 6. Boşluk, yarıçap, gölge, hareket

### 6.1 Boşluk ölçeği

`4, 8, 12, 16, 20, 24, 32, 40, 48, 64`

| Bağlam | Değer |
|---|---|
| Sayfa yan boşluğu (masaüstü) | 32 px |
| Sayfa yan boşluğu (mobil) | 16 px |
| Kart iç boşluğu | 20–24 px |
| Kartlar arası | 16–24 px |
| Bölümler arası | 32–40 px |
| Form alanları arası | 16 px |
| Etiket–girdi arası | 6 px |
| Tablo hücresi | 12 px 16 px |

### 6.2 Yarıçap

| Öğe | Yarıçap |
|---|---|
| Kart / panel | 8 px |
| Girdi / düğme | 6 px |
| Küçük rozet / etiket | 4 px |
| Modal | 12 px |
| Avatar / yuvarlak ikon | 999 px |

İç içe yarıçaplar konsantrik olmalı: dış 8 px + 16 px padding içinde iç öğe 0–4 px.

### 6.3 Gölge

- Varsayılan: kenarlık kullan, gölge kullanma.
- Yükselen panel/modal: `--fas-shadow`.
- Hover’da “zıplama” yok; yalnızca renk/kenarlık değişimi.

### 6.4 Hareket

- Hover/focus: 120 ms `ease-out`.
- Panel/menü açılışı: 180 ms `ease-out`.
- Drawer/modal: 240 ms `cubic-bezier(.2,.8,.2,1)`.
- `prefers-reduced-motion: reduce` → tüm animasyonlar 0 ms.
- Scroll ile her öğeyi “fade-up” yapma; yalnızca içerik değişiminde hafif geçiş.

---

## 7. Yerleşim ve sayfa yapısı

### 7.1 Uygulama kabuğu

- **Header:** 64 px. Sol: logo + ürün adı. Sağ: veri güncelliği, tema düğmesi, (varsa) yardım.
- **Sidebar:** 240 px, sabit; `lg` (992 px) ve üzerinde görünür. Altında offcanvas menü.
- **İçerik:** `max-width: 1280px`; 12 sütun; gutter 24 px; sayfa padding 32 px.
- **Mobil:** 16 px gutter; tek sütun; sidebar yerine hamburger + offcanvas; alt eylem çubuğu yok (klavye ile çakışmasın).
- **Footer:** Veri kaynağı, son güncelleme, “Yatırım tavsiyesi değildir.”, sürüm.

### 7.2 Kırılım noktaları

| Aralık | Davranış |
|---|---|
| `< 576` | Tek sütun, 16 px gutter, tablolar kart görünümü veya yatay kaydırma + sabit ilk sütun |
| `576–991` | Tek/iki sütun, offcanvas menü |
| `992–1279` | Sidebar görünür, 2 sütun form |
| `≥ 1280` | Tam yerleşim, 12 sütun, 1280 px içerik |

### 7.3 Ana sayfa (wireframe)

```
┌──────────────────────────────────────────────────────────────┐
│ [FAS] Fon Analiz Sistemi      Veri: 01.11.2026 17:28  [tema] │
├──────────────┬───────────────────────────────────────────────┤
│ ANALİZ       │  Fon Analizi                                  │
│  Ana Sayfa   │  TEFAS fonlarını kıyas ölçütleriyle karşılaştırın. │
│  Fon Bulucu  │                                               │
│  Portföy     │  ┌───────────────────────────┬──────────────┐ │
│  Metodoloji  │  │ 1  Fon                    │ Analiz özeti │ │
│              │  │    [çoklu seçim]          │              │ │
│              │  │ 2  Kıyas ölçütü           │ Fon: 2       │ │
│              │  │    [çoklu seçim]          │ Kıyas: 1     │ │
│              │  │ 3  Dönem                  │ 01.11.25–... │ │
│              │  │    [tarih aralığı]        │              │ │
│              │  │                           │ [Analiz Et]  │ │
│              │  │                           │ 10–30 sn     │ │
│              │  └───────────────────────────┴──────────────┘ │
│              │                                               │
│              │  Sonuçlar / boş durum                         │
└──────────────┴───────────────────────────────────────────────┘
```

Ana sayfa kuralları:

- H1: “Fon Analizi”. Altında tek cümlelik açıklama.
- Form tek panelde 3 numaralı bölüm (gerçek sıra olduğu için numara anlamlı).
- Sağda sticky “Analiz özeti” paneli: seçimler, tarih, tek birincil CTA, süre notu.
- Sonuçlar gelene kadar büyük boşluk yerine boş durum: “Analiz için fon ve kıyas seçin” + örnek metrik açıklaması.
- Sonuçlar: “Getiri”, “Metrikler”, “Risk–Getiri” sekmeleri. Kart başlığı ile grafik başlığı tekrar etmez.

### 7.4 Fon Bulucu (wireframe)

```
Fon Bulucu
Kategori seçin, vadeyi belirleyin; en yüksek getirili 10 fonu yönetici metrikleriyle görün.

┌ Kategori ────────┐ ┌ Vade ──────────────┐ ┌ Sıralama ────────┐ ┌ [Fonları Bul] ┐
│ [dropdown]       │ │ (1A)(3A)(6A)(YB)   │ │ [dropdown]       │ │               │
│                  │ │ (1Y)(3Y)(5Y)       │ │                  │ │               │
└──────────────────┘ └────────────────────┘ └──────────────────┘ └───────────────┘
i  Yöntem ve metrik tanımları → Metodoloji

┌ Özet ───────────────────────────────────────────────────────────────────────┐
│ 10 fon · 1 yıl · En iyi: ABC %42,18 · Ortalama: %18,42                     │
└─────────────────────────────────────────────────────────────────────────────┘
[Tablo] [Grafik]
```

Kurallar:

- Sahte “Arama” kartı kaldırılır; arama yoksa başlık da yok.
- Filtreler tek araç çubuğunda; mobilde alt alta.
- Bilgi şeridi tek satır, gerekiyorsa “Daha fazla” ile açılır.
- Sonuç özeti tablodan önce gelir.
- “En iyi” değerler renk + ikon + `En iyi` gizli metniyle işaretlenir.

### 7.5 Portföy (wireframe)

```
Portföy Analizi
Birden çok fonu ve dönemi aynı tabloda karşılaştırın.

┌ Portföy ──────────────┐ ┌ Kıyas ölçütü ─────────┐ ┌ Dönemler ──────────────┐
│ [çoklu seçim]         │ │ [çoklu seçim]         │ │ (3A) (6A) (1Y) (3Y)    │
└───────────────────────┘ └───────────────────────┘ └────────────────────────┘
┌ Eylem çubuğu ───────────────────────────────────────────────────────────────┐
│ [Analiz Et]   Analiz genellikle 10–30 saniye sürer.                        │
└─────────────────────────────────────────────────────────────────────────────┘
[Özet] [Dönem Detayları] [Grafik]
```

Kurallar:

- CTA tek başına, kart içinde değil; eylem çubuğunda.
- Dönemler switch değil, segment/chip; seçili durum mavi zemin + kenarlık.
- Sonuç sekmeleri alt çizgi stili; pil değil.
- Özet tablosunda metrik seçici segment kontrol.

### 7.6 Metodoloji / Detaylı Bilgi

```
Metodoloji
┌ İçindekiler (sticky) ─┐ ┌ 65–75ch metin ────────────────────────────────┐
│ Fon Bulucu nedir?     │ │ H1 + giriş                                   │
│ Kullanım              │ │ H2 Fon Bulucu nedir?                         │
│ Metrikler             │ │ H2 Kullanım (gerçek numaralı liste)          │
│ Yönetici başarısı     │ │ H2 Metrikler (tanım listesi/tablo)           │
│ Veri ve güncellik     │ │ H2 Yönetici başarısı                         │
└───────────────────────┘ └───────────────────────────────────────────────┘
```

Kurallar:

- H1 “Metodoloji” (rota `/metodoloji`; eski `/detayli-bilgi` yönlendirilir).
- Metrikler tablo değil, tanım listesi veya iki sütunlu kartlar; “Yön” bilgisi “Yüksek iyi / Düşük iyi” olarak metin + ikon.
- Madde içerikleri liste çocuğu olarak verilir (Dash 4 hatası düzeltilir).
- Veri kaynağı ve güncellik bölümü eklenir.

---

## 8. Tema mimarisi ve uygulama

### 8.1 Tek Bootstrap tabanı

Flatly + Darkly ikilisi kaldırılır. Tek taban: Bootstrap 5.3 (`dbc.themes.BOOTSTRAP`). Koyu tema `data-bs-theme="dark"` ile aynı CSS’ten türetilir.

```python
external_stylesheets = [
    dbc.themes.BOOTSTRAP,
    "https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css",
    dmc.styles.ALL,
]
```

DMC yalnızca `MultiSelect` için tutulacaksa stilleri token’lara bağlanır; alternatif olarak `dcc.Dropdown(multi=True)` ile Mantine bağımlılığı kaldırılır.

### 8.2 İlk boya (FOUC önleme)

`app.index_string` içinde, CSS’ten önce:

```html
<html lang="tr" data-bs-theme="light">
  <head>
    {%metas%}
    <script>
      (function () {
        try {
          var saved = localStorage.getItem('theme-store');
          if (saved) saved = JSON.parse(saved);
          var systemDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
          var theme = saved === 'dark' || saved === 'light'
            ? saved
            : (systemDark ? 'dark' : 'light');
          document.documentElement.setAttribute('data-bs-theme', theme);
          document.documentElement.style.colorScheme = theme;
        } catch (e) {}
      })();
    </script>
    ...
  </head>
```

### 8.3 Tema düğmesi

```python
dbc.Button(
    [
        html.I(className="bi bi-moon-stars fas-theme-icon"),
        html.Span("Karanlık", id="theme-label"),
    ],
    id="theme-toggle",
    color="link",
    className="fas-theme-toggle",
    **{"aria-label": "Karanlık görünüme geç", "aria-pressed": "false"},
)
```

Clientside callback:

```js
function(n_clicks, current) {
  var next = current === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-bs-theme', next);
  document.documentElement.style.colorScheme = next;
  var meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.content = next === 'dark' ? '#0B1220' : '#F6F8FB';
  var btn = document.getElementById('theme-toggle');
  var label = document.getElementById('theme-label');
  if (btn) btn.setAttribute('aria-pressed', next === 'dark' ? 'true' : 'false');
  if (label) label.textContent = next === 'dark' ? 'Aydınlık' : 'Karanlık';
  return next;
}
```

- `prevent_initial_call=True` korunur; ilk tema §8.2’de uygulanır.
- `index.py` içindeki `link.disabled` döngüsü, `.dbc` inline `backgroundColor` ve `bg-light` sınıf değiştirme kodu tamamen silinir.

### 8.4 CSS token iskeleti

`assets/tokens.css`:

```css
:root,
[data-bs-theme="light"] {
  --fas-bg: #F6F8FB;
  --fas-surface: #FFFFFF;
  --fas-surface-2: #F1F5F9;
  --fas-border: #E2E8F0;
  --fas-border-strong: #CBD5E1;
  --fas-ink: #0F172A;
  --fas-ink-2: #475569;
  --fas-text-muted: #55657D;
  --fas-primary: #1D4ED8;
  --fas-primary-hover: #1E40AF;
  --fas-primary-active: #1E3A8A;
  --fas-primary-soft: #DBEAFE;
  --fas-on-primary: #FFFFFF;
  --fas-success: #15803D;
  --fas-success-soft: #F0FDF4;
  --fas-danger: #B91C1C;
  --fas-danger-soft: #FEF2F2;
  --fas-warning: #B45309;
  --fas-warning-soft: #FFFBEB;
  --fas-info: #1D4ED8;
  --fas-info-soft: #EFF6FF;
  --fas-focus: #2563EB;
  --fas-chart-grid: #E2E8F0;
  --fas-chart-mix: #0F172A;
  --fas-shadow: 0 1px 2px rgba(15, 23, 42, .06), 0 8px 24px rgba(15, 23, 42, .05);
}

[data-bs-theme="dark"] {
  --fas-bg: #0B1220;
  --fas-surface: #111A2C;
  --fas-surface-2: #16223A;
  --fas-border: #22304A;
  --fas-border-strong: #33415C;
  --fas-ink: #E6EDF7;
  --fas-ink-2: #B6C2D6;
  --fas-text-muted: #94A3B8;
  --fas-primary: #60A5FA;
  --fas-primary-hover: #93C5FD;
  --fas-primary-active: #BFDBFE;
  --fas-primary-soft: #1E3A5F;
  --fas-on-primary: #0B1220;
  --fas-success: #4ADE80;
  --fas-success-soft: #12351F;
  --fas-danger: #F87171;
  --fas-danger-soft: #3A1414;
  --fas-warning: #FBBF24;
  --fas-warning-soft: #3A2A0A;
  --fas-info: #60A5FA;
  --fas-info-soft: #12243D;
  --fas-focus: #93C5FD;
  --fas-chart-grid: #22304A;
  --fas-chart-mix: #E6EDF7;
  --fas-shadow: 0 1px 2px rgba(0, 0, 0, .40), 0 12px 32px rgba(0, 0, 0, .35);
}
```

`assets/style.css` içinde `!important` kart zorlamaları silinir; yerine:

```css
body {
  background: var(--fas-bg);
  color: var(--fas-ink);
  font-family: "Public Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
  font-size: 15px;
  line-height: 1.6;
}

.card,
.modal-content,
.list-group-item {
  background: var(--fas-surface);
  color: var(--fas-ink);
  border-color: var(--fas-border);
  border-radius: 8px;
  box-shadow: none;
}

.card-header,
.card-footer {
  background: var(--fas-surface);
  border-color: var(--fas-border);
}

.text-muted {
  color: var(--fas-text-muted) !important;
}

:focus-visible {
  outline: 2px solid var(--fas-focus);
  outline-offset: 2px;
}
```

### 8.5 Gece teması kabul kriterleri

- Hiçbir kart, tablo, modal veya grafik `#FFFFFF` zorlamaz.
- Gece temasında tüm metin çiftleri AA’yı geçer.
- Tablo başlığı, zebra, hover ve seçili satır token’lardan gelir.
- Form kontrolleri, dropdown, tarih seçici, tooltip ve modal koyu temada okunur.
- Grafikler tema değişiminde beyaz kutuya dönüşmez.
- Navbar, sidebar, aktif menü ve düğmeler aynı mavi aileden gelir.
- Tema düğmesi durumu `aria-pressed` ile bildirir; metin “Karanlık/Aydınlık”.
- `meta theme-color` gövdeyle uyumludur (`#0B1220` / `#F6F8FB`).

---

## 9. Grafik sistemi

- `components/charts.py` içinde `plotly_white` kullanımı kaldırılır. Ortak bir `apply_chart_theme(fig, theme)` fonksiyonu yazılır.
- Tema, `dcc.Store(id="theme-store")` üzerinden callback’lere `State`/`Input` olarak geçirilir.
- Grafikler tema değişince yeniden çizilir veya clientside `Plotly.relayout` ile güncellenir.

```python
CHART_COLORS = {
    "light": ["#1D4ED8", "#0891B2", "#B45309", "#15803D", "#7C3AED", "#64748B"],
    "dark":  ["#60A5FA", "#22D3EE", "#FBBF24", "#4ADE80", "#C084FC", "#94A3B8"],
}

def apply_chart_theme(fig, theme: str = "light"):
    dark = theme == "dark"
    fig.update_layout(
        template=None,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        colorway=CHART_COLORS["dark" if dark else "light"],
        font=dict(
            family="Public Sans, system-ui, sans-serif",
            size=12,
            color="#E6EDF7" if dark else "#0F172A",
        ),
        xaxis=dict(
            gridcolor="#22304A" if dark else "#E2E8F0",
            zerolinecolor="#22304A" if dark else "#E2E8F0",
        ),
        yaxis=dict(
            gridcolor="#22304A" if dark else "#E2E8F0",
            zerolinecolor="#22304A" if dark else "#E2E8F0",
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="left",
            x=0,
            font=dict(color="#E6EDF7" if dark else "#0F172A"),
        ),
        margin=dict(l=8, r=8, t=48, b=8),
        hoverlabel=dict(
            bgcolor="#111A2C" if dark else "#FFFFFF",
            bordercolor="#22304A" if dark else "#E2E8F0",
            font=dict(color="#E6EDF7" if dark else "#0F172A"),
        ),
    )
    return fig
```

Grafik kuralları:

- Kart başlığı ile grafik başlığı aynı olmaz; grafik başlığı yalnızca içerikte yoksa kullanılır.
- Mix benchmark çizgisi `--fas-chart-mix`; siyah değil.
- `displayModeBar` varsayılan kapalı; hover’da görünür.
- Mobilde yükseklik 280 px, masaüstünde 360 px.
- `hovermode="x unified"` yalnızca çizgi grafiklerde.
- Risk–getiri saçılımında eksenler sıfır çizgisi ve çeyrek referansları taşır; etiket çakışması önlenir.
- Her grafiğin yanında “Veriyi tablo olarak gör” bağlantısı ve kısa metinsel özet (ekran okuyucu için) bulunur.

---

## 10. Bileşen şartnameleri

### 10.1 Header

- 64 px yükseklik, `var(--fas-surface)` zemin, alt kenarlık `var(--fas-border)`.
- Sol: logo (24 px) + ürün adı (15 px, 600). Logo ana sayfaya bağlantı.
- Sağ: veri güncelliği (13 px, `--fas-text-muted`), tema düğmesi (40 px yükseklik, ikon + metin), yardım.
- Mobilde: hamburger (44×44), logo, tema ikonu. Hamburger `aria-label="Menüyü aç"`, `aria-expanded`.

### 10.2 Sidebar / navigasyon

- 240 px; zemin `var(--fas-surface)`; sağ kenarlık.
- Grup etiketi 12 px, 600, `--fas-text-muted`; yalnızca gerçek gruplama varsa.
- Öğe: 40 px yükseklik, 12 px yatay padding, 8 px yarıçap, 18 px ikon.
- Pasif: `--fas-ink-2`, zemin şeffaf.
- Hover: `--fas-surface-2`.
- Aktif: `--fas-primary-soft` zemin, `--fas-primary` metin, sol 2 px mavi çubuk.
- “Metodoloji” menüde görünür.
- Mobil: `dbc.Offcanvas` (genişlik 280 px), aynı öğeler, 44 px hedef.

### 10.3 Düğmeler

| Tür | Zemin | Metin | Kenarlık | Kullanım |
|---|---|---|---|---|
| Primary | `--fas-primary` | `--fas-on-primary` | yok | Sayfadaki tek ana eylem |
| Secondary | `--fas-surface` | `--fas-ink` | `--fas-border-strong` | Yardımcı eylem |
| Ghost | şeffaf | `--fas-ink-2` | yok | İkincil bağlantı |
| Danger | `--fas-danger` | beyaz/koyu | yok | Yıkıcı eylem |
| Link | şeffaf | `--fas-primary` | yok | Metin bağlantısı |

- Yükseklik: 40 px (md), 32 px (sm), 48 px (lg). Mobilde en az 44 px.
- Yatay padding 16 px; ikon + metin arası 8 px.
- Yükleniyor: spinner 16 px + “Analiz ediliyor…” metni; düğme genişliği değişmez.
- Focus: 2 px `--fas-focus` + 2 px offset.
- Devre dışı: `opacity: .5; cursor: not-allowed`.

### 10.4 Formlar

- Etiket her zaman görünür; placeholder etiket yerine geçmez.
- Girdi yüksekliği 40 px; kenarlık 1 px `--fas-border-strong`; yarıçap 6 px.
- Focus: kenarlık `--fas-primary` + 2 px `--fas-focus` halkası.
- Hata: kenarlık `--fas-danger`, altında 13 px hata metni + ikon.
- Yardımcı metin 13 px `--fas-text-muted`.
- Çoklu seçim: seçilen öğeler chip; chip metni 13 px; kaldırma düğmesi 24×24.
- Tarih aralığı: `display_format="DD.MM.YYYY"`, `first_day_of_week=1`, Türkçe ay/gün.
- Tüm alanlar `fieldset/legend` veya `label for` ile programatik olarak eşlenir.

### 10.5 Kart / panel

- Tek seviye; kart içinde kart yok.
- Başlık 18 px 600; açıklama 13 px muted; gövde 24 px padding.
- Kenarlık 1 px; gölge yok (yükselen panel hariç).
- Eylemler sağ üstte, 32 px ikon düğmeler.

### 10.6 Tablolar

- Başlık: 12 px 600, `--fas-ink-2`, `--fas-surface-2` zemin, alt kenarlık `--fas-border-strong`.
- Satır: 44 px; yatay kenarlık `--fas-border`; dikey kenarlık yok.
- Zebra: `--fas-surface-2`; hover: `--fas-primary-soft`.
- Sayılar sağa hizalı, `IBM Plex Mono`, `tabular-nums`; metin sola.
- İlk sütun mobilde sabit (`position: sticky; left: 0`), zemin opak.
- Sıralama: başlıkta 16 px ok ikonu; `aria-sort`.
- En iyi/en kötü: zemin + 2 px sol renk çubuğu + gizli metin (“en iyi”); yalnızca renge bırakma.
- Tablo üstünde `caption` (ekran okuyucu) ve son güncelleme.
- 8+ sütunda mobilde kart görünümüne geç veya yatay kaydırmayı belirgin göster.

### 10.7 Uyarılar

- Tek satır, 4 px sol kenarlık, yumuşak zemin, 18 px ikon.
- Bilgi: `--fas-info-soft` / `--fas-info`; başarı: `--fas-success-soft`; uyarı: `--fas-warning-soft`; hata: `--fas-danger-soft`.
- Kapatma düğmesi 32×32; `aria-label="Uyarıyı kapat"`.
- Uzun açıklama gerekiyorsa “Detaylar” ile açılır; varsayılan olarak 2 satır.

### 10.8 Tooltip / yardım

- “?” metni yerine `bi bi-question-circle` 16 px ikon.
- Tetikleyici `button` veya `a`; `aria-describedby`.
- `dbc.Tooltip(..., trigger="hover focus")`; klavye ile açılır.
- Tooltip metni 13 px, en fazla 3 satır.

### 10.9 Boş / yükleniyor / hata

- **Boş:** 32 px ikon, 16 px 600 başlık, 14 px açıklama, birincil eylem. Örnek: “Henüz analiz yok. Fon ve kıyas seçip Analiz Et’e basın.”
- **Yükleniyor:** 3 satır iskelet (28 px yükseklik, `--fas-surface-2`, shimmer 1.2 s); 400 ms’den kısa işlemlerde spinner gösterme.
- **Hata:** “Veriye ulaşılamadı. TEFAS yanıt vermiyor olabilir.” + “Yeniden dene”. Ham istisna metni gösterme; logla.
- Durum metinleri `aria-live="polite"`.

### 10.10 Modal

- Maksimum 560 px; 12 px yarıçap; 24 px padding.
- Başlık 18 px 600; kapatma 32×32; Escape ve dış tıklama kapatır.
- Focus tuzağı; açılışta ilk alana odak; kapanışta tetikleyiciye dön.
- Ağırlık toplamı canlı güncellenir; %100’e normalize edileceği açıkça yazar.

### 10.11 Footer

```
TEFAS · KAP · TLREF   |   Veri güncelliği: 01.11.2026 17:28   |   Yatırım tavsiyesi değildir.   |   v1.0
```

- 13 px, `--fas-text-muted`, üst kenarlık.
- Mobilde 2 satıra kırılır; bağlantılar 44 px hedef.

---

## 11. Erişilebilirlik kabul kriterleri (WCAG 2.2 AA)

| Kriter | Gereksinim | Uygulama |
|---|---|---|
| 1.1.1 | Görsel olmayan içerik | Logo `alt`, grafiklerde metinsel özet |
| 1.3.1 | Bilgi ve ilişkiler | H1–H3 hiyerarşisi, `fieldset/legend`, tablo `caption`/`scope` |
| 1.4.1 | Renk kullanımı | En iyi/kötü değerlerde ikon + metin; pozitif/negatifte işaret |
| 1.4.3 | Kontrast | Tüm metinler ≥4.5:1; büyük metin ≥3:1 |
| 1.4.10 | Reflow | 320 px’te yatay kaydırma yok (tablo hariç, kontrollü) |
| 1.4.11 | Non-text kontrast | Form kenarları, ikonlar, grafik çizgileri ≥3:1 |
| 2.1.1 | Klavye | Tüm işlevler klavyeyle; tooltip focus ile |
| 2.4.3 | Odak sırası | Mantıklı DOM sırası; offcanvas’ta focus tuzağı |
| 2.4.7 | Görünür odak | 2 px `--fas-focus` + 2 px offset; `outline: none` yok |
| 2.4.11 | Odak engellenmez | Sticky header/sidebar odağı kapatmaz |
| 2.5.8 | Hedef boyutu | En az 24×24; tercihen 44×44 |
| 3.1.1 | Dil | `<html lang="tr">` |
| 3.3.1 | Hata tanımı | Alan altında açıklayıcı hata; renk + metin |
| 3.3.2 | Etiketler | Her kontrolün görünür etiketi |
| 4.1.2 | Ad/rol/değer | `aria-pressed`, `aria-expanded`, `aria-live`, `aria-sort` |
| 2.3.3 | Hareket | `prefers-reduced-motion` desteği |

Ek zorunluluklar:

- Her sayfada tek H1.
- “Atla ve içeriğe geç” bağlantısı.
- Emoji yalnızca metin değil, ikon olarak da kullanılmaz.
- Grafiklerde renk körlüğü güvenli palet; çizgi stili (düz/kesikli/noktalı) ile ayrım.
- Tablolarda `scope="col"`, `caption` ve sıralama durumu.
- Durum mesajları `role="status"` / `aria-live`.

---

## 12. Dil, terimler ve mikro metin

### 12.1 Terim sözlüğü

| Terim | Karar |
|---|---|
| Benchmark | İlk kullanımda “Kıyas ölçütü (benchmark)”, sonra “Kıyas” |
| Mix Benchmark | “Karma Kıyas” |
| Risk-free | “Risksiz getiri” |
| Fon Bulucu | Korunur |
| Portföy Analizi | Korunur |
| Metodoloji | “Detaylı Bilgi” yerine |
| Getiri | Korunur; “Toplam Getiri”, “Yıllıklandırılmış Getiri” |

### 12.2 Mikro metin örnekleri

| Yer | Mevcut | Öneri |
|---|---|---|
| Analiz notu | “TEFAS'tan veri aliniyor, bu islem 10-30 saniye surebilir.” | “Analiz genellikle 10–30 saniye sürer.” |
| Boş seçim | “Lutfen en az bir fon secin.” | “Analiz için en az bir fon seçin.” |
| Hata | `f"Hata: {exc}"` | “Veriye ulaşılamadı. TEFAS yanıt vermiyor olabilir.” + “Yeniden dene” |
| Tema | “Koyu” / “Acik” | “Karanlık görünüm” / “Aydınlık görünüm” |
| Fon Bulucu kartı | “Arama” | “Filtreler” veya kaldır |
| Grafik başlığı | “Getiri Grafigi” | “Kümülatif getiri” |
| Tarih | `2025-11-01` | `01.11.2025` |
| Yüzde | `12.34` | `%12,34` |
| Para | `1234.5` | `1.234,50 ₺` |

### 12.3 Sayı ve tarih biçimi

- Tarih: `DD.MM.YYYY`; gerekiyorsa saat `HH:mm`.
- Yüzde: `%12,34` (Türkçe ondalık virgül).
- Binlik: `1.234.567`.
- Metrikler: getiri/volatilite 2 hane; oranlar (Sharpe, Sortino, Alpha, Beta, IR) 3 hane.
- Eksik değer: `–` (en dash), `-` değil. “Veri yok” tooltip’i.
- Tüm sayı hücrelerinde `font-variant-numeric: tabular-nums`.

---

## 13. Sayfa bazlı uygulama notları

### 13.1 `pages/home.py`

- H1 + açıklama ekle.
- 4 kartı tek ayar paneli + sticky özet paneline dönüştür.
- “Fon”, “Kıyas”, “Dönem” bölümleri numaralı; gerçek sıra olduğu için numara kullanılabilir.
- CTA’yı sağ panelde tek primary yap; “Mix Benchmark Oluştur” secondary ghost.
- Sonuç alanı için boş durum, iskelet ve hata durumu ekle.
- Grafik kartlarında tekrar eden başlıkları kaldır.
- Durum metnini `aria-live` yap; ham hata gösterme.
- Favori yıldızını `bi bi-star` / `bi bi-star-fill` ile değiştir; `aria-pressed`.

### 13.2 `pages/fon_bulucu.py`

- H1 “Fon Bulucu”.
- “Arama” kartını kaldır; filtreleri tek araç çubuğuna al.
- Bilgi şeridini kompaktlaştır; “Metodoloji” bağlantısı.
- Sonuç üstüne özet şerit ekle.
- Tablo: en iyi değerlerde renk + ikon + gizli metin; `#1abc9c` kaldır.
- Bar grafiği: tek palet, sıfır çizgisi, yüzde etiketleri, tema uyumlu.
- Emoji `📊` ve `⭐` kaldır.
- Durum/hata mesajlarını insancıllaştır.

### 13.3 `pages/portfolio.py`

- H3 → H1; üst açıklama ekle.
- 3 kartı eşit yükseklikte tutma zorunluluğunu kaldır; CTA’yı eylem çubuğuna taşı.
- Dönem switch’lerini chip/segment yap.
- Özet tablosunda `#d4edda/#f8d7da` yerine token; `⭐` yerine ikon.
- Tablo başlıklarına `scope`, tabloya `caption`.
- Benchmark uyarılarını tek satır özet + detay modalına al.
- Ham hata gösterme.

### 13.4 `pages/detayli_bilgi.py`

- H3 → H1 “Metodoloji”.
- Sticky içindekiler + 72ch metin.
- `html.Li` çoklu çocuk hatasını düzelt:

```python
html.Li([html.B("Alpha:"), " Yönetici benchmark'ı geçebilmiş mi?"])
```

- Metrik tablosunu tanım listesine veya iki sütunlu karta çevir; “Yön” hücresi metin + ok ikonu.
- “Veri kaynağı ve güncellik” bölümü ekle.
- “Fon Bulucu’ya Dön” yerine ekmek kırıntısı + sidebar.

### 13.5 Yeni sayfalar / rotalar

- `/metodoloji` (eski `/detayli-bilgi` 301).
- 404: “Sayfa bulunamadı” + ana sayfa bağlantısı.
- README’deki `comparison`/`report` referanslarını gerçek sayfalarla eşleştir veya kaldır.

---

## 14. Dosya bazlı uygulama planı

| Dosya | Değişiklik |
|---|---|
| `app.py` | Tek Bootstrap teması; `lang="tr"`; font/ikon CDN; ilk tema scripti; başlık/meta. |
| `index.py` | Token tabanlı gövde; offcanvas menü; tema callback’i; `!important`/inline renk temizliği. |
| `assets/tokens.css` | Yeni: açık/koyu token seti. |
| `assets/style.css` | Yeniden yaz: kart, tablo, form, nav, focus, responsive. |
| `assets/logo-fas.svg` | Yeni düz wordmark; `logo-fas-white.svg`, `favicon.svg`. |
| `components/layout.py` | Header + sidebar + offcanvas; logo bağlantısı; ikonlar; `aria-*`. |
| `components/charts.py` | `apply_chart_theme`; palet; mix rengi; mobil yükseklik; metin alternatifi. |
| `pages/home.py` | Yeni düzen; H1; boş/yükleniyor/hata; tab/başlık temizliği. |
| `pages/fon_bulucu.py` | Filtre çubuğu; özet şerit; tablo vurguları; emoji temizliği. |
| `pages/portfolio.py` | H1; eylem çubuğu; chip dönemler; token tablo renkleri. |
| `pages/detayli_bilgi.py` | H1; TOC; Li düzeltmesi; tanım listesi. |
| `README.md` | `run.command`, gerçek sayfa listesi, tasarım dokümanı bağlantısı. |

---

## 15. Uygulama sırası

1. **P0 — Kırık temel (0.5–1 gün):** Tek Bootstrap teması, ilk boya scripti, beyaz kart zorlamasını kaldır, tablo/token renkleri, mobil menü.
2. **P1 — Yön (2–3 gün):** Token’lar, tipografi, header/sidebar, logo, sayfa H1’leri, CTA hiyerarşisi, boş/yükleniyor/hata durumları.
3. **P1 — Veri arayüzü (2–3 gün):** Tablo bileşeni, sayı/tarih biçimi, sıralama, en iyi/kötü işaretleri, grafik teması.
4. **P2 — Cila (1–2 gün):** Meta/OG/favicon, footer, 404, mikro metin, dokümantasyon.
5. **QA (1 gün):** §16 matrisi; ekran görüntüsü karşılaştırması; kontrast taraması.

Her aşama sonunda `npm`/Python testleri ve `python index.py` ile duman testi yapılır; mevcut pytest paketi çalıştırılır.

---

## 16. QA ve kabul matrisi

| Test | Yöntem | Geçme koşulu |
|---|---|---|
| Kontrast | Token çiftlerini otomatik hesapla | Tüm metinler AA |
| İlk açılış | Temiz profil, kayıtlı tema yok | Tek ve tutarlı tema; FOUC yok |
| Tema kalıcılığı | Toggle → yenile | Seçim korunur; tüm bileşenler uyumlu |
| Sistem teması | `prefers-color-scheme: dark` | İlk ziyarette koyu |
| Mobil navigasyon | 390 px | Tüm sayfalara erişim |
| Klavye | Tab/Shift+Tab | Tüm kontroller; görünür odak |
| Ekran okuyucu | VoiceOver/NVDA | H1, etiket, tablo, durum okunur |
| Tablolar | 320/768/1440 | Okunur; yatay kaydırma kontrollü |
| Grafikler | Açık/koyu | Beyaz kutu yok; eksen/legend okunur |
| Boş/hata | Veri yok / API hatası | Anlaşılır mesaj + yeniden dene |
| Türkçe | Metin taraması | Eksik diakritik yok |
| Emoji | Metin taraması | UI’da emoji yok |
| Performans | Lighthouse | LCP < 2.5 s; CLS < 0.1 |
| Debug | Üretim çalıştırması | `debug=False` |

---

## 17. Anti-slop kapısı

| Soru | Sonuç | Gerekçe |
|---|---|---|
| Logo değiştirilince başka şirkete ait görünür mü? | Hayır (hedef) | Mevcut: evet, jenerik Bootstrap. Yeni yön: mavi-kurumsal, veri odaklı. |
| Tasarım yönü tek cümlede adlandırılabiliyor mu? | Evet | “Sessiz kurumsal finans: beyaz zemin, lacivert mürekkep, tek mavi aksan.” |
| Fontlar bilinçli ve en fazla iki mi? | Evet | Public Sans + IBM Plex Mono. |
| Tek aksan var mı ve konudan mı geliyor? | Evet | Finansal güven/mavi; teal kaldırıldı. |
| Bölüm düzenleri anlamlı biçimde farklı mı? | Evet | Form + sticky özet; filtre çubuğu; eylem çubuğu; dokümantasyon. |
| İkon/görseller içeriğe özgü mü? | Evet | Bootstrap Icons + özel logo; emoji yok. |
| Tüm metin somut mu? | Evet | Sayı, dönem, kaynak, sonuç; klişe yok. |
| Kontrast ve odak tamam mı? | Evet | §4.3 ve §11. |
| Boş/yükleniyor/hata/uzun içerik var mı? | Evet | §10.9. |
| Kıdemli bir sanat yönetmeni niyeti okur mu? | Evet | Tutarlı boşluk, tip ölçeği, tek aksan. |

**Mevcut durum:** 10 sorunun 10’u “hayır”. Bu yüzden sadece detay değil, **yön** değişiyor.

---

## 18. Açık kararlar

1. Logo: düz wordmark mı, wordmark + veri çubuğu işareti mi? (Öneri: wordmark + 3 çubuk.)
2. “Benchmark” mı “Kıyas” mı? (Öneri: ilk kullanımda “Kıyas ölçütü (benchmark)”, sonra “Kıyas”.)
3. DMC `MultiSelect` korunacak mı, `dcc.Dropdown(multi=True)`’ye geçilecek mi? (Öneri: kısa vadede DMC + CSS; orta vadede tek sistem.)
4. Rapor/karşılaştırma sayfaları geri gelecek mi? (README ile uyum için karar gerekli.)
5. Karanlık tema varsayılanı sistem mi, açık mı? (Öneri: sistem; kullanıcı seçimi kalıcı.)

---

## 19. Teslim tanımı

- [ ] Tüm sayfalarda tek H1 ve tutarlı başlık hiyerarşisi.
- [ ] Açık/koyu tema tüm sayfalarda eksiksiz; beyaz kart zorlaması yok.
- [ ] Tüm metinler AA; odak halkaları görünür.
- [ ] Mobil menü ve tüm sayfalara erişim.
- [ ] Tablolar mobilde okunur; sayılar hizalı ve `tr-TR`.
- [ ] Grafikler tema uyumlu; mix çizgisi görünür.
- [ ] Boş/yükleniyor/hata durumları tasarlanmış.
- [ ] Emoji yok; ikonlar yükleniyor.
- [ ] Türkçe diakritikler tam.
- [ ] Logo düz SVG; favicon/OG tamam.
- [ ] `lang="tr"`, alt metinler, etiketler, `aria-*` tamam.
- [ ] README ve tasarım dokümanı güncel.
- [ ] Yeniden denetim skoru ≥ 85/100.

---

## 20. Uygulama durumu (bu sürüm)

Uygulandı:

- Tek Bootstrap tabanı + `data-bs-theme` ile tutarlı açık/koyu tema.
- `assets/tokens.css` renk, yüzey, odak ve grafik token'ları.
- Public Sans + IBM Plex Mono tipografisi; tabular rakamlar.
- Düz SVG logo, favicon ve tema uyumlu logo varyantları.
- Masaüstü sidebar + mobil offcanvas navigasyon.
- Ana Sayfa, Fon Bulucu, Portföy ve Metodoloji sayfalarının yeni düzeni.
- Boş durum, yüklenme ve insancıl hata mesajları.
- Tema uyumlu Plotly şablonu; mix çizgisi ve grafik renkleri.
- `tr-TR` sayı/tarih biçimi, yüzde işaretleri, tablo vurguları.
- WCAG 2.2 AA otomatik denetimi: 4 sayfa × 2 tema × masaüstü/mobil = 0 ihlal.
- DatePicker için Türkçe hafta günleri, yıl etiketi ve odak hedefleri.
- `debug=False` varsayılanı; README ve `.gitignore` düzeltmeleri.
- Tablolarda tıklamalı ve klavyeyle sıralama; özet satırı sabit.
- 404 sayfası ve bilinmeyen rotalarda yönlendirme.
- 1200×630 OG görseli; sayfa bazlı başlık/açıklama/OG meta etiketleri.
- Logo `text` öğeleri Public Sans glyph path'lerine dönüştürüldü.
- Durum satırlarında gerçek veri tarihi (`Veri: GG.AA.YYYY`).

Bilinen ve sonraki tura bırakılanlar:

- CSV/PDF dışa aktarma ve rapor şablonları.
- Grafikler için ayrı “veriyi tablo olarak gör” görünümü.
- DatePicker Türkçe hafta günleri/yıl etiketi, Dash bileşenindeki locale sınırlaması nedeniyle küçük bir JS katmanıyla sağlanıyor.
