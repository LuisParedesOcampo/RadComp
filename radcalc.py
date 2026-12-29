"""
Radiobiological calculation core for RadComp.

Pure functions (no Streamlit) so they can be tested automatically:
- LQ / LQL (Astrahan 2008) BED and EQD2
- inverse: maximum physical dose for a BED budget
- cumulative re-irradiation dose with per-course recovery
- comparison with a re-irradiation constraint and dose budget for the planned course
"""
import math

GREEN_RATIO = 0.9   # ratio < 0.9  -> within constraint
LIMIT_RATIO = 1.0   # ratio >= 1.0 -> above constraint


def biology_calculation(total_dose: float, fractions: int, ab: float, use_lql: bool = False):
    """
    Calcula BED y EQD2 con validación de seguridad.
    Soporta corrección LQL (Astrahan 2008) para dosis altas si use_lql=True.
    """
    if fractions <= 0 or ab <= 0:
        return 0.0, 0.0, 0.0

    d = total_dose / fractions  # Dosis por fracción

    # --- MODELO LQL (Linear-Quadratic-Linear) ---
    # Astrahan (2008): El umbral de transición (dT) es 2 * (alpha/beta)
    dt = 2 * ab

    if use_lql and d > dt:
        # Corrección para altas dosis (SBRT/SRS)
        # Parte A: Contribución hasta el umbral (Curva LQ)
        term_hq = dt * (1 + (dt / ab))

        # Parte B: Contribución lineal más allá del umbral
        term_lin = (d - dt) * (1 + ((2 * dt) / ab))

        # BED por fracción sumando ambas partes
        bed_per_frac = term_hq + term_lin
        bed = bed_per_frac * fractions
    else:
        # --- MODELO LQ ESTÁNDAR (Clásico) ---
        bed = total_dose * (1 + (d / ab))

    # Cálculo de EQD2 (Normalizado a 2Gy por fracción)
    # Se usa la fórmula estándar derivada del BED calculado
    eqd2 = bed / (1 + (2 / ab))

    return bed, eqd2, d


def max_physical_dose(bed_budget: float, fractions: int, ab: float, use_lql: bool = False) -> float:
    """
    Dosis física total máxima en `fractions` fracciones cuya BED no supera `bed_budget`.
    Inversa de biology_calculation (LQ; LQL si use_lql y d > dT = 2·α/β).
    """
    if bed_budget <= 0 or fractions <= 0 or ab <= 0:
        return 0.0
    n = fractions
    # LQ: D + D²/(n·α/β) = BED  ->  raíz positiva de la cuadrática
    total_lq = (n * ab / 2) * (-1 + (1 + 4 * bed_budget / (n * ab)) ** 0.5)
    dt = 2 * ab
    if use_lql and total_lq / n > dt:
        # LQL: BED/fx = dT(1 + dT/α/β) + (d − dT)(1 + 2dT/α/β), lineal en d
        bed_per_fx = bed_budget / n
        base = dt * (1 + dt / ab)
        slope = 1 + 2 * dt / ab
        d = dt + (bed_per_fx - base) / slope
        if d > dt:
            return d * n
    return total_lq


def eqd2_from_bed(bed: float, ab: float) -> float:
    """EQD2 = BED / (1 + 2/(α/β))."""
    return bed / (1 + (2 / ab))


def effective_bed(bed: float, recovery_percentage) -> float:
    """BED que permanece tras la recuperación indicada (None = curso planificado, 100%)."""
    if recovery_percentage is None:
        return bed
    return bed * (1 - recovery_percentage / 100)


def cumulative_bed(courses, ab: float) -> float:
    """
    Suma pico a pico de la BED de todos los cursos.

    `courses`: lista de dicts con total_dose, fractions, use_lql y recovery_percentage
    (None para el curso planificado). Cada recuperación reduce solo la BED de su curso;
    no se encadenan entre intervalos.
    """
    total = 0.0
    for c in courses:
        bed, _, _ = biology_calculation(c["total_dose"], c["fractions"], ab, c["use_lql"])
        total += effective_bed(bed, c.get("recovery_percentage"))
    return total


def cumulative_eqd2(courses, ab: float) -> float:
    return eqd2_from_bed(cumulative_bed(courses, ab), ab)


def recovery_order_issues(values):
    """
    Pares (i, j) de cursos (numerados desde 1) en los que un curso más reciente j
    tiene más recuperación (o más meses) que uno anterior i. Los None se ignoran.
    """
    return [
        (i + 1, j + 1)
        for i in range(len(values))
        for j in range(i + 1, len(values))
        if None not in (values[i], values[j]) and values[j] > values[i]
    ]


def classify_ratio(ratio: float) -> str:
    """'within' (< 0.9), 'borderline' (0.9–1.0) o 'above' (>= 1.0)."""
    if ratio < GREEN_RATIO:
        return "within"
    if ratio < LIMIT_RATIO:
        return "borderline"
    return "above"


def floor2(value: float) -> float:
    """Redondea hacia abajo a 2 decimales (los máximos mostrados nunca se pasan)."""
    return math.floor(value * 100) / 100


def dose_budget(previous_courses, constraint_eqd2: float, constraint_ab: float,
                fractions_list, use_lql_planned: bool = False, caps=None):
    """
    Margen restante para el curso planificado, con el α/β del límite.

    Devuelve previous_eqd2, budget_eqd2 y, para cada número de fracciones, la dosis
    física máxima para quedar en verde (< 0.9) y por debajo del límite (< 1.0).
    `caps(n_fx, previous_eqd2)`: topes de dosis física (verde, límite) del propio curso
    planificado, ver planned_dose_caps en clinical_data.py.
    """
    previous_eqd2 = cumulative_eqd2(previous_courses, constraint_ab)
    budget_eqd2 = constraint_eqd2 - previous_eqd2
    budget_green_eqd2 = GREEN_RATIO * constraint_eqd2 - previous_eqd2
    factor = 1 + (2 / constraint_ab)
    rows = []
    if budget_eqd2 > 0:
        for n_fx in fractions_list:
            max_green = max_physical_dose(max(budget_green_eqd2, 0) * factor,
                                          n_fx, constraint_ab, use_lql_planned)
            max_limit = max_physical_dose(budget_eqd2 * factor,
                                          n_fx, constraint_ab, use_lql_planned)
            if caps:
                cap_green, cap_limit = caps(n_fx, previous_eqd2)
                max_green, max_limit = min(max_green, cap_green), min(max_limit, cap_limit)
            rows.append({
                "fractions": n_fx,
                "max_green": floor2(max_green),
                "max_green_per_fx": floor2(max_green / n_fx),
                "max_limit": floor2(max_limit),
                "max_limit_per_fx": floor2(max_limit / n_fx),
            })
    return {"previous_eqd2": previous_eqd2, "budget_eqd2": budget_eqd2, "rows": rows}


def months_to_planned(interval_months):
    """
    Meses desde cada curso previo hasta el curso planificado.
    `interval_months`: intervalos entre cursos consecutivos (None si falta alguno).
    Devuelve una lista (un valor por curso previo, None si falta un intervalo).
    """
    result = []
    for k in range(len(interval_months)):
        tail = interval_months[k:]
        result.append(None if any(m is None for m in tail) else sum(tail))
    return result


def published_recovery(points, months):
    """
    % publicado para un intervalo: el del punto más alto ya alcanzado
    (sin interpolar ni extrapolar). None si el intervalo es menor que el primer punto.
    """
    if months is None:
        return None
    value = None
    for point_months, pct in sorted(points):
        if months >= point_months:
            value = pct
    return value
