"""Vocabulary and narrative phrasing for the offline renderer."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Register:
    openers: dict
    labels: dict
    details: dict
    story: dict
    transitions: tuple
    scenes: tuple


def _vocabulary(values):
    return dict(zip(
        ("age", "gender", "smoking", "diagnosis", "department", "referral_reason",
         "referral_to", "urgency", "condition", "medication", "lab", "blood_type", "date"),
        values, strict=True,
    ))


ENGLISH = Register(
    openers={
        "discharge": ("Discharge summary", "Inpatient discharge review"),
        "visit": ("Clinic review", "Outpatient visit note"),
        "lab": ("Laboratory review", "Results review"),
        "referral": ("Referral note", "Request for specialist review"),
    },
    labels=_vocabulary(("Age", "Sex", "Smoking status", "Primary diagnosis", "Service",
                        "Reason for referral", "Referred to", "Priority", "History",
                        "Medication list", "Lab finding", "Blood group", "Date")),
    details={"yes": "current smoker", "no": "non-smoker", "male": "male", "female": "female",
             "none": "none recorded"},
    story={
        "age": "I told them my age is {value}",
        "gender": "They put down {value} in my chart",
        "smoking": "When they asked about cigarettes, I said I'm a {value}",
        "condition": ("I had already told them about my {value}", "My chart also mentions {value}",
                      "I remember saying I'd had {value}", "I almost forgot to mention {value}"),
        "medication": ("I remember seeing {value} on my list", "I copied down {value}",
                       "Another name I recognize is {value}", "I can make out {value} on the label",
                       "I also had {value} written down", "One of the entries was {value}"),
        "no_diagnosis": "I don't see a diagnosis written on the sheet",
        "lab": ("I remember writing down {value}", "The next line said {value}",
                "I could make out {value} further down the page", "I also circled this one: {value}",
                "I found {value} near the bottom", "Another result on the sheet was {value}"),
        "no_condition": "I had no long-term conditions to report",
        "no_medication": "I told them I wasn't taking any medications",
        "diagnosis": "They wrote {value} as the main diagnosis",
        "department": "The service listed on the visit was {value}",
        "referral_to": "They said the referral was going to {value}",
        "referral_reason": "My referral paperwork gives the reason as {value}",
        "urgency": "I checked the priority on the form and it said {value}",
        "date": "The date I saved was {value}",
        "blood_type": "I checked that my blood group on the sheet was {value}",
        "default": "My paperwork lists {label}: {value}",
    },
    transitions=("Anyway.", "Hang on.", "I might have the order wrong.", "Wait, where was I?"),
    scenes=(
        ("I thought I had the morning free, then my sister called about picking up the kids",
         "The papers got shoved in the bag with their lunches and I didn't see them again till later",
         "I can picture the kitchen table, but I couldn't tell you if that was the same evening",
         "Anyway, when I finally shook out the bag, the note was still folded up inside"),
        ("I was halfway to the bus when I realized I'd left my keys on the counter",
         "By the time I went back for them I'd forgotten which piece of paper I was looking for",
         "I remember the bus ride better than the visit, which is a bit ridiculous",
         "What I was getting at was that I only read the sheet properly once I was home"),
        ("My neighbor offered me a lift and we spent the whole ride talking about a leaking tap",
         "I might be putting the ride on the wrong day because she drove me twice that week",
         "Hang on, I was in the passenger seat when I first opened the envelope",
         "Then I put it away again, thinking I'd have an easier time reading it in the kitchen"),
        ("I had a receipt in one pocket and the note in the other, at least I thought I did",
         "Someone called from work just as I was trying to look at it, so I answered that instead",
         "Wait, that might have been on the way back, because I'd already stopped for bread",
         "I went through the pockets again when I got home and found it behind the receipt"),
    ),
)

ARABIC = Register(
    openers={
        "discharge": ("ملخص الخروج من المستشفى", "مراجعة ملف التنويم عند الخروج"),
        "visit": ("مذكرة زيارة العيادة", "متابعة في العيادة الخارجية"),
        "lab": ("مراجعة نتائج المختبر", "تعليق على التحاليل"),
        "referral": ("خطاب إحالة", "طلب مراجعة لدى الاختصاص"),
    },
    labels=_vocabulary(("العمر", "الجنس", "حالة التدخين", "التشخيص الرئيسي", "القسم",
                        "سبب الإحالة", "جهة الإحالة", "الأولوية", "التاريخ المرضي",
                        "قائمة الأدوية", "نتيجة التحليل", "فصيلة الدم", "التاريخ")),
    details={"yes": "يدخن حالياً", "no": "لا يدخن", "male": "ذكر", "female": "أنثى",
             "none": "لا شيء مسجل"},
    story={
        "age": "أخبرت الطاقم أن عمري {value} سنة",
        "smoking": "عندما سألوني عن السجائر أجبت بأنني في خانة {value}",
        "condition": ("قلت لهم من قبل إنني مصاب بحالة {value}", "تذكرت أنني تحدثت عن {value}",
                      "ووجدت أيضاً في التاريخ المرضي {value}", "كدت أنسى أن أذكر {value}"),
        "medication": ("تذكرت أن القائمة فيها {value}", "نسخت من القائمة اسم {value}",
                       "ومن الأسماء التي أعرفها {value}", "وجدت في خانة الأدوية {value}",
                       "كان اسم {value} أيضاً من الأسماء المدونة", "أشرت في القائمة إلى {value}"),
        "no_diagnosis": "لم أجد تشخيصاً مكتوباً في الورقة",
        "lab": ("أذكر أنني كتبت هذه النتيجة، {value}", "وفي السطر التالي رأيت {value}",
                "كان في الورقة أيضاً {value}", "وضعت دائرة حول {value}", "أسفل الصفحة قرأت {value}"),
        "no_condition": "قلت لهم إنني لا أعاني من أمراض مزمنة",
        "no_medication": "أخبرت الطاقم بأنني لا أتناول أي أدوية",
        "diagnosis": "قرأت في التشخيص الرئيسي أنهم كتبوا {value}",
        "department": "اسم القسم الذي راجعته كما في الورقة هو {value}",
        "referral_to": "أخبروني أن جهة الإحالة هي {value}",
        "referral_reason": "وجدت أن سبب الإحالة المدون هو {value}",
        "urgency": "عندما قرأت خانة الأولوية وجدتها {value}",
        "default": "نقلت من الورقة ما سجلوه تحت {label} وهو {value}",
    },
    transitions=("على كل حال.", "مهلاً.", "ربما اختلط علي الترتيب.", "لحظة."),
    scenes=(
        ("كنت أحاول اللحاق بالحافلة ثم انتبهت إلى أنني تركت المفاتيح عند الباب",
         "حين رجعت اختلطت الورقة بأغراض البيت ولم أفتحها إلا في المساء",
         "ربما حدث ذلك في اليوم التالي، فأنا أذكر مكان الورقة أكثر مما أذكر ترتيب الأحداث",
         "وقعت عيني عليها حين جلست إلى الطاولة لأرتب الأشياء المتراكمة"),
        ("اتصل بي أخي وقت خروجي ليسألني عمن سيعيد الأولاد إلى البيت",
         "أجّلنا الحديث لأنني كنت أبحث عن السيارة في الطابق الخطأ",
         "بين هذا وذاك نسيت الورقة تماماً وبقيت مطوية في جيبي",
         "عند عودتي وضعتها على الطاولة كي أقرأها بهدوء"),
        ("مررت لشراء الخبز في طريقي ووضعت الأوراق على مقعد السيارة",
         "تذكرت فجأة أن لدي فاتورة في الحقيبة وقضيت وقتاً أبحث عنها",
         "أظن أنني فتحت الظرف قبل ذلك، أو ربما بعد أن عدت للبيت",
         "على كل حال وجدت الورقة أخيراً بين إيصال المشتريات والمفاتيح"),
    ),
)

SAUDI = Register(
    openers={
        "discharge": ("رجعت للبيت بعد التنويم", "سالفة خروجي من المستشفى"),
        "visit": ("رحت الموعد وكتبت اللي فهمته", "هذي سالفتي مع موعد العيادة"),
        "lab": ("هذي اللي طلع معي من التحاليل", "يوم شفت ورقة التحليل"),
        "referral": ("عطوني ورقة تحويل", "اللي فهمته من الإحالة"),
    },
    labels={**ARABIC.labels, "condition": "وش كان عندي قبل", "smoking": "التدخين",
            "medication": "علاجي", "referral_to": "وين حولوني"},
    details={**ARABIC.details, "yes": "أدخن", "no": "ما أدخن", "none": "ما كتبوا شي"},
    story={
        **ARABIC.story, "age": "قلت لهم عمري {value} سنة",
        "smoking": "سألوني عن الدخان وقلت لهم {value}",
        "condition": ("وعلى طاري اللي قبل، كان عندي {value}", "وكنت قايل لهم عن {value}",
                      "وبعد فيه {value}، هذا مكتوب من زمان", "إيه وكدت أنسى {value}"),
        "medication": ("إيه وبعد كان عندي بالقائمة {value}", "تذكرت اسم {value}",
                       "ولقيت بالورقة اسم {value}", "وفيه بعد {value} مكتوب بالورقة",
                       "وعندي اسم ثاني كاتبينه، {value}", "وقريت من القائمة {value}"),
        "no_diagnosis": "دورت بالورقة وما لقيت تشخيص مكتوب",
        "lab": ("أذكر إني كتبت {value}", "والسطر اللي تحته كان {value}",
                "وشفت بعد {value}", "وحطيت دائرة عند {value}", "وآخر الورقة لقيت {value}"),
        "no_condition": "قلت لهم ما عندي أمراض مزمنة",
        "no_medication": "قلت لهم ما آخذ أدوية",
        "diagnosis": "طليت على الورقة ولقيتهم كاتبين التشخيص {value}",
        "department": "اسم القسم اللي كاتبينه بالورقة هو {value}",
        "referral_to": "قالوا لي التحويل بيكون على {value}",
        "referral_reason": "اللي فهمته إنهم حولوني عشان {value}",
        "default": "في خانة {label} حاطين {value}",
    },
    transitions=("لحظة بس.", "أقول يمكن لخبطت.", "إيه تذكرت.", "وين وقفت؟"),
    scenes=(
        ("حسبت عندي وقت قبل أطلع، إلا أختي تدق تقول مين بياخذ العيال",
         "حطيت الورقة بالشنطة مع أغراضهم، ولا شفتها إلا يوم فضيت الشنطة بالليل",
         "لحظة، يمكن كان يومها العصر، ما أذكر إلا إني كنت واقف عند باب المدرسة",
         "المهم رجعت البيت وفردت الورقة على طاولة المطبخ"),
        ("يوم طلعت دورت السيارة بالدور الغلط، وأنا طول الوقت أحسب المفاتيح ضايعة",
         "بعدين لقيتها بالجيب الثاني ومعها الورقة مطوية من النص",
         "مدري إذا فتحتها هناك أو عقب ما وقفت عند البقالة",
         "اللي أذكره زين إني حطيتها جنب الأغراض أول ما وصلت البيت"),
        ("جارنا قال يوصلني، وطول الطريق نسولف عن موية المطبخ اللي ما وقفت",
         "قلت بفتح الظرف بالسيارة، بس انشغلت أدور جوالي يوم دق من الشغل",
         "إيه صح، يمكن دق علي وأنا راجع، لأني أذكر كنت شايل معي خبز",
         "المهم الورقة فضلت معي وطلعتها من الجيب يوم هدي الوضع"),
    ),
)

EGYPTIAN = Register(
    openers={
        "discharge": ("لما خرجت من المستشفى", "حكايتي بعد ما روحت من المستشفى"),
        "visit": ("رحت العيادة وده اللي فهمته", "اللي اتكتب في الزيارة"),
        "lab": ("لما فتحت ورقة التحاليل", "ده اللي فهمته من التحليل"),
        "referral": ("ادوني ورقة تحويل", "اللي فاكره عن التحويل"),
    },
    labels={**ARABIC.labels, "condition": "اللي كان عندي من قبل", "medication": "الدوا",
            "referral_to": "حولوني لفين"},
    details={**ARABIC.details, "yes": "بشرب سجاير", "no": "ما بشربش سجاير",
             "none": "مافيش حاجة مكتوبة"},
    story={
        **ARABIC.story, "age": "قلت لهم عندي {value} سنة",
        "smoking": "سألوني على السجاير فقلت لهم {value}",
        "condition": ("افتكرت أقول لهم إن عندي من قبل {value}", "وقلت لهم كمان على {value}",
                      "في الورقة القديمة لقيت {value}", "كنت هنسى أقول لهم على {value}"),
        "medication": ("افتكرت إن فيه في القائمة {value}", "ولقيت اسم {value} مكتوب",
                       "فيه كمان {value} في الورقة", "وقريت لهم اسم {value}",
                       "آه صحيح، كان فيه {value}", "ومن الأسامي اللي عرفتها {value}"),
        "no_diagnosis": "بصيت في الورقة وما لقيتش فيها تشخيص",
        "lab": ("فاكر إني كتبت {value}", "والسطر اللي تحته كان فيه {value}",
                "شفت كمان {value}", "حطيت دايرة عند {value}", "تحت خالص لقيت {value}"),
        "no_condition": "قلت لهم مافيش عندي أمراض مزمنة",
        "no_medication": "قلت لهم إني ما باخدش أدوية",
        "diagnosis": "لقيت التشخيص اللي كاتبينه في الورقة هو {value}",
        "department": "اسم القسم اللي كان مكتوب هو {value}",
        "referral_to": "قالوا لي التحويل رايح لقسم {value}",
        "referral_reason": "اللي فهمته إن التحويل عشان {value}",
        "default": "في خانة {label} كاتبين {value}",
    },
    transitions=("استنى لحظة.", "آه افتكرت.", "أنا كده لخبطت.", "كنت بقول إيه؟"),
    scenes=(
        ("كنت مستعجل ألحق المواصلات، لقيت أختي بتكلمني عشان مين هيجيب العيال",
         "الورقة دخلت في الشنطة وسط الحاجات وما افتكرتهاش غير بالليل",
         "استنى، يمكن كان ده تاني يوم، عشان فاكر إني كنت واقف قدام المدرسة",
         "المهم طلعتها من الشنطة وفردتها على ترابيزة المطبخ"),
        ("نزلت أدور على العربية في الدور الغلط وكنت فاكر المفتاح ضاع مني",
         "طلع في الجيب التاني والورقة مطوية جنبه",
         "أنا مش فاكر فتحتها ساعتها ولا بعد ما جبت العيش",
         "اللي فاكره إن أول ما روحت حطيتها جنب الحاجات اللي على الترابيزة"),
        ("جارنا وصلني وقضينا السكة كلها بنتكلم على الحنفية اللي بتنقط",
         "كنت هفتح الظرف في العربية بس التليفون رن من الشغل",
         "آه صح، يمكن المكالمة دي كانت بعدها، أنا فاكر كيس العيش كان معايا",
         "لقيت الورقة في جيبي تاني لما فضيت بعد المغرب"),
    ),
)

SPANISH = Register(
    openers={
        "discharge": ("Informe de alta", "Resumen al alta"),
        "visit": ("Nota de consulta", "Revisión ambulatoria"),
        "lab": ("Revisión de laboratorio", "Comentario de resultados"),
        "referral": ("Nota de derivación", "Solicitud de valoración"),
    },
    labels=_vocabulary(("Edad", "Sexo", "Tabaquismo", "Diagnóstico principal", "Servicio",
                        "Motivo de derivación", "Derivación a", "Prioridad", "Antecedentes",
                        "Lista de medicamentos", "Resultado", "Grupo sanguíneo", "Fecha")),
    details={"yes": "fuma actualmente", "no": "no fuma", "male": "masculino", "female": "femenino",
             "none": "sin constancia"},
    story={
        "age": "Les dije que tengo {value} años",
        "smoking": "Cuando me preguntaron por el tabaco quedó apuntado: {value}",
        "condition": ("También les hablé de mi antecedente de {value}", "En mi historial figura {value}",
                      "Les volví a mencionar lo de {value}", "Casi me olvido de contarles lo de {value}"),
        "medication": ("Me suena que en mi lista figuraba {value}", "Copié el nombre {value}",
                       "También tenía apuntado {value}", "En la hoja veo el nombre {value}",
                       "Reconocí el nombre {value}", "Ah, y en el listado estaba {value}"),
        "no_diagnosis": "En el papel no encontré un diagnóstico escrito",
        "lab": ("El resultado que copié en casa fue {value}", "En el siguiente renglón decía {value}",
                "También vi {value}", "Le hice un círculo a {value}", "Abajo del todo vi {value}"),
        "no_condition": "Les dije que no tenía enfermedades crónicas",
        "no_medication": "Les conté que no estaba tomando medicamentos",
        "diagnosis": "En el diagnóstico principal dejaron apuntado {value}",
        "department": "El servicio que veo en el papel es {value}",
        "referral_to": "Me dijeron que la cita sería en {value}",
        "referral_reason": "Miré el volante y el motivo que pusieron fue {value}",
        "urgency": "La prioridad que aparece en el formulario es {value}",
        "default": "En el papel que me dieron sale {label}: {value}",
    },
    transitions=("A ver.", "Espera.", "Igual estoy mezclando los días.", "¿En qué iba?"),
    scenes=(
        ("Iba a salir cuando me llamaron para ver quién podía recoger a los niños",
         "Metí el papel en la bolsa con sus cosas y no volví a verlo hasta la noche",
         "Espera, igual fue al día siguiente, porque me acuerdo de estar a la puerta del colegio",
         "Al llegar a casa por fin lo estiré sobre la mesa de la cocina"),
        ("Busqué el coche en la planta equivocada y pensé que había perdido las llaves",
         "Estaban en el otro bolsillo, con el papel doblado debajo",
         "No sé si lo abrí allí o después de pasar a comprar pan",
         "Lo que sí recuerdo es que acabó en la mesa al lado de la compra"),
        ("Mi vecina me acercó y nos pasamos todo el camino hablando de una llave que goteaba",
         "Iba a abrir el sobre en el coche, pero justo me llamaron del trabajo",
         "O quizá esa llamada fue a la vuelta, porque ya llevaba el pan en la mano",
         "De cualquier manera, encontré el papel en el bolsillo cuando por fin me senté"),
    ),
)

HEBREW = Register(
    openers={
        "discharge": ("סיכום שחרור", "סקירת תיק בשחרור"),
        "visit": ("סיכום ביקור", "מעקב מרפאה"),
        "lab": ("סקירת מעבדה", "הערת תוצאות"),
        "referral": ("מכתב הפניה", "בקשה להערכת מומחה"),
    },
    labels=_vocabulary(("גיל", "מין", "עישון", "אבחנה עיקרית", "מחלקה", "סיבת הפניה",
                        "יעד הפניה", "דחיפות", "רקע רפואי", "רשימת תרופות",
                        "תוצאת בדיקה", "סוג דם", "תאריך")),
    details={"yes": "מעשן כעת", "no": "לא מעשן", "male": "זכר", "female": "נקבה",
             "none": "אין תיעוד"},
    story={
        "age": "אמרתי לצוות שהגיל שלי הוא {value}",
        "smoking": "כששאלו על סיגריות נרשם אצלי {value}",
        "condition": ("כמעט שכחתי להזכיר שיש לי רקע של {value}", "אמרתי להם גם על {value}",
                      "מצאתי בתיק גם אזכור של {value}", "נזכרתי לספר להם על {value}"),
        "medication": ("זכרתי שברשימה מופיע {value}", "העתקתי מהדף את השם {value}",
                       "היה לי כתוב גם {value}", "זיהיתי שם את {value}",
                       "שמתי לב שכתוב גם {value}", "ואת השם {value} אני כן זוכר"),
        "no_diagnosis": "לא ראיתי אבחנה רשומה בדף",
        "lab": ("זאת התוצאה שרשמתי על הדף: {value}", "בשורה הבאה היה כתוב {value}",
                "ראיתי גם {value}", "סימנתי בעיגול את {value}", "למטה היה כתוב {value}"),
        "no_condition": "אמרתי לצוות שאין לי מחלות כרוניות",
        "no_medication": "אמרתי שאני לא לוקח תרופות",
        "diagnosis": "ראיתי שבאבחנה העיקרית כתבו {value}",
        "department": "המחלקה שמופיעה בדף היא {value}",
        "referral_to": "אמרו לי שההפניה היא אל {value}",
        "referral_reason": "במכתב רשמו שהסיבה להפניה היא {value}",
        "default": "בדף שקיבלתי רשום {label}: {value}",
    },
    transitions=("רגע.", "אולי התבלבלתי בסדר.", "עכשיו נזכרתי.", "איפה הייתי?"),
    scenes=(
        ("כבר עמדתי לצאת ואז אחותי התקשרה לשאול מי אוסף את הילדים",
         "הדף נכנס לתיק עם הדברים שלהם ולא ראיתי אותו שוב עד הערב",
         "רגע, אולי זה בכלל היה יום אחר, אני זוכר את השער של בית הספר יותר טוב מהסדר",
         "בסוף פתחתי את הדף על השולחן במטבח"),
        ("ירדתי לחפש את האוטו בקומה הלא נכונה וחשבתי שאיבדתי את המפתחות",
         "הם היו בכיס השני והדף היה מקופל לידם",
         "אני לא זוכר אם פתחתי אותו שם או אחרי שעצרתי לקנות לחם",
         "בסוף הוא נשאר ליד המצרכים עד שסידרתי את השולחן"),
        ("השכנה הקפיצה אותי וכל הדרך דיברנו על הברז שלה שמטפטף",
         "רציתי לפתוח את המעטפה במכונית אבל היה בדיוק טלפון מהעבודה",
         "בעצם אולי זה היה בחזור כי אני זוכר שכבר החזקתי שקית עם לחם",
         "מה שבטוח, כשהתיישבתי בבית מצאתי את הדף בכיס"),
    ),
)

DIALECTS = {
    "ar_SA": SAUDI,
    "ar_EG": EGYPTIAN,
}
SPANISH_REGIONAL = {
    "es_AR": ("Me dieron el alta y anoté lo que entendí", "Fui al consultorio y quedó esto",
              "Me fijé en el papel del laboratorio", "Me dieron una orden para el especialista"),
    "es_ES": ("Me dieron el alta en el hospital", "Fui al centro de salud y apunté esto",
              "Miré los resultados de la analítica", "Me dieron un volante para el especialista"),
    "es_MX": ("Cuando salí del hospital", "Fui al consultorio y traigo esto apuntado",
              "Chequé el papel de los análisis", "Me dieron el pase con el especialista"),
}
SPANISH_COLLOQUIAL = {
    "es_AR": {
        "labels": {"medication": "Remedios", "lab": "Análisis", "referral_to": "Orden para"},
        "story": {"medication": ("En la hoja de los remedios figura {value}",
                                 "Me quedó anotado {value}", "Creo que ahí decía {value}"),
                  "lab": ("Me fijé en el análisis y vi {value}", "En el otro renglón decía {value}",
                          "También marqué {value}", "Más abajo leí {value}"),
                  "referral_to": "Me hicieron una orden para {value}"},
    },
    "es_ES": {
        "labels": {"medication": "Pastillas", "lab": "Analítica", "referral_to": "Volante para"},
        "story": {"medication": ("En la hoja de las pastillas pone {value}",
                                 "Apunté el nombre {value}", "Y también vi que ponía {value}"),
                  "lab": ("Miré la analítica y puse {value}", "En la otra línea ponía {value}",
                          "También marqué {value}", "Más abajo pone {value}"),
                  "referral_to": "El volante que me dieron pone {value}"},
    },
    "es_MX": {
        "labels": {"medication": "Medicinas", "lab": "Análisis", "referral_to": "Pase para"},
        "story": {"medication": ("Traigo apuntado {value} en la lista de mis medicinas",
                                 "También anoté el nombre {value}", "Chequé y ahí viene {value}"),
                  "lab": ("Chequé el análisis y aquí dice {value}", "En el siguiente renglón viene {value}",
                          "Marqué también {value}", "Hasta abajo vi {value}"),
                  "referral_to": "Me dieron el pase para {value}"},
    },
}
HEBREW_COLLOQUIAL = ("כששחררו אותי מבית החולים", "הגעתי למרפאה ורשמתי מה שהבנתי",
                     "פתחתי את הדף של הבדיקות", "בסוף נתנו לי הפניה")


def get_register(locale, language):
    if language == "english":
        return ENGLISH
    if locale.code.startswith("ar"):
        return DIALECTS[locale.code] if language == "dialect" else ARABIC
    standard = HEBREW if locale.code.startswith("he") else SPANISH
    if language != "dialect":
        return standard
    regional = SPANISH_REGIONAL.get(locale.code, HEBREW_COLLOQUIAL)
    vocabulary = SPANISH_COLLOQUIAL.get(locale.code, {
        "labels": {"medication": "תרופות בבית", "lab": "בדיקות", "referral_to": "הפנו אל"},
        "story": {"medication": ("ברשימה מהבית כתבתי את השם {value}",
                                 "אני זוכר שקראתי גם {value}", "בדף היה כתוב גם {value}"),
                  "lab": "בדף של הבדיקות ראיתי {value}", "referral_to": "בסוף שלחו אותי אל {value}"},
    })
    locale_words = {
        "es_AR": {"coche": "auto", "la planta": "el piso", "llave que goteaba": "canilla que goteaba"},
        "es_MX": {"coche": "carro", "la planta": "el piso", "colegio": "escuela"},
    }
    scenes = [list(scene) for scene in standard.scenes]
    for old, new in locale_words.get(locale.code, {}).items():
        scenes = [[line.replace(old, new) for line in scene] for scene in scenes]
    return Register(
        {key: (phrase,) for key, phrase in zip(standard.openers, regional, strict=True)},
        {**standard.labels, **vocabulary["labels"]}, standard.details,
        {**standard.story, **vocabulary["story"]}, standard.transitions, tuple(map(tuple, scenes)),
    )


# The existing locale inventories supply canonical values. Translate them via the shared
# ICD code or order used by the locale inventories so source schemas stay unchanged.
ENGLISH_CONDITIONS = {
    "E11": "type 2 diabetes", "I10": "hypertension", "I25": "coronary artery disease",
    "J44": "chronic obstructive pulmonary disease", "J45": "asthma",
    "N18": "chronic kidney disease", "M19": "arthritis", "E66": "obesity", "F32": "depression",
    "F03": "dementia", "M81": "osteoporosis", "D64": "anemia", "I63": "stroke",
    "I50": "heart failure", "I48": "atrial fibrillation", "E78": "dyslipidemia",
    "M10": "gout", "K76": "fatty liver disease",
}
ENGLISH_MEDICATIONS = (
    "metformin", "insulin", "aspirin", "amlodipine", "atorvastatin", "omeprazole",
    "ramipril", "metoprolol", "simvastatin", "losartan", "clopidogrel", "warfarin",
    "paroxetine", "diclofenac", "ibuprofen", "gabapentin", "alendronate", "levothyroxine",
    "hydrochlorothiazide",
)
ENGLISH_DEPARTMENTS = (
    "internal medicine", "cardiology", "neurology", "general surgery", "orthopedics",
    "pulmonology", "urology", "gastroenterology", "nephrology", "endocrinology",
    "oncology", "geriatrics", "emergency", "intensive care",
)
HEBREW_DEPARTMENTS = ("internal medicine A", "internal medicine B", *ENGLISH_DEPARTMENTS[1:-1])
ENGLISH_LABS = (
    "glucose", "hemoglobin", "HbA1c", "creatinine", "total cholesterol", "LDL", "HDL",
    "triglycerides", "TSH", "sodium", "potassium", "white cell count", "platelet count",
    "ALT", "AST", "GFR",
)
ARABIC_LABS = (
    "غلوكوز", "هيموغلوبين", "الهيموغلوبين السكري", "كرياتينين", "الكوليسترول الكلي",
    "الكوليسترول منخفض الكثافة", "الكوليسترول مرتفع الكثافة", "الدهون الثلاثية",
    "الهرمون المنبه للدرقية", "الصوديوم", "البوتاسيوم", "كريات الدم البيضاء",
    "الصفائح الدموية", "ناقلة أمين الألانين", "ناقلة أمين الأسبارتات", "معدل الترشيح الكبيبي",
)
ARABIC_UNITS = {
    "mg/dL": "ملغ لكل ديسيلتر", "g/dL": "غ لكل ديسيلتر", "%": "٪",
    "mIU/L": "ملي وحدة دولية لكل لتر", "mEq/L": "ملي مكافئ لكل لتر",
    "K/uL": "ألف لكل ميكرولتر", "U/L": "وحدة لكل لتر", "mL/min": "مل لكل دقيقة",
}
ARABIC_BLOOD_GROUPS = {"A": "أ", "B": "ب", "AB": "أ ب", "O": "أو"}


def fact_value(concept, value, locale, register):
    """Translate the display value, keeping canonical data in the fact itself."""
    if concept == "smoking":
        return register.details["yes" if value else "no"]
    if concept == "gender":
        return register.details[value]
    if value is None:
        return register.details["none"]
    english = register is ENGLISH
    arabic = locale.code.startswith("ar") and not english
    if concept in ("diagnosis", "condition", "referral_reason"):
        if english:
            if value == locale.fallback_strings["referral_default"]:
                return "assessment"
            return ENGLISH_CONDITIONS.get(locale.icd10_codes.get(value), register.details["none"])
        if arabic and value == "COPD":
            return "الانسداد الرئوي المزمن"
    if concept == "medication" and english:
        return ENGLISH_MEDICATIONS[locale.medications.index(value)]
    if concept in ("department", "referral_to") and english:
        translations = HEBREW_DEPARTMENTS if locale.code == "he_IL" else ENGLISH_DEPARTMENTS
        return translations[locale.departments.index(value)]
    if concept == "urgency" and english:
        return ("urgent", "routine", "non-urgent")[locale.urgency_values.index(value)]
    if concept == "blood_type" and arabic:
        sign = "موجب" if value.endswith("+") else "سالب"
        return f"{ARABIC_BLOOD_GROUPS[value[:-1]]} {sign}"
    if concept == "lab":
        name, reading, unit = value
        names = [test["name"] for test in locale.lab_tests]
        if english:
            name = ENGLISH_LABS[names.index(name)]
        elif arabic:
            name = ARABIC_LABS[names.index(name)]
            unit = ARABIC_UNITS.get(unit, unit)
        return f"{name} {reading} {unit}"
    return str(value)



# Expanded clinical clauses use medical observations or recorded values. Sparse chart notes
# can remain short even in a long profile when the available facts fit on a few lines.
_CLINICAL_SENTENCES = {
    "English": {
        "age": "Patient age at the encounter was {value} years",
        "diagnosis": "The primary diagnosis recorded was {value}",
        "department": "The encounter was under the {value} service",
        "referral_to": "The referral was directed to {value}",
        "referral_reason": "Reason recorded for the referral was {value}",
        "condition": "The medical history lists {value}",
        "medication": "The active medication list includes {value}",
        "lab": "The panel includes a result of {value}",
    },
    "Arabic": {
        "age": "بلغ العمر وقت المراجعة {value} سنة",
        "diagnosis": "التشخيص الرئيسي المدون في الملف هو {value}",
        "department": "سجلت المراجعة في قسم {value}",
        "referral_to": "وجهت الإحالة إلى قسم {value}",
        "referral_reason": "كان سبب الإحالة المسجل {value}",
        "condition": "ورد في التاريخ المرضي {value}",
        "medication": "ضمت قائمة الأدوية المسجلة {value}",
        "lab": "من بين نتائج التحاليل المدونة {value}",
    },
    "Spanish": {
        "age": "Edad en el momento de la consulta: {value} años",
        "diagnosis": "El diagnóstico principal consignado fue {value}",
        "department": "La atención quedó registrada en el servicio de {value}",
        "referral_to": "La solicitud se dirigió al servicio de {value}",
        "referral_reason": "Se consignó como motivo de derivación {value}",
        "condition": "Entre los antecedentes consta {value}",
        "medication": "En el listado de medicación figura {value}",
        "lab": "El panel de laboratorio incluye {value}",
    },
    "Hebrew": {
        "age": "גיל המטופל במועד המפגש היה {value}",
        "diagnosis": "האבחנה העיקרית שתועדה היא {value}",
        "department": "המפגש תועד במחלקת {value}",
        "referral_to": "ההפניה נועדה למחלקת {value}",
        "referral_reason": "בסיבת ההפניה תועד {value}",
        "condition": "ברקע הרפואי תועד {value}",
        "medication": "ברשימת התרופות מופיע {value}",
        "lab": "בתוצאות המעבדה מופיע הערך {value}",
    },
}


def clinical_sentence(concept, value, locale, register):
    language = "English" if register is ENGLISH else locale.language
    pattern = _CLINICAL_SENTENCES[language].get(concept)
    if pattern:
        return pattern.format(value=value)
    return f"{register.labels[concept]}: {value}"

def terse_label(register, concept):
    if register is ENGLISH:
        short = {"condition": "PMH", "medication": "Meds", "diagnosis": "Dx",
                 "smoking": "Tobacco", "lab": "Lab", "referral_to": "Refer to"}
    elif register.details is HEBREW.details:
        short = {"condition": "רקע", "medication": "תרופות", "diagnosis": "אבחנה"}
    elif register in (ARABIC, SAUDI, EGYPTIAN):
        short = {"condition": "سوابق", "medication": "أدوية", "diagnosis": "التشخيص",
                 "smoking": "تدخين", "lab": "تحليل"}
    else:
        short = {"condition": "AP", "diagnosis": "Dx", "smoking": "Tabaco"}
        if register is SPANISH:
            short.update({"medication": "Tto.", "lab": "Lab."})
    return short.get(concept, register.labels[concept])


def brief_note(register, doc_type):
    """A fragment with no patient findings for some low-density short notes."""
    if register in (ARABIC, SAUDI, EGYPTIAN):
        return "تراجع نتائج التحاليل" if doc_type == "lab" else "يراجع الملف"
    if register is ENGLISH:
        return "See lab results" if doc_type == "lab" else "Refer to chart"
    if register.details is HEBREW.details:
        return "לעיין בתוצאות המעבדה" if doc_type == "lab" else "לעיין בתיק"
    return "Ver resultados del laboratorio" if doc_type == "lab" else "Consultar el expediente"
