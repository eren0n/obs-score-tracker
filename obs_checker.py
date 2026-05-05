import os
import time
import re
import json
import requests
import threading
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import ddddocr
from win10toast import ToastNotifier

load_dotenv()
OBS_USERNAME = os.getenv("OBS_USERNAME")
OBS_PASSWORD = os.getenv("OBS_PASSWORD")
GRADES_FILE = "last_grades.json"
CHAT_ID_FILE = "telegram_chat_id.txt"
TELEGRAM_TOKEN = "telegramtoken"

toaster = ToastNotifier()

def get_telegram_chat_ids():
    chat_ids = set()
    if os.path.exists(CHAT_ID_FILE):
        with open(CHAT_ID_FILE, "r") as f:
            for line in f:
                cid = line.strip()
                if cid:
                    chat_ids.add(cid)
            
    if not chat_ids:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getUpdates"
        try:
            response = requests.get(url).json()
            if response.get("ok") and len(response["result"]) > 0:
                for update in response["result"]:
                    if "message" in update and "chat" in update["message"]:
                        chat_ids.add(str(update["message"]["chat"]["id"]))
                        
                with open(CHAT_ID_FILE, "w") as f:
                    for cid in chat_ids:
                        f.write(cid + "\n")
        except:
            pass
            
    return list(chat_ids)

def send_telegram_message(message):
    chat_ids = get_telegram_chat_ids()
    if chat_ids:
        for chat_id in chat_ids:
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
            payload = {"chat_id": chat_id, "text": message}
            try:
                requests.post(url, json=payload)
            except Exception as e:
                print(f"Telegram mesajı gönderilirken hata (ID: {chat_id}): {e}")
    else:
        print("\n[!] TELEGRAM UYARISI: Chat ID bulunamadı!")
        print("Lütfen Telegram'a girip botunuza 'Merhaba' veya '/start' yazın, böylece sizi tanıyabilir!")

def solve_captcha(image_path):
    with open(image_path, 'rb') as f:
        img_bytes = f.read()
    ocr = ddddocr.DdddOcr(show_ad=False)
    text = ocr.classification(img_bytes)
    
    numbers = re.findall(r'\d+', text)
    if len(numbers) >= 2:
        num1 = int(numbers[0])
        num2 = int(numbers[1])
        return str(num1 + num2)
    return ""

def calculate_averages(requester_name):
    max_retries = 10
    driver = None
    for attempt in range(1, max_retries + 1):
        print(f"\n[{time.strftime('%H:%M:%S')}] {requester_name} için ortalama hesaplaması başlatılıyor... (Deneme {attempt}/{max_retries})")
        options = Options()
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--ignore-certificate-errors')
        # options.add_argument('--headless') 

        driver = webdriver.Edge(options=options)
        wait = WebDriverWait(driver, 10)
        
        try:
            driver.get("https://obs.yildiz.edu.tr/oibs/std/login.aspx")
            wait.until(EC.presence_of_element_located((By.ID, "txtParamT01"))).send_keys(OBS_USERNAME)
            password_input = driver.find_element(By.ID, "txtParamT02")
            driver.execute_script("arguments[0].removeAttribute('readonly')", password_input)
            password_input.send_keys(OBS_PASSWORD)
            
            driver.find_element(By.ID, "imgCaptchaImg").screenshot("captcha_avg.png")
            captcha_result = solve_captcha("captcha_avg.png")
            if captcha_result:
                driver.find_element(By.ID, "txtSecCode").send_keys(captcha_result)
            
            time.sleep(1)
            driver.find_element(By.ID, "btnLogin").click()
            
            ders_menu = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.XPATH, "//a[.//p[contains(text(), 'Ders ve Dönem İşlemleri') or contains(text(), 'Ders Ve Dönem İşlemleri')]]")))
            driver.maximize_window()
            driver.execute_script("arguments[0].click();", ders_menu)
            time.sleep(1)
            
            not_listesi_menu = wait.until(EC.presence_of_element_located((By.XPATH, "//a[.//p[contains(text(), 'Not Listesi') or contains(text(), 'Not Durum Belgesi')]]")))
            driver.execute_script("arguments[0].click();", not_listesi_menu)
            
            time.sleep(3)
            driver.switch_to.frame("IFRAME1")
            
            try:
                anket_btn = WebDriverWait(driver, 3).until(EC.presence_of_element_located((By.ID, "btnAnketiGec")))
                driver.execute_script("arguments[0].click();", anket_btn)
                time.sleep(2)
            except:
                pass
                
            buttons = driver.find_elements(By.XPATH, "//a[contains(@id, 'btnIstatistik')]")
            course_count = len(buttons)
            
            course_stats_msgs = []
            
            for i in range(course_count):
                buttons = driver.find_elements(By.XPATH, "//a[contains(@id, 'btnIstatistik')]")
                if i >= len(buttons):
                    break
                
                btn = buttons[i]
                
                # Dersi ve notu doğrudan butonun bulunduğu satırdan (tr) çekiyoruz! (Kayma/Eşleşmeme hatasını çözer)
                try:
                    tr = btn.find_element(By.XPATH, "./ancestor::tr[1]")
                    tds = tr.find_elements(By.TAG_NAME, "td")
                    if len(tds) >= 5:
                        ders_adi = tds[2].text.strip()
                        notlar_str = tds[4].text.strip().replace('\n', ' ')
                    else:
                        ders_adi = f"Ders {i+1}"
                        notlar_str = ""
                except:
                    ders_adi = f"Ders {i+1}"
                    notlar_str = ""
                    
                if not notlar_str or notlar_str.lower() == "açıklanmadı":
                    course_stats_msgs.append(f"📚 {ders_adi}\n↳ Not Açıklanmadı.")
                    continue
                    
                parsed_grades = re.findall(r'([a-zA-ZğüşıöçĞÜŞİÖÇ\s\d]+?)\s*:\s*(\d+)', notlar_str)
                
                if not parsed_grades:
                    course_stats_msgs.append(f"📚 {ders_adi}\n↳ Notlar okunamadı: {notlar_str}")
                    continue

                print(f"İstatistiklere bakılıyor: {ders_adi} ({notlar_str})")
                driver.execute_script("arguments[0].click();", btn)
                time.sleep(4)
                
                # İç iframe'e geçiş (Modalın asıl içeriği burada)
                try:
                    inner_iframe = driver.find_element(By.XPATH, "//iframe[contains(@id, 'bailwal_overlay_frame') or contains(@name, 'bailwal_overlay_frame')]")
                    driver.switch_to.frame(inner_iframe)
                except Exception as e:
                    pass # Eğer bulunamazsa IFRAME1'de devam et (belki sistem değişmiştir)
                
                modal_text = driver.page_source
                soup_modal = BeautifulSoup(modal_text, 'html.parser')
                modal_clean_text = soup_modal.get_text(separator=' ', strip=True)
                
                ders_toplam_etki = 0.0
                detaylar = []
                
                # İsimlere bakılmaksızın sırayla modal içerisindeki yüzdelikleri çekiyoruz. (Sıfır olanları eliyoruz)
                weights_found = re.findall(r'\(\%(\d+)\)', modal_clean_text)
                weights = [float(w) for w in weights_found if float(w) > 0]
                
                for idx, (exam_name, score_str) in enumerate(parsed_grades):
                    exam_name = exam_name.strip()
                    score = float(score_str)
                    
                    if idx < len(weights):
                        weight = weights[idx]
                        etki = (score * weight) / 100.0
                        ders_toplam_etki += etki
                        detaylar.append(f"  - {exam_name}: {int(score)} (Ağırlık: %{int(weight)} ➞ Etki: +{etki:.2f})")
                    else:
                        detaylar.append(f"  - {exam_name}: {int(score)} (Sıradaki ağırlık modalda bulunamadı!)")
                        
                msg = f"📚 {ders_adi}\n" + "\n".join(detaylar)
                msg += f"\n↳ Dersin Şu Anki Ortalaması: {ders_toplam_etki:.2f}"
                course_stats_msgs.append(msg)
                    
                # İçeriği okuduktan sonra kapatmak için IFRAME1'e geri dönüyoruz
                driver.switch_to.default_content()
                driver.switch_to.frame("IFRAME1")
                
                try:
                    close_btn = driver.find_element(By.XPATH, "//*[contains(@class, 'close') or contains(@id, 'close') or contains(text(), 'Kapat') or contains(text(), 'KAPAT')]")
                    driver.execute_script("arguments[0].click();", close_btn)
                    time.sleep(1)
                except:
                    try:
                        driver.switch_to.default_content()
                        close_btn = driver.find_element(By.XPATH, "//*[contains(@class, 'close') or contains(@id, 'close') or contains(text(), 'Kapat') or contains(text(), 'KAPAT')]")
                        driver.execute_script("arguments[0].click();", close_btn)
                        time.sleep(1)
                        driver.switch_to.frame("IFRAME1")
                    except:
                        print("Kapat butonu bulunamadı, sayfa yenileniyor...")
                        driver.refresh()
                        time.sleep(3)
                        driver.switch_to.frame("IFRAME1")
                        try:
                            anket_btn = WebDriverWait(driver, 3).until(EC.presence_of_element_located((By.ID, "btnAnketiGec")))
                            driver.execute_script("arguments[0].click();", anket_btn)
                            time.sleep(2)
                        except:
                            pass
                            
            mesaj = f"👤 {requester_name} isteği üzerine ders bazında ortalamalar:\n\n"
            mesaj += "\n\n".join(course_stats_msgs)
            
            send_telegram_message(mesaj)
            print(f"[{time.strftime('%H:%M:%S')}] Ortalama hesaplaması bitti ve Telegram'a gönderildi.")
            if driver:
                driver.quit()
            return # Başarılı olduysa fonksiyondan çık
            
        except Exception as e:
            print(f"Deneme {attempt} başarısız:", e)
            if driver:
                driver.quit()
            if attempt == max_retries:
                send_telegram_message(f"👤 {requester_name} isteği üzerine ortalama hesaplanırken bir hata oluştu veya sistem meşgul. Lütfen daha sonra tekrar deneyin.")

def telegram_polling_thread():
    last_update_id = 0
    while True:
        try:
            url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/getUpdates"
            params = {"offset": last_update_id, "timeout": 10}
            response = requests.get(url, params=params, timeout=15).json()
            if response.get("ok") and response["result"]:
                for update in response["result"]:
                    last_update_id = update["update_id"] + 1
                    if "message" in update and "text" in update["message"]:
                        text = update["message"]["text"]
                        chat_id = str(update["message"]["chat"]["id"])
                        
                        chat_ids = set()
                        if os.path.exists(CHAT_ID_FILE):
                            with open(CHAT_ID_FILE, "r") as f:
                                for line in f:
                                    if line.strip(): chat_ids.add(line.strip())
                        if chat_id not in chat_ids:
                            with open(CHAT_ID_FILE, "a") as f:
                                f.write(chat_id + "\n")
                                
                        if text.startswith("/ortalama"):
                            first_name = update["message"]["from"].get("first_name", "Kullanıcı")
                            last_name = update["message"]["from"].get("last_name", "")
                            full_name = f"{first_name} {last_name}".strip()
                            if not full_name:
                                full_name = "Kullanıcı"
                            print(f"\n[Telegram] {full_name} kullanıcısından /ortalama komutu alındı. İşlem başlatılıyor...")
                            send_telegram_message(f"👤 {full_name} isteği üzerine ortalama hesaplanıyor. Lütfen bekleyin...")
                            threading.Thread(target=calculate_averages, args=(full_name,)).start()
        except Exception:
            pass
        time.sleep(2)

def check_grades():
    max_retries = 10
    
    for attempt in range(1, max_retries + 1):
        print(f"\n[{time.strftime('%H:%M:%S')}] OBS kontrolü başlatılıyor... (Deneme: {attempt}/{max_retries})")
        options = Options()
        options.add_argument('--window-size=1920,1080')
        options.add_argument('--ignore-certificate-errors')
        options.add_argument('--headless') 

        driver = webdriver.Edge(options=options)
        wait = WebDriverWait(driver, 10)
        
        try:
            driver.get("https://obs.yildiz.edu.tr/oibs/std/login.aspx")
            
            wait.until(EC.presence_of_element_located((By.ID, "txtParamT01"))).send_keys(OBS_USERNAME)
            password_input = driver.find_element(By.ID, "txtParamT02")
            driver.execute_script("arguments[0].removeAttribute('readonly')", password_input)
            password_input.send_keys(OBS_PASSWORD)
            
            driver.find_element(By.ID, "imgCaptchaImg").screenshot("captcha_ocr_test.png")
            captcha_result = solve_captcha("captcha_ocr_test.png")
            if captcha_result:
                driver.find_element(By.ID, "txtSecCode").send_keys(captcha_result)
            
            time.sleep(1)
            driver.find_element(By.ID, "btnLogin").click()
            print("Giriş yapıldı, ana sayfa bekleniyor...")
            
            ders_menu_xpath = "//a[.//p[contains(text(), 'Ders ve Dönem İşlemleri') or contains(text(), 'Ders Ve Dönem İşlemleri')]]"
            ders_menu = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.XPATH, ders_menu_xpath)))
            
            print("=> Captcha doğrulandı! Sisteme başarıyla girildi.")
            driver.maximize_window()
            driver.execute_script("arguments[0].click();", ders_menu)
            time.sleep(1) 
            
            not_listesi_xpath = "//a[.//p[contains(text(), 'Not Listesi') or contains(text(), 'Not Durum Belgesi')]]"
            not_listesi_menu = wait.until(EC.presence_of_element_located((By.XPATH, not_listesi_xpath)))
            driver.execute_script("arguments[0].click();", not_listesi_menu)
            
            print("Not listesi yüklendi. Sistemi İframe içerisine alıyorum...")
            time.sleep(3)
            
            try:
                driver.switch_to.frame("IFRAME1")
                print("İçeriğe (IFRAME1) başarıyla girildi!")
            except Exception as e:
                print("İframe'e geçilemedi, tablo bulunamayabilir:", e)
                
            print("Ekranda 'btnAnketiGec' (Anket Butonu) aranıyor...")
            try:
                anket_btn = WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "btnAnketiGec")))
                driver.execute_script("arguments[0].click();", anket_btn)
                print("=> 'Anketi Sonra Cevapla' (btnAnketiGec) butonuna basıldı! Notlar yükleniyor...")
                time.sleep(2)
            except:
                print("=> Buton bulunamadı (Anketiniz yok veya tıklandı). Notlar çekilmeye çalışılıyor...")
                
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            tablolar = soup.find_all('table')
            current_grades = []
            
            for table in tablolar:
                if 'Ders Adı' in table.text and 'Sınav Notları' in table.text:
                    satirlar = table.find_all('tr')
                    for satir in satirlar:
                        hucreler = satir.find_all(['td', 'th'])
                        hucre_metinleri = [h.text.strip().replace('\n', ' ') for h in hucreler]
                        
                        if len(hucre_metinleri) >= 5 and "Ders Adı" not in hucre_metinleri[2]:
                            ders_adi = hucre_metinleri[2]
                            sinav_notu = hucre_metinleri[4]
                            
                            if not sinav_notu:
                                sinav_notu = "Açıklanmadı"
                                
                            current_grades.append(f"{ders_adi} : {sinav_notu}")
                    break
                    
            if not current_grades:
                print("Sayfada uygun bir not tablosu bulunamadı. Lütfen notlar sayfasında tablo olduğundan emin olun.")
                if driver:
                    driver.quit()
                return

            print("\n=== MEVCUT NOT LİSTENİZ ===\n")
            for not_satiri in current_grades:
                print(not_satiri)
            
            if os.path.exists(GRADES_FILE):
                with open(GRADES_FILE, "r", encoding="utf-8") as f:
                    try:
                        old_grades = json.load(f)
                    except:
                        old_grades = []
                    
                if current_grades != old_grades:
                    print("\nYENİ BİR NOT VEYA DEĞİŞİKLİK TESPİT EDİLDİ!")
                    
                    yeni_notlar = [not_str for not_str in current_grades if not_str not in old_grades]
                    if yeni_notlar:
                        mesaj_icerigi = "🚨 YENİ NOT AÇIKLANDI! 🚨\n\n" + "\n".join(yeni_notlar)
                    else:
                        mesaj_icerigi = "🚨 Not listenizde bir değişiklik tespit edildi. Lütfen OBS'yi kontrol edin."
                    
                    send_telegram_message(mesaj_icerigi)
                    
                    toaster.show_toast(
                        "OBS Bildirimi - Yıldız Teknik",
                        "AÇIKLANAN YENİ NOTLAR VAR!",
                        duration=10,
                        threaded=True
                    )
                else:
                    print("\nDeğişiklik yok. Notlarınız aynı.")
            else:
                print("\nİlk çalıştırma olduğu için mevcut notlar sisteme kaydedildi.")
                ilk_mesaj = "✅ OBS Not Bildirim Botu başarıyla aktif edildi!\nŞu anki not listesi sisteme işlendi. Bir not açıklandığında direkt buraya düşecek."
                send_telegram_message(ilk_mesaj)
                toaster.show_toast(
                    "OBS Bildirimi Başladı",
                    "Sistem çalışıyor. Yeni bir not girilirse haber verilecek.",
                    duration=5,
                    threaded=True
                )
                
            with open(GRADES_FILE, "w", encoding="utf-8") as f:
                json.dump(current_grades, f, ensure_ascii=False, indent=4)
                
            if driver:
                driver.quit()
            return
            
        except Exception as e:
            print(f"\n[!] Giriş başarısız oldu veya Captcha yanlış girildi.")
            print("Eski tarayıcı kapatılıp tekrar deneniyor...\n")
            if driver:
                driver.quit()
            time.sleep(2)
            
    print(f"\n[!] Üst üste {max_retries} kez giriş yapılamadı! (Sistemde genel bir sorun olabilir)")
    send_telegram_message(f"⚠️ DİKKAT: OBS sistemine arka arkaya {max_retries} kez giriş yapılamadı. 10 dakika sonra tekrar denenecek.")

def main_loop():
    if not OBS_USERNAME or not OBS_PASSWORD:
        print("Lütfen .env dosyasındaki OBS_USERNAME ve OBS_PASSWORD değerlerini doldurun.")
        return
        
    print("OBS Otomatik Not Kontrolcüsü Başlatıldı!")
    print("Her 10 dakikada bir kontrol edilecek...")
    
    polling_thread = threading.Thread(target=telegram_polling_thread, daemon=True)
    polling_thread.start()
    
    while True:
        try:
            check_grades()
            print(f"Bir sonraki kontrol 10 dakika sonra yapılacak... Lütfen bu ekranı kapatmayın.")
            time.sleep(600)  # 600 saniye = 10 Dakika
        except KeyboardInterrupt:
            print("Program kapatılıyor...")
            break
        except Exception as e:
            print("Döngü hatası:", e)
            time.sleep(60)

if __name__ == "__main__":
    main_loop()
