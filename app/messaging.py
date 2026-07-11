from app.html_tools import clean_space


def infer_company(domain: str, title: str) -> str:
    if title:
        first_part = title.split("|")[0].split("-")[0].strip()
        if first_part and len(first_part) <= 60:
            return clean_space(first_part)
    return domain.removeprefix("www.").split(".")[0].title()


def infer_segment(text: str, domain: str) -> str:
    normalized = text.lower()
    segment_rules = [
        ("Marketplace", ["marketplace", "matching", "sellers", "buyers"]),
        ("Travel", ["travel", "booking", "reservas", "hotels", "flights"]),
        ("Edtech", ["course", "courses", "learning", "formacion", "students"]),
        ("Fintech consumer", ["wallet", "banking", "payments", "crypto", "loan"]),
        ("Proptech", ["real estate", "property", "alquiler", "rent", "housing"]),
        ("Movilidad", ["mobility", "rides", "fleet", "scooter", "transport"]),
        ("Ticketing", ["tickets", "events", "entradas", "eventos"]),
        ("Wellness", ["wellness", "health", "fitness", "therapy", "salud"]),
        ("Consumer SaaS", ["app", "signup", "subscription", "users", "login"]),
    ]

    for segment, keywords in segment_rules:
        if any(keyword in normalized for keyword in keywords):
            return segment

    if domain.endswith(".es"):
        return "B2C Espana"
    return "B2C / Servicios"


def infer_business_model(text: str) -> str:
    normalized = text.lower()
    if "marketplace" in normalized or "matching" in normalized:
        return "Marketplace"
    if "booking" in normalized or "reservas" in normalized:
        return "Reservas"
    if "subscription" in normalized or "pricing" in normalized or "plans" in normalized:
        return "Suscripcion"
    if "app store" in normalized or "google play" in normalized:
        return "App consumer"
    if "course" in normalized or "formacion" in normalized:
        return "Formacion online"
    return "Servicio digital"


def choose_persona(
    segment: str,
    volume_score: int,
    complexity_score: int,
    support_signals: list[str],
) -> str:
    if complexity_score >= 15:
        return "COO / Head of Ops"
    if volume_score >= 18 or segment in {"Marketplace", "Travel", "Consumer SaaS"}:
        return "Head of CX / Customer Experience"
    if len(support_signals) >= 3:
        return "Customer Support Manager"
    return "Founder / CEO"


def build_pain_hypothesis(
    company: str,
    volume_signals: list[str],
    complexity_signals: list[str],
    maturity_signals: list[str],
) -> str:
    volume = readable_list(volume_signals[:4]) or "usuarios finales"
    complexity = readable_list(complexity_signals[:4]) or "pagos, cambios o dudas de cuenta"
    maturity = readable_list(maturity_signals[:3]) or "soporte poco visible"
    return (
        f"{company} puede estar recibiendo dudas repetidas por {complexity}. "
        f"Hay senales de volumen como {volume}, pero el soporte parece depender de {maturity}."
    )


def build_why_this_lead(
    category: str,
    support_maturity: str,
    support_tools: list[str],
    volume_signals: list[str],
) -> str:
    tools_text = readable_list(support_tools) if support_tools else "sin herramienta clara detectada"
    volume_text = readable_list(volume_signals[:5]) or "varias senales de uso"
    return (
        f"{category}: combina {volume_text} con madurez de soporte {support_maturity.lower()} "
        f"y {tools_text}."
    )


def build_action_plan(persona: str, category: str, support_maturity: str) -> str:
    # Formato timeline: "Fase | Cuándo | Canal | Qué hacer" (una línea por paso).
    return "\n".join(
        [
            f"Investigar | Día 0 | Web/LinkedIn | Confirmar que el soporte sigue {support_maturity.lower()} y localizar a {persona}",
            "Primer contacto | Día 1 | Email | Observación concreta sobre dudas repetidas + pregunta de 15 min",
            "Seguimiento | Día 4 | LinkedIn | Recordatorio breve si no hay respuesta, sin insistir",
            f"Demo | Día 7 | Call 15 min | Enseñar un caso corto de reducción de dudas repetidas ({category})",
        ]
    )


def build_messages(
    company: str,
    segment: str,
    persona: str,
    volume_signals: list[str],
    complexity_signals: list[str],
    maturity_signals: list[str],
    support_tools: list[str],
) -> dict[str, str]:
    complexity = readable_list(complexity_signals[:4]) or "pagos, cambios, onboarding o dudas de cuenta"
    volume = readable_list(volume_signals[:3]) or "un producto con bastante uso por parte de clientes"
    support_signal = support_signal_text(maturity_signals, support_tools)
    cautious = "Igual me equivoco, pero " if len(volume_signals) + len(complexity_signals) < 5 else ""

    first_message = (
        f"Buenas, he estado mirando {company} y me da la sensacion de que podeis tener "
        f"muchas dudas repetidas alrededor de {complexity}.\n\n"
        f"{cautious}por lo que se ve desde fuera, parece que hay {volume} y que el soporte "
        f"no esta demasiado montado mas alla de {support_signal}. Si parte de esas dudas "
        "siguen acabando en el equipo, creo que os podria ensenar algo util.\n\n"
        "Tiene sentido que te lo ensene en 15 min esta semana?"
    )

    return {
        "first_message_angle": (
            f"Entrar a {persona} con dudas repetidas en {segment.lower()} y soporte visible limitado."
        ),
        "first_message": first_message,
        "follow_up_1": (
            f"Te escribo de nuevo porque justo en productos como {company} suele haber muchas "
            "preguntas que se repiten y frenan al equipo. Si ahora mismo eso no os pasa, me dices "
            "y no insisto."
        ),
        "follow_up_2": (
            "Ultimo mensaje por mi parte. Si teneis dudas repetidas de clientes y quereis ver una "
            "forma simple de resolverlas antes de que lleguen al equipo, puedo ensenarte un ejemplo corto."
        ),
    }


def build_risk_notes(status: str, source: str, support_tools: list[str], signal_count: int) -> str:
    notes: list[str] = []
    if status != "analyzed":
        notes.append("Analisis incompleto; revisar manualmente.")
    if source == "commoncrawl":
        notes.append("Fuente historica; confirmar web actual antes de contactar.")
    if support_tools:
        notes.append("Tiene herramienta de soporte detectada; puede no ser un lead de baja madurez.")
    if signal_count < 5:
        notes.append("Pocas senales; usar mensaje prudente.")
    if not notes:
        notes.append("Hipotesis razonable, revisar antes de contactar.")
    return " ".join(notes)


def support_signal_text(maturity_signals: list[str], support_tools: list[str]) -> str:
    if support_tools:
        return readable_list(support_tools)
    if "whatsapp" in maturity_signals:
        return "WhatsApp"
    if "email_contact" in maturity_signals:
        return "email de contacto"
    if "contact_form" in maturity_signals:
        return "un formulario"
    if "basic_faq" in maturity_signals:
        return "una FAQ simple"
    return "lo que aparece en la web"


def readable_list(values: list[str]) -> str:
    clean_values = [value.replace("_", " ") for value in values if value]
    if not clean_values:
        return ""
    if len(clean_values) == 1:
        return clean_values[0]
    return ", ".join(clean_values[:-1]) + " y " + clean_values[-1]
