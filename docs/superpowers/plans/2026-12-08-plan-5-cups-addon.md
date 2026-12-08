# Home Print — Plan 5: Home Print CUPS eklentisi (USB yazıcılar)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** HAOS kutusuna takılan USB yazıcıyı CUPS kuyruğu olarak kendiliğinden kuran, Ingress'te küçük bir yönetim sayfası olan ve kuyrukları mDNS ile duyuran bir HA eklentisi. Home Print kuyruğu bugünkü keşif akışıyla bulur.

**Architecture:** Debian tabanlı imajda s6 dört servis çalıştırır: `dbus`, `avahi`, `cupsd`, `manager`. `manager` tek bir Python süreci (yalnızca stdlib). İçinde bir yönetim sayfası (`http.server`) ve 30 saniyede bir çalışan bir tarama döngüsü (`reconcile`) var. Döngü USB yazıcıları bulur, sürücü seçer ve `lpadmin` ile kuyruk kurar. CUPS ile konuşan her şey `Runner` arayüzünden geçer. Böylece mantık, kayıtlı komut çıktılarıyla birim testinde sınanır. Gerçek CUPS ile uçtan uca test CI'da Docker'da, kâğıtsız sanal yazıcıyla yapılır.

**Tech Stack:** Debian trixie (HA base-debian), CUPS, cups-filters, Avahi, ipp-usb, s6-overlay (base imajda var), Python 3 stdlib. Testler: pytest (mevcut `requirements_test.txt`), Docker, GitHub Actions (buildx + QEMU).

**Spec:** `docs/superpowers/specs/2026-12-08-home-print-cups-design.md`

## Kararlar (spec'in önüne geçer)

- **Ruling A — imaj adı:** `image: ghcr.io/ada-kilinc/{arch}-home-print-cups`, yani her mimariye ayrı imaj. Neden: HA base imajları mimari başına yayınlanıyor (`ghcr.io/home-assistant/{arch}-base-debian`), `{arch}` biçimi belgede hâlâ destekleniyor ve manifest birleştirme işi kalkıyor. Spec 7.2'deki "tek multi-arch imaj" yerine bu geçerli.
- **Ruling B — sabit Ingress portu:** `ingress_port: 8632`. Neden: Port 0 olsaydı portu Supervisor API'sinden okumak gerekirdi. Bu da CI'daki testi ve yerel çalıştırmayı zorlaştırırdı. Çakışma ihtimali düşük, çakışırsa günlükte açık bir hata verilir. Spec 7.2'deki `ingress_port: 0` yerine bu geçerli.
- **Ruling C — Avahi ana makine adı:** Sabit `home-print-cups`. Neden: HAOS'un ana makine adını okumak `hassio_api` gerektirirdi. Spec'teki `<ana makine adı>-cups` yalnızca öneriydi.
- **Ruling D — `virtual_printer` seçeneği (yeni, Ada onaylamalı):** Varsayılanı `false`. Açılınca eklenti, kâğıt basmayan bir sanal yazıcı (`ippeveprinter`) ve ona bağlı `Home_Print_Virtual` kuyruğunu kurar. Neden: Avahi denemesi (Görev 3), CI'daki uçtan uca test ve kullanıcının "Home Print ↔ eklenti yolu çalışıyor mu" sorusu aynı şeyle cevaplanır. Kâğıt harcanmaz, ayrıca test iskeleti yazmak gerekmez.
- **Ruling F — ayrı repo (Ada'nın kararı, Görev 10'dan sonra):** Eklenti `ada-kilinc/home-print-addons` reposuna, geçmişiyle birlikte taşındı (`git filter-repo`). Yeni repoda dosya yolları aynı kalıyor (`cups/`, `repository.yaml`, `scripts/cups_package_diff.py`, `tests/test_cups_package_diff.py`, iki workflow ve issue şablonu). İmaj adları değişmiyor; GHCR paketlerine yeni repo için yazma izni verilir. Yeni repo `main`'den test imajı, `cups-v*` etiketinden sürüm imajı yayınlar. Görev 11 ve 12 bu repoya göre yapılır. Home Print reposuna yalnızca belgeler ve README'deki bağlantı girer, `cups-dev` dalı kapatılır.
- **Ruling E — IPP-over-USB yazıcıların bulunması:** `ipp-usb` yazıcıyı loopback'te DNS-SD ile duyurur. `manager` bunu `avahi-browse -rpt _ipp._tcp` çıktısındaki `127.0.0.1`/`::1` kayıtlarından okur. Aynı yazıcının `usb://` kaydı, TXT'deki `usb_SER` seri numarasıyla eşleşirse atlanır. Seri yoksa marka ve modelle eşleşirse atlanır. **Test edilemiyor:** Çıktı biçimleri belgelerden yazılmış sentetik fixture'lardır ve öyle işaretlenir.

## Global Constraints

- Eklenti: `name: Home Print CUPS`, `slug: home_print_cups`, `stage: experimental`, `arch: [aarch64, amd64]`. Geliştirme sürümü `0.1.0-dev.N`, ilk yayın `0.1.0`.
- `config.yaml` anahtarları: `usb: true`, `udev: true`, `host_network: true`, `ingress: true`, `ingress_port: 8632`, `panel_admin: true`, `panel_icon: mdi:printer`, `panel_title: Printers`. `privileged`, `full_access`, `hassio_api` ve `homeassistant_api` yok.
- Seçenekler: `paper_size: A4` (şema `list(A4|Letter)`), `virtual_printer: false` (şema `bool`).
- Temel imaj: `ghcr.io/home-assistant/{arch}-base-debian:trixie`. Görev 1 bu etiketin varlığını doğrular, yoksa `bookworm` kullanılır.
- Paketler: `cups cups-filters cups-ipp-utils hplip printer-driver-gutenprint printer-driver-splix printer-driver-foo2zjs printer-driver-brlaser ipp-usb avahi-daemon avahi-utils dbus python3`. Debian'da bulunmayan paket listeden çıkarılır ve `DOCS.md`'ye yazılır.
- Kalıcı veri: CUPS ayarları `/data/cups` (ilk açılışta imajdaki varsayılanlar kopyalanır, `/etc/cups` oraya bağlanır), durum `/data/state.json`.
- CUPS: `Listen *:631`, `WebInterface No`, `DefaultShared Yes`, `BrowseLocalProtocols dnssd`, `ServerAlias *`. `/` için `Allow @LOCAL` ve `localhost`, `/admin` için yalnızca `localhost`. Hiçbir yerde parola yok.
- Yönetim sayfası: `0.0.0.0:8632` adresinde dinler. Yalnızca soket eş adresi `ALLOWED_IP` olan istekleri kabul eder (varsayılan `172.30.32.2`, ortam değişkeniyle değiştirilebilir). Diğerlerine 403 döner, `X-Forwarded-For` gibi başlıklara bakılmaz. Bağlantılar görelidir, arayüz İngilizce.
- Kuyruk adı: `[A-Za-z0-9_-]`, en fazla 127 karakter, çakışırsa `_2`, `_3`… eklenir. Tarama aralığı 30 sn.
- Kod `cups/rootfs/opt/home_print_cups/home_print_cups/` altında, testler `cups/tests/` altında. Çalıştırma: `pytest -q cups/tests`. ruff, `cups` klasörünü de kapsar.
- Sürümler: `cups-vX.Y.Z` etiketi, **GitHub Release yok**, notlar `cups/CHANGELOG.md`'de. `release.yml`'a dokunulmaz.
- Her şey `cups-dev` dalında yapılır. `main`'e birleştirme yalnızca Görev 11 geçince ve Ada'nın onayıyla olur (Görev 12).
- Commit yazarı `Ada Kılınç <adakilinc23@gmail.com>`, mesaj sonunda yalnızca `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. GitHub'daki her şey İngilizce.

## Review Focus

1. **Seri numarası olmayan iki aynı model yazıcı:** Cihaz anahtarı `device-uri`'ye düşer, iki ayrı kuyruk kurulur (`_2`). Testi Görev 4'te.
2. **`lpadmin` hata verir (bozuk PPD, CUPS kapalı):** Hata durumda saklanır ve sayfada görünür. Aynı cihaz her 30 saniyede bir yeniden denenmez, yalnızca Rescan'de ya da cihaz yeniden takılınca denenir. Testi Görev 6'da.
3. **Boşluklu ya da ASCII dışı model adı** ("Brother HL-1110 series", "Kyocera ÉCOSYS"): Kuyruk adı kurala uyar. Testi Görev 4'te.
4. **LAN'dan 8632'ye `X-Forwarded-For: 172.30.32.2` başlıklı istek:** 403 döner. Testi Görev 7'de.
5. **631 başka bir CUPS eklentisi tarafından kullanılıyor:** `lpstat -r` "scheduler is not running" der. Sayfa üstte bir uyarı gösterir, günlüğe tek bir açık hata yazılır. Testi Görev 7'de.

---

### Task 1: Eklenti iskeleti ve CI'da imaj derleme

**Files:**
- Create: `repository.yaml` (`name: Home Print add-ons`, `url: https://github.com/ada-kilinc/home-print`, `maintainer: Ada Kılınç`)
- Create: `cups/config.yaml`, `cups/Dockerfile` (`ARG BUILD_FROM`, `FROM $BUILD_FROM`, apt ile paketler, `COPY rootfs /`)
- Create: `cups/tests/check_drivers.sh`
- Create: `.github/workflows/cups.yml`

**Interfaces:**
- Produces: `cups.yml` işi, `cups-dev` dalına push'ta ve `cups-v*` etiketinde `ghcr.io/ada-kilinc/{arch}-home-print-cups:<config.yaml version>` imajını gönderir. PR'larda yalnızca derler.

- [ ] **Step 1:** `ghcr.io/home-assistant/aarch64-base-debian:trixie` ve `amd64-base-debian:trixie` etiketlerinin var olduğunu `docker manifest inspect` ile doğrula. Yoksa `bookworm` kullan ve bunu commit mesajına yaz.
- [ ] **Step 2:** `check_drivers.sh <image>` yaz. Script imajda `cupsd` başlatır, `lpinfo -m` çıktısında `splix`, `foo2zjs`, `brlaser`, `hpcups` ya da `hplip`, `gutenprint` ve `everywhere` girdilerinin her birinden en az birini arar. Biri eksikse adını yazar ve 1 ile çıkar.
- [ ] **Step 3:** `cups.yml` yaz. Matris `[amd64, aarch64]`, aarch64 için QEMU kullanılır. `BUILD_FROM` mimariye göre verilir. Sürüm `cups/config.yaml`'dan okunur. amd64'te `check_drivers.sh` çalışır. Push koşulu: `refs/heads/cups-dev` ya da `refs/tags/cups-v*`. İş `paths: [cups/**, .github/workflows/cups.yml]` ile sınırlanır.
- [ ] **Step 4:** Yerelde `docker build --build-arg BUILD_FROM=ghcr.io/home-assistant/amd64-base-debian:trixie -t hpc cups && cups/tests/check_drivers.sh hpc` çalıştır. Beklenen: çıkış kodu 0. Eksik paket varsa Global Constraints'e göre çıkar.
- [ ] **Step 5:** `pytest -q tests/test_release_zip.py` çalıştır, PASS olmalı. Push et ve `cups-dev` için CI'da `HACS validation`, `hassfest` ve `cups` işlerinin yeşil olduğunu gör. HACS kırmızıysa dur, spec 6'daki yedek plan (ayrı repo) için Ada'ya dön.
- [ ] **Step 6:** Commit: `feat(cups): add the add-on skeleton and image build`.

### Task 2: CUPS, Avahi ve sanal yazıcı servisleri

**Files:**
- Create: `cups/rootfs/etc/cups/cupsd.conf` (Global Constraints'teki değerler), `cups/rootfs/etc/avahi/avahi-daemon.conf` (`host-name=home-print-cups`, `use-ipv6=yes`, `publish-workstation=no`)
- Create: `cups/rootfs/etc/s6-overlay/s6-rc.d/{dbus,avahi,cupsd,manager}/` (`type`, `run`, `dependencies.d`), `cups/rootfs/etc/cont-init.d/` ya da `init-data` oneshot (ilk açılışta `/data/cups` kopyası ve `/etc/cups` bağlantısı)
- Create: `cups/tests/smoke.sh`

**Interfaces:**
- Produces: Çalışan `cupsd` (631) ve DNS-SD duyurusu. `virtual_printer: true` ise `ippeveprinter -p 8501 -d /tmp/virtual-spool -k -f application/pdf,image/jpeg,image/pwg-raster "Home Print Virtual"` ve `lpadmin -p Home_Print_Virtual -E -v ipp://localhost:8501/ipp/print -m everywhere`. Bu görevde `manager` yalnızca bu sanal kuyruğu kurar, sonra uyur. Görev 7'de değişecek.

- [ ] **Step 1:** `smoke.sh <image>` yaz. Script `/data/options.json` = `{"paper_size":"A4","virtual_printer":true}` ile konteyneri `--network host` olarak başlatır, en fazla 60 sn `lpstat -p Home_Print_Virtual` bekler. Sonra konteynerde `avahi-browse -rpt _ipp._tcp` çıktısında `rp=printers/Home_Print_Virtual` arar. Son olarak konteyneri yeniden başlatıp kuyruğun hâlâ durduğunu (`/data` kalıcılığı) doğrular.
- [ ] **Step 2:** `smoke.sh hpc` çalıştır. Beklenen: FAIL (servisler yok).
- [ ] **Step 3:** Servisleri ve ayar dosyalarını yaz. `run` betikleri seçenekleri `bashio::config` ile okur.
- [ ] **Step 4:** Yeniden derle ve `smoke.sh hpc` çalıştır. Beklenen: PASS. CI'da `cups.yml`'ın amd64 adımına `smoke.sh`'yi ekle. Runner'da Avahi çakışması olursa mDNS kontrolü yalnızca CI'da atlanabilir, ama atlandığı açıkça loglanmalı.
- [ ] **Step 5:** `cups/config.yaml` sürümünü `0.1.0-dev.1` yap, push et ve CI'nin iki imajı da gönderdiğini gör.
- [ ] **Step 6:** Commit: `feat(cups): run CUPS and Avahi with an optional virtual printer`.

### Task 3: Avahi denemesi Ada'nın Pi'sinde — DURMA NOKTASI

Elle yapılır, Ada ile birlikte. Bu görev geçmeden Görev 4'e başlanmaz.

- [ ] **Step 1:** Ada'dan HAOS'un 64 bit olduğunu doğrulamasını iste (Ayarlar → Sistem → Donanım'da kart adı `rpi4-64` olmalı). 32 bit ise dur ve test planını Ada ile yeniden konuş.
- [ ] **Step 2:** GHCR'da iki paketi de herkese açık yap (Ada'nın onayıyla, ilk seferde paket ayarlarından).
- [ ] **Step 3:** Ada eklenti mağazasında "Repositories"e `https://github.com/ada-kilinc/home-print#cups-dev` ekler. Mağazada "Home Print CUPS (experimental)" görünmeli. Görünmezse `#dal` biçimi desteklenmiyor demektir: geçici `ada-kilinc/home-print-cups-test` reposu açmayı Ada'ya öner.
- [ ] **Step 4:** Ada eklentiyi kurar, `virtual_printer: true` yapar ve başlatır. Günlükte hata olmamalı.
- [ ] **Step 5:** Kontroller (her birinin sonucunu Ada'dan al ve plana not düş):
  - Ayarlar → Cihazlar'da Home Print "Home Print Virtual"ı keşfedilmiş olarak gösteriyor.
  - Dizüstünden `ping homeassistant.local` çalışıyor.
  - HA'nın daha önce keşfettiği başka cihazlar hâlâ duruyor, yeni keşifler gelmeye devam ediyor.
  - Eklenti günlüğünde Avahi "Host name conflict" ya da benzeri bir uyarı vermiyor.
- [ ] **Step 6:** Ada sanal yazıcıyı Home Print'e ekler ve karttan 1 sayfalık bir PDF gönderir. Kâğıt çıkmaz. İş "completed" olmalı.
- [ ] **Step 7:** Geçtiyse Görev 4'e geç. Geçmediyse dur: spec 7.3'teki yedek plan (Supervisor discovery) için tasarım belgesini güncelle ve Ada'ya sun.

### Task 4: USB yazıcıları bulma ve kalıcı durum

**Files:**
- Create: `cups/rootfs/opt/home_print_cups/home_print_cups/{__init__,devices,state}.py`
- Create: `cups/tests/conftest.py` (paket yolunu `sys.path`'e ekler), `cups/tests/test_devices.py`, `cups/tests/test_state.py`
- Create: `cups/tests/fixtures/lpinfo_lv_*.txt`, `avahi_browse_ippusb.txt` (sentetik, dosya başında `# synthetic: format from lpinfo(8)/avahi-browse(1)` yazar)

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class UsbPrinter: key: str; uri: str; make: str; model: str; serial: str | None; device_id: str; ipp_usb: bool`
  - `parse_lpinfo_lv(text: str) -> list[UsbPrinter]`: yalnızca `usb://` girdileri. `key` = `usb:<serial>`, seri yoksa `uri:<uri>`.
  - `parse_ipp_usb(avahi_text: str) -> list[UsbPrinter]`: yalnızca loopback kayıtları, `ipp_usb=True`, `uri` = `ipp://localhost:<port>/<rp>`, `key` = `usb:<usb_SER>`, yoksa `uri:<uri>`.
  - `merge_printers(usb: list[UsbPrinter], ipp_usb: list[UsbPrinter]) -> list[UsbPrinter]` (Ruling E).
  - `queue_name(make: str, model: str, taken: set[str]) -> str`
  - `@dataclass class QueueRecord: queue: str; driver: str; chosen_by: Literal["auto", "user"]; error: str | None = None`, `@dataclass class State: queues: dict[str, QueueRecord]; ignored: set[str]`, `load_state(path: Path) -> State` (dosya yoksa ya da bozuksa boş State, bozuksa `.bad` diye yedekler), `save_state(path: Path, state: State) -> None` (geçici dosya + `replace`).

- [ ] **Step 1:** Testleri yaz:
  - `test_parse_samsung_with_serial` → `key == "usb:Z5ZDBJBZ00123"`, `make == "Samsung"`, `model == "SCX-4623F Series"`
  - `test_two_identical_without_serial_have_distinct_keys` (Review Focus 1)
  - `test_ipp_usb_hides_matching_usb_entry` ve `test_ipp_usb_without_serial_matches_by_model`
  - `test_queue_name_sanitizes` → `queue_name("Brother", "HL-1110 series", set()) == "Brother_HL-1110_series"`, `queue_name("Kyocera", "ÉCOSYS P2135d", set()) == "Kyocera_COSYS_P2135d"`, `queue_name("A", "B", {"A_B"}) == "A_B_2"`, 200 karakterlik model → `len <= 127` (Review Focus 3)
  - `test_state_roundtrip`, `test_corrupt_state_is_backed_up_and_empty`
- [ ] **Step 2:** `pytest -q cups/tests` çalıştır, FAIL olmalı (modül yok).
- [ ] **Step 3:** `devices.py` ve `state.py`'yi yaz. `device_id` alanları (`MFG`/`MANUFACTURER`, `MDL`/`MODEL`, `CMD`/`COMMAND SET`) büyük-küçük harfe duyarsız okunur.
- [ ] **Step 4:** `pytest -q cups/tests` çalıştır, PASS olmalı. `ruff check cups && ruff format --check cups` temiz olmalı.
- [ ] **Step 5:** Commit: `feat(cups): find USB printers and keep add-on state`.

### Task 5: Sürücü eşleştirme

**Files:**
- Create: `cups/rootfs/opt/home_print_cups/home_print_cups/drivers.py`, `cups/tests/test_drivers.py`
- Create: `cups/tests/fixtures/lpinfo_m.txt`. Görev 1'deki imajdan gerçek `lpinfo -m` çıktısıdır, yalnızca Samsung, HP, Brother, Generic ve `everywhere` satırları tutulur. Dosya başına `# captured from home-print-cups <sürüm> image` yazılır.

**Interfaces:**
- Consumes: `UsbPrinter` (Görev 4)
- Produces: `@dataclass(frozen=True) class Driver: name: str; make_model: str`, `parse_lpinfo_m(text: str) -> list[Driver]`, `pick_driver(printer: UsbPrinter, drivers: list[Driver]) -> Driver | None`, `search_drivers(drivers: list[Driver], query: str, limit: int = 50) -> list[Driver]`

Kural (`pick_driver`): `ipp_usb` yazıcı için her zaman `everywhere`. Diğerlerinde aday, `make_model`'i yazıcının markasıyla başlayan ve modelin ilk kelimesini (ör. `SCX-4623F`, `1020`) bütün bir kelime olarak içeren sürücüdür. Adaylar arasında aile sırası uygulanır: `splix` > `foo2zjs` > `brlaser` > `hpcups`/`hplip` > `gutenprint` > diğerleri. Aynı ailede kısa `make_model` önce gelir. Özel aday yoksa: `CMD` içinde `PCL` geçiyorsa genel PCL sürücüsü, `POSTSCRIPT` geçiyorsa genel PostScript sürücüsü seçilir, ikisi de yoksa `None` döner.

- [ ] **Step 1:** Testleri yaz (beklenen `name`'ler fixture'daki gerçek satırlardan kopyalanır):
  - `test_samsung_scx4623f_gets_splix`
  - `test_hp_laserjet_1020_gets_foo2zjs` (hplip bu model için kapalı kaynak eklenti istiyor)
  - `test_brother_hl1110_gets_brlaser`
  - `test_unknown_pcl_printer_gets_generic_pcl`
  - `test_unknown_printer_without_cmd_gets_none`
  - `test_ipp_usb_gets_everywhere`
  - `test_search_is_case_insensitive_and_limited`
- [ ] **Step 2:** `pytest -q cups/tests/test_drivers.py` çalıştır, FAIL olmalı.
- [ ] **Step 3:** `drivers.py`'yi yaz.
- [ ] **Step 4:** `pytest -q cups/tests` çalıştır, PASS olmalı.
- [ ] **Step 5:** Commit: `feat(cups): pick a driver for a USB printer`.

### Task 6: Kendiliğinden kurulum (`reconcile`)

**Files:**
- Create: `cups/rootfs/opt/home_print_cups/home_print_cups/{cups,autosetup}.py`, `cups/tests/test_autosetup.py`

**Interfaces:**
- Consumes: Görev 4 ve 5'teki her şey.
- Produces:
  - `class CupsError(Exception)`, `class Runner(Protocol): def run(self, args: list[str]) -> str`, `class SubprocessRunner` (60 sn zaman aşımı, sıfır dışı çıkışta stderr ile `CupsError`)
  - `scan(runner: Runner) -> list[UsbPrinter]` (`lpinfo -l -v` + `avahi-browse -rpt _ipp._tcp` → `merge_printers`)
  - `reconcile(runner: Runner, state: State, paper_size: str, *, force: bool = False) -> tuple[State, list[UsbPrinter]]`
  - `set_driver(runner, state, key, driver_name) -> State` (`chosen_by="user"`), `remove_queue(runner, state, key) -> State` (cihaz bağlıysa `ignored`'a ekler), `setup_again(runner, state, key) -> State` (`ignored`'dan çıkarır, kaydı siler, `reconcile(force=True)` çağırır)

Kurulum çağrısı: `lpadmin -p <queue> -E -v <uri> -m <driver> -o printer-is-shared=true`. Ek olarak sürücülü kuyrukta `-o PageSize=<A4|Letter>`, `everywhere` kuyruğunda `-o media-default=iso_a4_210x297mm` ya da `na_letter_8.5x11in`.

- [ ] **Step 1:** Testleri `FakeRunner` ile yaz. `FakeRunner` komuta göre fixture döndürür ve çağrıları kaydeder:
  - `test_new_samsung_creates_queue_with_splix_and_a4`: Tam `lpadmin` argüman listesi assert edilir.
  - `test_known_device_is_not_reinstalled`
  - `test_user_choice_is_never_overwritten`
  - `test_ignored_device_is_skipped` ve `test_setup_again_reinstalls`
  - `test_remove_connected_printer_ignores_it`, `test_remove_unplugged_printer_forgets_it`
  - `test_lpadmin_failure_is_recorded_and_not_retried_until_force` (Review Focus 2)
  - `test_no_driver_records_error_no_driver`: `error == "no_driver"`, `lpadmin` çağrılmaz.
  - `test_letter_paper_for_everywhere_queue`
- [ ] **Step 2:** `pytest -q cups/tests/test_autosetup.py` çalıştır, FAIL olmalı.
- [ ] **Step 3:** `cups.py` ve `autosetup.py`'yi yaz. `reconcile` her çağrıda durumu yalnızca değiştiyse kaydeder (kaydı çağıran yapar).
- [ ] **Step 4:** `pytest -q cups/tests` çalıştır, PASS olmalı.
- [ ] **Step 5:** Commit: `feat(cups): set up queues for USB printers on their own`.

### Task 7: Yönetim sayfası ve `manager` süreci

**Files:**
- Create: `cups/rootfs/opt/home_print_cups/home_print_cups/{web,status,__main__}.py`, `.../static/{index.html,app.js,style.css}`
- Modify: `cups/rootfs/etc/s6-overlay/s6-rc.d/manager/run` (`python3 -m home_print_cups`)
- Create: `cups/tests/test_web.py`, `cups/tests/test_status.py`

**Interfaces:**
- Consumes: Görev 6'daki fonksiyonlar.
- Produces:
  - `parse_lpstat(text: str) -> dict[str, str]` (kuyruk → `"ready" | "printing" | "stopped"`), `scheduler_running(runner) -> bool`
  - `make_server(port: int, allowed_ip: str, manager: Manager) -> ThreadingHTTPServer`
  - `class Manager`: tek kilit altında `state`, son tarama ve `paper_size` tutar. Metotları `rescan()`, `printers() -> list[dict]`, `set_driver(key, name)`, `test_page(key)` (`lp -d <queue> /usr/share/cups/data/testprint`), `remove(key)`, `setup_again(key)`, `drivers(query)`. Ayrıca 30 sn'lik arka plan döngüsü var.
  - HTTP: `GET /` · `GET /api/printers` · `GET /api/drivers?q=` · `POST /api/rescan` · `POST /api/printers/<key>/driver` (JSON `{"driver": ...}`) · `POST /api/printers/<key>/test-page` · `POST /api/printers/<key>/remove` · `POST /api/printers/<key>/setup-again`. Bilinmeyen anahtar 404, hatalı gövde 400, `CupsError` 502 + `{"error": msg}` döner.
  - `/api/printers` öğesi: `{"key", "name", "queue", "connection": "usb"|"ipp-usb"|"virtual"|"other", "driver", "chosen_by": "auto"|"user"|"manual", "status": "ready"|"printing"|"stopped"|"not_connected"|"no_driver"|"ignored"|"error", "error"}`. En üst düzeyde `{"scheduler_running": bool, "printers": [...]}` döner.
  - `virtual_printer` Görev 2'deki gibi kalır, ama artık `manager` tarafından kurulur (`connection: "virtual"`).
  - CUPS'ta olup durumda kaydı olmayan kuyruklar (elle kurulanlar, ör. Görev 11'deki DeskJet) `key = "queue:<ad>"`, `connection: "other"`, `chosen_by: "manual"` ile listelenir. Otomatik kurulum bunlara hiç dokunmaz. Testi: `test_manual_queue_listed_and_left_alone`.

- [ ] **Step 1:** Testleri yaz:
  - `test_other_ip_gets_403`
  - `test_forwarded_header_does_not_help` (Review Focus 4)
  - `test_printers_json_shape`
  - `test_change_driver_calls_set_driver`
  - `test_unknown_key_404`
  - `test_cups_error_502`
  - `test_scheduler_down_flag` (Review Focus 5)
  - `test_index_uses_relative_urls`: `index.html` ve `app.js` içinde `"/api` ile başlayan bir yol olmamalı.
  - `test_parse_lpstat_states`
- [ ] **Step 2:** `pytest -q cups/tests` çalıştır, FAIL olmalı.
- [ ] **Step 3:** Yaz. Sayfa spec 7.5'teki içeriği gösterir. Test page ve Remove için `confirm()` onayı istenir. Üstte "Experimental — report how your printer works" metni ve issue şablonu bağlantısı olur. `scheduler_running` false ise kırmızı bir şerit çıkar: "CUPS is not running. Is another CUPS add-on using port 631?". Renkler `prefers-color-scheme` ile açık/koyu temaya uyar.
- [ ] **Step 4:** `pytest -q cups/tests` çalıştır, PASS olmalı. İmajı derle, `ALLOWED_IP=<docker ağ geçidi>` ve `virtual_printer: true` ile çalıştır. Sayfayı gerçek tarayıcıda aç, açık ve koyu temada ekran görüntüsü al, `docs/images/cups-page.png`'ye kaydet ve bak.
- [ ] **Step 5:** Sürümü `0.1.0-dev.2` yap. Commit: `feat(cups): add the Printers page`.

### Task 8: Kâğıtsız uçtan uca test (CI)

**Files:**
- Create: `cups/tests/e2e/test_e2e.py` (yalnızca `E2E_CUPS=1` iken çalışır, yoksa skip)
- Modify: `.github/workflows/cups.yml` (amd64 imajıyla konteyneri başlatıp `E2E_CUPS=1 pytest -q cups/tests/e2e`)

**Interfaces:**
- Consumes: Home Print'in `HomePrintClient(host, port, base_path, tls, verify_ssl, session)`, `print_job(data, *, document_format, job_name, user_name, options: PrintOptions)` ve `get_job(job_id)`. Görev 2'deki sanal kuyruk.

- [ ] **Step 1:** Testleri yaz:
  - `test_get_printer_attributes_via_cups`: `printer-uuid` dolu, `document-format-supported` içinde `application/pdf` var.
  - `test_print_pdf_reaches_virtual_printer`: `tests/fixtures/` altındaki 1 sayfalık PDF gönderilir, iş en fazla 60 sn içinde `completed` olur, `docker exec <c> ls /tmp/virtual-spool` boş değil.
  - `test_page_rejects_non_ingress_ip`: `127.0.0.1`'den `GET http://127.0.0.1:8632/` → 403.
- [ ] **Step 2:** Konteyner olmadan `E2E_CUPS=1 pytest -q cups/tests/e2e` çalıştır. Bağlantı hatasıyla FAIL olmalı.
- [ ] **Step 3:** CI adımını ekle, yerelde Docker ile çalıştır. Beklenen: PASS.
- [ ] **Step 4:** Commit: `test(cups): print through the add-on end to end without paper`.

### Task 9: Haftalık paket kontrolü

**Files:**
- Create: `scripts/cups_package_diff.py`, `tests/test_cups_package_diff.py`, `cups/packages.lock` (`dpkg-query -W -f '${Package} ${Version}\n'` çıktısı, sıralı)
- Create: `.github/workflows/cups-weekly.yml` (pazartesi 06:00 UTC: amd64 imajı derlenir, liste alınır, script çalışır)

**Interfaces:**
- Produces: `diff_packages(old: str, new: str) -> list[str]` (`"cups 2.4.10-3 -> 2.4.10-3+deb13u1"` biçiminde satırlar). CLI çıkış kodu: fark yoksa 0, varsa 1 ve satırlar stdout'a.

- [ ] **Step 1:** Testleri yaz: `test_no_change_empty`, `test_upgrade_listed`, `test_added_and_removed_listed`.
- [ ] **Step 2:** `pytest -q tests/test_cups_package_diff.py` çalıştır, FAIL olmalı.
- [ ] **Step 3:** Script'i ve workflow'u yaz. Fark varsa `cups-image-update` etiketli açık bir issue aranır. Varsa ona yorum eklenir, yoksa `gh issue create` ile yeni issue açılır (İngilizce, "Rebuild Home Print CUPS: Debian packages changed"). Workflow izinleri: `issues: write`. Release yapılırken `packages.lock` yenilenir (Görev 12).
- [ ] **Step 4:** `pytest -q` çalıştır, PASS olmalı. `gh workflow run cups-weekly.yml --ref cups-dev` ile bir kez çalıştır. `packages.lock` güncelse issue açılmamalı.
- [ ] **Step 5:** Commit: `ci(cups): check weekly for Debian package updates`.

### Task 10: Belgeler

**Files:**
- Create: `cups/DOCS.md`, `cups/CHANGELOG.md` (`## 0.1.0` altında ilk sürüm), `cups/translations/en.yaml` (`paper_size`, `virtual_printer` açıklamaları), `cups/icon.png` (128×128), `cups/logo.png` (~250×100, mevcut `brand/` görsellerinden)
- Create: `.github/ISSUE_TEMPLATE/usb-printer.yml`. Alanlar: yazıcı marka ve modeli, bağlantı (USB / IPP-over-USB), sayfada görünen sürücü ve "automatic/chosen by user", eklenti sürümü, HA sürümü, mimari, eklenti günlüğü. Hepsi zorunlu, günlük hariç.
- Modify: `README.md`. "USB printers (experimental)" bölümü eklenir: neyin test edildiği (sanal yazıcı, DeskJet üzerinden CUPS), neyin edilmediği (gerçek USB, sürücüler), "Add add-on repository" My Home Assistant düğmesi, geri bildirim çağrısı. `docs/images/cups-page.png` da eklenir.
- Modify: `CLAUDE.md`. "Working here" bölümüne `ruff check`/`ruff format --check`'in `cups`'ı da kapsadığı, `pytest -q cups/tests` ve eklenti sürümlerinin `cups-vX.Y.Z` etiketiyle (Release olmadan) yayınlandığı eklenir.

- [ ] **Step 1:** Dosyaları yaz. `DOCS.md` şunları içerir: kurulum, sayfanın kullanımı, `paper_size`, `virtual_printer`, port 631 çakışması, "anyone on your network can print to shared queues", "the USB path has not been tested on real hardware".
- [ ] **Step 2:** `ruff check custom_components tests scripts cups`, `ruff format --check custom_components tests scripts cups`, `pytest -q`, `pytest -q cups/tests`, `npm run format:check`, `npm run build:check` ve `npm test` çalıştır. Hepsi temiz olmalı.
- [ ] **Step 3:** Commit: `docs(cups): document the add-on and ask USB users for reports`.

### Task 11: Gerçek test Ada'nın Pi'sinde — DURMA NOKTASI

Elle yapılır, Ada ile birlikte. Baskı yalnızca Ada onay verince ve tek seferde yapılır.

- [ ] **Step 1:** Ada eklenti mağazasından eski `home-print#cups-dev` deposunu kaldırır, `home-print-addons`'u ekler ve eklentiyi oradan `0.1.0-dev.N` olarak kurar. `virtual_printer` kapalıdır.
- [ ] **Step 2:** Sayfa kenar çubuğunda açılıyor, şifre sormuyor, "No printers yet" gösteriyor ve Rescan çalışıyor mu kontrol et. Yönetici olmayan bir kullanıcıda panel görünmemeli.
- [ ] **Step 3:** DeskJet kuyruğu kurulur. Ada Advanced SSH & Web Terminal'de (koruma modu kapalı) `docker exec addon_<hash>_home_print_cups lpadmin -p DeskJet_Test -E -v ipp://<deskjet-ip>/ipp/print -m everywhere -o printer-is-shared=true` komutunu çalıştırır. Kuyruk sayfada görünmeli (connection `other`, chosen_by `manual`, otomatik kurulum ona dokunmaz).
- [ ] **Step 4:** Home Print "DeskJet_Test"i keşfeder ve Ada ekler. Durum, mürekkep sensörleri (gelmeyebilir, not et) ve kartta seçenekler kontrol edilir.
- [ ] **Step 5:** **Ada'nın onayıyla, tek sefer:** Karttan 1 sayfalık PDF CUPS kuyruğuna gönderilir. Kâğıt çıkmalı, iş `completed` olmalı.
- [ ] **Step 6:** Kuyruk silinir (`lpadmin -x DeskJet_Test`). Sonuçlar spec 8'deki tabloya "gerçek test" notu olarak işlenir. Commit: `docs(cups): record the real test on a Raspberry Pi 4`.

**Uygulamada:** Kapsayıcının adı HAOS'ta `app_<hash>_home_print_cups` oldu, `addon_` değil. Step 5 kâğıtsız yapıldı: Ada kâğıt istemedi. Kuyruğa `job-hold-until-default=indefinite` verildi, iş CUPS'ta bekletildi ve `cancel -a` ile iptal edildi. Sonuçlar spec 8'de.

### Task 12: Yayın — Ada'nın onayıyla

Ruling F'den sonra: Adım 1 ve etiket `home-print-addons`'ta, belgeler `home-print`'te.

- [ ] **Step 1:** `home-print-addons`'ta `cups/config.yaml` sürümünü `0.1.0` yap, `cups/packages.lock`'u amd64 imajından yenile. Commit: `chore: release cups 0.1.0`.
- [ ] **Step 2:** Ada'nın onayıyla `home-print-addons`'ta `cups-v0.1.0` etiketini at ve push et. CI imajları göndermeli. Bu repoda HACS olmadığı için GitHub Release açmak serbest; açılıp açılmayacağına Ada karar verir. `home-print`'te `cups-addon-docs` dalı (belgeler ve README bağlantısı) Ada'nın onayıyla `main`'e girer; `cups-dev` dalı silinir.
- [ ] **Step 3:** Ada eklentiyi `0.1.0`'a günceller. Eklenti açılmalı ve kuyruklar durmalı.
