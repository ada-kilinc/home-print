# Home Print CUPS: USB yazıcılar için eklenti — Tasarım Belgesi

Tarih: 2026-12-08 · Durum: onaylandı (2026-12-08). Güncelleme: eklenti ayrı repoya taşındı, bkz. 5
İlgili: #5 (Plan 5, kapsam daraltılarak yeniden açılacak), #12, ana tasarım belgesi `2026-11-15-home-print-design.md` (7.4)

## 1. Amaç ve neden

Plan 5 (CUPS + SANE köprüsü + OCR) 26 Kasım'da iptal edildi. Gerekçe, evlerdeki yazıcıların çoğunun ağ yazıcısı olması ve USB/eski cihazlar için hazır eklentiler bulunmasıydı.

Sonra #12 geldi. Bir kullanıcı, Raspberry Pi'deki CUPS ile paylaştığı USB'li bir Samsung yazıcıyı Home Print'le kullanıyor. Demek ki bu kullanıcı grubu gerçekten var. Yazıcısını doğrudan HAOS kutusuna takan biri için de düzgün bir yol yok. HA forumunda bu soru defalarca sorulmuş. Mevcut CUPS eklentileri dağınık durumda: niallr'ınki CUPS arayüzünü Ingress'te açamıyor ve kullanıcıyı 631 numaralı porta yolluyor, MaxWinterstein'ınki "experimental" ve parolası imaja gömülü (`print`/`print`).

Hedef: Kullanıcı USB yazıcısını HA'nın çalıştığı cihaza takar ve eklentiyi kurar. Yazıcı Home Print'te kendiliğinden görünür, telefondan yazdırılır. Aynı yazıcı evdeki diğer cihazlara da (dizüstü, iPhone) ağ yazıcısı olarak görünür.

## 2. Hedefler

- CUPS'u ve yaygın sürücüleri içeren bir HA eklentisi.
- Takılan USB yazıcı için kuyruk kendiliğinden kurulur. Uygun sürücü yoksa kullanıcı bunu eklentinin sayfasında görür ve sürücüyü kendisi seçer.
- Eklentinin kendi küçük yönetim sayfası HA kenar çubuğunda (Ingress) açılır. Ayrıca IP, port ya da şifre gerekmez.
- Kuyruklar mDNS ile yerel ağa duyurulur. Home Print onları bugünkü keşif akışıyla bulur, dizüstü ve telefonlar da görür.
- amd64 ve aarch64 imajları CI'da derlenip yayınlanır.
- Eklenti açıkça **experimental** olarak işaretlenir. USB yazıcısı olan kullanıcılardan geri bildirim istenir.

## 3. Hedef dışı

- SANE köprüsü ve OCR. Bunlar kesin olarak kapsam dışında.
- Bağımsız Docker imajı (Container/Core kurulumları için). Bu kullanıcıların zaten hazır CUPS imajları var, bizim hedefimiz HAOS kutusu.
- CUPS'un kendi web arayüzü. Bu eklentide kapalı (bkz. 6 ve 7.3).
- Ağ yazıcılarını CUPS'a ekleme arayüzü. Ağ yazıcılarını Home Print zaten doğrudan kullanıyor.
- DOCX/ODT gibi ofis belgelerini yazdırma.
- armv7/armhf/i386. HA bunları kullanımdan kaldırdı.

## 4. Başarısız sayılacak durumlar

- Yazıcı yönetiminin (kuyruk ekleme/silme, sürücü değiştirme) HA girişi olmadan yapılabilmesi.
- İmaja gömülü ya da varsayılan bir parola.
- Home Print'in HACS kurulumunun ya da release zip akışının bozulması.
- Test edilmemiş bir şeyin README'de "çalışıyor" diye anlatılması.
- Eklentinin, HA'nın kendi mDNS'ini (`homeassistant.local`, diğer entegrasyonların keşfi) bozması.

## 5. Kısıtlar

- Eklentiler yalnızca HAOS ve Supervised kurulumlarda var.
- Eklenti ayrı bir repoda durur: `ada-kilinc/home-print-addons` (Ada'nın kararı, 2026-12-08). İlk tasarımda aynı repoya konmuştu. Görev 1–10 orada yapıldı ve geçmişiyle birlikte taşındı. Home Print reposunda yalnızca bu belgeler ve README'deki bağlantı kalır.
- GitHub'daki her şey İngilizce: eklentinin sayfası, `DOCS.md`, README, issue şablonu, commit ve sürüm notları.
- USB yazıcı yolu gerçek donanımda test edilemiyor, çünkü Ada'nın USB yazıcısı yok (bkz. 8).

## 6. Değerlendirilen yaklaşımlar

**Yönetim arayüzü (Ada seçti: B)**

| Yaklaşım | Artı | Eksi | Karar |
|---|---|---|---|
| A. CUPS arayüzünü nginx ile yeniden yazıp Ingress'e sokmak | Tam CUPS arayüzü, az kod | CUPS mutlak yollar (`/admin`) ve kendi yönlendirmelerini kullanıyor. İncelediğimiz hiçbir eklenti bunu çalıştıramamış, kırılgan | Reddedildi |
| B. Kuyruklar kendiliğinden kurulur, Ingress'te küçük bir kendi sayfamız olur | Tamamen bizim kontrolümüzde, şifre yok, hedefe en yakın akış | Daha çok kod, sürücü eşleştirme bizim sorumluluğumuz | **Seçildi** |
| C. Ingress'te yalnızca bir bağlantı, arayüz 631 portundan (niallr'ın yolu) | En az iş | IP ve şifre derdi tam da kaçındığımız şey | Reddedildi |

**Keşif (Ada seçti: ağa açık)**

| Yaklaşım | Artı | Eksi | Karar |
|---|---|---|---|
| mDNS: `host_network` + konteynerde Avahi | Home Print'te kod değişmez, dizüstü ve telefonlar da görür, #12'deki kurulumla aynı | Güvenlik puanı 1 düşer, ağdaki herkes yazdırabilir, Avahi ile HA'nın mDNS'inin yan yana çalışması belgelenmemiş | **Seçildi** |
| Supervisor discovery (`discovery:` + `async_step_hassio`) | İç ağda kalır, dışarıya bir şey açılmaz | Home Print'te değişiklik ve yeni sürüm gerekir, özel entegrasyonlarla çalıştığı belgelerde doğrulanamadı, dizüstü göremez | Reddedildi |

**Depo (karar benim, araştırmaya dayanarak)**

Eklenti aynı repoya konur. HACS, `repository.yaml` dosyasına yalnızca `custom_components/` altında klasör yoksa bakıyor (`hacs/integration`, `repositories/integration.py`). Bizde `home_print` var, o dala hiç girilmiyor. Release zip yalnızca `custom_components/home_print`'ten üretiliyor (`scripts/build_release_zip.py`). Supervisor eklentileri her derinlikte arıyor, gizli klasörleri ve `rootfs` klasörlerini atlıyor. Repoda şu an başka bir `config.yaml` yok. Kalan risk: `hacs/action`'ın kodunu okumadık. Bunu, eklentiyi ekleyen ilk PR'da CI çalıştırarak doğrularız (bkz. 8). Olmazsa yedek plan ayrı bir repo.

**Güncelleme (2026-12-08):** Aynı repo teknik olarak sorunsuz çalıştı (HACS doğrulaması ve hassfest yeşildi). Ada yine de eklentiyi ayrı bir repoda tutmayı seçti: `ada-kilinc/home-print-addons`. Bu sayede eklentinin kendi sürümleri ve issue'ları olur, HACS ile hiç karışmaz. Bedeli şu: uçtan uca test Home Print'in IPP istemcisini kullanmak için CI'da `home-print`'i ayrıca checkout ediyor.

**Temel imaj (karar benim)**

Debian (`ghcr.io/home-assistant/base-debian`, trixie). Alpine'de HPLIP, SpliX ve foo2zjs ya yok ya da eksik. İncelediğimiz iki eklenti de Debian kullanıyor.

## 7. Yapı

### 7.1 Depo düzeni

```
home-print/
├── repository.yaml            # yeni: eklenti mağazası için (name, url, maintainer)
├── cups/                      # yeni: eklenti
│   ├── config.yaml
│   ├── Dockerfile
│   ├── DOCS.md, CHANGELOG.md, icon.png, logo.png
│   ├── translations/en.yaml
│   └── rootfs/                # s6 servisleri, cupsd.conf, avahi ayarı, sayfa
├── custom_components/home_print/   # değişmez
└── ...
```

### 7.2 Eklenti yapılandırması (`cups/config.yaml`)

- `name: Home Print CUPS`, `slug: home_print_cups`, `stage: experimental`.
- `arch: [aarch64, amd64]`.
- `image: ghcr.io/ada-kilinc/home-print-cups`. Tek bir multi-arch imaj olur, etiketi `version` alanından gelir.
- `usb: true` (`/dev/bus/usb`, hotplug dahil) ve `udev: true` (yazıcının marka/model bilgisi için). `privileged` ve `full_access` kullanılmaz.
- `host_network: true`. Bu, mDNS için ve LAN'dan 631'e erişim için gerekli.
- `ingress: true`, `ingress_port: 0`. Host ağında port çakışmasın diye portu Supervisor seçer. Ayrıca `panel_admin: true`, `panel_icon: mdi:printer`, `panel_title: Printers`.
- Kalıcı veri `/data` altında: CUPS ayarları ve PPD'ler `/data/cups`'ta. HA yedeklerine girer.
- AppArmor varsayılan profille açık kalır. Beklenen güvenlik puanı 5 + 2 (Ingress) − 1 (host ağı) = 6.

### 7.3 CUPS ve Avahi

- CUPS 631'de dinler. Kuyruklar paylaşımlıdır ve DNS-SD ile duyurulur (`_ipp._tcp`, `rp=printers/<ad>`).
- **Yazdırma:** Yerel ağdan kimlik doğrulaması olmadan yapılır. Ağ yazıcılarında da durum bugün böyle.
- **Yönetim:** Yalnızca konteynerin içinden yapılır. Sayfa `lpadmin`/`lpinfo`/`lpstat` komutlarını yerelde çalıştırır. CUPS'un web arayüzü kapalıdır (`WebInterface No`). `/admin` yalnızca localhost'a açıktır. Hiçbir yerde parola yoktur.
- **Avahi:** Konteynerin içinde D-Bus ile çalışır. HAOS ana makinesi kendi adını (`homeassistant.local`) zaten duyuruyor. Bu yüzden Avahi'ye ayrı bir ana makine adı verilir (öneri: `<ana makine adı>-cups`). Böylece ad çakışması ve `-2` ekli yeniden adlandırma olmaz.
- **Doğrulanmamış risk:** Avahi ile HA Core'un mDNS'inin (python-zeroconf) aynı makinede 5353'ü paylaşması belgelenmemiş. niallr'ın eklentisi bunu HAOS 17.1'de yapıyor.
- **Önce deneme (Ada onayladı):** Plan, yalnızca Avahi ve tek bir CUPS kuyruğu çalıştıran küçük bir denemeyle başlar. Deneme Ada'nın Raspberry Pi 4'ünde yapılır. Bakılacaklar: Home Print kuyruğu buluyor mu, `homeassistant.local` hâlâ çözülüyor mu, HA'nın başka keşifleri bozulmuyor mu. Deneme geçmeden eklentinin geri kalanı yapılmaz.
- **Deneme geçmezse yedek plan (Ada onayladı):** Avahi çıkarılır. Eklenti kuyruğu Home Print'e Supervisor discovery ile bildirir: `discovery: [home_print]` ve Home Print'te yeni bir `async_step_hassio`. Bunun için Home Print'te küçük bir değişiklik ve yeni bir sürüm gerekir. Ayrıca özel entegrasyonlarla çalıştığı önce doğrulanmalı. Dizüstü ve telefonlar kuyruğu kendiliğinden görmez. Bu durumda tasarım belgesi güncellenir ve Ada'ya yeniden sunulur.

### 7.4 USB yazıcının kendiliğinden kurulması

- **Ne zaman:** Eklenti açılırken ve sonrasında belli aralıklarla (öneri: 30 sn) USB'deki yazıcılara bakılır. Kullanıcı sayfadaki "Rescan" düğmesine basınca da bakılır. Hotplug için udev olaylarını dinlemek yerine bu düzenli tarama yeterli.
- **Sürücü seçimi sırası:**
  1. Yazıcı IPP-over-USB destekliyorsa (USB arayüz sınıfı 7/1/4) `ipp-usb` üzerinden sürücüsüz kurulur (`-m everywhere`). `ipp-usb` yalnızca loopback'te çalışır. Ağa onu değil, CUPS kuyruğunu duyururuz.
  2. Desteklemiyorsa, yazıcının IEEE 1284 kimliğindeki marka ve modele göre `lpinfo --make-and-model` ile bir sürücü seçilir. "En iyi eşleşme" kuralı imajdaki gerçek sürücü listesiyle belirlenir. Ayrıntı uygulayıcıya bırakıldı (bkz. 10). Tek şart var: genel bir sürücü (generic PCL/PostScript) yalnızca marka ve modele özel bir eşleşme yoksa ve yazıcı o dili bildiriyorsa seçilebilir.
  3. Uyan sürücü yoksa kuyruk kurulmaz. Yazıcı sayfada "No driver found" olarak görünür ve kullanıcı sürücüyü listeden kendisi seçer.
- **Aynı yazıcı iki kez kurulmaz:** IPP-over-USB destekleyen bir yazıcı CUPS'un `usb` arka ucunda da görünür. Bu durumda yalnızca `ipp-usb` yolu kullanılır.
- **Kuyruk adı:** Marka ve modelden üretilir (ör. `Samsung_SCX-4623F`). Yeniden başlatmalarda değişmez. Kuyruk, cihazın seri numarasına ya da `device-uri`'sine bağlanır.
- **Yazıcı çıkarıldığında** kuyruk silinmez, sayfada "Not connected" olarak görünür. Kullanıcı sayfadan silebilir.
- **Kullanıcının seçimi kalıcıdır.** Sürücüyü kullanıcı seçtiyse otomatik kurulum bir daha o kuyruğa dokunmaz.
- **Takılı bir yazıcının kuyruğu silinirse** (karar benim): Cihaz `/data`'daki bir "yok sayılanlar" listesine girer, otomatik kurulum onu bir daha kurmaz. Sayfada "Ignored" olarak görünür, yanında **Set up again** düğmesi olur. Böylece silinen kuyruk 30 sn sonra kendiliğinden geri gelmez.
- **Kâğıt boyutu** (karar benim): Eklentide `paper_size` seçeneği olur (`A4` / `Letter`, varsayılan `A4`). Sürücülü kuyruklar bu boyutla kurulur. Home Print işlere `media` göndermiyor, yani boyutu kuyruğun varsayılanı belirliyor. Pek çok PPD de varsayılan olarak Letter kullanıyor.

### 7.5 Ingress sayfası

- Konteynerde küçük bir Python HTTP sunucusu çalışır. Arkasında tek bir HTML sayfası ve az miktarda JavaScript vardır. Yalnızca `172.30.32.2`'den gelen bağlantıları kabul eder. Bu, HA belgesinin önerdiği şey. Bağlantılar görelidir (Ingress yolu kuruluma göre değiştiği için).
- Yalnızca HA yöneticileri görür (`panel_admin: true`). Arayüz İngilizce.
- İçerik:
  - Her yazıcı için: ad, bağlantı (USB / IPP-over-USB), sürücü ve nasıl seçildiği (automatic / chosen by user), durum (Ready / Printing / Stopped / Not connected / No driver found).
  - **Rescan** düğmesi.
  - **Change driver:** `lpinfo -m` listesinde aranabilen bir seçici.
  - **Print test page:** Kâğıt harcadığı için onay ister.
  - **Remove:** Onay ister.
  - Sayfanın üstünde "Experimental" notu ve geri bildirim için issue bağlantısı.

### 7.6 Home Print tarafı

Kod değişikliği beklenmiyor:

- Keşif (`config_flow.py`, `async_step_zeroconf`) yolu mDNS'teki `rp` alanından okuyor (`/printers/<ad>`).
- CUPS'un istediği küçük harfli dil etiketi 1.0.4'te eklendi (#12).
- Benzersiz kimlik CUPS kuyruğunun `printer-uuid`'sinden gelir.

Bilinen farklar şunlar. Bunlar README'de anlatılır, koda dokunulmaz:

- USB sürücülerinin çoğu mürekkep/toner seviyesi bildirmez. Bu sensörler "unknown" kalabilir.
- Ada'nın testindeki gibi bir ağ yazıcısı CUPS'a da eklenirse, Home Print aynı yazıcıyı iki ayrı cihaz olarak görür: doğrudan ve CUPS üzerinden.

Gerçek testte bir değişiklik gerektiği ortaya çıkarsa ayrı bir iş olarak ele alınır.

### 7.7 Sürümleme, CI ve güvenlik güncellemeleri

- **Sürüm numarası:** Eklentinin sürümü entegrasyondan bağımsızdır (`cups/config.yaml` içindeki `version`). Etiketler `cups-vX.Y.Z` biçimindedir. `release.yml` yalnızca `v*` etiketlerinde çalıştığı için entegrasyonun yayın akışı etkilenmez. Commit düzeni aynı kalır: önce özellik commit'i, sonra `chore: release cups X.Y.Z`.
- **GitHub Release yok, yalnızca etiket var** (karar benim): HACS entegrasyonu GitHub Release'lerden kuruyor (`zip_release`). İçinde `home_print.zip` olmayan bir eklenti sürümü "Latest" olursa HACS bozulur. Ayrıca `release.yml` `release: published` olayında da çalışır ve sürüm kontrolünde başarısız olur. Eklentinin sürüm notları İngilizce olarak `cups/CHANGELOG.md`'de tutulur, Supervisor bu dosyayı güncelleme ekranında zaten gösteriyor.
- **CI:** PR'larda iki mimari de derlenir, aarch64 QEMU ile. Bu derlemelerde imaj yayınlanmaz. `cups-v*` etiketinde imaj GHCR'a gönderilir.
- **Herkese açılmadan önce Ada'da test (Ada'nın isteği):** Eklenti önce ayrı bir `cups-dev` dalında geliştirilir. `main`'e, README'ye ve bir `cups-v*` etiketine ancak Ada'nın Pi'sindeki test geçince girer. Bu dalda `config.yaml`'daki sürüm `0.1.0-dev.N` gibi bir şeydir. Dala her push'ta CI aynı etiketle bir test imajını GHCR'a gönderir. Ada eklenti deposunu dalı gösteren bir adresle ekler (`https://github.com/ada-kilinc/home-print#cups-dev`). Supervisor'ın `#dal` biçimini desteklediği planın ilk adımında doğrulanır. Desteklemiyorsa ayrı, geçici bir test reposu açılır. GHCR paketi Supervisor'ın çekebilmesi için herkese açık olmak zorunda, ama hiçbir yerde listelenmez.
- **Güvenlik güncellemeleri:** Haftalık zamanlanmış bir iş imajı yeniden derler ve kurulu CUPS ile güvenlik paketlerinin sürümlerini son yayınla karşılaştırır. Fark varsa bir issue açar. Yeni sürümü Ada çıkarır. Supervisor güncellemeyi ancak `version` değişince gösterdiği için otomatik yeniden yayın yapılmaz.

### 7.8 Belgeler

- **README:** "USB printers (experimental)" bölümü. İçinde neyin test edildiği, neyin edilmediği, kurulum düğmesi ("Add add-on repository") ve geri bildirim çağrısı var.
- **`cups/DOCS.md`:** Kurulum, sayfanın kullanımı, port 631 çakışması (başka bir CUPS eklentisi kuruluysa) ve güvenlik notu (LAN'dan herkes yazdırabilir).
- **`.github/ISSUE_TEMPLATE/`:** Yeni bir "USB printer report" şablonu. Alanlar: yazıcı marka/modeli, bağlantı, sayfada görünen sürücü ve seçilme şekli, eklenti ve HA sürümü, mimari, eklenti günlüğü.
- **Plan netleşince:** Ana tasarım belgesinin 7.4 bölümündeki ve yol haritasındaki "Plan 5 iptal edildi" notları "kapsam daraltılarak yeniden açıldı" diye güncellenir. #5'in yeniden açılması ve başlığının değişmesi Ada'nın onayıyla yapılır.

## 8. Test: ne nasıl test ediliyor, ne edilmeden kalıyor

| Parça | Nasıl test ediliyor | Test edilmeden kalan |
|---|---|---|
| Aynı repoda HACS ve release zip | Eklentiyi ekleyen PR'da mevcut CI (HACS action, hassfest, `test_release_zip.py`) ve zip'in elle açılıp bakılması | — |
| Supervisor'ın repoyu eklenti deposu olarak okuması | Ada'nın HA'sında "Add repository" ile ekleme | — |
| İmajın iki mimaride derlenmesi | CI (aarch64 QEMU ile). aarch64 imajı Ada'nın Raspberry Pi 4'ünde gerçekten çalıştırılır | amd64 imajı gerçek bir HAOS kutusunda denenmez, yalnızca CI'daki Docker testinde çalışır |
| Sürücü paketlerinin imajda olması | CI'da `lpinfo -m` çıktısında her paketten en az bir sürücü aranır | Sürücülerin gerçek yazıcıyla doğru baskı alıp almadığı |
| CUPS kuyruğu → baskı (kâğıtsız uçtan uca) | CI: imaj Docker'da çalıştırılır, kuyruk `ippeveprinter`'a yönlendirilir, Home Print'in istemcisi (`HomePrintClient`) kuyruğa PDF gönderir, `ippeveprinter`'ın aldığı dosya kontrol edilir | — |
| USB yazıcı bulma, sürücü eşleştirme mantığı | Birim testleri: kayıtlı `lpinfo -v`, `lpinfo -m` ve 1284 kimliği çıktılarıyla | Gerçek USB cihazında bulma, hotplug, `ipp-usb` yolu: **test edilmeden kalıyor, experimental** |
| Ingress sayfası | Birim testleri (172.30.32.2 dışındaki istekler reddedilir, komut çıktıları ayrıştırılır, eylemler doğru `lpadmin` çağrısını yapar). Ada'nın HA'sında tarayıcıda açılıp bakılır | — |
| mDNS duyurusu ve Home Print'in kuyruğu bulması | **Gerçek test:** Ada'nın HA'sında, DeskJet 4670'in sürücüsüz kuyruğuyla (aşağıda) | Farklı ağ kurulumları (VLAN, birden çok arayüz) |
| Avahi ve HA mDNS'inin yan yana çalışması | Gerçek testte: `homeassistant.local` çözülüyor mu, HA'nın diğer keşifleri sürüyor mu | Farklı HAOS sürümleri |
| CUPS üzerinden gerçek baskı | **Gerçek test, tek seferde ve Ada'nın onayıyla:** Home Print kartından CUPS kuyruğuna 1 sayfalık PDF | USB yazıcıyla gerçek baskı |

**Ada'nın test cihazı:** Raspberry Pi 4. HAOS'un 64 bit (aarch64) sürümünü çalıştırdığı planın ilk adımında doğrulanır (Ayarlar → Sistem → Donanım / Hakkında). 32 bit sürümü çalıştırıyorsa eklenti o cihazda çalışmaz ve test planı yeniden konuşulur.

**Sıra:** (1) Avahi denemesi Ada'nın Pi'sinde yapılır (7.3). (2) Eklentinin geri kalanı `cups-dev` dalında geliştirilir, CI'daki testler yeşil olur. (3) Gerçek test Ada'nın Pi'sinde yapılır: tablodaki "gerçek test" satırları. (4) Ancak bundan sonra `main`'e birleştirilir, README güncellenir, `cups-v0.1.0` etiketi atılır.

**Gerçek testte DeskJet'in kuyruğa eklenmesi:** Ağ yazıcısı ekleme arayüzü kapsam dışında. Bu yüzden test kuyruğu, eklentinin içinde `lpadmin -p DeskJet_Test -v ipp://<deskjet>/ipp/print -m everywhere` komutuyla elle kurulur. Komut Advanced SSH & Web Terminal eklentisinden `docker exec` ile çalıştırılır (koruma modu kapalı olmalı). Kurulum adımları planda yazılır. Test bitince kuyruk silinir.

**Geri bildirim:** README ve `DOCS.md`'de USB yolunun gerçek donanımda denenmediği açıkça yazılır. Kullanıcılardan issue şablonuyla geri bildirim istenir.

**Gerçek testin sonucu (Aralık 2026, Raspberry Pi 4, `0.1.0-dev.3`):**

- Eklenti `home-print-addons` deposundan kuruldu. Sayfa şifre sormadan açıldı, günlükte hata yok, Avahi `end0` üzerinde çalışıyor, 631 uyarısı çıkmadı, Rescan çalışıyor. Panel kenar çubuğunda ancak eklentide "Show in sidebar" açılınca görünüyor. Bu adım README'ye ve `DOCS.md`'ye eklendi.
- `DeskJet_Test` kuyruğu elle kuruldu ve sayfada "Added by hand, Ready" olarak göründü.
- Testte bir hata çıktı: Sayfa, ağda bulunan yazıcıları ve kendi paylaştığımız kuyruğun ağdan geri gelen kopyasını da "Added by hand / Stopped" diye listeliyordu, çünkü `lpstat -e` DNS-SD ile bulunanları da sayıyor. `0.1.0-dev.4` adları `lpstat -p`'den alıyor.
- Home Print kuyruğu keşfetti, ama adı "Printer - IPP Everywhere" geldi. CUPS'ın everywhere kuyrukları `printer-make-and-model` olarak bunu bildiriyor. Home Print 1.0.5 kuyruğun açıklamasını (`printer-info`) kullanıyor.
- Durum sensörü Idle gösterdi. Mürekkep sensörleri gelmedi. CUPS mürekkep düzeylerini (`marker-levels`) yazıcıdan bir işi gönderirken okuyor. Bu testte hiçbir iş yazıcıya gitmediği için düzeyler hiç oluşmamış olabilir. Gerçek bir baskıdan sonra gelip gelmediği denenmedi.
- Baskı: Ada kâğıt kullanılmasını istemedi. Kuyruğa `job-hold-until-default=indefinite` verildi ve karttan bir PDF gönderildi. İş CUPS'a ulaştı (`DeskJet_Test-1`), bekletildi, sonra `cancel -a` ile iptal edildi. Yazıcıya bir şey gitmedi. Kâğıda baskı bu yüzden test edilmeden kalıyor. İşin kuyruktan yazıcıya geçtiğini CI'daki `ippeveprinter` testi gösteriyor.
- Kart bekletilen işi "The printer is pausing…" diye gösterdi, sayfa yenilenince Ready'ye döndü. Bu Home Print'te küçük bir ifade sorunu ve ayrıca ele alınacak.
- HAOS'ta eklentinin kapsayıcı adı `addon_` ile değil, `app_` ile başlıyor.

## 9. Riskler

- **Sürücü paketleme işin en zor kısmı.** Paket adları ve hangi Debian sürümünde ne geldiği planın ilk adımında imaj derlenerek doğrulanır. Varsayılan liste: `cups`, `cups-filters`, `cups-ipp-utils`, `hplip`, `printer-driver-gutenprint`, `printer-driver-splix`, `printer-driver-foo2zjs`, `printer-driver-brlaser`, `ipp-usb`, `avahi-daemon`, `dbus`. Debian'da olmayan ya da derlenemeyen bir paket çıkarılır ve README'de belirtilir.
- **Her CUPS güvenlik güncellemesinde imaj yenilenmeli.** Haftalık iş bunu hatırlatır (bkz. 7.7).
- **Avahi'nin HA'nın mDNS'iyle yan yana çalışması** doğrulanmadı (bkz. 7.3).
- **Port 631 çakışması:** Başka bir CUPS eklentisi kuruluysa CUPS açılamaz. Sayfada ve günlükte açık bir hata gösterilir.
- **Test imkânı sınırlı:** USB yolu gerçek donanımda denenmeyecek.

## 10. Uygulayıcıya bırakılanlar

- Dosya adları, s6 servislerinin yapısı, Python sunucusunun iç yapısı.
- Sürücü eşleştirmede "en iyi eşleşme" kuralının ayrıntısı (7.4'teki şartla).
- Tarama aralığı (öneri 30 sn).
- Sayfanın görsel ayrıntıları. HA'nın açık/koyu temasına uyması yeterli.
- `ipp-usb`'nin yapılandırma ayrıntıları (loopback dışına açılmaması şartıyla).
- CI'daki uçtan uca testin nasıl kurulacağı (aynı konteyner ya da ayrı `ippeveprinter` konteyneri).
