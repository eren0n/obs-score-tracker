# 🔧 Implementation Guide — YTÜ OBS Not Botu

Bu belge, `obs_checker.py` scriptinin iç mimarisini, çalışma mantığını ve bakım prosedürlerini açıklar. Projeye katkıda bulunacak geliştiriciler veya scripti kendi ihtiyaçlarına uyarlamak isteyenler için hazırlanmıştır.

---

## 📐 Sistem Mimarisi

Script, iki eş zamanlı iş parçacığı (thread) üzerine kurulmuştur:

```
┌─────────────────────────────────────────────────────────┐
│                      main_loop()                        │
│                                                         │
│   ┌──────────────────────────┐   ┌────────────────────┐ │
│   │  Ana Thread (while True) │   │  Daemon Thread     │ │
│   │                          │   │                    │ │
│   │  check_grades()          │   │  telegram_         │ │
│   │  └─ Her 10 dk'da bir     │   │  polling_thread()  │ │
│   │     OBS'ye gir           │   │  └─ Sürekli çalışır│ │
│   │     Notları karşılaştır  │   │     /ortalama      │ │
│   │     Bildirim gönder      │   │     komutunu dinler│ │
│   └──────────────────────────┘   └────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

- **Ana thread** (`check_grades`): Headless Edge açar, OBS'ye giriş yapar, not tablosunu okur, `last_grades.json` ile karşılaştırır ve fark varsa bildirim gönderir.
- **Daemon thread** (`telegram_polling_thread`): Telegram'dan gelen `/ortalama` komutunu long-polling yöntemiyle dinler. Komut alındığında `calculate_averages()` fonksiyonunu **yeni bir thread**'de başlatır (ana thread'i bloklamaz).

---

## 🔑 Kimlik Doğrulama & Captcha Akışı

YTÜ OBS girişi, standart bir kullanıcı adı/parola formunun yanı sıra **matematiksel bir captcha** içerir (örn. `12 + 7 = ?`).

### Çözüm Yaklaşımı (`solve_captcha`)

1. Selenium ile captcha görselini `screenshot()` metoduyla PNG olarak kaydedilir.
2. `ddddocr` kütüphanesi görseldeki metni OCR ile okur.
3. `re.findall(r'\d+', text)` ile iki sayı ayıklanır ve toplanır.
4. Sonuç form alanına girilir.

```python
# obs_checker.py — solve_captcha()
numbers = re.findall(r'\d+', text)
if len(numbers) >= 2:
    return str(int(numbers[0]) + int(numbers[1]))
```

> **Bakım notu:** OBS captcha formatı değişirse (örn. çarpma işlemi eklenirse) bu regex ve aritmetik mantığın güncellenmesi gerekir.

---

## 🗂️ Not Scraping Mantığı (`check_grades`)

### İframe Yapısı

OBS, not listesini doğrudan sayfada değil, iç içe geçmiş iframe'lerde sunar:

```
obs.yildiz.edu.tr (ana sayfa)
└── IFRAME1  ← Not listesi burada
    └── bailwal_overlay_frame  ← İstatistik modali burada (sadece /ortalama'da)
```

Kod önce `driver.switch_to.frame("IFRAME1")` ile not listesine geçer.

### Tablo Ayrıştırma

```python
# "Ders Adı" ve "Sınav Notları" başlıklarını içeren tablo bulunur
for table in tablolar:
    if 'Ders Adı' in table.text and 'Sınav Notları' in table.text:
        # Her satırda: tds[2] = Ders Adı, tds[4] = Sınav Notları
```

### Durum Karşılaştırması

- Mevcut notlar `last_grades.json` dosyasına liste olarak kaydedilir.
- Her çalışmada yeni liste eski listeyle karşılaştırılır.
- Yeni eklenen satırlar `yeni_notlar` listesine alınarak bildirim içeriği oluşturulur.

---

## 📊 Ortalama Hesaplama Mantığı (`calculate_averages`)

`/ortalama` komutu alındığında şu adımlar izlenir:

1. OBS'ye **görünür modda** (headless değil) giriş yapılır (modal iframe sorunu nedeniyle).
2. Not listesi sayfasına gidilir, her ders için `btnIstatistik` butonuna tıklanır.
3. Modal iframe'e (`bailwal_overlay_frame`) geçilir.
4. Modal metni BeautifulSoup ile ayrıştırılır; `(%DD)` formatındaki ağırlıklar regex ile çekilir:

```python
weights_found = re.findall(r'\(%(\d+)\)', modal_clean_text)
weights = [float(w) for w in weights_found if float(w) > 0]
```

5. Not listesindeki sınav notları ile bu ağırlıklar **sıra bazlı** eşleştirilir (isim eşleştirmesi yapılmaz, sıfır ağırlıklılar atlanır):

```python
for idx, (exam_name, score_str) in enumerate(parsed_grades):
    if idx < len(weights):
        etki = (score * weights[idx]) / 100.0
```

6. Her ders için toplam etki hesaplanır ve Telegram'a gönderilir.

> **Neden sıra bazlı eşleştirme?** Modal içindeki sınav adları OBS'nin dil/formatlama farkları nedeniyle not listesiyle birebir eşleşmeyebilir. Sıfır ağırlıklı satırlar (genellikle toplam satırı) filtrelenerek hata önlenir.

---

## 🔔 Bildirim Sistemi

### Telegram
- `requests.post` ile Telegram Bot API'ye mesaj gönderilir.
- Chat ID'ler `telegram_chat_id.txt` dosyasında saklanır.
- Dosya yoksa `getUpdates` API'si çağrılarak mevcut chat'lerden ID'ler toplanır.

### Windows Toast (`win10toast`)
- Sadece Windows 10/11'de çalışır.
- Non-blocking çalışması için `threaded=True` parametresi kullanılır.

---

## 🗃️ Dosya Yapısı

```
obs-not-botu/
├── obs_checker.py          # Ana script
├── requirements.txt        # Python bağımlılıkları
├── .env                    # Kimlik bilgileri (git'e eklenmez)
├── last_grades.json        # Son kaydedilen notlar (otomatik oluşur, git'e eklenmez)
├── telegram_chat_id.txt    # Telegram Chat ID'leri (otomatik oluşur, git'e eklenmez)
├── README.md               # Kullanım kılavuzu
├── IMPLEMENTATION_GUIDE.md # Bu dosya
└── LICENSE                 # MIT Lisansı
```

---

## 🔧 Bakım & Güncelleme Rehberi

OBS arayüzü değiştiğinde güncellenmesi gereken kritik noktalar:

| Bölüm | Dosya | Satır Aralığı | Açıklama |
|---|---|---|---|
| Giriş formu ID'leri | `obs_checker.py` | ~94–105 | `txtParamT01`, `txtParamT02`, `btnLogin`, `imgCaptchaImg` |
| Menü XPath'leri | `obs_checker.py` | ~107–113 | `Ders ve Dönem İşlemleri` ve `Not Listesi` menü linkleri |
| Not tablosu sütun indexleri | `obs_checker.py` | ~349–356 | `tds[2]` (Ders Adı), `tds[4]` (Sınav Notu) |
| İstatistik modal iframe adı | `obs_checker.py` | ~167 | `bailwal_overlay_frame` |
| Ağırlık regex pattern | `obs_checker.py` | ~180 | `\(%(\d+)\)` formatı |

---

## 🧪 Geliştirme Araçları

Repoda yer almayan (`.gitignore` ile dışlanmış) yardımcı geliştirme scriptleri:

| Dosya | Amaç |
|---|---|
| `dump_iframe.py` | IFRAME1 içeriğini HTML olarak diske yazar (debug) |
| `dump_modal.py` | İstatistik modalının HTML içeriğini yazar (debug) |
| `login_test.py` | Sadece giriş ve captcha akışını test eder |
| `test_istatistik.py` | Ortalama hesaplama mantığını izole test eder |
