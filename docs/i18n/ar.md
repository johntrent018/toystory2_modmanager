# Arabic Localization Guide (`ar`) — Toy Story 2 Mod Manager

This document serves as the official **Localization Quality Assurance (LQA)** and **Cultural Quality Assurance (CQA)** reference for the Arabic (`ar`) translation of the **Toy Story 2 Mod Manager** (PC, 1999).

Because *Toy Story 2: Buzz Lightyear to the Rescue!* (1999) never received an official Arabic localization, this guide documents the terminology standards, Disney/Pixar dubbing choices, technical conventions, and cultural adaptations applied across all JSON localization files.

---

## 1. General Localization Principles

* **Target Register:** **Modern Standard Arabic (MSA / *Fusha*)** with a natural, player-friendly tone. MSA ensures universal readability across all Arabic-speaking regions (MENA) while matching the official modern Disney+ Arabic standard.
* **Official Disney/Pixar Naming:** Character names and franchise titles strictly follow **Disney's official Modern Standard Arabic dubbing** rather than literal translations from the French localized names (e.g., *Buzz l'Éclair* → **بظ يطير** instead of the Egyptian dubbing's *باز يطير*, and *Toy Story* → **حكاية لعبة**).
* **Cultural Quality Assurance (CQA):** Military ranks and character titles (such as `الرقيب` for *Sarge*) were audited to ensure full cultural and religious neutrality.
* **Technical & Brand Integrity:**
  * All placeholders (`{name}`, `{version}`, `{file}`, etc.), escape sequences (`\n`), symbols (`✔`, `✘`, `↻`), and URLs are preserved intact.
  * Brand names, software titles, and file extensions (`Toy Story 2`, `Discord`, `GitHub`, `GNU GPL v3`, `ToyTwoToolbox`, `NGN`, `BMP`, `.zip`) remain untranslated in Latin script.
  * Technical UI terms (`HUD`, `Textures`, `Ticket`) include the English term in parentheses upon first occurrence for clarity among Arabic modders.
* **Note on Monospace Editors (VS Code):** Standard monospace fonts visually stretch Arabic text by inserting *kashida* (`ـ`) characters to enforce fixed glyph widths. The underlying UTF-8 JSON strings remain unaltered and render compactly in standard UI fonts.

---

## 2. Core Glossary & Terminology Decisions

| Concept (FR / EN) | Arabic (`ar`) | Rationale & LQA Decision |
| :--- | :--- | :--- |
| **Toy Story 2** | **حكاية لعبة 2** | Official Disney Arabic title for the franchise (*Hikayat Lu'ba*), preferred over the literal *قصة لعبة*. |
| **Pixar** | **بيكسار** | Official Arabic transliteration with a long *alif* (replacing the phonetic typo *بيكسر*). |
| **Buzz l'Éclair / Buzz Lightyear** | **بظ يطير** | Official Disney Modern Standard Arabic spelling (distinguished from the Egyptian dialectal spelling *باز يطير*). |
| **Zurg** | **زيرغ** | Standardized phonetic spelling across all files (replacing inconsistent variants like *زورغ* or *زرغ*). |
| **Papy Pépite / Stinky Pete** | **بيت المنقّب** | Official Disney MSA character name (*Pete the Prospector*), replacing literal translations of the French or English nicknames. |
| **Pile-Poil / Bullseye** | **بولزآي** | Official Disney Arabic name (*Bullseye*), as *Pile-Poil* is a French-exclusive adaptation. |
| **Karting / RC** | **آر سي** | Official Disney Arabic name (*RC*), as *Karting* is a French-exclusive localization. |
| **M. Patate / Mr. Potato Head** | **أستاذ بطاطس** | Official Disney credit spelling without the definite article *الـ* before *أستاذ*. |
| **Sergent / Sarge** | **الرقيب** | Official Disney MSA military rank (*The Sergeant*). Audited for CQA: completely neutral in military/gaming contexts and distinct from religious attributes. |
| **Jeton (Pizza Planet Token)** | **القطعة التذكارية** | Translated as "commemorative token" to distinguish collectibles from regular currency (`القطع النقدية` / coins) requested by Hamm. |
| **Niveau / Level** | **المرحلة** | Standardized across all files (instead of `المستوى`), as *المرحلة* (feminine) is the standard term for platformer stages in Arabic gaming. |
| **Mod / Mods** | **مود / مودات** | Universal loanword used by the Arabic PC gaming and modding community. |
| **Gestionnaire de mods / Mod Manager** | **مدير المودات** | Standard software terminology in Arabic. |
| **Onglet / Tab** | **تبويب** | Standard Arabic UI term for application tabs. |
| **Licence / Licensing** | **الترخيص** | Preferred over `الرخصة` for software licensing headings (while retaining `رخصة` inside proper license names like `رخصة جنو العمومية`). |
| **Crédits / Credits** | **فريق العمل والشكر والتقدير** | Idiomatic software credits header, avoiding the awkward literal calque `الحقوق والتقديرات`. |

---

## 3. File-by-File Localization Breakdown

### 3.1. Characters (`characters.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_name` | Personnages | الشخصيات | Standard plural header. |
| `buzz._name` | Buzz l'Éclair | بظ يطير | Official Disney MSA name. |
| `buzz.BUZZINF` | Vers l'infini et au-delà ! | إلى اللانهائية وما بعدها! | Official Disney Arabic catchphrase. |
| `buzz.Usbuz50` | Je défends la galaxie contre la menace d'invasion de l'infâme empereur Zurg, ennemi juré de l'alliance sidérale ! | أنا أحمي المجرة من خطر غزو الإمبراطور الشرير زيرغ، العدو اللدود للتحالف النجمي! | Adapted to match official Disney lore terms (*الإمبراطور الشرير زيرغ*, *التحالف النجمي*). |
| `buzz.Usbuz66` | Mayday, mayday ! Répondez, Star Command ! Envoyez des renforts ! Star Command, me recevez-vous ? | نداء استغاثة، نداء استغاثة! أجيبي يا قيادة النجوم! أرسلوا تعزيزات! قيادة النجوم، هل تسمعينني؟ | "Mayday" localized as `نداء استغاثة` (distress call); *Star Command* treated as feminine in Arabic (`أجيبي`). |
| `buzz.Usbuzz01` | To infinity and beyond ! (short version, weird pitch) | إلى اللانهائية وما بعدها! (نسخة قصيرة بنبرة غريبة) | Technical parenthetical note translated to help Arabic modders identify the audio pitch variant. |
| `rex.usrex20` | Je sais comment obtenir le prochain jeton, Buzz ! | أعرف كيف نحصل على القطعة التذكارية التالية يا بظ! | Uses `القطعة التذكارية` for Pizza Planet tokens. |
| `hamm.USHAMM05` | Il me faudrait des pièces, Buzz ! | أحتاج إلى بعض القطع النقدية يا بظ! | Uses `القطع النقدية` to differentiate coins from tokens. |
| `rc._name` | Karting la voiture de course | آر سي سيارة السباق | Restores original name `آر سي` (*RC*). |
| `mrpotatohead._name` | Monsieur Patate | أستاذ بطاطس | Matches official Disney Arabic credits. |
| `sergeant._name` | Sergent | الرقيب | Official Disney MSA rank. |
| `sergeant.UsSarg10` | Vous avez perdu un boulon ou quoi ?! | هل فقدت صوابك أم ماذا؟! | French idiom ("lost a bolt") adapted to natural Arabic (`فقدت صوابك` = "lost your mind"). |
| `bullseye._name` | Pile-Poil | بولزآي | Restores original name `بولزآي` (*Bullseye*). |
| `jessie.USJESS05` | Et qui va sauver mes bebettes ? | ومن سينقذ مخلوقاتي الصغيرة؟ | Colloquial *bebettes* rendered naturally as `مخلوقاتي الصغيرة` ("my little creatures"). |
| `tikes._name` | Mini-bonhommes | الدمى الصغيرة | Natural descriptive naming for the Toddle Tots. |

### 3.2. Enemies & Bosses (`enemies.json`)

*(Note: Unmapped placeholder keys marked `"À remplir"` in French are preserved in the JSON structure as empty strings `""` so automated validation scripts can track missing SFX mappings across all languages.)*

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_name` | Ennemis | الأعداء | Standard plural header. |
| `copter_robot._name` | Robot bleu qui vole | الروبوت الأزرق الطائر | Natural adjective ordering in Arabic. |
| `jumper._name` | Robot rouge qui bondit | الروبوت الأحمر القافز | Matches `copter_robot` naming pattern. |
| `zurgcar._name` | Voiture Zurg | سيارة زيرغ | Standardized `زيرغ` spelling. |
| `tinrobot.RobWind` | Clé dans le dos du robot qui le remonte | مفتاح في ظهر الروبوت يقوم بتعبئته | `تعبئته` is the exact Arabic verb for winding up a clockwork toy. |
| `jackhammer._name` | Marteau-piqueur | المثقاب الهوائي | Standard technical term for jackhammer. |
| `slime_monster._name` | Monstre Poubelle | وحش سلة المهملات | Descriptive name matching the level boss. |
| `buggybuzz._name` | Buzz l'éclair en Buggy | بظ يطير في عربة الباغي | Transliterates *Buggy* (`عربة الباغي`) as used by Arabic gamers. |
| `emperor_zurg._name` | Empereur Zurg | زيرغ | Concise boss label matching `زيرغ` across all files. |
| `stinkypete._name` | Papy Pépite | بيت المنقّب | Official Disney MSA name. |
| `stinkypete.USPROS07` | Jouet de l'espace à la noix ! | يا لك من لعبة فضاء تافهة! | French slang *à la noix* adapted to natural disdainful MSA (`تافهة`). |

---

### 3.3. UI Sound Effects (`ui_sfx.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_name` | Éléments sonores des menus | المؤثرات الصوتية للقوائم | Standardized `المؤثرات الصوتية` for SFX. |
| `BoxFall` | Sélection d'une option dans le menu principal ou le menu des options, scroll dans le menu des options, etc. | تحديد خيار في القائمة الرئيسية أو قائمة الإعدادات، التمرير في قائمة الإعدادات، إلخ. | "Scroll" localized with standard Arabic UI term `التمرير`. |
| `Pickup5` | Objet de course ou jeton Pizza Planet récupéré / Fermeture d'une fenêtre de dialogue | التقاط عنصر سباق أو قطعة بيتزا بلانيت التذكارية / إغلاق نافذة حوار | Keeps `بيتزا بلانيت` (*Pizza Planet*) + `قطعة... تذكارية`. |

---

### 3.4. Level Sound Effects (`level_sfx.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_name` | Niveaux | المراحل | Standardized `المراحل`. |
| `common.hud._name` | Affichage Tête Haute | شاشة العرض العلوية (HUD) | Includes `(HUD)` in parentheses for modder clarity. |
| `common.hud.50coins` | 50 pièces récoltées sur l'ATH | جمع 50 قطعة نقدية على شاشة العرض (HUD) | Consistent `HUD` and `قطعة نقدية` terminology. |
| `common.others.GenBeep6` | Tic des jetons Pizza Planet qui apparaissent dans l'écran de bilan de fin du niveau | صوت عدّ قطع بيتزا بلانيت التذكارية في شاشة ملخص نهاية المرحلة | Clarifies the tallying sound effect on the end-of-level summary screen. |
| `8.Vidgame1` | Bruit n°1 des bornes d'arcade | صوت أجهزة الأركيد رقم 1 | *Bornes d'arcade* localized as `أجهزة الأركيد`. |
| `13.PickAxe` | Pioche de Papy Pépite | فأس بيت المنقّب | Harmonized with `بيت المنقّب`. |

---

### 3.5. Level Names (`levels.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `1` | La maison d'Andy | منزل أندي | Direct translation of *Andy's House*. |
| `2` | Le quartier d'Andy | حي أندي | Direct translation of *Andy's Neighborhood*. |
| `3` | Bombardement | قصف القنابل | Adapted from English *Bombs Away!* to keep a playful tone rather than an overly military term. |
| `4` | Le chantier | موقع البناء | Direct translation of *Construction Yard*. |
| `5` | Ruelles et caniveaux | الأزقة والمجاري | Direct translation of *Alleys and Gullies*. |
| `6` | Ça glisse ! | أرضية زلقة! | Idiomatic adaptation of *Slime Time* / *Ça glisse !*. |
| `7` | La ferme aux jouets d'Al | حظيرة ألعاب آل | Matches *Al's Toy Barn* (`حظيرة ألعاب آل`). |
| `8` | Spatioland d'Al | أرض الفضاء لآل | Faithful to English *Al's Space Land*. |
| `9` | Rencontre dans la ferme aux jouets | المواجهة في حظيرة الألعاب | Uses `المواجهة` (Confrontation/Encounter) to reflect the boss encounter in *Toy Barn Encounter*. |
| `10` | On décolle dans l'ascenseur | الصعود بالمصعد | Concise title matching *Elevator Hop*. |
| `11` | Le grenier d'Al | علّية آل | Includes *shadda* (`علّية`) to ensure accurate pronunciation (*attic*). |
| `12` | L'infâme empereur Zurg | الإمبراطور الشرير زيرغ | Matches *Evil Emperor Zurg* and Buzz's dialogue in `characters.json`. |
| `13` | Infiltration à l'aéroport | التسلل إلى المطار | Direct translation of *Airport Infiltration*. |
| `14` | Rodéo routier | مطاردة المدرج | Adapted from English *Tarmac Trouble* ("Runway Chase"), which is much clearer to Arabic players than a literal "road rodeo". |
| `15` | Affrontement final | المواجهة النهائية | Direct translation of *Final Showdown*. |

### 3.6. Cutscenes (`cutscenes.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `intro.pixar_aliens_ts2` | Premier trailer (Pixar, aliens, Toy Story 2) | العرض الدعائي الأول (بيكسار، الفضائيون، حكاية لعبة 2) | Uses official `بيكسار` and `حكاية لعبة 2`. |
| `movie_bits.al_stealing_woody` | Niveau 1 - Al vole Woody | المرحلة 1 - آل يسرق وودي | Uses `المرحلة` instead of `المستوى`. |
| `movie_bits.rex_playing_game` | Niveau 3 (Bonus) - Rex joue à un jeu | المرحلة 3 (إضافية) - ريكس يلعب لعبة | Feminine adjective `(إضافية)` agrees with `المرحلة`. |
| `movie_bits.buzz_meets_buzz` | Niveau 8 - Buzz rencontre Buzz | المرحلة 8 - بظ يواجه بظ الآخر | Uses `بظ` (MSA) and `يواجه` (confronts) for narrative clarity. |
| `movie_bits.stinky_pete_defeated` | Niveau 15 (Bonus 1) - Le Prospecteur est vaincu | المرحلة 15 (إضافية 1) - هزيمة بيت المنقّب | Harmonized with `بيت المنقّب`. |

---

### 3.7. Music Tracks (`musics.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `others.credits` | Crédits | قائمة المطورين | Clear track title for end credits music. |
| `others.level_complete` | Niveau terminé | إنهاء المرحلة | Verbal noun (`إنهاء المرحلة`) used for consistent track naming. |
| `others.miniboss` | Mini-boss | الزعيم الفرعي | Standard Arabic gaming term for *miniboss* (avoiding literal "small boss"). |
| `others.race` | Course | السباق | Direct translation. |
| `others.gameover` | Game over | انتهاء اللعبة | Universal Arabic gaming standard for *Game Over*. |
| `others.titlescreen` | Écran titre | شاشة البداية | More idiomatic in Arabic gaming than literal `شاشة العنوان`. |
| `others.menus` | Menus | القوائم | Standard plural. |

---

### 3.8. Static Screens (`screens.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `misc.intro_choose_resolution` | Lancement du jeu - Choix de la résolution | تشغيل اللعبة - اختيار الدقة | Standard technical phrasing. |
| `misc.bonus_movie_awarded` | Film bonus débloqué | تم فتح المشهد الإضافي | Uses `المشهد` (scene/cutscene) for consistency with `cutscenes.json`. |
| `misc.boss_defeated` | Boss vaincu | تمت هزيمة الزعيم | Feminine verb agreement (`تمت`) with `هزيمة`. |
| `misc.congrats_50tokens` | 50 jetons obtenus | تم الحصول على 50 قطعة تذكارية | Uses `قطعة تذكارية` for Pizza Planet tokens. |
| `misc.game_won` | Jeu fini | تم إنهاء اللعبة | Natural passive phrasing. |
| `misc.loading` | Chargement | جارٍ التحميل | Proper MSA orthography (`جارٍ` with *tanwin* instead of `جاري`). |
| `loading_levels_label` | `{level}` | `{level}` | Placeholder preserved intact. |

---

### 3.9. Core Application & Navigation (`app.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `_meta.language_name` | Français (France) | العربية | Standard MSA selector label without regional qualifier. |
| `app_data.title` | Gestionnaire de mods – Toy Story 2 PC | مدير المودات – Toy Story 2 PC | Preserves game title and en-dash. |
| `app_data.tabs.mod_list` | Liste des mods | قائمة المودات | Standard UI label. |
| `app_data.tabs.create_mod` | Créer un mod | إنشاء مود | Cross-referenced identically in FAQ and Settings help texts. |
| `app_data.tabs.settings` | Paramètres | الإعدادات | Standard UI label. |
| `app_data.tabs.help` | Aide | مساعدة | Standard UI label. |
| `app_data.tabs.about` | À propos | حول | Standard UI label. |
| `common.error` | Erreur | خطأ | Dialog title. |
| `common.success` | Succès | تم بنجاح | More idiomatic for confirmation dialogs than abstract noun `نجاح`. |
| `common.browse` | Parcourir… | استعراض… | Standard file browser button label. |

---

### 3.10. Resource Types (`resources.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `resource_types.levels` | Niveaux | المراحل | Plural definite. |
| `resource_types.musics` | Musiques | الموسيقى | Uncountable collective noun in Arabic. |
| `resource_types.sfx` | Effets sonores | المؤثرات الصوتية | Standard audio term. |
| `resource_types.screens` | Écrans | الشاشات | Plural definite. |
| `resource_types.cutscenes` | Cinématiques | المشاهد السينمائية | Standard gaming term for cutscenes. |
| `resource_types.texts` | Textes | النصوص | Plural definite. |
| `resource_item.musics` | Musique | مقطوعة موسيقية | Uses `مقطوعة موسيقية` (music track) because `موسيقى` cannot be counted directly in Arabic. |
| `resource_groups.cutscenes.movie_bits` | Extraits du film | مقاطع من الفيلم | Natural plural. |

### 3.11. Mod List Tab (`mod_list.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `refresh` | Rafraîchir la liste | تحديث القائمة | Standard UI action. |
| `empty` | Aucun mod trouvé.\nCréez-en un, importez une archive .zip, ou déposez-la dans le dossier « mods » puis cliquez sur ↻. | لم يتم العثور على أي مود.\nأنشئ مودًا جديدًا، أو استورد أرشيف .zip، أو ضعه في مجلد «mods» ثم انقر على ↻. | Preserves `\n`, `mods`, `.zip`, and `↻`. |
| `select_prompt` | Sélectionnez un mod dans la liste de gauche. | حدّد مودًا من القائمة على اليسار. | *(Note: If the UI dynamically mirrors to RTL in the future, update `على اليسار` to `الجانبية` ["side list"]).* |
| `conflict.title` | Conflit entre mods | تعارض بين المودات | Clear conflict dialog title. |
| `delete_confirm` | Voulez-vous vraiment supprimer le mod « {name} » ({author}) ?\n\nSon archive .zip sera supprimée définitivement. | هل تريد حقًا حذف المود «{name}» ({author})؟\n\nسيتم حذف أرشيف .zip الخاص به نهائيًا. | Uses Arabic question mark `؟` and preserves `\n\n`. |
| `search_help` | Recherche par nom. Astuces : « by:auteur » filtre sur l'auteur, « version:1.2 » sur la version. | البحث بالاسم. تلميحات: «by:المؤلف» للتصفية حسب المؤلف، و«version:1.2» حسب الإصدار. | Keeps functional search prefixes (`by:`, `version:`) in English while localizing the example parameter `المؤلف`. |

---

### 3.12. Create / Edit Mod Tab & Icon Cropper (`create_mod.json` & `crop.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `remove` | Retirer la sélection | إلغاء التحديد | Concise UI button label (avoids redundant *تحديد الاختيار*). |
| `image_files` | Images | ملفات الصور | Matches `جميع الملفات` ("All files") in file dialogs. |
| `leave_edit` | Attention, vous êtes en train de modifier le mod « {name} ». Si vous quittez cet onglet, les modifications non enregistrées seront perdues.\n\nÊtes-vous sûr de vouloir quitter ? | تنبيه: أنت تقوم حاليًا بتعديل المود «{name}». إذا غادرت هذا التبويب، فستفقد التعديلات غير المحفوظة.\n\nهل أنت متأكد من أنك تريد المغادرة؟ | Proper conditional particle `فـ` and preposition `متأكد من`. |
| `resources` | Ressources modifiées * | الموارد المعدّلة * | Includes *shadda* (`المعدّلة` = modified) to distinguish from *المعدلة* (adjusted/balanced). |
| `texts_unrecognized` | La langue de l'exécutable du jeu n'a pas pu être reconnue. Vous ne pourrez donc pas inclure les modifications de texte dans votre mod. | تعذّر التعرّف على لغة الملف التنفيذي للعبة. لذلك، لن تتمكن من تضمين تعديلات النصوص في المود الخاص بك. | Uses standard `الملف التنفيذي للعبة` (game executable). |
| `crop.title` | Rogner l'icône | قص الأيقونة | Standard image editing action. |
| `crop.zoom` | Taille de la zone | التكبير / التصغير | Standard UI slider label for zoom controls. |

---

### 3.13. Settings Tab (`settings.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `game_path.status_valid` | ✔ Dossier valide : les mods peuvent être activés et désactivés. | ✔ مجلد صالح: يمكن تفعيل المودات وتعطيلها. | Preserves `✔` status symbol. |
| `game_path.status_invalid` | ✘ Aucun dossier valide renseigné : les mods ne peuvent pas être activés ni désactivés. | ✘ لم يتم تحديد أي مجلد صالح: لا يمكن تفعيل المودات أو تعطيلها. | Preserves `✘` status symbol. |
| `game_path.exe_recognized` | Exécutable du jeu reconnu en version {version} | تم التعرّف على الملف التنفيذي للعبة بالنسخة {version} | Definite feminine noun `النسخة` requires definite feminine adjectives below. |
| `game_path.exe_versions` | `cz_CZ`: tchèque, `pl_PL`: polonaise, `ru_RU`: russe, `en_US`: états-unienne, `en_GB`: britannique, `fr_FR`: française, `de_DE`: allemande, `se_SV`: suédoise, `no_NO`: norvégienne, `es_ES`: espagnole, `nl_NL`: néerlandaise, `da_DK`: danoise, `it_IT`: italienne, `fi_FI`: finlandaise | `cz_CZ`: التشيكية, `pl_PL`: البولندية, `ru_RU`: الروسية, `en_US`: الأمريكية, `en_GB`: البريطانية, `fr_FR`: الفرنسية, `de_DE`: الألمانية, `se_SV`: السويدية, `no_NO`: النرويجية, `es_ES`: الإسبانية, `nl_NL`: الهولندية, `da_DK`: الدنماركية, `it_IT`: الإيطالية, `fi_FI`: الفنلندية | All language/region adjectives agree in gender and definiteness with `النسخة`. `en_US` uses `الأمريكية` (standard in Arabic gaming). |

---

### 3.14. Error Messages & Image Gallery (`errors.json` & `gallery.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `bad_image` | « {file} » n'est pas une image gérée (png, jpg, gif, webp). | «{file}» ليس ملف صورة مدعومًا (png، jpg، gif، webp). | Uses Arabic comma `،` between extensions. |
| `file_too_large` | « {file} » est trop volumineux (maximum {max} Mo). | حجم «{file}» كبير جدًا (الحد الأقصى {max} ميغابايت). | Converts French unit `Mo` to standard Arabic `ميغابايت` (MB). |
| `bmp_wrong_format` | « {file} » doit être un BMP de {width}×{height} pixels, {bits} bits, non compressé (trouvé : {found}). | يجب أن يكون «{file}» صورة BMP بأبعاد {width}×{height} بكسل، وعمق {bits} بت، وغير مضغوطة (الموجود: {found}). | Technical units (`بكسل`, `بت`) localized naturally while keeping `BMP` and `{width}×{height}`. |
| `gallery.title` | Image {current} / {total} | الصورة {current} / {total} | Preserves `{current} / {total}` counter structure. |

---

### 3.15. Help / FAQ & About Tabs (`help.json` & `about.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `help.info_2` | Les fichiers de niveaux (NGN) contiennent les textures... | تحتوي ملفات المراحل (NGN) على الخامات (Textures)... | Introduces `الخامات (Textures)` for 3D modding clarity. |
| `help.a1` | ...héberge des mods disponibles à tous sur Google Drive : https://google.com . Vous pouvez également... (pas de drag and drop... | ...أستضيف مودات متاحة للجميع على Google Drive: https://google.com . يمكنك أيضًا... (ميزة السحب والإفلات... | Preserves exact URL spacing; *drag and drop* localized as `السحب والإفلات`. |
| `help.a5` | Vous pouvez directement ouvrir un ticket sur la page Github... | يمكنك فتح تذكرة (Ticket) مباشرة على صفحة GitHub... | Includes `(Ticket)` and standardizes `GitHub` casing. |
| `about.license_title` | Licence | الترخيص | Software licensing noun `الترخيص`. |
| `about.license_name` | Licence publique GNU GPL v3 | رخصة جنو العمومية الإصدار 3 (GNU GPL v3) | Official FSF Arabic name (`رخصة جنو العمومية`). |
| `about.license_note` | ...quelle que soit son utilisation commerciale... (c'est le principe essentiel du copyleft)... | ...سواء أكان ذلك لأغراض تجارية أم غير تجارية... (وهو المبدأ الأساسي للحقوق المتروكة - Copyleft)... | Clarifies commercial/non-commercial scope legally and uses official Arabic term `الحقوق المتروكة` for *Copyleft*. |
| `about.credits_title` | Crédits | فريق العمل والشكر والتقدير | Natural Arabic credits section title. |

### 3.16. Audio & SFX Panel (`audio.json`)

| Key | French (Source) | Arabic (`ar`) | LQA / Adaptation Notes |
| :--- | :--- | :--- | :--- |
| `sfx_panel.hint` | Écoutez un son avec le lecteur, puis remplacez-le par un fichier .wav (le jeu gère mal le stéréo : préférez un son mono). | استمع إلى الصوت باستخدام المشغّل، ثم استبدله بملف .wav (اللعبة لا تدعم الصوت الستيريو جيدًا: يُفضّل استخدام صوت أحادي Mono). | Includes `(Mono)` for audio export clarity and preserves `.wav`. |
| `player.play` / `pause` / `replay` | Lecture / Pause / Réécouter | تشغيل / إيقاف مؤقت / إعادة التشغيل | Standard Arabic media player button labels. |
| `audio_panel.col_modified` | Ressource modifiée | المورد المعدّل | Harmonized with `الموارد المعدّلة` (with *shadda*). |
| `audio_panel.hint_musics` | Écoutez une musique avec le lecteur, puis remplacez-la par un fichier .wav de 5 minutes maximum. | استمع إلى المقطوعة الموسيقية باستخدام المشغّل، ثم استبدلها بملف .wav بمدة لا تتجاوز 5 دقائق. | Uses `المقطوعة الموسيقية` for countable music tracks. |
| `audio_panel.spoken_in` | Voix dans une autre langue que celle du jeu : {language} | الأداء الصوتي بلغة مختلفة عن لغة اللعبة: {language} | Uses `الأداء الصوتي` (voice-over/dubbing) and preserves `{language}`. |
