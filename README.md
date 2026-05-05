# 🎓 YTÜ OBS Otomatik Not Kontrol & İstatistik Botu

<div align="center">

![Python](https://img.shields.io/badge/Python-3.8+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Selenium](https://img.shields.io/badge/Selenium-4.x-43B02A?style=for-the-badge&logo=selenium&logoColor=white)
![Telegram](https://img.shields.io/badge/Telegram-Bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-10%2F11-0078D6?style=for-the-badge&logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

**Yıldız Teknik Üniversitesi OBS'yi arka planda izler. Yeni not açıklandığında Telegram ve Windows bildirimiyle anında haber verir.**

🌐 **Dil / Language:** [🇹🇷 Türkçe](#-türkçe) · [🇬🇧 English](#-english)

</div>

---

# 🇹🇷 Türkçe

## ✨ Özellikler

| Özellik | Açıklama |
|---|---|
| 🤖 **Otomatik Captcha Çözücü** | Giriş ekranındaki toplama captcha'sını `ddddocr` ile otomatik çözer |
| 📱 **Telegram Bildirimi** | Yeni notları anında Telegram'a mesaj olarak iletir |
| 💻 **Windows Toast Bildirimi** | Arka planda çalışırken yeni not geldiğinde Windows 10/11 bildirimi gönderir |
| 📊 **Anlık Ortalama Hesaplama** | `/ortalama` komutuyla tüm derslerin ağırlıklı not ortalamasını hesaplar |
| 🔄 **Döngüsel Kontrol** | 10 dakikada bir OBS'yi arka planda sessizce denetler |
| 🛡️ **Akıllı Retry Mekanizması** | Yanlış captcha veya ağ hatalarında 10 kez otomatik yeniden dener |

## 🛠️ Kurulum

### Ön Gereksinimler

- Python 3.8+
- Microsoft Edge tarayıcı

### 1. Repoyu Klonlayın

```bash
git clone https://github.com/eren0n/obs-score-tracker.git
cd obs-score-tracker
```

### 2. Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

### 3. `.env` Dosyasını Oluşturun

```env
OBS_USERNAME=ogrenci_numaraniz
OBS_PASSWORD=obs_sifreniz
```

> ⚠️ `.env` dosyanızı asla Git'e eklemeyin. Bu dosya `.gitignore` tarafından zaten dışlanmaktadır.

### 4. Telegram Bot Kurulumu

1. Telegram'da **[@BotFather](https://t.me/BotFather)**'a giderek `/newbot` ile bot oluşturun.
2. Aldığınız API Token'ı `obs_checker.py` dosyasındaki `TELEGRAM_TOKEN` değişkenine yapıştırın.
3. Oluşturduğunuz bota `/start` yazın. Script, Chat ID'nizi otomatik algılar.

## 🚀 Kullanım

```bash
python obs_checker.py
```

- Mevcut notlarınız `last_grades.json` dosyasına kaydedilir.
- **Her 10 dakikada bir** OBS kontrol edilir; değişiklik tespit edilirse bildirim gönderilir.
- Telegram botuna `/ortalama` yazarak güncel ağırlıklı not ortalamanızı alabilirsiniz.

### Telegram Komutları

| Komut | Açıklama |
|---|---|
| `/ortalama` | Tüm ders notlarının ağırlıklı ortalamasını hesaplar ve gönderir |

## ⚠️ Önemli Notlar

- Bu proje **tamamen kişisel kullanım ve eğitim amaçlıdır**. Kontrol aralığını 10 dakikanın altına düşürmeyiniz.
- YTÜ OBS arayüzünde HTML/XPath yapısı değişirse botun elementleri bulamayabileceğini göz önünde bulundurunuz. Bakım için [`IMPLEMENTATION_GUIDE.md`](IMPLEMENTATION_GUIDE.md) dosyasına bakınız.
- Script yalnızca **Windows** ortamında çalışır.

## 🤝 Katkıda Bulunma

1. Repoyu forklayın
2. Feature branch oluşturun (`git checkout -b feature/yeni-ozellik`)
3. Commit edin (`git commit -m 'feat: Yeni özellik eklendi'`)
4. Pushlayın (`git push origin feature/yeni-ozellik`)
5. Pull Request açın

---

# 🇬🇧 English

## ✨ Features

| Feature | Description |
|---|---|
| 🤖 **Automatic Captcha Solver** | Solves the arithmetic captcha on the login page using `ddddocr` OCR |
| 📱 **Telegram Notifications** | Instantly sends newly announced grades to your Telegram account |
| 💻 **Windows Toast Notifications** | Displays a Windows 10/11 notification when a new grade appears |
| 📊 **Live GPA Calculation** | Calculates the weighted average of all your courses on demand via `/ortalama` |
| 🔄 **Periodic Monitoring** | Silently checks OBS every 10 minutes in the background |
| 🛡️ **Smart Retry Logic** | Automatically retries up to 10 times on captcha or network failures |

## 🛠️ Installation

### Prerequisites

- Python 3.8+
- Microsoft Edge browser

### 1. Clone the Repository

```bash
git clone https://github.com/eren0n/obs-score-tracker.git
cd obs-score-tracker
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Create a `.env` File

```env
OBS_USERNAME=your_student_id
OBS_PASSWORD=your_obs_password
```

> ⚠️ Never commit your `.env` file. It is already excluded by `.gitignore`.

### 4. Set Up the Telegram Bot

1. Open Telegram and message **[@BotFather](https://t.me/BotFather)**, then use `/newbot` to create a bot.
2. Paste the provided HTTP API Token into the `TELEGRAM_TOKEN` variable in `obs_checker.py`.
3. Send `/start` to your new bot. The script will automatically detect your Chat ID on first run.

## 🚀 Usage

```bash
python obs_checker.py
```

- Your current grades are saved to `last_grades.json` on first run.
- OBS is checked **every 10 minutes**; you receive a notification if anything changes.
- Send `/ortalama` to your Telegram bot to get the weighted average of all your courses.

### Telegram Commands

| Command | Description |
|---|---|
| `/ortalama` | Calculates and sends the weighted grade average for all courses |

## ⚠️ Important Notes

- This project is intended **solely for personal and educational use**. Please do not reduce the check interval below 10 minutes.
- If YTU OBS updates its HTML/XPath structure, the bot may fail to locate elements. Refer to [`IMPLEMENTATION_GUIDE.md`](IMPLEMENTATION_GUIDE.md) for a maintenance guide.
- The script runs on **Windows only** due to the `win10toast` dependency.

## 🏗️ Architecture

For a detailed technical breakdown, see [`IMPLEMENTATION_GUIDE.md`](IMPLEMENTATION_GUIDE.md).

```
obs_checker.py
├── main_loop()               → Main loop (calls check_grades every 10 min)
├── check_grades()            → Headless Edge login, grade comparison, notification
├── calculate_averages()      → Weighted average calculation per course
├── telegram_polling_thread() → Listens for Telegram commands in background
└── solve_captcha()           → Solves the arithmetic captcha via ddddocr
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Commit your changes (`git commit -m 'feat: Add new feature'`)
4. Push to the branch (`git push origin feature/new-feature`)
5. Open a Pull Request

---

## 📄 License / Lisans

This project is licensed under the [MIT License](LICENSE).
Bu proje [MIT Lisansı](LICENSE) altında lisanslanmıştır.
