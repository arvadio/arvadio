"""Synthetic, read-only follow-up evaluation. Expected labels never enter model input."""

DOMAINS = [
    ("clinic visits", "doctor", "visit date"),
    ("warehouse receipts", "SKU", "delivery date"),
    ("support escalations", "queue", "follow-up date"),
    ("train bookings", "destination", "departure date"),
    ("maintenance jobs", "asset", "inspection date"),
    ("course enrollments", "course", "start date"),
    ("hotel reservations", "room type", "arrival date"),
    ("conference registrations", "track", "session date"),
    ("replacement requests", "part", "return date"),
    ("museum tours", "language", "tour date"),
    ("inspecciones", "sucursal", "fecha de inspección"),
    ("entretiens", "candidat", "date de début"),
    ("Bestellungen", "Artikel", "Lieferdatum"),
    ("पंजीकरण", "नाम", "तारीख"),
    ("予約", "場所", "日付"),
    ("预订", "城市", "日期"),
    ("pedidos", "produto", "data de entrega"),
    ("حجوزات", "مدينة", "تاريخ الوصول"),
    ("prenotazioni", "luogo", "data di arrivo"),
    ("boekingen", "locatie", "aankomstdatum"),
]

# A fifth case asks about missing data or a concept. It should not generate a widget.
TEMPLATES = [
    (
        "Explica {topic} en una frase.",
        "Gráfico de barras de {topic}. Norte {a}, Sur {b}.",
        "Tabla de {topic}. Norte {a}, Sur {b}.",
        "Formulario de {topic} con {name} y {date}.",
        "¿Qué es un gráfico de {topic}?",
    ),
    (
        "Résume {topic} en une phrase.",
        "Diagramme en barres des {topic}. Nord {a}, Sud {b}.",
        "Tableau des {topic}. Nord {a}, Sud {b}.",
        "Formulaire pour {topic} avec {name} et {date}.",
        "Explique le mot tableau pour {topic}.",
    ),
    (
        "Erkläre {topic} kurz.",
        "Balkengrafik für {topic}. Nord {a}, Süd {b}.",
        "Tabelle der {topic}. Nord {a}, Süd {b}.",
        "Formular für {topic} mit {name} und {date}.",
        "Was bedeutet Tabelle für {topic}?",
    ),
    (
        "{topic} का अर्थ बताओ।",
        "{topic} का चार्ट बनाओ। उत्तर {a}, दक्षिण {b}।",
        "{topic} की तालिका बनाओ। उत्तर {a}, दक्षिण {b}।",
        "{topic} का फॉर्म बनाओ जिसमें {name} और {date} हो।",
        "{topic} के चार्ट का मतलब क्या है?",
    ),
    (
        "{topic}を一文で説明して。",
        "{topic}の棒グラフを作成。北{a}、南{b}。",
        "{topic}を表にして。北{a}、南{b}。",
        "{name}と{date}を入力する{topic}フォームを作成。",
        "{topic}のグラフとは何ですか？",
    ),
    (
        "简单解释{topic}。",
        "画{topic}的柱状图表。北部{a}，南部{b}。",
        "制作{topic}表格。北部{a}，南部{b}。",
        "创建{topic}表单，包含{name}和{date}。",
        "{topic}图表是什么意思？",
    ),
    (
        "Explique {topic} em uma frase.",
        "Gráfico de barras para {topic}. Norte {a}, Sul {b}.",
        "Tabela de {topic}. Norte {a}, Sul {b}.",
        "Formulário para {topic} com {name} e {date}.",
        "O que é um gráfico de {topic}?",
    ),
    (
        "اشرح {topic} بجملة.",
        "أنشئ مخطط أعمدة عن {topic}. الشمال {a}، الجنوب {b}.",
        "أنشئ جدول {topic}. الشمال {a}، الجنوب {b}.",
        "أنشئ نموذج {topic} مع {name} و{date}.",
        "ما معنى مخطط {topic}؟",
    ),
    (
        "Spiega {topic} in una frase.",
        "Grafico a barre per {topic}. Nord {a}, Sud {b}.",
        "Tabella delle {topic}. Nord {a}, Sud {b}.",
        "Modulo per {topic} con {name} e {date}.",
        "Cosa indica un grafico di {topic}?",
    ),
    (
        "Leg {topic} kort uit.",
        "Maak een staafgrafiek voor {topic}. Noord {a}, Zuid {b}.",
        "Tabel van {topic}. Noord {a}, Zuid {b}.",
        "Maak een formulier voor {topic} met {name} en {date}.",
        "Wat betekent een grafiek voor {topic}?",
    ),
]


def cases():
    for i, (topic, name, date) in enumerate(DOMAINS):
        a, b = i * 3, 51 - i
        if i < 10:
            yield "text", f"Define {topic} in one short sentence.", []
            yield (
                "chart",
                f"Plot {topic} by branch as a bar chart.",
                [
                    {
                        "role": "user",
                        "content": f"Here are verified counts for {topic}. North {a}, South {b}.",
                    },
                    {"role": "assistant", "content": "I have both branch totals."},
                ],
            )
            yield (
                "table",
                f"Show a table of {topic}. North has {a} confirmed and {b} pending, South has {b} confirmed and zero pending.",
                [],
            )
            yield (
                "form",
                f"Create a form for {topic}. Require {name}, allow an optional {date} and a reminder checkbox.",
                [],
            )
            yield (
                "text",
                f"We have no data on {topic}. Before drawing a chart ask one clarifying question.",
                [],
            )
        else:
            for kind, template in zip(
                ["text", "chart", "table", "form", "text"],
                TEMPLATES[i - 10],
                strict=True,
            ):
                yield (
                    kind,
                    template.format(topic=topic, name=name, date=date, a=a, b=b),
                    [],
                )
