# 🔧 Implementation Guide — YTÜ OBS Not Botu

🌐 **Dil / Language:** [🇹🇷 Türkçe](#-türkçe) · [🇬🇧 English](#-english)

---

# 🇹🇷 Türkçe

Bu belge, `obs_checker.py` scriptinin iç mimarisini, çalışma mantığını ve bakım prosedürlerini açıklar. Projeye katkıda bulunacak geliştiriciler veya scripti kendi ihtiyaçlarına uyarlamak isteyenler için hazırlanmıştır.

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

1. Selenium ile captcha görseli `screenshot()` metoduyla PNG olarak kaydedilir.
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
obs-score-tracker/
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

---

# 🇬🇧 English

This document explains the internal architecture, operational logic, and maintenance procedures of `obs_checker.py`. It is intended for developers who want to contribute to the project or adapt it to their own needs.

## 📐 System Architecture

The script is built on two concurrent threads:

```
┌─────────────────────────────────────────────────────────┐
│                      main_loop()                        │
│                                                         │
│   ┌──────────────────────────┐   ┌────────────────────┐ │
│   │  Main Thread (while True)│   │  Daemon Thread     │ │
│   │                          │   │                    │ │
│   │  check_grades()          │   │  telegram_         │ │
│   │  └─ Every 10 minutes:    │   │  polling_thread()  │ │
│   │     Login to OBS         │   │  └─ Runs forever   │ │
│   │     Compare grades       │   │     Listens for    │ │
│   │     Send notification    │   │     /ortalama cmd  │ │
│   └──────────────────────────┘   └────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

- **Main thread** (`check_grades`): Opens a headless Edge instance, logs into OBS, reads the grade table, compares it against `last_grades.json`, and sends a notification if any change is detected.
- **Daemon thread** (`telegram_polling_thread`): Listens for the `/ortalama` command via Telegram long-polling. When received, it spawns `calculate_averages()` in a **new thread** so it does not block the main loop.

---

## 🔑 Authentication & Captcha Flow

YTU OBS login includes a **mathematical captcha** in addition to the standard username/password form (e.g. `12 + 7 = ?`).

### Solution Approach (`solve_captcha`)

1. Selenium captures the captcha image via `screenshot()` and saves it as a PNG.
2. `ddddocr` reads the text in the image using OCR.
3. Two numbers are extracted with `re.findall(r'\d+', text)` and summed.
4. The result is entered into the captcha field.

```python
# obs_checker.py — solve_captcha()
numbers = re.findall(r'\d+', text)
if len(numbers) >= 2:
    return str(int(numbers[0]) + int(numbers[1]))
```

> **Maintenance note:** If the captcha format changes (e.g. multiplication is introduced), this regex and arithmetic logic must be updated.

---

## 🗂️ Grade Scraping Logic (`check_grades`)

### Iframe Structure

OBS serves the grade list inside nested iframes rather than directly in the page:

```
obs.yildiz.edu.tr (main page)
└── IFRAME1  ← Grade list lives here
    └── bailwal_overlay_frame  ← Statistics modal lives here (/ortalama only)
```

The code first switches context with `driver.switch_to.frame("IFRAME1")` to reach the grade list.

### Table Parsing

```python
# Find the table that contains both "Ders Adı" and "Sınav Notları" headers
for table in tablolar:
    if 'Ders Adı' in table.text and 'Sınav Notları' in table.text:
        # Each row: tds[2] = Course Name, tds[4] = Exam Grades
```

### State Comparison

- The current grade list is saved as a JSON array in `last_grades.json`.
- On every run, the freshly scraped list is compared against the saved one.
- Lines that appear only in the new list are extracted as `yeni_notlar` and included in the notification message.

---

## 📊 Average Calculation Logic (`calculate_averages`)

When the `/ortalama` command is received, the following steps are executed:

1. OBS is opened in **visible mode** (not headless) due to a modal iframe rendering issue.
2. The grade list page is navigated to, and `btnIstatistik` is clicked for each course.
3. The driver switches into the statistics modal iframe (`bailwal_overlay_frame`).
4. The modal HTML is parsed with BeautifulSoup; weights in `(%DD)` format are extracted via regex:

```python
weights_found = re.findall(r'\(%(\d+)\)', modal_clean_text)
weights = [float(w) for w in weights_found if float(w) > 0]
```

5. Exam scores from the grade list are matched to these weights **by position** (no name matching — zero-weight rows are skipped):

```python
for idx, (exam_name, score_str) in enumerate(parsed_grades):
    if idx < len(weights):
        etki = (score * weights[idx]) / 100.0
```

6. The total weighted contribution is calculated per course and sent via Telegram.

> **Why position-based matching?** Exam names in the modal may not exactly match those in the grade list due to OBS language/formatting differences. Filtering out zero-weight rows (typically the "total" row) prevents misalignment errors.

---

## 🔔 Notification System

### Telegram
- Messages are sent via `requests.post` to the Telegram Bot API.
- Chat IDs are stored in `telegram_chat_id.txt`.
- If the file doesn't exist, the `getUpdates` API is called to collect IDs from recent chats.

### Windows Toast (`win10toast`)
- Works on Windows 10/11 only.
- Uses `threaded=True` to display notifications without blocking the main thread.

---

## 🗃️ File Structure

```
obs-score-tracker/
├── obs_checker.py          # Main script
├── requirements.txt        # Python dependencies
├── .env                    # Credentials (excluded from git)
├── last_grades.json        # Last saved grades (auto-created, excluded from git)
├── telegram_chat_id.txt    # Telegram Chat IDs (auto-created, excluded from git)
├── README.md               # User guide
├── IMPLEMENTATION_GUIDE.md # This file
└── LICENSE                 # MIT License
```

---

## 🔧 Maintenance & Update Guide

Critical locations to update when the OBS interface changes:

| Section | File | Line Range | Description |
|---|---|---|---|
| Login form IDs | `obs_checker.py` | ~94–105 | `txtParamT01`, `txtParamT02`, `btnLogin`, `imgCaptchaImg` |
| Menu XPaths | `obs_checker.py` | ~107–113 | `Ders ve Dönem İşlemleri` and `Not Listesi` menu links |
| Grade table column indices | `obs_checker.py` | ~349–356 | `tds[2]` (Course Name), `tds[4]` (Exam Grade) |
| Statistics modal iframe name | `obs_checker.py` | ~167 | `bailwal_overlay_frame` |
| Weight regex pattern | `obs_checker.py` | ~180 | `\(%(\d+)\)` format |

---

## 🧪 Development Tools

The following helper scripts are excluded via `.gitignore` and not included in the repository:

| File | Purpose |
|---|---|
| `dump_iframe.py` | Saves the IFRAME1 content as HTML to disk (debug) |
| `dump_modal.py` | Saves the statistics modal HTML to disk (debug) |
| `login_test.py` | Tests only the login and captcha flow in isolation |
| `test_istatistik.py` | Tests the average calculation logic in isolation |
