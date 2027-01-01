# -*- coding: utf-8 -*-
# The words of the web page (benchmark_combined.html) in Russian and in English.
#
# build_combined.py builds the page in Russian; the language switch of the page puts the English
# text in place. Every string the page shows in both languages is one entry here:
#
#   STRINGS  {key: (Russian, English)}
#            Keys are [a-z0-9_]. A key never contains the words the privacy gate reads as a secret
#            (token, secret, password, api_key, bearer, authorization, credential): "tpt" stands for
#            tokens per task, "spd" for speed. A value may hold {name} slots that the builder or the
#            page script fills in, and plural forms separated by "|" (Russian: one|few|many, English:
#            one|many). The build stops when a key lacks either language.
#   EN_OF    English twins of the long Russian texts that build_combined.py itself owns (they are
#            printed in the PDF as well, and some of them are pinned by the selftest): the build
#            stops when a twin is missing.
#   NR_EN / NR_SRC    the English twin of the note of a row shown without a place
#            (models_meta.json -> run_conditions), and the Russian note it translates. When the
#            Russian note changes, the twin is stale: the page shows the Russian note and the build
#            prints a warning (the selftest names the gap).
#   ANN_EN / ANN_SRC  the same for the reason of an annulled task (its test definition).
#   METH_EN  the short English version of "Как считается балл" (the full text stays Russian).
#
# No value holds an address, a path, a host other than the site's own, or anything from notes.

STRINGS = {
    # ---- header
    "title": ("Лучшие локальные модели для вашего GPU — Local LLM Benchmark",
              "The best local models for your GPU — Local LLM Benchmark"),
    "skip": ("К списку моделей", "Skip to the model list"),
    "h1": ("Лучшие локальные модели для вашего GPU", "The best local models for your GPU"),
    "tabs_aria": ("Разделы", "Sections"),
    "tab_results": ("Результаты", "Results"),
    "tab_tests": ("Описание тестов", "Test descriptions"),
    "lang_aria": ("Язык", "Language"),
    "theme": ("Тёмная тема", "Dark theme"),
    "pdf_title": ("PDF-версия Benchmark 26.09, на русском", "PDF version of Benchmark 26.09, in Russian"),

    # ---- memory picker and rank switch
    "pick_h": ("Память видеокарты", "GPU memory"),
    "presets_aria": ("Быстрый выбор памяти", "Memory presets"),
    "gb": ("ГБ", "GB"),
    "slider_aria": ("Память видеокарты, ГБ", "GPU memory, GB"),
    "fit_line": ("{fit} из {total} {total_w} {fit_w}", "{fit} of {total} {total_w} {fit_w}"),
    "n_model": ("модель|модели|моделей", "model|models"),
    "n_model_gen": ("модели|моделей|моделей", "model|models"),
    "n_fits": ("помещается|помещаются|помещаются", "fits|fit"),
    "rank_aria": ("Ранжировать по", "Rank by"),
    "rank_i": ("Общий балл", "Overall"),
    "rank_c": ("Кодинг", "Coding"),
    "rank_t": ("Текст", "Text"),
    "rank_r": ("Ризонинг", "Reasoning"),

    # ---- the answer sentence
    "sfx_i": ("общий балл", "overall score"),
    "sfx_c": ("балл по кодингу", "coding score"),
    "sfx_t": ("балл по тексту", "text score"),
    "sfx_r": ("балл по ризонингу", "reasoning score"),
    "lead_one": ("Наивысший {sfx} для {gb}\u00a0ГБ: <b>{name}</b>, {s}.", "Highest {sfx} for {gb}\u00a0GB: <b>{name}</b>, {s}."),
    "lead_needs": (" Ей хватает {v}\u00a0ГБ.", " It needs only {v}\u00a0GB."),
    "lead_few": ("Наивысший {sfx} для {gb}\u00a0ГБ, {s}, делят {n} {n_w}: {names}.",
                 "{n} {n_w} share the highest {sfx} for {gb}\u00a0GB, {s}: {names}."),
    "lead_many": ("Наивысший {sfx} для {gb}\u00a0ГБ, {s}, делят {n} {n_w}: {sat}.",
                  "{n} {n_w} share the highest {sfx} for {gb}\u00a0GB, {s}: {sat}."),
    "and_w": (" и ", " and "),
    "sat_i": ("общий балл не различает лидеров", "the overall score does not separate the leaders"),
    "sat_c": ("задачи кодинга не различают лидеров", "the coding tasks do not separate the leaders"),
    "sat_t": ("тексты не различают лидеров", "the text tests do not separate the leaders"),
    "sat_r": ("задачи ризонинга не различают лидеров", "the reasoning tasks do not separate the leaders"),
    "lead_tail": (" Ещё у {k} {k_w} интервал перекрывает {whose}: разница может быть случайной.",
                  " {k} more {k_w} {k_v} {whose} interval: the difference may be chance."),
    "n_overlap": ("перекрывает|перекрывают|перекрывают", "overlaps|overlap"),
    "whose_one": ("её интервал", "its"),
    "whose_many": ("интервал лидеров", "the leaders'"),
    "lead_none": ("Ни одна модель не помещается в {gb}\u00a0ГБ.", "No model fits in {gb}\u00a0GB."),
    "lead_noranked": ("Для {gb}\u00a0ГБ нет моделей с полным прогоном: {suite}.",
                      "No model that fits in {gb}\u00a0GB ran the whole suite: {suite}."),
    "suite_i": ("кодинг, текст и ризонинг", "coding, text and reasoning"),
    "suite_c": ("кодинг", "coding"),
    "suite_t": ("текст", "text"),
    "suite_r": ("ризонинг", "reasoning"),

    # ---- the answer list
    "a_pos": ("Место", "#"),
    "a_model": ("Модель", "Model"),
    "a_score": ("Балл", "Score"),
    "a_ci": ("95% интервал", "95% interval"),
    "s_c": ("Код", "Code"),
    "s_t": ("Текст", "Text"),
    "s_r": ("Риз", "Reas."),
    "tied": ("равны", "tied"),
    "a_caption": ("Лучшие модели для {gb}\u00a0ГБ: {sfx}", "Best models for {gb}\u00a0GB: {sfx}"),
    "n_deriv": ("строка семейства|строки семейства|строк семейства", "family row|family rows"),
    "fam_aria": ("Показать остальные строки семейства {label}: {n}", "Show the {n} other family rows of {label}"),
    "more": ("ещё {n} с тем же баллом", "{n} more with the same score"),
    "less": ("свернуть", "collapse"),
    "nr_line": ("Вне зачёта: <span translate=\"no\">{label}</span>, {suites} — прогон в других условиях, места нет.",
                "Off the record: <span translate=\"no\">{label}</span>, {suites} — run under different conditions, no place."),
    "why": ("Почему", "Why"),
    "read_i": ("Балл — доля решённых задач; кодинг, текст и ризонинг весят поровну.",
               "Score is the share of tasks solved; coding, text and reasoning weigh the same."),
    "read_c": ("Балл — доля решённых задач кодинга ({nc}).", "Score is the share of the {nc} coding tasks solved."),
    "read_t": ("Балл — доля решённых тестов «Текст» ({nt}).", "Score is the share of the {nt} text tests solved."),
    "read_r": ("Балл — доля решённых задач ризонинга ({nr}).", "Score is the share of the {nr} reasoning tasks solved."),
    "read_ci": ("Черта — 95% интервал: где черты перекрываются, разница может быть случайной.",
                "The line is the 95% interval: where lines overlap, the difference may be chance."),
    "how": ("Как считается балл", "How the score works"),
    "allfit": ("Все {fit} {fit_w} для {gb}\u00a0ГБ — полная таблица", "All {fit} {fit_w} for {gb}\u00a0GB — full table"),

    # ---- the status line (the numbers come from the build)
    "status_aria": ("Состояние данных", "Data status"),
    "status": ("Данные от {date} · протокол подсчёта {proto} · Лучший балл делят: {tops}; каждое семейство считается один раз. "
               "Внутри этих групп задачи модели не различают.",
               "Data as of {date} · scoring protocol {proto} · The top score is shared: {tops}; each family counted once. "
               "Within these groups the tasks do not tell the models apart."),
    "status_top": ("{suite} — {n} с {score}", "{suite} — {n} at {score}"),

    # ---- the folds
    "folds_h": ("Полные таблицы и пояснения", "Full tables and notes"),
    "mx_i_t": ("Общий балл: все помещающиеся модели", "Overall score: all models that fit"),
    "mx_i_sub": ("при равных весах и свёрнутых семействах — те же места, что в списке наверху в режиме «Общий балл»; веса "
                 "настраиваются",
                 "at equal weights with families collapsed, the same places as the list above in its Overall mode; the weights "
                 "can be adjusted"),
    "mx_c_sub": ("{nc} · финал AtCoder (WTF) — отдельный счёт", "{nc} tasks · the AtCoder final (WTF) is scored separately"),
    "mx_t_sub": ("{nt}", "{nt} tests"),
    "mx_r_sub": ("{nr}", "{nr} tasks"),
    "key_t": ("Обозначения", "Key"),
    "key_sub": ("что значат значки и пометки в таблицах", "what the marks in the tables mean"),
    "meth_t": ("Как считается балл — протокол подсчёта {proto} (с {since})",
               "How the score works — scoring protocol {proto} (since {since})"),
    "meth_ru": ("Полный текст на русском:", "Full text in Russian:"),
    "keyline": ("<i class=\"p\"></i> решена · <i class=\"f\"></i> не решена · <i class=\"f tr\"></i> не закончила сама (лимит токенов) · "
                "<i class=\"f ta\"></i> оборвана движком · «·» не получала. Номер задачи в заголовке открывает её описание. "
                "Остальное — в «Обозначениях».",
                "<i class=\"p\"></i> solved · <i class=\"f\"></i> not solved · <i class=\"f tr\"></i> did not finish (token limit) · "
                "<i class=\"f ta\"></i> cut off by the engine · “·” not given. A task number in the header opens its description. "
                "Everything else is in the Key."),

    # ---- the toolbar of the tables
    "mxbar_aria": ("Фильтры таблиц", "Table filters"),
    # The button and the line act on the three matrices; the overall table always ranks and shows only the models that
    # fit (external audit 5.4, 2026-12-11: the line said "places among all models" right above that table)
    "mxstat": ("Показаны помещающиеся в {gb}\u00a0ГБ: {fit} из {total} моделей страницы. В трёх матрицах места — среди всех "
               "моделей таблицы, и не помещающихся тоже{fam}; общий балл ранжирует только помещающиеся.",
               "Showing those that fit in {gb}\u00a0GB: {fit} of the page's {total} models. In the three matrices places are "
               "counted among all models of the table, including those that do not fit{fam}; the overall score ranks only those "
               "that fit."),
    "mxstat_all": ("Показаны все {total} моделей страницы, не помещающиеся в {gb}\u00a0ГБ — серым курсивом{fam}. Это — в трёх "
                   "матрицах: общий балл и сейчас ранжирует и показывает только помещающиеся.",
                   "Showing all {total} models of the page; those that do not fit in {gb}\u00a0GB are in grey italics{fam}. "
                   "This is the three matrices: the overall score still ranks and shows only those that fit."),
    "mxstat_fam": ("; каждое семейство — один раз", "; each family counts once"),
    "mxall": ("Показать и не помещающиеся", "Also show models that do not fit"),
    "mxgo": ("изменить память", "change memory"),
    "fam_sw": ("свернуть семейства", "collapse families"),
    "info_aria": ("Что это", "What is this"),
    "q_ph": ("Поиск: qwen*, *coder*", "Search: qwen*, *coder*"),
    "q_aria": ("Поиск модели по имени", "Search models by name"),
    "search_info": ("Как искать", "How to search"),
    "search_tip": ("* и ? — подстановки; без них ищется вхождение. С «regex» — полноценное регулярное выражение.",
                   "* and ? are wildcards; without them the text is matched anywhere in the name. With \"regex\" the query "
                   "is a full regular expression."),
    # the search counter: the models the tables show; then how many more match the search but no table shows them now,
    # because they do not fit the memory (found_mem) or are folded into a family (found_fam)
    "found": ("найдено: {n}", "found: {n}"),
    "found_more": (" (ещё {parts})", " ({parts})"),
    "found_mem": ("{k} {k_w} фильтром памяти", "{k} more hidden by the memory filter"),
    "found_fam": ("{k} — в свёрнутых семействах", "{k} more folded into families"),
    "n_hid": ("скрыта|скрыты|скрыты", "hidden|hidden"),
    "tiemore": ("Ещё {n} с тем же баллом ({place}) — показать", "{n} more with the same score ({place}) — show"),
    # said politely to a screen reader when a long tie group of a matrix is opened (the focus moves to its first new row)
    "tieopen": ("Показаны ещё {n} с тем же баллом ({place})", "Showing {n} more with the same score ({place})"),
    "xr_tip": ("Места в других таблицах: {list}", "Places in the other tables: {list}"),
    # the tip of +N: "показана лучшая" only on a row at the place of the family's best row; a weaker row stands in (the best
    # one is hidden by a filter) -> fam_title_w and fam_weaker. {rows} is n_famrow in the plural that {n} asks for
    "fam_title": ("семейство {f}: ещё {n} {rows}, показана лучшая", "family {f}: {n} more {rows}, the best one is shown"),
    "fam_title_w": ("семейство {f}: ещё {n} {rows}", "family {f}: {n} more {rows}"),
    "n_famrow": ("строка свёрнута|строки свёрнуты|строк свёрнуто", "row folded|rows folded"),
    "fam_weaker": (". Лучшая строка семейства сейчас скрыта фильтром (памятью или поиском); эта строка стоит на месте, "
                   "которое заняла бы, будь она единственной строкой семейства, поэтому её место может отличаться от места "
                   "соседей с тем же баллом",
                   ". The family's best row is hidden by a filter now (memory or search); this row stands where it would "
                   "stand as the family's only row, so its place can differ from that of its neighbours with the same score"),
    # the words next to a family's row when its best row is hidden by a filter, so that the row stands at its own place:
    # after +N (fam_own), or alone when no other row of the family is shown (fam_mark)
    "fam_mark": ("семейство: своё место", "family: own place"),
    "fam_own": (", своё место", ", own place"),
    "fam_weaker0": ("семейство {f}: его лучшая строка сейчас скрыта фильтром (памятью или поиском). Эта строка стоит на "
                    "месте, которое заняла бы, будь она единственной строкой семейства, поэтому её место может отличаться "
                    "от места соседей с тем же баллом",
                    "family {f}: its best row is hidden by a filter now (memory or search). This row stands where it would "
                    "stand as the family's only row, so its place can differ from that of its neighbours with the same score"),

    # ---- the overall table
    "wts": ("Настроить веса", "Adjust weights"),
    "wnote": ("Каждый ползунок задаёт свою «значимость» 0–100 и двигается независимо от других. K — уже нормированные веса "
              "(значимость ÷ сумма значимостей), их сумма всегда 1; если все три обнулить, берутся равные доли.",
              "Each slider sets its own weight from 0 to 100 and moves independently of the others. K are the normalised "
              "weights (weight ÷ sum of weights); they always add up to 1. With all three at zero the weights are equal."),
    "w_aria_c": ("Значимость кодинга, 0-100", "Weight of coding, 0-100"),
    "w_aria_t": ("Значимость текста, 0-100", "Weight of text, 0-100"),
    "w_aria_r": ("Значимость ризонинга, 0-100", "Weight of reasoning, 0-100"),
    "i_ranked": ("{n} с местом", "{n} ranked"),
    "i_unranked": (" · {n} без места", " · {n} without a place"),
    "i_fam": (" · ещё {n} в свёрнутых семействах (+N)", " · {n} more folded into families (+N)"),
    "i_shown": (" · показано {n}", " · {n} shown"),
    "nores": ("Ничего не найдено под текущие фильтры.", "Nothing matches the current filters."),
    # the overall table is empty, but the search matches models that do not fit (external audit 5.4, 2026-12-11)
    "nores_mem": ("Поиск находит только модели, которые не помещаются в {gb}\u00a0ГБ: общий балл ранжирует только "
                  "помещающиеся. Они есть в трёх матрицах, если нажать «Показать и не помещающиеся».",
                  "The search finds only models that do not fit in {gb}\u00a0GB: the overall score ranks only those that fit. "
                  "They are in the three matrices with \"Also show models that do not fit\"."),
    "miss_title": ("эту сюиту модель не проходила (или прошла не полностью)", "the model did not run this suite (or not in full)"),
    "nr_badge": ("вне зачёта", "off the record"),
    "no_place": ("нет одной из сюит с ненулевым весом — без места", "missing a suite with a non-zero weight — no place"),
    "th_pos": ("№", "#"),
    "th_model": ("Модель", "Model"),
    "th_score": ("Балл", "Score"),
    "th_ci": ("95% ДИ для I", "95% CI for I"),
    "th_spd": ("ток/с<span class=\"star\">*</span><span class=\"cav\">условия не унифицированы</span>",
               "tok/s<span class=\"star\">*</span><span class=\"cav\">conditions not unified</span>"),
    "th_tpt": ("Ток/зад", "Tok/task"),

    # ---- the tests tab
    "ts_lede": ("Каждый тест — короткая формулировка задачи. Нажмите «Подробнее…», чтобы увидеть полную постановку, "
                "правильный ответ и способ проверки код-грейдером (без участия LLM-судьи). Номера тестов в таблице "
                "результатов ведут прямо сюда.",
                "Each test is a short statement of the task. Open \"Details\" to see the full task, the correct answer and "
                "how the code grader checks it (no LLM judge is involved; the details are in Russian). The task numbers in "
                "the result tables link here."),
    "ts_c": ("Кодинг", "Coding"),
    "ts_t": ("Текст", "Text"),
    "ts_r": ("Ризонинг", "Reasoning"),
    "tsn_c": ("{nc} в балле (30 базовых + 2 «длинный контекст») и отдельно задачи финала мирового тура AtCoder "
              "(WTF-2026: в счёт идут {nw}; в балл не входят)",
              "{nc} tasks in the score (30 base + 2 \"long context\") and, separately, tasks of the AtCoder World Tour "
              "Finals (WTF-2026: {nw}; not part of the score)"),
    "tsn_t": ("{nt}", "{nt} tests"),
    "tsn_r": ("{nr_orig} (процедурно сгенерированы)", "{nr_orig} original tests (procedurally generated)"),
    "more_ru": ("Подробнее…", "Details (in Russian)"),
    "ru_note": ("Полное описание — на русском.", "Full description in Russian."),
    # the three labels of an opened test card (the texts under them stay Russian)
    "lab_task": ("Задача", "Task"),
    "lab_answer": ("Правильный ответ", "Correct answer"),
    "lab_check": ("Проверка", "How it is checked"),
    "ann_card": ("Задача аннулирована {date} и не засчитывается ни в один счёт: {reason}.",
                 "Task annulled on {date} and counted nowhere: {reason}."),

    # ---- footer
    # (2026-12-14) the date and the PDF are those of Benchmark 26.09; the footer says so on both tabs
    "footer": ("Протокол подсчёта {proto} · данные Benchmark 26.09 от {date} · <a href=\"benchmark_combined_report.pdf\">PDF-версия Benchmark 26.09</a>",
               "Scoring protocol {proto} · Benchmark 26.09 data as of {date} · <a href=\"benchmark_combined_report.pdf\">PDF of Benchmark 26.09 (in Russian)</a>"),
    # (2026-12-16) the privacy note, the target of the address #privacy (the sign-in through Google names it)
    "priv": ("<b>Конфиденциальность.</b> Сайт открыт только по приглашению: вход проверяет Cloudflare Access — по коду, "
             "присланному на почту, или через аккаунт Google. При входе Cloudflare узнаёт ваш адрес почты (при входе через "
             "Google — ещё имя из профиля Google), ставит в браузер cookie с отметкой о входе и записывает вход в свой журнал "
             "(почта, время, IP-адрес); всё это нужно только для проверки доступа. Сам сайт cookie не ставит, счётчиков и "
             "аналитики не подключает, сведений о посетителях не собирает и никому не передаёт; в браузере страница хранит "
             "лишь выбранные вами настройки вида. С вопросами обращайтесь к владельцу сайта, от которого получили приглашение.",
             "<b>Privacy.</b> This site is open by invitation only: Cloudflare Access checks every sign-in, with a code sent "
             "by e-mail or with a Google account. At sign-in Cloudflare learns your e-mail address (with Google, also the name "
             "in your Google profile), sets a cookie that marks you as signed in and records the sign-in in its log (e-mail, "
             "time, IP address); all of this serves only to check access. The site itself sets no cookies, runs no counters "
             "or analytics, collects nothing about its visitors and passes nothing on; in your browser the page keeps only the "
             "display settings you chose. Questions go to the owner of the site who sent you the invitation."),

    # ---- the key (legend); [cond] items are printed only when the page has such cells
    "k_cells": ("Ячейки", "Cells"),
    "k_rows": ("Строки", "Rows"),
    "k_p": ("решена", "solved"),
    "k_f": ("не решена: ответ неверный", "not solved: wrong answer"),
    "k_tr": ("не закончила сама: дошла до лимита токенов. Это не то же самое, что неверный ответ, но балл за неё не даётся",
             "did not finish by itself: hit the token limit. Not the same as a wrong answer, but it scores nothing"),
    "k_tl": ("не закончила: движок остановил генерацию по длине (исчерпан бюджет токенов или окно контекста); "
             "под ячейкой пунктир",
             "did not finish: the engine stopped it at its length limit (the token budget or the context ran out); "
             "a dashed line under the cell"),
    "k_ta": ("оборвана движком: текст есть, но нет ни счётчика токенов, ни причины остановки (защита от повторов или "
             "падение раннера)",
             "cut off by the engine: there is text, but no token count and no stop reason (repetition guard or a runner crash)"),
    "k_rp": ("↑ в углу — базовая попытка не прошла, повтор с увеличенным бюджетом прошёл; в балл не входит",
             "↑ in the corner — the base attempt failed, a retry with a larger budget passed; not counted"),
    "k_ob": ("в углу ячейки — генерация заняла больше токенов, чем бюджет таблицы на задачу ({budget}): эта ячейка "
             "получена с бюджетом больше табличного",
             "in the corner of a cell — the generation used more tokens than the table's budget per task ({budget}); "
             "this cell was produced with a larger budget"),
    "k_na": ("задачу не получала", "not given"),
    "k_ann": ("зачёркнутый столбец и серые ячейки — аннулированная задача, она не входит ни в один счёт: {ann}",
              "a struck-through column with grey cells — an annulled task; it counts nowhere. {ann}"),
    "k_pos": ("место; равные баллы делят группу мест (<code>54–58</code>), внутри группы порядок алфавитный. Номер "
              "напечатан у первой строки группы, линия отделяет группы",
              "place; equal scores share a range (<code>54–58</code>), alphabetical inside. The range is printed on the "
              "group's first row; a rule separates groups"),
    "k_score": ("<code>*3</code> — у трёх потерянных задач генерация не закончилась сама; <code>↑1</code> — ещё одна "
                "проходит при повторе, в балл не входит; <code>†</code> — сюита пройдена не полностью: без места",
                "<code>*3</code> — three lost tasks did not finish by themselves; <code>↑1</code> — one more passes on a "
                "retry, not counted; <code>†</code> — the suite was not run in full: no place"),
    "k_fam": ("свёрнутые строки той же модели (семейство). Пометка «своё место»: лучшая строка семейства скрыта фильтром "
              "(памятью или поиском), и место этой строки посчитано так, будто она в семействе одна, поэтому оно может "
              "отличаться от места соседей с тем же баллом; без числа пометка читается «семейство: своё место»",
              "folded rows of the same model (a family). The mark “own place”: the family's best row is hidden by a filter "
              "(memory or search), and this row's place is counted as if it were the family's only row, so it can differ "
              "from that of its neighbours with the same score; without a number the mark reads “family: own place”"),
    "k_nr": ("строка показана с баллом, но без места и вне групп равных: её условия прогона отличались (в подсказке у пометки)",
             "shown with its score but without a place and outside tie groups: its run conditions differed (see the mark's tip)"),
    "k_gb_t": ("ГБ / ≈", "GB / ≈"),
    "k_gb": ("память под веса и кэш; ≈ — оценка, не замер", "memory for weights and cache; ≈ — estimated, not measured"),
    "k_spd_t": ("ток/с<span class=\"star\">*</span>", "tok/s<span class=\"star\">*</span>"),
    "k_wtf": ("{cols} — финал WTF-2026: отдельный счёт (пройдено/{nwn}), в балл кодинга и в интегральную оценку не входит",
              "{cols} — the WTF-2026 final: a separate count (passed/{nwn}); not part of the coding score or the overall score"),
    "k_spd": ("условия не унифицированы: справочно, на место не влияет; метка <code>1к</code> / <code>2к</code> — на "
              "скольких видеокартах шёл прогон (есть только там, где это записано)",
              "conditions not unified: for reference, never affects places; the mark <code>1 GPU</code> / <code>2 GPUs</code> "
              "— on how many GPUs the run went (only where recorded)"),
    "k_tpt": ("медиана выходных токенов на задачу: меньше — экономичнее", "median output tokens per task: fewer is cheaper"),
    "k_hover": ("наведите на строку или коснитесь имени модели — появятся её места в других таблицах (c — кодинг, "
                "t — текст, r — ризонинг)",
                "hover a row or tap a model's name to see its places in the other tables (c — coding, t — text, "
                "r — reasoning)"),
    "k_hover_t": ("наведение, касание", "hover, tap"),
    "k_ci": ("балл и его 95% интервал (в списке наверху)", "the score and its 95% interval (in the list at the top)"),

    # ---- the two benchmarks, since 2026-12-13: the tab "Benchmark 26.12" (Benchmark v2.0) and the tab
    # "Benchmark 26.09" (everything the page showed before). The names of the tabs are the same in both languages.
    "btabs_aria": ("Бенчмарки", "Benchmarks"),
    "v2_sub": ("новые задачи", "new tasks"),
    # (2026-12-14) a short lead: the weights stand once, in the formula under it; that the places are computed again
    # after every model is said in the notes (v2_n_places)
    "v2_lead": ("Пять наборов задач — кодинг, ризонинг, текст, длинный контекст с кодом и агентные; у каждой задачи не "
                "меньше {k} генераций. <b>I</b> — взвешенное среднее долей пройденных задач:",
                "Five task suites — coding, reasoning, text, long context with code and agentic; every task has at least "
                "{k} generations. <b>I</b> is the weighted mean of the pass fractions:"),
    "v2_run": ("Прогон идёт: готово <b>{n}</b> из {total} моделей · таблица от {date}",
               "The run is in progress: <b>{n}</b> of {total} models done · table of {date}"),
    # (2026-12-14) the two tabs point to each other; the picker by GPU memory is on Benchmark 26.09 only
    "v2_oldtab": ("Подобрать модель под память видеокарты можно на вкладке <a href=\"#b2609\">Benchmark 26.09</a> — "
                  "там прежний набор задач и модели, проверенные на нём.",
                  "To pick a model by GPU memory, see the tab <a href=\"#b2609\">Benchmark 26.09</a>: the earlier task set "
                  "and the models run on it."),
    "b09_intro": ("Прежний набор задач. Новый — на вкладке <a href=\"#b2612\">Benchmark 26.12</a>.",
                  "The earlier task set. The new one is on the tab <a href=\"#b2612\">Benchmark 26.12</a>."),
    # (2026-12-14) one line under the table: what the shading, the interval and k mean (the same words as the tooltips)
    "v2_legend": ("<b>Лига 1</b> (строки с фоном) — лидеры (наибольший I) и все модели, которых данные от них не "
                  "отделяют. <b>95% интервал</b> — бутстреп по задачам: насколько I может сдвинуться при другой выборке "
                  "задач. <b>k</b> — сколько генераций у каждой задачи. Подробнее — в «Как читать эту таблицу» ниже.",
                  "<b>League 1</b> (shaded rows): the leaders (the highest I) and every model the data cannot tell from "
                  "them. <b>95% interval</b>: a bootstrap over the tasks, how far I could move with another sample of "
                  "tasks. <b>k</b>: how many generations each task has. More under “How to read this table” below."),
    "v2_run_done": ("Первый этап прогона закончен: готовы все {total} моделей · таблица от {date}",
                    "Stage one of the run is complete: all {total} models are done · table of {date}"),
    "v2_run_done2": ("Оба этапа прогона закончены: готовы все {total} моделей · таблица от {date}",
                     "Both stages of the run are complete: all {total} models are done · table of {date}"),
    "v2_none": ("Таблица ещё не построена.", "No table has been built yet."),
    "v2_noranked": ("Ни одна модель ещё не прошла все пять наборов.", "No model has run all five suites yet."),
    "v2_t_aria": ("Таблица Benchmark 26.12", "The table of Benchmark 26.12"),
    "v2_th_i": ("I", "I"),
    "v2_th_ci": ("95% интервал", "95% interval"),
    "v2_th_lg": ("Лига", "League"),
    "v2_th_k": ("k", "k"),
    "v2_s_coding": ("Кодинг", "Coding"),
    "v2_s_reasoning": ("Ризонинг", "Reasoning"),
    "v2_s_text": ("Текст", "Text"),
    "v2_s_longctx_code": ("Длинный контекст", "Long context"),
    "v2_s_agentic": ("Агентные", "Agentic"),
    "v2_tip_pos": ("Место по I. Модели с равным I делят группу мест", "Place by I. Models with an equal I share a range of places"),
    "v2_tip_i": ("Взвешенное среднее долей пройденных задач пяти наборов; веса — над таблицей",
                 "The weighted mean of the pass fractions of the five suites; the weights are above the table"),
    "v2_tip_ci": ("95% интервал I: бутстреп по задачам. Перекрытие интервалов ещё не значит, что модели не различаются — "
                  "это решает лига",
                  "The 95% interval of I: a bootstrap over the tasks. Overlapping intervals do not yet mean that the models "
                  "are not told apart — the league decides that"),
    "v2_tip_lg": ("Лига 1 — лидеры (наибольший I) и все модели, которых данные от них не отделяют; так же из остальных "
                  "строятся лиги 2, 3 и дальше",
                  "League 1 is the leaders (the highest I) and every model the data cannot tell from them; leagues 2, 3 "
                  "and on are built the same way from the rest"),
    "v2_tip_s": ("Доля пройденных задач набора: среднее по задачам доли зачтённых генераций",
                 "The pass fraction of the suite: the mean over its tasks of the share of passed generations"),
    "v2_tip_k": ("Сколько генераций у каждой задачи", "How many generations each task has"),
    # (2026-12-30, the owner's decision of that day) the level of reasoning effort each model ran at (v2/pool.json)
    "v2_th_ef": ("Усилие", "Effort"),
    "v2_tip_ef": ("Сколько модель рассуждает перед ответом: уровень, на котором она прошла наборы. «вкл.» — уровней у модели нет, "
                  "рассуждение включено",
                  "How much the model reasons before it answers: the level it ran the suites at. “on”: the model has no levels, "
                  "its reasoning was on"),
    "v2_ef_on": ("вкл.", "on"),
    "v2_ef_up": ("Это уровень по умолчанию. У модели есть уровень выше: {top}",
                 "This is the default level. The model has a higher one: {top}"),
    "v2_ef_legend": ("<b>Усилие</b> — сколько модель рассуждает перед ответом. Каждая модель этой таблицы шла на уровне, который "
                     "задан у неё по умолчанию; «вкл.» — уровней нет, рассуждение включено.{up} Новые прогоны идут на самом высоком "
                     "уровне, который есть у модели.",
                     "<b>Effort</b>: how much a model reasons before it answers. Every model of this table ran at its own default "
                     "level; “on” means that it has no levels and its reasoning was on.{up} New runs are made at the highest level "
                     "a model offers."),
    "v2_ef_legend_up": (" <b>↑</b> — у модели есть уровень выше: {list}.", " <b>↑</b>: the model has a higher level: {list}."),
    # (2026-12-13) the table can be ordered by a column: the place and the league stay those by I
    # (2026-12-20, the owner's decision of that day) the marks of the token budget in the suite cells
    "v2_lim_legend": ("<b>⌛N</b> у балла набора — N попыток упёрлись в лимит длины ответа: это не ошибка, а нехватка лимита. "
                      "Пока они засчитаны как непройденные; их перегоняют с лимитом в 2 раза больше, затем в 4. "
                      "<b>×2</b> / <b>×4</b> / <b>×8</b> — попытки перегнаны с таким лимитом и засчитаны по новой генерации "
                      "или сразу шли с ним, и обычного им не хватило бы. "
                      "<b>↻N</b> — N попыток зациклились: модель повторяла один и тот же текст и с увеличенным лимитом; "
                      "это провал модели. "
                      "Подробности — в подсказке у метки.",
                      "<b>⌛N</b> next to a suite's score: N generations ran into the output limit — not an error, a limit "
                      "that was too small. For now they are counted as failed; they are generated again with the limit "
                      "raised 2 times, then 4. <b>×2</b> / <b>×4</b> / <b>×8</b>: generations run again with such a limit and scored "
                      "by the new generation, or run with it from the start and in need of it. <b>↻N</b>: N generations looped — the model repeated the same text even with "
                      "the limit raised; this is the model's failure. The details are in the tooltip of the mark."),
    "v2_sort_hint": ("Заголовок столбца со стрелкой (место, I или набор) выстраивает таблицу по нему, повторное нажатие — в "
                     "обратном порядке. Место и лига всегда считаются по I.",
                     "A column header with an arrow (place, I or a suite) orders the table by it; press it again to reverse "
                     "the order. The place and the league are always those by I."),
    "v2_wait_h": ("Ещё в прогоне — без места", "Still being run — no place yet"),
    "v2_wait_n": ("готово {n} из 5 наборов{list}", "{n} of 5 suites ready{list}"),
    "v2_wait_0": ("ещё не начата", "not started yet"),
    "v2_wait_nr": ("готовы все 5 наборов, вне зачёта: {why}", "all 5 suites ready, unranked: {why}"),
    "v2_st2": ("Второй этап: ещё по {add} генерации получат {names} — модели лиги 1 и те, кто отстаёт от лидера меньше чем "
               "на {margin}; их числа могут сдвинуться.",
               "Stage two: {names} will get {add} more generations of every task — the models of league 1 and those less "
               "than {margin} behind the leader; their numbers may move."),
    "v2_cost_h": ("Длина ответа и время на задачу", "Output length and time per task"),
    "v2_cost_note": ("Медианы по задачам за время прогона качества: выходные токены / секунды (у агентных задач ещё вызовы "
                     "инструментов). Это не замер скорости: модели шли на разных видеокартах и в разных условиях; замер "
                     "скорости в одинаковых условиях ещё не сделан.",
                     "Medians over the tasks, taken during the quality run: output tokens / seconds (for the agentic tasks also "
                     "the tool calls). This is not a speed measurement: the models ran on different cards and under different "
                     "conditions; the speed under the same conditions has not been measured yet."),
    "v2_cost_aria": ("Длина ответа и время на задачу по наборам", "Output length and time per task, by suite"),
    "v2_notes_h": ("Как читать эту таблицу", "How to read this table"),
    "v2_n_rule": ("<b>Подсчёт предварительный.</b> Баллы посчитаны нынешними проверками. Таблица будет "
                  "пересчитана по правилу владельца бенчмарка: ошибка — только конкретный ответ, неверный по существу; обрыв "
                  "генерации по лимиту токенов или времени и верный ответ в другой формулировке ошибкой не считаются. "
                  "С 20.12.2026 часть этого правила уже в таблице: попытки, оборванные лимитом длины ответа, помечены ⌛ "
                  "и перегоняются с повышенным лимитом; перегнанные (×2, ×4, ×8) засчитаны по новой генерации. Попытка, "
                  "которая и с повышенным лимитом повторяла один и тот же текст (↻), — провал модели.",
                  "<b>The scores are provisional.</b> They were computed with the current checkers. The "
                  "table will be scored again under the rule of the benchmark's owner: an error is only a concrete answer "
                  "that is wrong in substance; a generation cut off by the token or time limit and a correct answer in other "
                  "words are not errors. Since 2026-12-20 part of this rule is in the table: generations cut by the output "
                  "limit are marked ⌛ and are run again with a raised limit; those run again (×2, ×4, ×8) are scored by the "
                  "new generation. One that repeated the same text even with a raised limit (↻) is the model's failure."),
    "v2_n_places": ("<b>Места.</b> Место — по I; модели с равным I делят группу мест. Места всех моделей пересчитываются "
                    "после каждой модели, прошедшей все пять наборов. Модель, у которой готовы не все пять наборов, места не "
                    "получает и стоит в списке под таблицей.",
                    "<b>Places.</b> The place is by I; models with an equal I share a range of places. The places of all "
                    "models are computed again after every model that has run all five suites. A model without all five "
                    "suites gets no place and stands in the list under the table."),
    "v2_n_ci": ("<b>Интервал и лига.</b> 95% интервал I — бутстреп по задачам. Модель отделена от лидеров (моделей с "
                "наибольшим I), только когда 95% интервал парной разности с каждым из них не содержит 0 и знаковый тест с "
                "поправкой Холма даёт p&nbsp;&lt;&nbsp;0,05. Лига 1 — лидеры, все, кто от них не отделён, и все, у кого I не "
                "ниже наименьшего I среди этих моделей; лиги 2, 3 и дальше строятся так же из остальных моделей. Подсказка у номера лиги — "
                "разность с лидерами таблицы, её интервал и p.",
                "<b>Interval and league.</b> The 95% interval of I is a bootstrap over the tasks. A model is separated from "
                "the leaders (the models with the highest I) only when the 95% interval of the paired difference with each "
                "of them excludes 0 and the sign-flip test with Holm's adjustment gives p&nbsp;&lt;&nbsp;0.05. League 1 is "
                "the leaders, every model not separated from them and every model whose I is not below the lowest I among those; leagues 2, 3 "
                "and on are built the same way from the other models. The tooltip of a league number gives the difference "
                "to the leaders of the table, its interval and p."),
    "v2_n_ag_rec": ("<b>Агентные задачи.</b> Засчитаны вердикты, которые записал харнесс на GPU-машине: там скрытые тесты "
                    "выполнялись в контейнере Docker. Повторно на машине, где строится таблица, они не запускались.",
                    "<b>Agentic tasks.</b> The verdicts are those the harness recorded on the GPU machine, where the hidden "
                    "tests ran inside a Docker container. They were not run again on the machine that builds the table."),
    "v2_n_ag_rep": ("<b>Агентные задачи.</b> Файлы, которые написали модели, проверены повторно в контейнере Docker на машине, "
                    "где строится таблица.",
                    "<b>Agentic tasks.</b> The files the models wrote were checked again inside a Docker container on the "
                    "machine that builds the table."),
    "v2_n_private": ("<b>Что не публикуется.</b> Тексты задач, ответы моделей и записи агентных прогонов не публикуются до "
                     "смены сезона задач: по ним можно восстановить задачи. Генераторы, проверки и публичные наборы задач "
                     "открыты в репозитории бенчмарка.",
                     "<b>What is not published.</b> The task texts, the models' answers and the records of the agentic runs "
                     "stay private until the season of tasks is rotated: the tasks could be rebuilt from them. The generators, "
                     "the checkers and the public task sets are open in the benchmark's repository."),
    "v2_n_sets": ("<b>Наборы задач.</b> Таблица построена {date} по живым наборам: {sets}.",
                  "<b>Task sets.</b> The table was built on {date} from the live sets: {sets}."),
}

# English twins of the Russian texts that build_combined.py owns.
EN_OF = {
    # the tooltip of the family switch (FAM_TIP)
    "fam_tip": ("A family is one upstream model and its derivatives: fine-tunes, abliterations, merges, repacks and "
                "quantizations. Only families whose base is confirmed in the registry are collapsed; a derivative whose "
                "base is not confirmed there stays a row of its own. While families are collapsed (the default), each "
                "table keeps one row per family, the best one (on equal scores, the upstream model itself). No score "
                "changes. Places are recounted in every table: each family counts once, by its best row, in the overall "
                "table as well as in the place column and the cross-table places of the three matrices. In the matrices "
                "the other rows count a family at its best row even when that row does not fit the chosen memory. The "
                "exception is a row marked “own place”: its family's best row is hidden by a filter (memory or search), "
                "and its own place is counted as if it were the family's only row. The overall table "
                "counts places only among the rows that fit, so with the memory slider lowered the places there and in "
                "the matrices can differ. With all rows shown, places count every row."),
    # the speed footnote (SPEED_FOOT)
    "spd_foot": ("speed was measured under different conditions — one GPU or two, with and without speculative decoding, "
                 "different engines and their versions — so across rows it compares only roughly; it never affects a "
                 "place and never breaks a tie."),
    "spd_mark": "conditions not unified",

    # The tooltips (title attributes) of the tables. build_combined.py writes them in Russian and puts
    # each Russian tooltip with its English twin into the i18n block; the language switch swaps them.
    # {name} slots are filled by the builder. The build stops when one of these keys is missing.
    # why a lost generation did not finish (KIND_RU / KIND_SHORT)
    "kind_cap": "hit the token limit",
    "kind_length": "stopped by the engine at its length limit (the token budget or the context window ran out)",
    "kind_aborted": ("cut off by the engine — there is text, but no token count and no stop reason "
                     "(Ollama's repetition guard or a runner crash)"),
    "kind_short_cap": "at the token limit",
    "kind_short_length": "stopped by the engine at its length limit",
    "kind_short_aborted": "cut off by the engine",
    # a cell, the marks next to a score
    "tip_cell_unfin": "the generation did not finish by itself: {kinds}",
    "tip_cell_ann": "the task is annulled — the cell counts nowhere",
    "tip_ob": ("the generation took {ev} tokens — more than the table's budget ({budget} per task): this cell was "
               "produced with a larger budget than the table's"),
    "tip_ob_noev": ("the generation took more tokens than the table's budget ({budget} per task): this cell was "
                    "produced with a larger budget than the table's"),
    "tip_unf": ("tasks that did not finish by themselves: {n} ({parts}). This is not the same as a wrong answer: "
                "the model did not stop by itself"),
    "tip_rsc_one": ("one more lost task passes on a retry with a larger token budget. Not counted: the score is the base "
                    "attempt only"),
    "tip_rsc_many": ("{n} more lost tasks pass on a retry with a larger token budget. Not counted: the score is the base "
                     "attempt only"),
    "tip_inc": "the suite was not run in full ({a} of {n} tasks) — no place and no overall score",
    "tip_nr": "off the record — no place and no tie group: {note}",
    # the column heads of the three matrices
    "tip_th_pos": ("Place. Models with an equal score share a place range (54–58); alphabetical inside the range. While "
                   "families are collapsed (the default), each family counts once, by its best row — also when that row "
                   "does not fit the chosen memory or is hidden by the search. The exception is a row marked “own place”: "
                   "its family's best row is hidden by a filter, and its place is counted as if it were the family's only "
                   "row. The overall table counts "
                   "families the same way, but only among the rows that fit the chosen memory. A row \"off the record\" "
                   "has no place and belongs to no group"),
    "tip_th_spd": ("Mean generation speed over all graded tasks of the suite, passed or not; a speed of {cap} tok/s or "
                   "more is a failed measurement and is left out. For reference: it never "
                   "affects a place and never breaks a tie. It was measured under different conditions (one GPU or two "
                   "over OCuLink, with and without MTP speculative decoding, different engines), so across models it "
                   "compares only roughly. The mark 1 GPU / 2 GPUs tells on how many GPUs the run went: {placement}"),
    "placement_who": ("the new runners record the placement in the result row (meta.devices); the runners that wrote the "
                      "corpus did not"),
    "placement_none": "no row of these tables records the placement",
    "placement_some": "in these tables the placement is recorded for {n} of {total} rows; a row without the mark has none recorded",
    "tip_th_tpt": "Median output tokens per task — fewer is cheaper",
    "tip_wtf": ("WTF: passed out of {n} AtCoder final tasks that count{ann}; in brackets — how many of them were run, if "
                "not all. Not part of the score, the place or the overall score"),
    "ann_short": "{col} annulled on {date}: {reason}",
    # the speed mark 1к / 2к of a row (dev_tag)
    "dev_one": "one GPU",
    "dev_n": "{n} GPUs",
    "dev_part": "{gpus} (CUDA devices {d}): {v} tok/s",
    "dev_unrec": "placement not recorded: {v} tok/s",
    "dev_lead_one": "Placement of the run on GPUs",
    "dev_lead_many": "Speed measured in different placements; one mean over them, not one number",
    # the column heads of the overall table
    "tip_i_pos": "Place. Models with an equal I share a place range; alphabetical inside the range",
    "tip_i_c": "Coding: passed out of {n} base tasks (WTF not included)",
    "tip_i_t": "Text: passed out of {n}",
    "tip_i_r": "Reasoning: passed out of {n}",
    "tip_i_ci": ("95% interval for the score I itself at the current weights: the suites' Wilson intervals combined by the "
                 "square-and-add rule (MOVER). It always contains I and moves with the sliders. Overlapping intervals — "
                 "this task set does not tell the models apart"),
    "tip_i_wtf": ("WTF: passed out of {n} AtCoder final tasks that count{ann}; in brackets — how many of them were run, if "
                  "not all. Not part of I or of the place"),
    "tip_i_spd": ("Mean generation speed over all graded tasks of the suite, passed or not; a speed of {cap} tok/s or more "
                  "is a failed measurement and is left out. For reference: it never affects "
                  "a place and never breaks a tie. The mark 1 GPU / 2 GPUs tells on how many GPUs the run went, if the "
                  "runner recorded it; without the mark the placement is not recorded"),
}

# The note of a row shown without a place (models_meta.json -> run_conditions): English twin and the Russian note it translates.
NR_EN = {
    "qwen3.6-27b-q6": "a June 2026 run on llama.cpp with the settings the model's publisher recommends (temperature 0.6, "
                      "top-p 0.95, top-k 20) and a budget of 40,960 tokens per task instead of 20,000",
}
NR_SRC = {
    "qwen3.6-27b-q6": "прогон июня 2026 на llama.cpp с настройками, которые рекомендует издатель модели (температура 0.6, "
                      "top-p 0.95, top-k 20), и с бюджетом 40 960 токенов на задачу вместо 20 000",
}
# The reason of an annulled task: English twin and the Russian reason it translates.
ANN_EN = {
    "wtf_e_evenrows": "the statement the model receives does not name the rule the reference answers were computed with "
                      "(at most one chip per cell)",
}
ANN_SRC = {
    "wtf_e_evenrows": "в условии, которое получает модель, не названо правило, по которому посчитаны эталонные ответы "
                      "(в клетке не более одной фишки)",
}

# "How the score works" in short, for the English mode; the full method stays Russian under it.
METH_EN = [
    "<b>One attempt per cell.</b> A cell's score is the model's base attempt. A retry with a larger token budget is shown "
    "with ↑ but not counted.",
    "<b>Places come in groups.</b> Equal scores share a place range (3–5), alphabetical inside. A row \"off the record\" "
    "has no place.",
    "<b>Not finished is not wrong, but it scores nothing.</b> Generations that hit the token limit or were cut by the "
    "engine are marked separately.",
    "<b>Families.</b> A base model with its fine-tunes, merges and quantizations counts once, by its best row, unless all "
    "rows are shown. When a filter hides that row, another row of the family is shown, its place counted as if it were "
    "the family's only row; if that place differs from the best row's, the row carries the mark “own place”. With one generation per cell, 1–3 tasks between a base model "
    "and a derivative are noise.",
    "<b>Overall score.</b> I = Kc·Fc + Kt·Ft + Kr·Fr, equal weights by default. Its 95% interval combines the three "
    "suites' Wilson intervals (MOVER).",
    "<b>Speed and tokens per task are for reference.</b> They were measured under different conditions and never affect "
    "places.",
]

# The strings the page script uses (the rest are put in place by the language switch through data-i18n attributes).
JS_KEYS = (
    "gb", "fit_line", "n_model", "n_model_gen", "n_fits",
    "sfx_i", "sfx_c", "sfx_t", "sfx_r", "lead_one", "lead_needs", "lead_few", "lead_many", "and_w",
    "sat_i", "sat_c", "sat_t", "sat_r", "lead_tail", "whose_one", "whose_many", "lead_none", "lead_noranked", "n_overlap",
    "suite_i", "suite_c", "suite_t", "suite_r",
    "a_pos", "a_model", "a_score", "a_ci", "rank_c", "rank_t", "rank_r", "s_c", "s_t", "s_r", "tied", "a_caption",
    "n_deriv", "fam_aria", "more", "less", "nr_line", "why",
    "read_i", "read_c", "read_t", "read_r", "allfit",
    "mxstat", "mxstat_all", "mxstat_fam", "mxall", "found", "found_more", "found_mem", "found_fam", "n_hid",
    "tiemore", "tieopen", "xr_tip", "fam_title", "fam_title_w", "n_famrow", "fam_weaker",
    "fam_mark", "fam_own", "fam_weaker0", "lab_task", "lab_answer", "lab_check", "i_ranked", "i_unranked", "i_fam", "i_shown", "nores", "nores_mem", "miss_title", "nr_badge", "no_place", "title",
)

# words the privacy gate reads as the name of a secret when they stand in a key
_GATE_WORDS = ("token", "secret", "password", "api_key", "bearer", "authorization", "credential")


def problems():
    """What is wrong with the tables above: [] when the page can be built from them."""
    import re
    out = []
    for name, table in (("STRINGS", STRINGS),):
        for k, v in table.items():
            if not re.match(r"^[a-z0-9_]+$", k) or any(w in k for w in _GATE_WORDS):
                out.append("%s key %r: use [a-z0-9_] and none of %s" % (name, k, ", ".join(_GATE_WORDS)))
            if not (isinstance(v, tuple) and len(v) == 2 and all(isinstance(x, str) and x.strip() for x in v)):
                out.append("%s[%r] must be (Russian, English), both non-empty" % (name, k))
    for k, v in EN_OF.items():
        if not re.match(r"^[a-z0-9_]+$", k) or any(w in k for w in _GATE_WORDS) or not (isinstance(v, str) and v.strip()):
            out.append("EN_OF[%r]: a key of [a-z0-9_] and a non-empty English text" % k)
    for k in JS_KEYS:
        if k not in STRINGS:
            out.append("JS_KEYS names %r, which STRINGS does not hold" % k)
    for a, b, name in ((NR_EN, NR_SRC, "NR"), (ANN_EN, ANN_SRC, "ANN")):
        if set(a) != set(b):
            out.append("%s_EN and %s_SRC must name the same keys" % (name, name))
    return out
