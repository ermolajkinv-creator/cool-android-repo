# Репозитории с подписанными индексами F-Droid v2

Файл `fdroid.jsonl.gz` содержит по одной записи на пакет в каждом источнике. Один пакет может встречаться в нескольких репозиториях, где у него могут различаться версия и ключ подписи. При сборке общего каталога `tools/merge.py` объединяет карточки с одним идентификатором и сохраняет варианты. Файлы APK остаются у поставщиков.

В таблице 23 источника. Нажми на название, чтобы сверить отпечаток сертификата репозитория. Для 20 дополнительных источников ссылки ведут на конкретные версии списков Droid-ify и Neo Store. Отпечатки закреплены в [tools/fdroid.py](../tools/fdroid.py). У Collabora Office скрипт обращается к домену `pkgs.collaboraoffice.com`, указанному в подписанном индексе.

| Репозиторий и источник отпечатка | Подписанный указатель | Данные |
|---|---|---|
| [F-Droid](https://f-droid.org/en/docs/Release_Channels_and_Signing_Keys/) | [entry.jar](https://f-droid.org/repo/entry.jar) | [index-v2.json](https://f-droid.org/repo/index-v2.json) |
| [IzzyOnDroid](https://apt.izzysoft.de/fdroid/) | [entry.jar](https://apt.izzysoft.de/fdroid/repo/entry.jar) | [index-v2.json](https://apt.izzysoft.de/fdroid/repo/index-v2.json) |
| [Guardian Project](https://guardianproject.info/fdroid/) | [entry.jar](https://guardianproject.info/fdroid/repo/entry.jar) | [index-v2.json](https://guardianproject.info/fdroid/repo/index-v2.json) |
| [KDE](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L301) | [entry.jar](https://cdn.kde.org/android/stable-releases/fdroid/repo/entry.jar) | [index-v2.json](https://cdn.kde.org/android/stable-releases/fdroid/repo/index-v2.json) |
| [Fedilab](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L192) | [entry.jar](https://fdroid.fedilab.app/repo/entry.jar) | [index-v2.json](https://fdroid.fedilab.app/repo/index-v2.json) |
| [FUTO](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L332) | [entry.jar](https://app.futo.org/fdroid/repo/entry.jar) | [index-v2.json](https://app.futo.org/fdroid/repo/index-v2.json) |
| [MM20 Apps](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L338) | [entry.jar](https://fdroid.mm20.de/repo/entry.jar) | [index-v2.json](https://fdroid.mm20.de/repo/index-v2.json) |
| [SpiritCroc](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L282) | [entry.jar](https://s2.spiritcroc.de/fdroid/repo/entry.jar) | [index-v2.json](https://s2.spiritcroc.de/fdroid/repo/index-v2.json) |
| [Molly](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L158) | [entry.jar](https://molly.im/fdroid/foss/fdroid/repo/entry.jar) | [index-v2.json](https://molly.im/fdroid/foss/fdroid/repo/index-v2.json) |
| [Bitwarden](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L213) | [entry.jar](https://mobileapp.bitwarden.com/fdroid/repo/entry.jar) | [index-v2.json](https://mobileapp.bitwarden.com/fdroid/repo/index-v2.json) |
| [SimpleX Chat](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L314) | [entry.jar](https://app.simplex.chat/fdroid/repo/entry.jar) | [index-v2.json](https://app.simplex.chat/fdroid/repo/index-v2.json) |
| [Brave Browser](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L389) | [entry.jar](https://brave-browser-apk-release.s3.brave.com/fdroid/repo/entry.jar) | [index-v2.json](https://brave-browser-apk-release.s3.brave.com/fdroid/repo/index-v2.json) |
| [IronFox](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L369) | [entry.jar](https://fdroid.ironfoxoss.org/fdroid/repo/entry.jar) | [index-v2.json](https://fdroid.ironfoxoss.org/fdroid/repo/index-v2.json) |
| [Breezy Weather](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L344) | [entry.jar](https://breezy-weather.github.io/fdroid-repo/fdroid/repo/entry.jar) | [index-v2.json](https://breezy-weather.github.io/fdroid-repo/fdroid/repo/index-v2.json) |
| [Keyguard](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L350) | [entry.jar](https://gh.artemchep.com/keyguard-repo-fdroid/repo/entry.jar) | [index-v2.json](https://gh.artemchep.com/keyguard-repo-fdroid/repo/index-v2.json) |
| [Cryptomator](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L294) | [entry.jar](https://static.cryptomator.org/android/fdroid/repo/entry.jar) | [index-v2.json](https://static.cryptomator.org/android/fdroid/repo/index-v2.json) |
| [Session](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L248) | [entry.jar](https://fdroid.getsession.org/fdroid/repo/entry.jar) | [index-v2.json](https://fdroid.getsession.org/fdroid/repo/index-v2.json) |
| [Threema Libre](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L241) | [entry.jar](https://releases.threema.ch/fdroid/repo/entry.jar) | [index-v2.json](https://releases.threema.ch/fdroid/repo/index-v2.json) |
| [Collabora Office](https://github.com/Droid-ify/client/blob/82553dc6e3993c1e7d2f03621e22af3a0c69095a/app/src/main/kotlin/com/looker/droidify/model/Repository.kt#L172) | [entry.jar](https://pkgs.collaboraoffice.com/downloads/fdroid/repo/entry.jar) | [index-v2.json](https://pkgs.collaboraoffice.com/downloads/fdroid/repo/index-v2.json) |
| [Etopa](https://github.com/NeoApplications/Neo-Store/blob/1eda32476b9b45ec6f3a7dddca76146abe31358a/src/main/kotlin/com/machiav3lli/fdroid/data/database/entity/Repository.kt#L712) | [entry.jar](https://ltheinrich.de/fdroid/repo/entry.jar) | [index-v2.json](https://ltheinrich.de/fdroid/repo/index-v2.json) |
| [Kuschku](https://github.com/NeoApplications/Neo-Store/blob/1eda32476b9b45ec6f3a7dddca76146abe31358a/src/main/kotlin/com/machiav3lli/fdroid/data/database/entity/Repository.kt#L694) | [entry.jar](https://repo.kuschku.de/fdroid/repo/entry.jar) | [index-v2.json](https://repo.kuschku.de/fdroid/repo/index-v2.json) |
| [Tagesschau](https://github.com/NeoApplications/Neo-Store/blob/1eda32476b9b45ec6f3a7dddca76146abe31358a/src/main/kotlin/com/machiav3lli/fdroid/data/database/entity/Repository.kt#L820) | [entry.jar](https://fdroid.tagesschau.de/repo/entry.jar) | [index-v2.json](https://fdroid.tagesschau.de/repo/index-v2.json) |
| [xarantolus](https://github.com/NeoApplications/Neo-Store/blob/1eda32476b9b45ec6f3a7dddca76146abe31358a/src/main/kotlin/com/machiav3lli/fdroid/data/database/entity/Repository.kt#L937) | [entry.jar](https://raw.githubusercontent.com/xarantolus/fdroid/main/fdroid/repo/entry.jar) | [index-v2.json](https://raw.githubusercontent.com/xarantolus/fdroid/main/fdroid/repo/index-v2.json) |

Названия, краткие описания, имена авторов, категории, ссылки и сведения о сборках взяты из этих индексов. [Исходные метаданные F-Droid](https://gitlab.com/fdroid/fdroiddata) опубликованы под [GNU AGPL](https://gitlab.com/fdroid/fdroiddata/-/blob/master/LICENSE). Поле `license` относится к указанному приложению. Права на приложения, названия и изображения принадлежат их владельцам. Для показанных в витрине значков см. [ICONS.md](ICONS.md).

## Как обновить данные

В корне проекта с Python 3.10+ и OpenSSL 3 выполни

```sh
python3 tools/fdroid.py
python3 tools/test_fdroid.py
```

Команда импорта сначала загружает `entry.jar` по HTTPS. Она проверяет подпись CMS, сравнивает сертификат фактического подписанта с заранее сохранённым отпечатком и проверяет цепочку SHA-256 от манифеста до всего `index-v2.json`. Изменение ключа, неожиданный формат или устаревший индекс останавливают импорт. При ошибке сохраняется прежний файл. Если сервер успел обновить индекс между двумя запросами, повтори загрузку. Отпечатки при смене ключей нужно сверять с публикациями владельцев.

Для повторной сборки из уже загруженных пар `<домен>.jar` и `<домен>.json` доступен флаг `--offline ПАПКА`. В этом режиме возраст данных не проверяется. Проверки подписи и контрольных сумм сохраняются. Новую версию общего каталога после импорта нужно собрать и подписать отдельно.

## Что попадает в каталог

- Требуются обычный APK, один сертификат, положительный код версии и объявленный `targetSdk` от 24. Сборки с `maxSdk` ниже 26 отбрасываются.
- Для каждого пакета в каждом репозитории скрипт сначала ищет подходящие сборки с поддержкой `arm64-v8a` или без указанных нативных библиотек. Только при их отсутствии он рассматривает сборки для `armeabi-v7a`, `x86` и `x86_64`. Перед установкой клиент проверяет совместимость с процессором и версией Android устройства.
- В выбранной группе скрипт берёт наибольший `versionCode`. При совпадении предпочтение получает рекомендованный репозиторием ключ подписи.
- Исключаются дополнительные каналы выпуска и версии с отметками `KnownVuln`, `DisabledAlgorithm`, `NoSourceSince`, `SourceArchived` или `ApplicationDebuggable`. Качество и полнота этих отметок зависят от источника. Проверка подписи подтверждает происхождение, но не гарантирует безопасность приложения.
- MM20 Apps, IronFox и Collabora Office публикуют ночные или тестовые сборки под отдельными идентификаторами пакетов. Скрипт исключает их через `preview_ids`, даже если поставщик оставил поле `releaseChannels` пустым.
- Приоритет языков в названии и описании — русский, английский, первый доступный перевод. Время указано в миллисекундах Unix. `abi` хранит список через запятую. Если данных нет, поле пропускается. `signer` содержит SHA-256 сертификата APK, а `sha256` — SHA-256 файла APK.

## Проверка живых ссылок

С Android SDK Build Tools в PATH можно проверить пять APK из F-Droid, IzzyOnDroid, Guardian Project, Fedilab и Etopa. Понадобится интернет. Скрипт сверит размер, контрольную сумму, подпись, идентификатор пакета и код версии во временной папке. APK не запускаются и не устанавливаются.

```sh
TERRA_LIVE=1 python3 tools/test_fdroid.py -v
```

Поставщики иногда удаляют старые сборки. Если скачивание перестало работать, обнови индекс и повтори проверку.
