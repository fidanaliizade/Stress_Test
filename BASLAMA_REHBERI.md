# Stress Tester — Başlama Bələdçisi

> Salam! Bu bələdçi proqramı işlətməyi sənə addım-addım öyrədəcək.
> Heç bir proqramlaşdırma biliyin olmasa belə, bunu edə bilərsən!

---

## Bu proqram nədir?

Bu proqram sənin **kompüterin nə qədər güclü olduğunu ölçür**.

Üç şeyi test edir:

| Test           | Nəyi yoxlayır?                                         |
| -------------- | ------------------------------------------------------ |
| **CPU testi**  | Prosessorun nə qədər sürətli hesablama etdiyini        |
| **RAM testi**  | Operativ yaddaşın nə qədər sürətli məlumat saxladığını |
| **Disk testi** | Sabit diskin nə qədər sürətli fayl yazdığını/oxuduğunu |

Proqram işləyib bitdikdən sonra sənə bu kimi nəticələr göstərəcək:

```
Ortalama CPU yükü    :  98.1%
Yaddaş yazma sürəti :  401 MB/s
Disk oxuma sürəti   :  561 MB/s
```

---

## ADDIM 1 — Lazımlı alətləri yüklə

> Bunu yalnız **bir dəfə** etmək lazımdır!

Terminali aç:

- **Linux:** `Ctrl + Alt + T`
- **Windows:** `Win` düyməsinə bas, `cmd` yaz, Enter bas
- **Mac:** `Command + Space`, `Terminal` yaz, Enter bas

Terminaldə bu iki əmri sıra ilə yaz (hər birindən sonra Enter bas):

```bash
cd stress_test_project
```

> Bu əmr: "proqramın qovluğuna keç" deməkdir.

```bash
pip install psutil numpy --break-system-packages
```

> Bu əmr: "proqramın işləməsi üçün lazım olan 2 aləti yüklə" deməkdir.
> `--break-system-packages` hissəsi isə Linux-a "icazə ver, yüklə" deməkdir.

Gözlə, internet sürətindən asılı olaraq 1-2 dəqiqə çəkə bilər.
Bitdikdə bu kimi bir şey görəcəksən:

```
Successfully installed psutil-5.x.x numpy-1.x.x
```

Bu "Uğurla yükləndi" deməkdir. Gəl növbəti addıma keçək!

> **Niyə `--break-system-packages` yazırıq?**
> Pop!\_OS, Ubuntu 23+ və Debian 12+ kimi yeni Linux sistemlər Python
> paketlərinin yanlışlıqla sistem fayllarını korlamaması üçün qorunma
> qoyublar. Bu flag həmin qorumanı keçir və bizim sadə proqramımız üçün
> tamamilə təhlükəsizdir.

# ─────────────────────────────────────────────────────────────────────────

# DEFAULT CONFIGURATION

# Change these values to make tests shorter/longer or use more/less memory.

# ─────────────────────────────────────────────────────────────────────────

CPU_DURATION = 30 # seconds to run CPU test
CPU_WORKERS = None # None = use ALL logical CPU cores
RAM_TARGET_GB = 3.0 # how much RAM to allocate (gigabytes)
RAM_CHUNK_MB = 100 # allocate in these sized chunks (megabytes)
DISK_SIZE_MB = 500 # total temporary file size (megabytes)
DISK_CHUNK_MB = 1 # write / read in these sized chunks (megabytes)

BUNLARI ISTEYE GORE DEYISE BILERSINIZ!

---

## ADDIM 2 — Proqramı işlət

İndi terminaldə bu əmri yaz:

```bash
python stress_tester.py
```

> Windows-da işləməsə, `python3 stress_tester.py` yaz.

Enter bas. Ekranda bu menyu görünəcək:

```
╔════════════════════════════════════════════════════════╗
║              SYSTEM STRESS TESTER v1.0                 ║
║  Cores: 16   RAM: 30.6 GB   Python 3.12                ║
╠════════════════════════════════════════════════════════╣
║  [1]  CPU Stress Test                                  ║
║  [2]  RAM Stress Test                                  ║
║  [3]  Disk I/O Stress Test                             ║
║  [4]  Run All Tests                                    ║
║  [0]  Exit                                             ║
╚════════════════════════════════════════════════════════╝
  Select test [0-4]:
```

Bir rəqəm yaz (1, 2, 3 və ya 4) və Enter bas. Hər şey başlayacaq!

---

## Hər Test Nə Edir?

### Test 1 — CPU Testi

```
[1] yaz → Enter
```

Proqram kompüterin bütün prosessor nüvələrini eyni vaxtda işə salır.
Hər nüvə 30 saniyə ərzində bu 3 işi dəfələrlə edir:

- Kök hesablamalar (math.sqrt)
- Matris vurması (numpy matrix)
- 10.000-ə qədər sadə ədədləri tapmaq

Hər 2 saniyədən bir ekranda CPU yükü göstərilir:

```
  [   2.0s]  System CPU:  98.4%
  [   4.0s]  System CPU:  99.1%
  [   6.0s]  System CPU:  97.8%
```

Test bitdikdə bu kimi nəticə görəcəksən:

```
  Average CPU usage             98.1%      ← ortalama CPU yükü
  Peak CPU usage                99.1%      ← ən yüksək an
  Total iterations              6,240      ← neçə dəfə hesablandı
  Total elapsed time            30.0 s     ← neçə saniyə çəkdi
```

> Test 30 saniyə çəkir. Bu normaldir, gözlə!

---

### Test 2 — RAM Testi

```
[2] yaz → Enter
```

Proqram operativ yaddaşdan (RAM) 1 GB yer ayırır, ora məlumat yazır,
sonra oxuyur, sonra isə silir.

Test 3 hissəyə bölünür:

**Hissə 1 — Yazma:**

```
  Chunk   1/10: OK     408 MB/s  |  RAM used: 42.1%
  Chunk   2/10: OK     391 MB/s  |  RAM used: 45.6%
  ...
```

> Hər sətir: "100 MB yazıldı, yazma sürəti 408 MB/saniyə idi" deməkdir.

**Hissə 2 — Oxuma:**

```
  Reading  [████████████████████████████████████] 100.0%  (10/10)
```

> Proqres çubuğu doluduqca oxuma bitir.

**Hissə 3 — Silmə:**

```
  Memory freed.  RAM usage: 45.0% → 35.0%
```

> Yaddaş geri verildi.

**Nəticə:**

```
  Total allocated               1024 MB       ← neçə MB ayrıldı
  Alloc / write speed           401.3 MB/s    ← yazma sürəti
  Read-back speed               10,842.7 MB/s ← oxuma sürəti
```

> Oxuma sürəti yazma sürətindən çox yüksək görünə bilər — bu normaldır,
> çünki yazılan məlumat prosessor keşinde qalır.

---

### Test 3 — Disk Testi

```
[3] yaz → Enter
```

Proqram 500 MB-lıq müvəqqəti fayl yaradır, onu oxuyur, sonra silir.

**Hissə 1 — Yazma:**

```
  Writing  [████████████████░░░░░░░░░░░░░░░░░░░░]  44.0%  (220/500)
  Wrote 500 MB in 1.23 s  (406.5 MB/s)
```

**Hissə 2 — Oxuma:**

```
  Reading  [████████████████████████████████████] 100.0%  (500/500)
  Read 500 MB in 0.89 s  (561.8 MB/s)
```

**Hissə 3 — Silinmə:**

```
  Temp file deleted: ...stress_test_disk.tmp
```

> Müvəqqəti fayl avtomatik silinir, heç nə saxlanmır.

**Nəticə:**

```
  File size                     500 MB
  Write speed                   406.5 MB/s    ← yazma sürəti
  Read speed                    561.8 MB/s    ← oxuma sürəti
  Total I/O time                2.12 s        ← ümumi vaxt
```

---

### Test 4 — Hamısı Eyni Vaxtda

```
[4] yaz → Enter
```

CPU → RAM → Disk testlərini ardıcıl olaraq həmişəki kimi işlədir.
Hər şeyin bitməsi üçün təxminən **2-3 dəqiqə** gözlə.

---

## Sürət Nəticələrini Necə Başa Düşmək Olar?

### CPU testi üçün

| Nəticə      | Nə deməkdir?                              |
| ----------- | ----------------------------------------- |
| 90-100% CPU | Əla! Prosessor tam gücündə işlədi         |
| 60-80% CPU  | Normal. Arxa fon proqramları CPU paylaşır |
| 30-50% CPU  | Zəif. Başqa ağır proqramlar açıqdır       |

### RAM testi üçün

| Yazma sürəti   | Nə deməkdir?         |
| -------------- | -------------------- |
| 3000+ MB/s     | Çox sürətli DDR5 RAM |
| 1500-3000 MB/s | Normal DDR4 RAM      |
| 500-1500 MB/s  | Köhnə DDR3 RAM       |

### Disk testi üçün

| Yazma sürəti  | Nə deməkdir?           |
| ------------- | ---------------------- |
| 1000+ MB/s    | NVMe SSD (çox sürətli) |
| 400-1000 MB/s | SATA SSD (sürətli)     |
| 50-150 MB/s   | HDD (adi sabit disk)   |

---

## Tez-tez Soruşulan Suallar

**S: "error: externally-managed-environment" xətası var**

C: Bu Pop!\_OS, Ubuntu 23+ və Debian 12+ sistemlərində çıxan normaldır.
Həll çox sadədir — sona `--break-system-packages` əlavə et:

```bash
pip install psutil numpy --break-system-packages
```

---

**S: "pip: command not found" xətası var**

C: `pip` əvəzinə `pip3` yaz:

```bash
pip3 install psutil numpy --break-system-packages
```

Əgər bu da işləməsə:

```bash
python3 -m pip install psutil numpy --break-system-packages
```

---

**S: "No module named psutil" xətası var**

C: ADDIM 1-i yenidən et (bu dəfə `--break-system-packages` ilə):

```bash
pip install psutil numpy --break-system-packages
```

---

**S: "python: command not found" xətası var**

C: `python` əvəzinə `python3` yaz:

```bash
python3 stress_tester.py
```

---

**S: CPU testi niyə 30 saniyə çəkir?**

C: 30 saniyə standart vaxtdır. Daha qısa etmək istəyirsənsə,
`stress_tester.py` faylının ən yuxarısında bu sətri tap:

```python
CPU_DURATION = 30
```

`30` rəqəmini dəyişdir, məsələn `10` yaz, saxla, yenidən işlət.

---

**S: RAM testi zamanı "WARNING: not enough RAM" xətası gördüm**

C: Proqram yaddaşın az olduğunu gördü və onu özü azaltdı.
Bu normaldır, test davam edəcək.

---

**S: Disk testi zamanı müvəqqəti fayl silindi mi?**

C: Bəli, həmişə silinir. Hətta test yarıda kəsilib Ctrl+C bassana belə,
fayl avtomatik silinir. Arxayın ol.

---

**S: Proqram işini bitirdi, indi nə edim?**

C: Ekranda nəticələri gördün. İstəyirsənsə:

- Yenidən test et → menyu görünəcək, yenidən seç
- Çıx → `0` yaz, Enter bas

---

## Fayllar

```
stress_test_project/
├── stress_tester.py           ← Əsas proqram (bunu işlət)
├── stress_requirements.txt    ← Yükləmə siyahısı
├── README.md                  ← İngilis dilindəki bələdçi
└── BASLAMA_REHBERI.md         ← Bu fayl (Azərbaycanca bələdçi)
```

---

## Qısa Xülasə — Yalnız 2 Əmr Bilmək Kifayətdir

```bash
# Kitabxanaları yüklə (yalnız bir dəfə)
pip install psutil numpy --break-system-packages

# Proqramı işlət
python3 stress_tester.py
```

Menyu açılır → nömrə seçirsən → nəticəni görürsən. Bitdi!
