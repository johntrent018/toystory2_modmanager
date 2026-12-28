# Russian Localization Guide (`ru_RU`) — Toy Story 2 Mod Manager

This document serves as the official **Localization Quality Assurance (LQA)** and **Cultural Quality Assurance (CQA)** reference for the Russian (`ru_RU`) translation of the **Toy Story 2 Mod Manager** (PC, 1999).

Unlike Arabic, *Toy Story 2: Buzz Lightyear to the Rescue!* (1999) had an official/retail Russian PC release (`ru_RU`), alongside an active Russian modding community. This guide documents how official Disney/Pixar Russia dubbing standards, legacy 1999 PC game strings, and modern Russian modding terminology were harmonized across all JSON localization files.

---

## 1. General Localization Principles

* **Official Disney/Pixar Russia Naming:** Character names and movie locations follow **Disney Russia's official theatrical/home-video dubbing** (e.g., *Buzz l'Éclair* → **Базз Лайтер**, *Papy Pépite / Stinky Pete* → **Вонючка Пит**, *Zig-Zag / Slinky* → **Спиралька**, *Pile-Poil / Bullseye* → **Булзай**) rather than literal translations of French-exclusive adaptations.
* **1999 PC Game Executable Alignment (`levels.json`):** Level titles match the exact strings extracted from the Russian PC executable (`ru_RU`), normalized from all-lowercase bitmap font text into proper Russian sentence case with full `ё` orthography.
* **Register & Tone Consistency:** Eliminated overly colloquial diminutives (such as *папочка* → **папке**) and raw English loanwords (such as *валидный* → **корректный**) in error dialogs to maintain a clean, professional software register while retaining natural gaming jargon (*моды*, *текстуры*, *озвучка*).
* **Typographical & Grammatical Standards:**
  * Consistent use of the Cyrillic letter **`ё`** (`побеждён`, `самолёт`, `налёт`, `взлёт`), Russian typographic guillemets (`«...»`), and em-dashes (`—`).
  * Proper noun-adjective ordering and case agreement around dynamic placeholders (e.g., `({version} версия)` in `settings.json`).
  * Strict preservation of placeholders (`{name}`, `{version}`, `{file}`, etc.), escape sequences (`\n`), symbols (`✔`, `✘`, `↻`), URLs, and brand/technical identifiers (`Toy Story 2`, `Discord`, `GitHub`, `GNU GPL v3`, `ToyTwoToolbox`, `NGN`, `BMP`, `.zip`, `.wav`).

---

## 2. Core Glossary & Terminology Decisions

| Concept (FR / EN) | Russian (`ru_RU`) | Rationale & LQA Decision |
| :--- | :--- | :--- |
| **Toy Story 2** | **«История игрушек 2»** | Official Disney Russia title (*Istoriya igrushek 2*), enclosed in Russian guillemets when referenced as a movie title. |
| **Buzz l'Éclair / Buzz Lightyear** | **Базз Лайтер** | Official Disney Russia character name. |
| **Zurg** | **Зург** | Official Russian transliteration of Emperor Zurg. |
| **Papy Pépite / Stinky Pete** | **Вонючка Пит** | Official Disney Russia name (*Vonyuchka Pit*), preferred over literal *Старатель* ("Prospector") to match official dubbing. |
| **Bayonne / Hamm** | **Хэмм** | Official Russian name (*Hamm*), as *Bayonne* is a French-exclusive adaptation. |
| **Bo la bergère / Bo Peep** | **Бо Пип** | Official Disney Russia name. |
| **Karting / RC** | **Ар-Си** | Official Disney Russia transliteration of *RC*, as *Karting* is a French-exclusive adaptation. |
| **M. Patate / Mr. Potato Head** | **Мистер Картофельная Голова** | Official full Disney Russia character name. |
| **Zig-Zag / Slinky** | **Спиралька** | Official Disney Russia name (*Spiralka* = "Little Spiral"). |
| **Pile-Poil / Bullseye** | **Булзай** | Official Disney Russia transliteration of *Bullseye*, as *Pile-Poil* is a French-exclusive localization. |
| **Pizza Planet** | **«Планета Пицца»** | Official Disney Russia restaurant name, declined in the genitive case (`«Планеты Пицца»`) when modifying tokens. |
| **Jeton / Token** | **Жетон** | Distinct from collectible coins (`монетки`) requested by Hamm. |
| **Film (animated movie)** | **Мультфильм** | In Russian, animated features (*мультфильм*) are always distinguished from live-action films (*фильм*). |
| **Cinématique / Cutscene** | **Видеоролик / Ролик** | Natural Russian gaming terminology for pre-rendered cutscenes. |
| **Voix / Dubbing** | **Озвучка** | Standard Russian gaming/modding term for voice-overs and localized audio tracks. |
| **Mod / Mods** | **Мод / Моды** | Universal loanword in the Russian PC modding community. |
| **Onglet / Tab** | **Вкладка** | Standard Windows/desktop UI term for tabs. |
| **À propos / About** | **О программе** | Standard Russian desktop application convention for the "About" section. |

---

## 3. File-by-File Localization Breakdown

### 3.1. Characters (`characters.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_name` | Personnages | Персонажи | Standard plural header. |
| `buzz._name` | Buzz l'Éclair | Базз Лайтер | Official Disney Russia name. |
| `buzz.BUZZINF` | Vers l'infini et au-delà ! | Бесконечность — не предел! | Iconic official Disney Russia catchphrase. |
| `buzz.Usbuz50` | Je défends la galaxie contre la menace d'invasion de l'infâme empereur Zurg, ennemi juré de l'alliance sidérale ! | Я защищаю галактику от угрозы вторжения коварного императора Зурга, заклятого врага Галактического Альянса! | Uses official Russian lore terms (`коварного императора Зурга`, `Галактического Альянса`). |
| `buzz.Usbuz66` | Mayday, mayday ! Répondez, Star Command ! Envoyez des renforts ! Star Command, me recevez-vous ? | Мэйдэй, мэйдэй! Ответьте, Звёздный Командный Центр! Пришлите подкрепление! Звёздный Командный Центр, как слышите? | Uses `Звёздный Командный Центр` for *Star Command* and natural radio phrasing (`как слышите?`). |
| `buzz.Usbuzz01` | To infinity and beyond ! (short version, weird pitch) | Бесконечность — не предел! (короткая версия, искажённый тон) | Translates the parenthetical technical note for Russian modders. |
| `rex.usrex20` | Je sais comment obtenir le prochain jeton, Buzz ! | Я знаю, как достать следующий жетон, Базз! | Uses `жетон` for Pizza Planet tokens. |
| `hamm.USHAMM05` | Il me faudrait des pièces, Buzz ! | Мне бы пригодились монетки, Базз! | Uses `монетки` to differentiate coins from tokens. |
| `rc._name` | Karting la voiture de course | Ар-Си | Restores official Disney Russia name `Ар-Си` (*RC*). |
| `mrpotatohead._name` | Mr. Patate | Мистер Картофельная Голова | Full official Disney Russia name. |
| `sergeant.UsSarg10` | Vous avez perdu un boulon ou quoi ?! | У вас что, винтиков не хватает?! | French idiom ("lost a bolt") adapted to the exact Russian idiom (`винтиков не хватает` = "missing a few screws"). |
| `slinky._name` | Zig-Zag | Спиралька | Official Disney Russia name. |
| `bullseye._name` | Pile-Poil | Булзай | Official Disney Russia name. |
| `tikes._name` | Mini-bonhommes | Человечки-неваляшки | Descriptive Russian name for the Toddle Tots roly-poly toys. |

### 3.2. Enemies & Bosses (`enemies.json`)

*(Note: Unmapped placeholder keys marked `"À remplir"` in French are preserved in the JSON structure as empty strings `""` so automated validation scripts can track missing SFX mappings across all languages.)*

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_name` | Ennemis | Враги | Standard plural header. |
| `copter_robot._name` | Robot bleu qui vole | Летающий синий робот | Natural Russian participial adjective order. |
| `jumper._name` | Robot rouge qui bondit | Прыгающий красный робот | Matches `copter_robot` naming pattern. |
| `tinrobot.RobWind` | Clé dans le dos du robot qui le remonte | Ключ на спине робота заводит его | `заводит` is the exact Russian verb for winding up a clockwork mechanism. |
| `jackhammer._name` | Marteau-piqueur | Отбойный молоток | Standard technical term for jackhammer. |
| `buggybuzz._name` | Buzz l'éclair en Buggy | Базз Лайтер на багги | Natural transliteration `багги` (*Buggy*). |
| `emperor_zurg._name` | Le maléfique empereur Zurg | Коварный император Зург | Harmonized with `Usbuz50` in `characters.json`. |
| `stinkypete._name` | Papy Pépite | Вонючка Пит | Official Disney Russia character name. |
| `stinkypete.USPROS07` | Jouet de l'espace à la noix ! | Жалкая космическая игрушка! | French slang *à la noix* adapted to natural disdainful Russian (`Жалкая`). |

---

### 3.3. UI Sound Effects (`ui_sfx.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_name` | Éléments sonores des menus | Звуки меню | Concise UI audio header. |
| `BoxFall` | Sélection d'une option dans le menu principal ou le menu des options, scroll dans le menu des options, etc. | Выбор пункта в главном меню или меню настроек, прокрутка в меню настроек и т. д. | "Scroll" localized with standard Russian UI term `прокрутка`. |
| `Pickup5` | Objet de course ou jeton Pizza Planet récupéré / Fermeture d'une fenêtre de dialogue | Подбор гоночного предмета или жетона «Планеты Пицца» / Закрытие диалогового окна | Uses official `«Планеты Пицца»` in genitive case. |

---

### 3.4. Level Sound Effects (`level_sfx.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_name` | Niveaux | Уровни | Standard plural header. |
| `common.hud._name` | Affichage Tête Haute | Интерфейс (HUD) | Includes `(HUD)` in parentheses for modder clarity. |
| `common.hud.50coins` | 50 pièces récoltées sur l'ATH | Собрано 50 монет на индикаторе (HUD) | Consistent `HUD` and `монет` (coins) terminology. |
| `common.others.GenBeep6` | Tic des jetons Pizza Planet qui apparaissent dans l'écran de bilan de fin du niveau | Звук подсчёта жетонов «Планеты Пицца» на экране итогов уровня | Clarifies the token tallying sound effect on the end-of-level summary screen. |
| `8.Vidgame1` | Bruit n°1 des bornes d'arcade | Звук игровых автоматов №1 | *Bornes d'arcade* localized as `игровых автоматов`. |
| `13.PickAxe` | Pioche de Papy Pépite | Кирка Вонючки Пита | Harmonized with `Вонючка Пит` (genitive `Вонючки Пита`). |

---

### 3.5. Level Names (`levels.json`)

*(Note: Titles below come directly from the 1999 Russian PC executable `ru_RU`, normalized from all-lowercase bitmap text to proper Russian sentence case with `ё` restoration.)*

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `1` | La maison d'Andy | Дом Энди | Official `ru_RU` executable title. |
| `2` | Le quartier d'Andy | Двор Энди | Official `ru_RU` executable title. |
| `3` | Bombardement | Налёт | Official `ru_RU` title with `ё` restored (`Налёт`). |
| `4` | Le chantier | Стройплощадка | Official `ru_RU` executable title. |
| `5` | Ruelles et caniveaux | Переулки | Official `ru_RU` executable title. |
| `6` | Ça glisse ! | Слизь | Official `ru_RU` executable title (from English *Slime Time*). |
| `7` | La ferme aux jouets d'Al | Магазин Эла | Official `ru_RU` executable title. |
| `8` | Spatioland d'Al | Космодром Эла | Official `ru_RU` executable title. |
| `9` | Rencontre dans la ferme aux jouets | Схватка в магазине | Official `ru_RU` executable title. |
| `10` | On décolle dans l'ascenseur | На лифте | Official `ru_RU` executable title. |
| `11` | Le grenier d'Al | Пентхаус Эла | Official `ru_RU` executable title (from English *Al's Penthouse*). |
| `12` | L'infâme empereur Zurg | Злой император Зург | Official `ru_RU` executable title (from English *Evil Emperor Zurg*). |
| `13` | Infiltration à l'aéroport | Диверсия в аэропорту | Official `ru_RU` executable title. |
| `14` | Rodéo routier | Взлёт и посадка | Official `ru_RU` title with `ё` restored (`Взлёт`). |
| `15` | Affrontement final | 3! 2! 1! Пуск! | Official `ru_RU` executable title (from English *Final Showdown* / countdown). |

### 3.6. Cutscenes (`cutscenes.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `intro.pixar_aliens_ts2` | Premier trailer (Pixar, aliens, Toy Story 2) | Первый трейлер (Pixar, пришельцы, «История игрушек 2») | Uses official Russian title `«История игрушек 2»`. |
| `movie_bits.rex_playing_game` | Niveau 3 (Bonus) - Rex joue à un jeu | Уровень 3 (бонус) — Рекс играет в видеоигру | Avoids repetitive *играет в игру* by specifying `видеоигру` (video game). |
| `movie_bits.toy_gang_enters_atb` | Niveau 7 - La bande de jouets entre dans la ferme aux jouets d'Al | Уровень 7 — Игрушки проникают в «Амбар игрушек Эла» | Uses official Disney Russia dubbing name `«Амбар игрушек Эла»` (*Al's Toy Barn*). |
| `movie_bits.stinky_pete_defeated` | Niveau 15 (Bonus 1) - Le Prospecteur est vaincu | Уровень 15 (бонус 1) — Вонючка Пит побеждён | Harmonized with `Вонючка Пит` and proper `ё` spelling (`побеждён`). |
| `movie_bits.jumping_off_plane` | Niveau 15 (Bonus 2) - Saut de l'avion | Уровень 15 (бонус 2) — Прыжок с самолёта | Fixes untranslated Latin `Bonus` and restores `ё` in `самолёта`. |

---

### 3.7. Music Tracks (`musics.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `others.credits` | Crédits | Титры | Standard Russian term for end credits. |
| `others.level_complete` | Niveau terminé | Уровень пройден | Idiomatic Russian gaming phrase (matching `Игра пройдена`). |
| `others.miniboss` | Mini-boss | Мини-босс | Standard gaming term. |
| `others.race` | Course | Гонка | Direct translation. |
| `others.gameover` | Game over | Конец игры | Standard Russian gaming phrase for *Game Over*. |
| `others.titlescreen` | Écran titre | Главный экран | Natural Russian gaming UI term (avoiding book-publishing calque *Титульный экран*). |
| `others.menus` | Menus | Меню | Standard plural/collective noun in Russian. |

---

### 3.8. Static Screens (`screens.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `misc.intro_choose_resolution` | Lancement du jeu - Choix de la résolution | Запуск игры — Выбор разрешения | Uses typographic em-dash `—`. |
| `misc.bonus_movie_awarded` | Film bonus débloqué | Бонусный ролик разблокирован | Uses `ролик` (cutscene/clip) rather than `фильм` (feature film) for consistency with `cutscenes.json`. |
| `misc.boss_defeated` | Boss vaincu | Босс побеждён | Proper `ё` orthography (`побеждён`). |
| `misc.congrats_50tokens` | 50 jetons obtenus | Собрано 50 жетонов | Uses `Собрано` ("Collected"), matching `level_sfx.json`. |
| `misc.game_won` | Jeu fini | Игра пройдена | Standard Russian gaming completion phrase. |
| `misc.loading` | Chargement | Загрузка | Standard loading label. |

---

### 3.9. Core Application & Navigation (`app.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_meta.language_name` | Français (France) | Русский | Standard Russian UI language selector label. |
| `app_data.title` | Gestionnaire de mods – Toy Story 2 PC | Менеджер модов – Toy Story 2 PC | Preserves game title and en-dash. |
| `app_data.tabs.mod_list` | Liste des mods | Список модов | Standard UI label. |
| `app_data.tabs.create_mod` | Créer un mod | Создать мод | Cross-referenced identically in Help and Settings texts. |
| `app_data.tabs.settings` | Paramètres | Настройки | Standard UI label. |
| `app_data.tabs.help` | Aide | Справка | Standard Windows/desktop Russian UI term for Help. |
| `app_data.tabs.about` | À propos | О программе | Standard Russian desktop convention for "About". |
| `common.error` | Erreur | Ошибка | Dialog title. |
| `common.success` | Succès | Готово | Idiomatic Russian confirmation title (more natural than abstract *Успех*). |
| `common.browse` | Parcourir… | Обзор… | Standard Russian file dialog button. |

---

### 3.10. Resource Types (`resources.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `resource_types.levels` | Niveaux | Уровни | Plural nominative. |
| `resource_types.musics` | Musiques | Музыка | Uncountable collective noun in Russian. |
| `resource_types.sfx` | Effets sonores | Звуковые эффекты | Standard audio term. |
| `resource_types.screens` | Écrans | Экраны | Plural nominative. |
| `resource_types.cutscenes` | Cinématiques | Видеоролики | Standard gaming term for cutscenes. |
| `resource_types.texts` | Textes | Тексты | Plural nominative. |
| `resource_item.musics` | Musique | Музыкальная композиция | Uses `Музыкальная композиция` (music track) because `Музыка` cannot be counted directly in Russian. |
| `resource_groups.cutscenes.movie_bits` | Extraits du film | Фрагменты из мультфильма | Uses `мультфильма` (animated movie) rather than `фильма` (live-action movie). |


### 3.11. Mod List Tab (`mod_list.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `refresh` | Rafraîchir la liste | Обновить список | Standard UI action. |
| `empty` | Aucun mod trouvé.\nCréez-en un, importez une archive .zip, ou déposez-la dans le dossier « mods » puis cliquez sur ↻. | Моды не найдены.\nСоздайте мод, импортируйте архив .zip или поместите его в папку «mods», затем нажмите ↻. | Preserves `\n`, `mods`, `.zip`, and `↻`. |
| `conflict.question` | Voulez-vous désactiver complètement le ou les mods actifs ? | Вы хотите полностью отключить конфликтующие активные моды? | Natural Russian phrasing (`конфликтующие активные моды` = "conflicting active mods"). |
| `delete_confirm` | Voulez-vous vraiment supprimer le mod « {name} » ({author}) ?\n\nSon archive .zip sera supprimée définitivement. | Вы действительно хотите удалить мод «{name}» ({author})?\n\nЕго архив .zip будет удалён безвозвратно. | Preserves `\n\n` and `.zip`. |
| `search_help` | Recherche par nom. Astuces : « by:auteur » filtre sur l'auteur, « version:1.2 » sur la version. | Поиск по названию. Подсказки: «by:автор» — фильтр по автору, «version:1.2» — по версии. | Keeps functional search prefixes (`by:`, `version:`) in English while localizing the example parameter `автор`. |

---

### 3.12. Create / Edit Mod Tab & Icon Cropper (`create_mod.json` & `crop.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `coming_soon` | Bientôt disponible. | Скоро появится. | Natural software UI phrasing for upcoming features. |
| `row_hint` | Double-cliquez sur une ligne pour choisir un autre fichier. Un seul fichier par élément. | Дважды щёлкните по строке, чтобы выбрать другой файл. Только один файл на элемент. | Uses standard Windows/desktop Russian verb `щёлкните` (click) rather than anglicism *кликните*. |
| `texts_unrecognized` | La langue de l'exécutable du jeu n'a pas pu être reconnue. Vous ne pourrez donc pas inclure les modifications de texte dans votre mod. | Не удалось определить язык исполняемого файла игры. Поэтому вы не сможете включить изменения текста в свой мод. | Uses standard `исполняемого файла игры` (game executable). |
| `crop.title` | Rogner l'icône | Обрезать иконку | Standard image editing action. |
| `crop.zoom` | Taille de la zone | Масштаб | Standard Russian UI slider label for zoom controls. |

---

### 3.13. Settings Tab (`settings.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `game_path.status_valid` | ✔ Dossier valide : les mods peuvent être activés et désactivés. | ✔ Папка корректна: моды можно включать и отключать. | Preserves `✔` status symbol. |
| `game_path.status_invalid` | ✘ Aucun dossier valide renseigné : les mods ne peuvent pas être activés ni désactivés. | ✘ Действительная папка не указана: включение и отключение модов невозможно. | Preserves `✘` status symbol. |
| `game_path.exe_recognized` | Exécutable du jeu reconnu en version {version} | Обнаружен исполняемый файл игры ({version} версия) | Places `{version}` before the feminine noun `версия` for natural Russian adjective-noun syntax. |
| `game_path.exe_versions` | `cz_CZ`: tchèque, `pl_PL`: polonaise, `ru_RU`: russe, `en_US`: états-unienne, `en_GB`: britannique, `fr_FR`: française, `de_DE`: allemande, `se_SV`: suédoise, `no_NO`: norvégienne, `es_ES`: espagnole, `nl_NL`: néerlandaise, `da_DK`: danoise, `it_IT`: italienne, `fi_FI`: finlandaise | `cz_CZ`: чешская, `pl_PL`: польская, `ru_RU`: русская, `en_US`: американская, `en_GB`: британская, `fr_FR`: французская, `de_DE`: немецкая, `se_SV`: шведская, `no_NO`: норвежская, `es_ES`: испанская, `nl_NL`: нидерландская, `da_DK`: датская, `it_IT`: итальянская, `fi_FI`: финская | All adjectives agree in gender (feminine nominative) with `версия`. `en_US` uses `американская` (standard in Russian gaming). |

---

### 3.14. Error Messages & Image Gallery (`errors.json` & `gallery.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `vanilla_missing` | Le fichier d'origine « {file} » est introuvable dans mods/_vanilla. | Исходный файл «{file}» не найден в папке mods/_vanilla. | Corrected overly informal diminutive *папочке* ("little folder") to neutral `папке`. |
| `not_zip` | « {file} » n'est pas un archive .zip valide. | «{file}» не является корректным архивом .zip. | Replaced anglicism *валидным* with standard `корректным` for consistency across all error strings. |
| `missing_member` | Archive « {file} » invalide : mod.json déclare « {member} », mais ce fichier est absent de l'archive. | Некорректный архив «{file}»: mod.json ссылается на «{member}», но этот файл отсутствует в архиве. | Uses natural technical verb `ссылается на` ("references"). |
| `file_too_large` | « {file} » est trop volumineux (maximum {max} Mo). | Файл «{file}» слишком велик (максимум {max} МБ). | Converts French unit `Mo` to standard Russian `МБ` (megabytes). |
| `bmp_wrong_format` | « {file} » doit être un BMP de {width}×{height} pixels, {bits} bits, non compressé (trouvé : {found}). | Файл «{file}» должен быть изображением BMP размером {width}×{height} пикс., {bits} бит, без сжатия (обнаружено: {found}). | Technical units (`пикс.`, `бит`) localized naturally while preserving `BMP` and `{width}×{height}`. |
| `gallery.title` | Image {current} / {total} | Изображение {current} / {total} | Preserves `{current} / {total}` counter structure. |

---

### 3.15. Help / FAQ & About Tabs (`help.json` & `about.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `help.a1` | ...héberge des mods disponibles à tous sur Google Drive : https://google.com . Vous pouvez également... (pas de drag and drop... | ...размещаю общедоступные моды на Google Drive: https://google.com . Вы также можете... (перетаскивание drag-and-drop... | Preserves exact URL spacing; includes `(drag-and-drop)` alongside `перетаскивание`. |
| `help.a5` | Vous pouvez directement ouvrir un ticket sur la page Github... | Вы можете напрямую создать обращение (issue) на странице приложения в GitHub... | Uses standard Russian GitHub terminology `обращение (issue)` and references `вкладке «О программе»`. |
| `about.developed_by` | Application développée par {author} ({handle}). | Разработчик приложения: {author} ({handle}). | Clean, gender-neutral attribution format in Russian. |
| `about.license_note` | ...quelle que soit son utilisation commerciale... (c'est le principe essentiel du copyleft)... | ...как в некоммерческих, так и в коммерческих целях... (это главный принцип копилефта)... | Idiomatic Russian legal phrasing for commercial/non-commercial distribution and standard transliteration `копилефт` (*Copyleft*). |
| `about.credits_title` | Crédits | Авторы и благодарности | Natural Russian "Credits & Acknowledgments" section title. |

### 3.16. Audio & SFX Panel (`audio.json`)

| Key | French (Source) | Russian (`ru_RU`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `sfx_panel.hint` | Écoutez un son avec le lecteur, puis remplacez-le par un fichier .wav (le jeu gère mal le stéréo : préférez un son mono). | Прослушайте звук в плеере, а затем замените его файлом .wav (игра плохо поддерживает стерео: лучше использовать моно). | Keeps `.wav` and standard Russian audio terms (`стерео`, `моно`). |
| `player.play` / `pause` / `replay` | Lecture / Pause / Réécouter | Воспроизвести / Пауза / Повтор | Concise Russian media player button labels. |
| `audio_panel.col_original` / `col_modified` | Ressource d'origine / Ressource modifiée | Исходный ресурс / Изменённый ресурс | Harmonized with `Исходный файл` (`errors.json`) and `Изменённые ресурсы` (`create_mod.json`). |
| `audio_panel.hint_musics` | Écoutez une musique avec le lecteur, puis remplacez-la par un fichier .wav de 5 minutes maximum. | Прослушайте музыку в плеере, а затем замените её файлом .wav длительностью не более 5 минут. | Preserves `.wav` and 5-minute constraint clearly. |
| `audio_panel.expand_all` / `collapse_all` | Tout déplier / Tout replier | Развернуть всё / Свернуть всё | Standard Russian tree-view UI controls. |
| `audio_panel.spoken_in` | Voix dans une autre langue que celle du jeu : {language} | Озвучка на другом языке (отличном от языка игры): {language} | Uses `Озвучка` (voice-over/dubbing), standard among Russian gamers and modders, and preserves `{language}`. |