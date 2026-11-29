<p align="center"><img src="docs/img/banner.png" alt="Jarvis — hand gestures + voice control"></p>

<p align="center">
  <img src="https://img.shields.io/badge/Linux-Ubuntu%20%7C%20Wayland%20%7C%20X11-7c3aed?logo=linux&logoColor=white" alt="Linux">
  <img src="https://img.shields.io/badge/macOS-Apple%20Silicon%20%7C%20Intel-3b82f6?logo=apple&logoColor=white" alt="macOS">
  <img src="https://img.shields.io/badge/Python-3.12-a855f7?logo=python&logoColor=white" alt="Python 3.12">
  <img src="https://img.shields.io/badge/AI-100%25%20local-22c55e" alt="Local AI">
  <img src="https://img.shields.io/badge/لغة-مصري%20%2B%20English-f59e0b" alt="Arabic + English">
  <img src="https://img.shields.io/badge/license-MIT-64748b" alt="MIT">
</p>

<p align="center">
  <b>اتحكّم في جهازك بإيدك وصوتك.</b> قول "افتح كروم" فيفتح، اقرص بصوابعك فيعمل كليك، حرّك صباعين فيبدّل بين البرامج.<br>
  الصوت والإشارات والدردشة كلهم شغالين على جهازك، من غير ما حاجة تتبعت لأي سيرفر.<br><br>
  <i>Control your computer with hand gestures and your voice — in Egyptian Arabic or English. Fully local.</i>
</p>

<p align="center">
  <a href="#-التثبيت">التثبيت</a> ·
  <a href="#-الإشارات">الإشارات</a> ·
  <a href="#-الأوامر-الصوتية">الأوامر الصوتية</a> ·
  <a href="#-إزاي-شغال-من-جوه">إزاي شغال</a> ·
  <a href="#-الإعدادات">الإعدادات</a> ·
  <a href="#-مشاكل-شائعة">مشاكل شائعة</a> ·
  <a href="#-english">English</a>
</p>

---

## ✨ المميزات

| | |
|---|---|
| 🖱️ **ماوس بالإيد** | اقرص الإبهام والسبابة عشان تعمل كليك. وفيه كليك يمين ودبل كليك بالصوت |
| ✋ **إشارات للفيديو والنوافذ** | تشغيل وإيقاف، تقديم وترجيع، Alt+Tab، تبديل التابات، وتقسيم النافذة |
| 🎤 **أوامر صوتية بالمصري والإنجليزي** | من غير كلمة تنبيه، أي أمر بيتنفذ على طول. بيعرف لوحده انت بتتكلم عربي ولا إنجليزي |
| 🤖 **دردشة مع Jarvis** | لما تقول "جارفيس"، بيرد عليك بالصوت ويدردش ويحكي نكت. الموديل شغال على جهازك |
| 📂 **بيفتح مشاريعك** | "افتح مشروع امتياز" بيدوّر في فولدراتك ويفتح المشروع في الـ editor، حتى لو قلت الاسم بالعربي |
| 🔒 **خصوصية كاملة** | الكاميرا والميكروفون بيتعالجوا على جهازك ومش بيتسجلوا. الحاجة الوحيدة اللي محتاجة نت هي الرد بالصوت، ولو مفيش نت بيستخدم صوت الجهاز |
| 🐧🍎 **Linux و macOS** | شغال على Wayland من غير صلاحيات root، وعلى الماك بأذونات النظام العادية |
| 🛡️ **مش بيتنفذ بالغلط** | الإشارات لازم تثبت كام فريم، وبتنام لما متستخدمهاش، وبيرفض الإيد اللي في الخلفية |

---

## 📸 لقطات

<table>
  <tr>
    <td width="50%"><img src="docs/img/mouse-click.png" alt="Pinch to click"><br><p align="center"><b>🤏 قرصة = كليك</b> (وضع الماوس)</p></td>
    <td width="50%"><img src="docs/img/arm-palm.png" alt="Palm to arm"><br><p align="center"><b>✋ كف ثابت = تفعيل الإشارات</b> (الدايرة بتتملي)</p></td>
  </tr>
  <tr>
    <td><img src="docs/img/alt-tab.png" alt="Alt+Tab"><br><p align="center"><b>✌️ صباعين + حركة = Alt+Tab</b></p></td>
    <td><img src="docs/img/window-grab.png" alt="Window grab"><br><p align="center"><b>🤏 قرصة طويلة + حركة = النافذة يمين</b></p></td>
  </tr>
  <tr>
    <td><img src="docs/img/switch-mode.png" alt="Switch mode"><br><p align="center"><b>👍 = تبديل بين الماوس وحركة الإيد</b></p></td>
    <td><img src="docs/img/terminal.png" alt="Terminal log"><br><p align="center"><b>🎤 الأوامر الصوتية في الترمينال</b></p></td>
  </tr>
</table>

> الرسم بيتلوّن بتدرّج من الأزرق للبنفسجي، وبيظهر فوق صورة الكاميرا. في اللقطات دي شلنا صورة الكاميرا عشان الخصوصية، وسبنا الرسم بس.

---

## 🚀 التثبيت

```bash
git clone https://github.com/engmohesham/jarvis.git
cd jarvis
./install.sh          # تثبيت عادي (~1.5GB بالموديلات)
./run.sh
```

لو عايز **الدردشة الذكية** (Jarvis يرد ويدردش ويفهم الأوامر الغريبة):

```bash
./install.sh --llm    # بينزّل Qwen2.5-3B (~2GB) وعلى الماك بيثبّت llama.cpp
```

> أول تشغيل بينزّل موديل التعرف على الكلام (Whisper small، حوالي 500MB) مرة واحدة بس.

### 🍎 macOS

1. ثبّت [Homebrew](https://brew.sh) لو مش عندك.
2. شغّل `./install.sh`. هيثبّت Python 3.12 وكل المكتبات.
3. افتح **System Settings → Privacy & Security** واسمح للترمينال اللي بتشغّل منه (Terminal / iTerm / VS Code) بالحاجات دي:

   | الإذن | ليه |
   |---|---|
   | **Camera** | تتبّع الإيد |
   | **Microphone** | الأوامر الصوتية |
   | **Accessibility** | الكليك والكيبورد (Cmd+Tab والأسهم) |

4. **اقفل الترمينال خالص وافتحه تاني.** الماك مش بيطبّق الأذونات الجديدة غير كده.
5. شغّل `./run.sh`.

**فروق الماك:**

| Linux | macOS |
|---|---|
| Alt+Tab | Cmd+Tab |
| Super+↑ (تكبير) | Ctrl+Cmd+F (Fullscreen) |
| Super+←/→ (نص الشاشة) | مش مدعوم |
| MPRIS (بيتحكم في الفيديو حتى لو النافذة مش قدامك) | زرار Play/Pause بتاع الكيبورد |
| wpctl للصوت | osascript |

### 🐧 Linux (Ubuntu / Debian)

`install.sh` بيعمل الحاجات دي:
- بيثبّت `python3-venv pulseaudio-utils mpv libnotify-bin`.
- بيدّي اليوزر صلاحية على `/dev/uinput` بـ udev rule (`TAG+="uaccess"`). دي عشان الكليك والكيبورد يشتغلوا على **Wayland** من غير sudo.
- لو الكليك مش شغال بعد التثبيت، اعمل **logout و login** مرة واحدة.

عشان الدردشة، نزّل `llama-server` من [llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases) وحط مساره في `config.local.yaml`:

```yaml
llm:
  server: /path/to/llama-server
```

### متطلبات الجهاز

| | الأقل | المريح |
|---|---|---|
| RAM | 4GB (من غير دردشة) | 8GB+ (مع الدردشة) |
| CPU | أي معالج 4 cores | 8 cores (التعرف على الكلام أسرع) |
| كاميرا | أي webcam | 720p وإضاءة كويسة |
| GPU | مش محتاج | — |

---

## ✋ الإشارات

<p align="center"><img src="docs/img/gestures.png" alt="All gestures" width="900"></p>

البرنامج فيه **وضعين**. اعمل **👍** (أو اضغط حرف `m`) عشان تنقل من وضع للتاني. الصوت شغال في الاتنين.

### 🖱️ وضع الماوس (بيبدأ عليه)

ده للشغل العادي: بتحرّك المؤشر بالتاتش باد أو الماوس، وبتعمل الكليك بإيدك.

| الحركة | النتيجة |
|---|---|
| 🤏 قرصة (إبهام + سبابة) ثبّتها لحظة | كليك شمال واحد |
| 🗣️ "كليك يمين" / "دبل كليك" | كليك يمين / دبل كليك |
| 👍 | روح لوضع حركة الإيد |

> القرصة لازم تثبت 0.15 ثانية، وبعدها لازم تفتح صوابعك قبل الكليك اللي بعده. ده بيمنع الكليك المتكرر بالغلط.

### ✋ وضع حركة الإيد

ده للفيديو والبرامج والنوافذ. الإشارات **نايمة** لحد ما ترفع **كفك مفتوح ✋** ثابت لحظة. هتلاقي دايرة بتتملي، وبعدها صوت تنبيه، والإشارات تفضل شغالة. لو مستخدمتهاش 10 ثواني بتنام تاني.

| الحركة | النتيجة |
|---|---|
| ✋ كف ثابت | تفعيل الإشارات |
| 🤏 قرصة قصيرة | تشغيل / إيقاف الفيديو |
| 👉 / 👈 شاور بصباعك أو اسحب إيدك | قدّم / رجّع 10 ثواني (لو فضلت مشاور بيكرر) |
| ✌️ صباعين وحرّك يمين / شمال | Alt+Tab. كل حركة بتنقلك برنامج، والبرنامج بيتختار لما تغيّر الإشارة |
| ☝️ صباع واحد وحرّك يمين / شمال | التاب الجاية / اللي قبلها (Ctrl+Tab) |
| 🤏 قرصة طويلة (0.6 ثانية) وبعدين حرّك | بتمسك النافذة: يمين أو شمال = نص الشاشة، فوق = تكبير، تحت = ترجيع |
| 👍 | ارجع لوضع الماوس |

### ⌨️ مفاتيح نافذة الكاميرا

| المفتاح | الوظيفة |
|---|---|
| `m` | بدّل الوضع |
| `a` | تفعيل الإشارات على طول، من غير ما تحتاج الكف |
| `p` | إيقاف الإشارات مؤقتًا |
| `v` | اسمع أمر دلوقتي |
| `q` / `Esc` | خروج |

---

## 🎤 الأوامر الصوتية

البرنامج **بيسمع على طول**. أي أمر بتقوله بيتنفذ في الحال، **من غير ما يتكلم**.
لو بدأت كلامك بـ **"جارفيس"** بيرد عليك **بالصوت** ويدردش معاك بالإنجليزي. ولو قلت "جارفيس" لوحدها بيرد "Yes?" ويستناك تكمّل.

| النوع | أمثلة |
|---|---|
| 🚀 **البرامج** | `افتح كروم` · `شغل تيليجرام` · `اقفل سبوتيفاي` · `open terminal` · `افتح الإعدادات` |
| 📂 **المشاريع** | `افتح مشروع امتياز` (بيدوّر في `project_roots` ويفتح في Cursor/VS Code) · `افتح فولدر بايثون` |
| 🎬 **الفيديو** | `وقف` · `كمل` · `قدم 30 ثانية` · `رجع عشر ثواني` |
| 🔊 **الصوت** | `ارفع الصوت` · `وطي الصوت` · `الصوت 50` · `اكتم` · `الصوت علي الآخر` |
| 🖱️ **الماوس** | `شغل الماوس` · `اقفل الماوس` · `كليك يمين` · `دبل كليك` |
| 🪟 **النوافذ** | `التاب الجاية` · `بدّل البرنامج` · `اقفل الشاشة` |
| 🌐 **النت** | `ابحث عن أسعار الذهب` · `افتح يوتيوب` · `شغلي تملي معاك لعمرو دياب` (بيشغّل أول فيديو) |
| 💬 **الدردشة** | `جارفيس احكيلي نكتة` · `Jarvis, how are you?` · `جارفيس اقترح عليا فيلم` |

### إزاي بيفهم كلامك؟

1. **قواعد سريعة** (أقل من 10ms): regex بيفهم الأوامر المعروفة. اسم البرنامج أو المشروع بيتطابق بالـ fuzzy matching، وبيحوّل الحروف العربي لإنجليزي، فـ "كيرسر" بتتفهم Cursor و"امتياز" بتتفهم imtiaz.
2. **الموديل المحلي** (2–4 ثواني): لو القواعد مفهمتش، الجملة بتروح للـ LLM. هو بيقرر هل ده أمر (يرجّع JSON زي `{"action":"open_app","target":"spotify"}`)، ولا دردشة فيرد عليك.

> 💡 لو اسم برنامج أو مشروع مش بيتلقط، ضيفه في `aliases`:
> ```yaml
> aliases:
>   كروم: brave
>   الشغل: my-company-project
> ```

---

## 🧠 إزاي شغال من جوه

<p align="center"><img src="docs/img/architecture.png" alt="Architecture" width="900"></p>

| الجزء | التقنية | التفاصيل |
|---|---|---|
| **تتبع الإيد** | MediaPipe Gesture Recognizer | موديل ML بيطلّع 21 نقطة للإيد، ومعاها اسم الإشارة (Open_Palm، Victory، Thumb_Up...) |
| **القرصة والاتجاه** | قواعد هندسية | المسافة بين الإبهام والسبابة مقسومة على حجم الكف، فمش بتفرق قربت من الكاميرا ولا بعدت. وفيه hysteresis، يعني حد للقرصة وحد تاني أكبر للفك |
| **ضد الغلط** | State machine | الإشارة لازم تثبت كذا فريم، والإيد لازم تبان 3 فريمات ورا بعض، والإيد البعيدة أو الصغيرة بتترفض |
| **الكلام** | faster-whisper (int8, CPU) | `base` بيحدد اللغة في حوالي 0.3 ثانية، وبعدين `small` بيكتب الكلام. ومن غير ما تبعت أي حاجة للنت |
| **اللغة** | Arabic bias | العامية المصرية ساعات بتتفهم إنجليزي، فالإنجليزي مش بيتختار إلا لو احتماله أكبر من العربي **3 مرات** (`english_margin`) |
| **الميكروفون** | VAD بالطاقة | بيقيس دوشة الأوضة أول ما يشتغل، وبعدين بيسجّل الجملة وبيقف بعد 0.6 ثانية سكوت. ومش بيسمع نفسه وهو بيتكلم |
| **الدردشة** | llama-server + GGUF | الموديل بيرجّع JSON، والتفكير مقفول عشان يرد أسرع. بيفتكر آخر 3 مرات اتكلمتوا فيهم، وبيقفل لوحده لما البرنامج يقفل |
| **الرد بالصوت** | Edge TTS | صوت مصري (Shakir/Salma) أو إنجليزي (Andrew). الردود بتتخزن عشان تتقال تاني في الحال |
| **الكيبورد والماوس** | `uinput` / `pynput` | على Linux بيعمل جهاز وهمي في الـ kernel، فبيشتغل على Wayland. على الماك بيستخدم Quartz events |
| **الفيديو** | MPRIS (D-Bus) | بيتحكم في Brave وFirefox وVLC وSpotify حتى لو النافذة مش قدامك |

### هيكل المشروع

```
jarvis/
├── main.py           # اللوب الرئيسي، والأوضاع، وربط الإشارات بالأوامر، والرسم على الشاشة
├── hands.py          # MediaPipe Gesture Recognizer
├── gestures.py       # تصنيف الإشارات، والسحب، والتثبيت، والدايرة
├── mouse.py          # الماوس بالقرصة (+ وضع ماوس كامل في config)
├── wincontrol.py     # مسك النافذة، Alt+Tab، والتابات
├── voice.py          # الميكروفون، وVAD، وWhisper، وتحديد اللغة
├── commands.py       # فهم الأوامر (عربي/إنجليزي، fuzzy) وفهرسة البرامج والمشاريع
├── llm.py            # الموديل المحلي (llama-server)
├── speaker.py        # الرد بالصوت (Edge TTS + cache)
├── actions.py        # تنفيذ الأوامر (كيبورد، ميديا، صوت، برامج) لـ Linux وmacOS
├── osutil.py         # الحاجات اللي بتختلف بين Linux وmacOS
├── draw.py           # الرسم (تدرّج أزرق/بنفسجي، والكتابة العربي بخط Cairo)
├── config.yaml       # كل الإعدادات، وكل إعداد جنبه شرح
├── install.sh        # التثبيت لـ Linux وmacOS
└── run.sh            # التشغيل
```

---

## ⚙️ الإعدادات

كل حاجة في [`config.yaml`](config.yaml)، وكل سطر جنبه شرح.
**إعداداتك الشخصية** حطها في `config.local.yaml`، وده بيتحط فوق الأساسي ومش بيترفع على GitHub. فيه نموذج في [`config.local.example.yaml`](config.local.example.yaml).

أهم الإعدادات:

| الإعداد | الافتراضي | يعني إيه |
|---|---|---|
| `default_mode` | `mouse` | البرنامج يبدأ على `mouse` ولا `video` (حركة الإيد) |
| `camera.index` | `0` | رقم الكاميرا |
| `gestures.require_arm` | `true` | الإشارات تنام لحد ما ترفع كفك |
| `gestures.arm_timeout` | `10` | تنام بعد كام ثانية من غير حركة |
| `gestures.hold_time` | `0.45` | قد إيه تثبّت الإشارة قبل ما تتنفذ |
| `gestures.hand_confidence` | `0.75` | لو أعلى، بيغلط أقل في الحاجات اللي في الخلفية |
| `mouse.click_only` | `true` | `false` = ماوس كامل بالإيد: حركة وسكرول وسحب |
| `mouse.pinch_down` | `0.22` | قد إيه لازم تقرّب صوابعك عشان الكليك |
| `voice.model` | `small` | `base` أسرع، `medium` أدق |
| `voice.english_margin` | `3.0` | لو كلامك العربي بيتكتب إنجليزي، علّيه |
| `voice.require_wake` | `false` | `true` = مفيش أمر بيتنفذ غير لو قلت "جارفيس" الأول |
| `llm.model` | Qwen2.5-3B | أي موديل GGUF |
| `tts.language` | `en` | لغة الرد بالصوت (`en` / `ar`) |
| `editor` | `code` | الـ editor اللي بيفتح فيه المشاريع |
| `project_roots` | `~/Projects` ... | الفولدرات اللي بيدوّر فيها على مشاريعك |

### تجربة من غير كاميرا

```bash
./run.sh --dry --text "افتح مشروع امتياز"   # بيطبع هيعمل إيه من غير ما ينفّذ
./run.sh --no-voice                          # إشارات بس
```

---

## 🩺 مشاكل شائعة

<details><summary><b>الكاميرا مش بتفتح</b></summary>

- غيّر `camera.index` لـ `1` أو `2`.
- على الماك: اتأكد إن الترمينال عنده إذن Camera، وبعدها اقفله وافتحه تاني.
- على Linux: اتأكد إن مفيش برنامج تاني ماسك الكاميرا، زي Zoom أو المتصفح.
</details>

<details><summary><b>الكليك والكيبورد مش شغالين</b></summary>

- **Linux:** شغّل `ls -l /dev/uinput`. لو مفيش `+` في آخر الصلاحيات، اعمل logout و login، أو شغّل `./install.sh` تاني.
- **macOS:** System Settings → Privacy & Security → **Accessibility** → فعّل الترمينال، وبعدها اقفله وافتحه تاني.
</details>

<details><summary><b>كلامي العربي بيتكتب إنجليزي (أو العكس)</b></summary>

- لو العربي بيطلع إنجليزي: علّي `voice.english_margin` لـ `5`.
- لو بتتكلم إنجليزي أغلب الوقت: نزّله لـ `2`.
- الترمينال بيطبع `🌐 ar=0.95 en=0.01 → ar` لكل جملة، فتقدر تشوف البرنامج قرر إيه.
</details>

<details><summary><b>بطيء في فهم الكلام</b></summary>

- خلّي `voice.model: base`. أسرع حوالي 3 مرات، بس أقل دقة.
- لو بتتكلم لغة واحدة بس، حط `voice.language: ar` أو `en`. كده مش هيضيّع وقت في تحديد اللغة.
- علّي `voice.threads` لعدد الـ cores عندك.
</details>

<details><summary><b>بيسمع كلام الفيديو أو الناس اللي حواليا وينفذه</b></summary>

- خلّي `voice.require_wake: true`. كده مش هينفّذ غير الكلام اللي يبدأ بـ "جارفيس".
</details>

<details><summary><b>بيلقط إيد في الخلفية أو بيعمل كليك بالغلط</b></summary>

- علّي `gestures.hand_confidence` لـ `0.85`.
- نزّل `mouse.pinch_down` لـ `0.18`، كده لازم تقرص أكتر عشان يعمل كليك.
- خلّي الإضاءة قدامك، مش وراك.
</details>

<details><summary><b>الدردشة مش شغالة</b></summary>

- الترمينال بيطبع `الموديل المحلي مش موجود` لو مش لاقي `llama-server` أو ملف الموديل.
- شغّل `./install.sh --llm`. على Linux، حط مسار `llama-server` في `config.local.yaml`.
- لو مش محتاجها، حط `llm.enabled: false` عشان توفّر حوالي 3GB رام.
</details>

---

## ❓ أسئلة

**هل الكاميرا أو الصوت بيتبعتوا لأي مكان؟**
لأ. الصورة والصوت بيتعالجوا في الذاكرة ومش بيتحفظوا. الحاجة الوحيدة اللي بتروح للنت هي **نص** رد Jarvis، عشان يتحوّل لصوت (Edge TTS). تقدر تقفلها بـ `tts.enabled: false`.

**ينفع على Windows؟**
لسه. الجزء اللي بيختلف بين الأنظمة كله في `osutil.py` و`actions.py`، فدعم Windows محتاج إضافة صغيرة هناك.

**ليه الماوس بقى كليك بس؟**
تحريك المؤشر بالإيد في الهوا متعب وأقل دقة من التاتش باد. الكليك بالقرصة بيكمّل التاتش باد بدل ما ينافسه. لو عايز الماوس الكامل، حط `mouse.click_only: false`.

---

## 🗺️ الخطط الجاية

- [ ] دعم Windows
- [ ] تسجيل إشارات مخصصة من غير كود
- [ ] كلمة تنبيه offline بدل الـ VAD
- [ ] وضع البرزنتيشن (رجوعه كوضع تالت اختياري)
- [ ] واجهة إعدادات بدل `config.yaml`

## 🤝 المساهمة

الـ Pull requests مرحّب بيها. قبل ما تبعت، جرّب:

```bash
./run.sh --dry --text "<أمر>"
```

ولو بتضيف دعم لنظام جديد، ابدأ من `osutil.py`.

## 🙏 شكر

- الفكرة الأصلية من [mahmoudwaelali/hand-control](https://github.com/mahmoudwaelali/hand-control).
- [MediaPipe](https://github.com/google-ai-edge/mediapipe) · [faster-whisper](https://github.com/SYSTRAN/faster-whisper) · [llama.cpp](https://github.com/ggml-org/llama.cpp) · [edge-tts](https://github.com/rany2/edge-tts) · [Qwen](https://github.com/QwenLM).
- خط [Cairo](https://fonts.google.com/specimen/Cairo) تحت رخصة [OFL](assets/Cairo-OFL.txt).

---

## 🇬🇧 English

**Jarvis** lets you control your computer with hand gestures and voice commands in Egyptian Arabic or English. Everything runs locally: hand tracking (MediaPipe), speech recognition (faster-whisper) and chat (any GGUF model via llama.cpp).

### Quick start

```bash
git clone https://github.com/engmohesham/jarvis.git && cd jarvis
./install.sh          # add --llm for the local chat model (~2GB)
./run.sh
```

**macOS:** needs Homebrew. Grant your terminal **Camera**, **Microphone** and **Accessibility** in *System Settings → Privacy & Security*, then restart the terminal.
**Linux:** the installer adds a udev rule so the virtual keyboard and mouse (`/dev/uinput`) work on Wayland without root. Log out and back in if clicks don't register.

### Two modes. 👍 switches between them.

| Mouse mode (default) | Hand mode (raise ✋ palm to arm) |
|---|---|
| 🤏 pinch → left click | 🤏 short pinch → play / pause |
| say "right click" / "double click" | 👉 👈 point → seek ±10s |
| | ✌️ two fingers + move → Alt/Cmd+Tab |
| | ☝️ one finger + move → next / previous tab |
| | 🤏 long pinch + move → snap / maximize window |

### Voice

Commands run instantly and silently: *"open Chrome"*, *"volume 50"*, *"pause"*, *"skip 30 seconds"*, *"open project X"*, *"play Amr Diab on YouTube"*.
Start with **"Jarvis"** and it answers out loud and chats with you.

Language is auto-detected between Arabic and English. Arabic is favored because Egyptian dialect is often misdetected as English; tune this with `voice.english_margin`.

### Config

All settings live in `config.yaml`, and each line has a comment explaining it. Put personal overrides in `config.local.yaml` (gitignored).

### License

MIT.
