# Fon Analiz Sistemi (FAS)

TEFAS üzerinden fon verisi çeken, risk-getiri metrikleri hesaplayan ve interaktif raporlar sunan bir web uygulaması.

## Hızlı Başlangıç

En son sürümü GitHub Releases sayfasından zip olarak indirin:
https://github.com/arca-san/fas/releases/latest

Zip'i bir klasöre çıkarın ve:

### Windows
```bash
run.bat
```

### Linux / macOS
```bash
chmod +x run.command
./run.command
```

İlk çalıştırmada `.venv` sanal ortamı otomatik oluşturulur ve bağımlılıklar yüklenir.
Başlangıçta yalnızca **yayınlanmış release'ler** kontrol edilir; yeni bir release
varsa uyarı ve güncelleme komutu gösterilir (master'daki her commit güncelleme sayılmaz).

Alternatif olarak git ile:
```bash
git clone https://github.com/arca-san/fas.git
cd fas
# Windows: run.bat   |   Linux/macOS: ./run.command
```

## Manuel Kurulum

Eğer otomatik scriptleri kullanmak istemezseniz:

```bash
python -m venv .venv

# Windows
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python index.py

# Linux / macOS
source .venv/bin/activate
pip install -r requirements.txt
python index.py
```

Uygulama başlatıldığında tarayıcınızda `http://127.0.0.1:8050` adresinden erişebilirsiniz.

## Proje Yapısı

```
fas/
├── app.py              # Dash uygulaması
├── index.py            # Uygulama kabuğu ve tema yönetimi
├── DESIGN.md           # Tasarım sistemi ve şartname
├── run.bat / run.command
├── assets/             # Token'lar, stil, tema JS, logo
├── config/             # Ayarlar, sabitler, logger
├── data/               # Veri çekme, temizleme, cache
│   └── fetchers/       # TEFAS API wrapper
├── core/               # Metrik hesaplamaları, modeller
├── components/         # Dash UI bileşenleri ve grafikler
└── pages/              # Ana Sayfa, Fon Bulucu, Portföy, Metodoloji
```

## Sürüm ve Release

- Sürüm numarası `VERSION` dosyasında tutulur.
- Yeni sürüm yayınlamak için: `VERSION` güncelleyin, `v*` formatında tag push edin
  (`git tag -a v0.1.1 -m "FAS v0.1.1" && git push origin v0.1.1`).
- GitHub Actions (`release.yml`) `VERSION` ile tag’i karşılaştırır ve release zip’ini otomatik yayınlar.
- Kullanıcılar yalnızca release yayınlandığında güncelleme uyarısı görür.
- `scripts/check_update.py` git çalışma ağacında güncellemeyi otomatik olarak
  `git pull --ff-only origin master` ile uygular; git yoksa ya da çekme
  başarısız olursa manuel komutu gösterir.

## Gereksinimler

- Python 3.10+
- pip

## Lisans

MIT
