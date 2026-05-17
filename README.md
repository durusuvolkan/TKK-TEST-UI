# DACO UI — Taktik Kontrol Kolu (TKK) Test Yazılımı

DACO UI, **Taktik Kontrol Kolu (TKK)** donanımlarının işlevsel testlerini gerçekleştirmek, analog/dijital sensör verilerini doğrulamak ve kalibrasyon süreçlerini yönetmek amacıyla geliştirilmiş, **Python & PySide6 (Qt)** tabanlı yeni nesil, yüksek performanslı bir masaüstü test arayüzüdür.

Eski tek formlu C# WinForms mimarisinin yerine; modern, asenkron, iş parçacığı (multi-threaded) güvenliğine sahip, genişletilebilir ve üst düzey görsel deneyim sunan bir mimariyle sıfırdan inşa edilmiştir.

---

## 📸 Arayüz Görselleri

Uygulama, göz yormayan ve endüstriyel standartlara uygun estetik bir tasarıma sahiptir. Dahili tema yöneticisi sayesinde kullanıcılar tek bir tıklama ile **Koyu Tema** ve **Açık Tema** arasında dinamik geçiş yapabilirler.

### 🌑 Koyu Tema (Dark Mode)
Uygulamanın varsayılan modern, yüksek kontrastlı ve karanlık ortamlarda gözü yormayan arayüz tasarımı:
![DACO UI Koyu Tema](assets/screenshots/darkUI.png)

### ☀️ Açık Tema (Light Mode)
Aydınlık ortamlarda ve yüksek ışıklı laboratuvar koşullarında rahat okuma sağlayan açık renkli arayüz tasarımı:
![DACO UI Açık Tema](assets/screenshots/lightUI.png)

---

## 🚀 Temel Özellikler

- **Asenkron ve Blokajsız Haberleşme (Multi-threaded):** Seri port (`pyserial`) ve CAN veriyolu okuma işlemleri, ana UI (arayüz) iş parçacığını dondurmamak için arka planda çalışan bağımsız `QThread` işçileri (`SerialWorker` & `CanWorker`) ile yürütülür.
- **Dinamik Joystick İzleyici (Radar Görünümü):** X ve Y eksenlerinden gelen koordinatları gerçek zamanlı olarak dairesel bir radar grafiği üzerinde gösterir. Joystick'in hareket geçmişini (kuyruk/trail efekti) çizerek sapmaları ve mekanik kararlılığı izlemeyi kolaylaştırır.
- **Fiziksel Switch ve Buton Simülatörü:** TKK üzerindeki yönlü switchlerin (SW3, SW4, SW5), tetik mekanizmasının (SW1) ve diğer butonların (SW2, SW6, SW7) fiziksel yönelimlerini gerçek zamanlı grafiksel animasyonlarla simüle eder.
- **32 Kanallı Dijital Giriş Kontrol Listesi:** Donanımdan okunan dijital giriş pinlerinin durumunu 32'li LED panel yapısında anlık gösterir. Operatörler test ettikleri butonları yanlarındaki "Tamam" (OK) onay kutularıyla işaretleyerek sistematik test protokolleri uygulayabilirler.
- **Gelişmiş Kalibrasyon Sihirbazı:** TKK joystick'inin ham ADC değerlerini kalibre etmek için adım adım yönlendirmeli bir arayüz sunar. Eksenlerin minimum, merkez ve maksimum sınırlarını belirler ve hesaplanan kalibrasyon verilerini cihaz flash hafızasına asenkron yazdırır.
- **Gerçek Zamanlı Veri Kaydı (CSV):** Alınan tüm durum verilerini, milisaniye hassasiyetli zaman damgalarıyla (`recordings/` dizini altına) anlık olarak CSV formatında kayıt altına alır.
- **Haberleşme İstatistikleri ve Ham Veri İzleme:** Saniyede gelen paket sayısı (PPS), toplam paket miktarı, olası parser/checksum hataları ve en son alınan 10-baytlık ham veri paketinin hex formatındaki anlık görüntüsü durum çubuğunda (StatusBar) gösterilir.
- **Çerçevesiz Premium Pencere Tasarımı (Frameless Window):** Özel başlık çubuğu (Custom Title Bar) ile pencerelerin taşınması, boyutlandırılması ve kontrolü modern işletim sistemi standartlarında, göze hitap eden micro-animasyonlarla sağlanmıştır.

---

## 🛠️ Proje Mimarisi ve Dosya Yapısı

Proje, katmanlı mimari (Separation of Concerns) prensiplerine göre yapılandırılmıştır. Seri haberleşme protokolü, iş mantığı (services), veri modelleri (models) ve görsel bileşenler (ui) tamamen birbirinden izole edilmiştir.

```text
DACO_UI/
├── assets/                    # Uygulama kaynakları (ikonlar, logolar, QSS stilleri)
│   ├── screenshots/           # Arayüz ekran görüntüleri (Dark/Light)
│   ├── style.qss              # Koyu tema QSS stil şablonu
│   └── style_light.qss        # Açık tema QSS stil şablonu
├── config.json                # Haberleşme, grafik ve kayıt parametreleri
├── main.py                    # Uygulama giriş noktası (QApplication başlatıcı)
├── pyproject.toml             # Python bağımlılık ve paket yönetim dosyası
├── daco_ui/                   # Çekirdek Python paketi
│   ├── protocol/              # STM32 serial/CAN haberleşme protokol tanımları
│   │   ├── checksum.py        # Checksum (hata kontrolü) hesaplayıcı
│   │   ├── constants.py       # Protokol sabitleri ve bit maskeleri
│   │   ├── frames.py          # Status (Durum) ve Command (Komut) veri sınıfları
│   │   └── parser.py          # Gelen byte akışını anlamlandıran ayrıştırıcı
│   ├── serial_io/             # Seri port arayüzü ve asenkron QThread işçisi
│   ├── can_io/                # CAN Bus arayüzü ve asenkron CAN işçisi
│   └── services/              # Kalibrasyon ve cihaz yönetim servisleri
├── ui/                        # Görsel bileşenler katmanı (PySide6)
│   ├── main_window.py         # Ana ekran koordinatörü ve dashboard yerleşimi
│   ├── joystick_widget.py     # Radar görünümlü dairesel joystick izleyici
│   ├── switch_widget.py       # Fiziksel switch yön simülatörü
│   ├── status_bar.py          # PPS, hata kaydı ve ham veri izleyici çubuğu
│   ├── toolbar_widget.py      # Port seçimi, kayıt kontrolü ve tema geçiş araçları
│   └── widgets/               # Yardımcı kontrol panelleri (Analog, Dijital, Kalibrasyon)
└── tests/                     # Birim (Unit) testleri klasörü
```

---

## 📡 Haberleşme Protokolü Detayları

### 1. STM32 → PC Durum Paketi (Status Frame)
STM32 gömülü yazılımı, her ~5ms aralıkla PC'ye **10-baytlık** sabit uzunlukta bir paket gönderir.

| Byte | Tanım | Açıklama |
| :---: | :--- | :--- |
| **0** | Başlık (Header) | `0xB5` (Sabit başlangıç byte'ı) |
| **1** | Dijital Grup 1 | Tetik (SW1), SW4-UP, SW4-DOWN durum bitleri |
| **2** | Dijital Grup 2 | SW2, SW6, SW7 durum bitleri |
| **3** | Dijital Grup 3 | SW3 (UP/DOWN/LEFT/RIGHT) ve SW5 (UP/DOWN/LEFT/RIGHT) bitleri |
| **4** | X-Ekseni Yüksek Byte | Kalibrasyon modunda ham ADC; Normal modda fitted X üst bitleri |
| **5** | X-Ekseni Düşük Byte | Kalibrasyon modunda ham ADC; Normal modda fitted X alt bitleri |
| **6** | Y-Ekseni Yüksek Byte | Kalibrasyon modunda ham ADC; Normal modda fitted Y üst bitleri |
| **7** | Y-Ekseni Düşük Byte | Kalibrasyon modunda ham ADC; Normal modda fitted Y alt bitleri |
| **8** | Hata Byte'ı | Donanımsal hata kodları (varsayılan `0x00`) |
| **9** | Hata Kontrolü (Checksum) | 1-8. baytların toplamının tersi tabanlı 7-bit checksum |

#### Checksum Doğrulama Algoritması (Python):
```python
def verify_status_checksum(data: bytes) -> bool:
    payload_sum = sum(data[1:9]) & 0xFF
    expected = ((0xFF - payload_sum) + 1) & 0x7F
    return data[9] == expected
```

---

### 2. PC → STM32 Komut Paketi (Command Frame)
PC'den cihaza konfigürasyon yazma, kalibrasyon başlatma veya reset komutları **9-baytlık** paketler halinde gönderilir.

| Byte | Tanım | Değeri / Açıklama |
| :---: | :--- | :--- |
| **0** | Başlık (Header) | `0xA5` (Sabit başlangıç byte'ı) |
| **1** | Komut Tipi | `0xDD` (Kalibrasyon Başlat), `0x02` (X Kalibrasyon Yaz), `0xD5` (Sistem Reset) vb. |
| **2 - 7** | Payload | Komuta özel parametreler (Boş alanlar `0x00` ile doldurulur) |
| **8** | Checksum | 1-7. baytların toplamının tersi (`0xFF` maskeli) |

---

## ⚙️ Yapılandırma (`config.json`)

Uygulamanın çalışma parametreleri `config.json` dosyası üzerinden kolaylıkla özelleştirilebilir:

```json
{
    "serial": {
        "default_baud": 115200,          // Varsayılan seri haberleşme hızı
        "timeout": 0.05,                 // Port okuma zaman aşımı (saniye)
        "validate_checksum": true        // Hatalı paket kontrolü aktif/pasif
    },
    "display": {
        "joystick_trail_length": 60,     // Radar üzerindeki kuyruk izi uzunluğu
        "graph_window": 200              // Zamansal grafik pencere genişliği
    },
    "recording": {
        "output_dir": "recordings"       // CSV kayıt dosyalarının kaydedileceği klasör adı
    },
    "calibration": {
        "ack_timeout_ms": 2000           // Cihazdan ACK yanıtı bekleme süresi (ms)
    }
}
```

---

## 💻 Kurulum ve Çalıştırma

### 📋 Ön Gereksinimler
- **Python 3.10** veya üzeri sürüm.
- Tercihen sanal ortam (virtual environment) kullanımı.

### 1. Projeyi Klonlayın ve Klasöre Geçin
```bash
git clone <depo_adresi>
cd DACO_UI
```

### 2. Sanal Ortam Oluşturun ve Aktifleştirin
**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Paketleri Kurun
Projeyi geliştirici moduyla (editable) ve test araçlarıyla birlikte kurmak için:
```bash
pip install -e .[dev]
```

### 4. Uygulamayı Başlatın
```bash
python main.py
```

---

## 🧪 Testlerin Çalıştırılması

Projede protokol çözümleyiciler, checksum doğrulayıcılar ve eksen dönüştürücü mantıklar birim testleri (unit tests) ile kapsanmıştır. Test senaryolarını çalıştırmak için aşağıdaki komutu kullanabilirsiniz:

```bash
pytest tests -v
```

Bu komut `tests/` dizinindeki tüm testleri (`test_checksum.py`, `test_axis_decode.py`, `test_frame_parser.py` vb.) otomatik olarak yürüterek sonuçları detaylıca raporlar.

---
*Geliştiren ve Katkıda Bulunanlara teşekkür ederiz. DACO UI, kritik donanım testlerinizi optimize etmek için tasarlanmıştır.*
