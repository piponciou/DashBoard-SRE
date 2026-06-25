"""
modelo_financiero.py

Construye y valida TODOS los numeros del proyecto antes de escribir
el informe y el dashboard, para garantizar consistencia total entre
ambos entregables.

SUPUESTOS (todos explicitos, ninguno oculto):
- Costo hora desarrollo junior: CLP 5.000/hora (punto medio del rango 4.000-6.000 acordado)
- Horas dedicadas: 2.5 h/dia promedio x 2 personas x 7 dias = 35 horas
- Plan Claude: CLP 24.000 (pago unico, ya realizado, mes 0)
- Google AI Studio (Gemini): CLP 10.000/mes
- Render: free tier ahora, evaluamos cuando hay que migrar
- Modelo de negocio: cobro minimo para cubrir costos operacionales, sin
  margen de lucro significativo en el MVP (decision explicita del usuario)
- Horizonte: 5 anios, igual que el caso de estudio del curso
- Tasa de descuento: 12% anual (la misma que usa el caso de ejemplo del curso)
- Impuesto a la renta: 27% (igual que el caso de ejemplo del curso, Chile)
"""

import json

# ============================================================
# BLOQUE 1: INVERSION INICIAL (CAPEX) - Mes 0
# ============================================================

TARIFA_HORA_CLP = 5_000  # punto medio acordado 4.000-6.000
HORAS_POR_DIA_POR_PERSONA = 2.5
DIAS_MVP = 7
PERSONAS = 2

horas_totales = HORAS_POR_DIA_POR_PERSONA * DIAS_MVP * PERSONAS
costo_desarrollo_horas = horas_totales * TARIFA_HORA_CLP

PLAN_CLAUDE_CLP = 24_000          # pago unico ya realizado durante el MVP
GOOGLE_AI_STUDIO_SETUP_CLP = 0    # la cuenta de Google AI Studio es gratuita para crear, el costo es por uso (OPEX)

capex = {
    "Desarrollo de la plataforma (horas valorizadas)": costo_desarrollo_horas,
    "Suscripcion Claude (herramienta de desarrollo, pago unico)": PLAN_CLAUDE_CLP,
    "Setup inicial Google AI Studio / Render (gratis)": GOOGLE_AI_STUDIO_SETUP_CLP,
}
total_capex = sum(capex.values())

print("=" * 70)
print("BLOQUE 1: INVERSION INICIAL (CAPEX)")
print("=" * 70)
print(f"Horas totales de desarrollo: {horas_totales} horas")
for concepto, valor in capex.items():
    print(f"  {concepto}: CLP {valor:,.0f}")
print(f"TOTAL CAPEX: CLP {total_capex:,.0f}")
print()

# ============================================================
# BLOQUE 2: COSTOS OPERACIONALES (OPEX) MENSUALES - Escenario base
# ============================================================
# Escenario base = uso actual real: 2 personas probando + demo al profesor,
# muy por debajo del limite de seguridad de 150 llamadas/dia que ya
# implementamos en el backend.

GOOGLE_AI_STUDIO_MENSUAL_CLP = 10_000  # dado por el usuario
RENDER_MENSUAL_CLP = 0                  # free tier actual

opex_base_mensual = {
    "Google AI Studio (Gemini API)": GOOGLE_AI_STUDIO_MENSUAL_CLP,
    "Render (plan free)": RENDER_MENSUAL_CLP,
}
total_opex_base_mensual = sum(opex_base_mensual.values())
total_opex_base_anual = total_opex_base_mensual * 12

print("=" * 70)
print("BLOQUE 2: OPEX MENSUAL - ESCENARIO BASE (uso actual, ~2 usuarios)")
print("=" * 70)
for concepto, valor in opex_base_mensual.items():
    print(f"  {concepto}: CLP {valor:,.0f}/mes")
print(f"TOTAL OPEX BASE: CLP {total_opex_base_mensual:,.0f}/mes -> CLP {total_opex_base_anual:,.0f}/anio")
print()

# ============================================================
# BLOQUE 3: COSTO MARGINAL POR ANALISIS DE IA (el numero clave para escalar)
# ============================================================
# Usamos el costo real calculado en la conversacion con Gemini 2.5 Flash-Lite:
# input ~2000 tokens, output ~800 tokens, precios reales de Google.
# Convertimos USD -> CLP con un tipo de cambio de referencia.

USD_A_CLP = 950  # tipo de cambio de referencia (ajustable, se declara explicitamente)

PRECIO_INPUT_USD_POR_MILLON = 0.10
PRECIO_OUTPUT_USD_POR_MILLON = 0.40
TOKENS_INPUT_POR_ANALISIS = 2000   # prompt sistema + RAG + caso de usuario
TOKENS_OUTPUT_POR_ANALISIS = 800   # respuesta JSON estructurada

costo_input_usd = (TOKENS_INPUT_POR_ANALISIS / 1_000_000) * PRECIO_INPUT_USD_POR_MILLON
costo_output_usd = (TOKENS_OUTPUT_POR_ANALISIS / 1_000_000) * PRECIO_OUTPUT_USD_POR_MILLON
costo_por_analisis_usd = costo_input_usd + costo_output_usd
costo_por_analisis_clp = costo_por_analisis_usd * USD_A_CLP

print("=" * 70)
print("BLOQUE 3: COSTO MARGINAL POR ANALISIS DE IA (la unidad economica clave)")
print("=" * 70)
print(f"Costo por analisis: USD {costo_por_analisis_usd:.6f} = CLP {costo_por_analisis_clp:.2f}")
print()

# ============================================================
# BLOQUE 4: ESCENARIOS DE CRECIMIENTO (la parte que pidio el usuario)
# ============================================================
# Modelamos: EMPRESAS CLIENTE (no usuarios individuales) -> cada empresa
# tiene varios empleados de areas de negocio subiendo SRE regularmente.
# Esto refleja el modelo SaaS B2B real: se vende a organizaciones, no a
# personas sueltas.

# Supuesto de uso por empresa: una empresa mediana tiene varias areas
# (marketing, comercial, operaciones, etc.) generando SRE. Asumimos un uso
# moderado-realista: 15 analisis/mes por empresa cliente (varias areas,
# pocos SRE por semana cada una).
ANALISIS_POR_EMPRESA_AL_DIA = 15

# Limite real que vimos en la practica: con billing activado, el limite de
# seguridad propio del backend es de 150 analisis/dia = 4.500/mes (tope
# duro autoimpuesto, configurable via variable de entorno en Render).
LIMITE_PROPIO_ANALISIS_MES = 150 * 30

escenarios_empresas = [1, 5, 10, 25, 50]  # 1 = uso actual (solo nuestra prueba)

print("=" * 70)
print("BLOQUE 4: ESCENARIOS DE CRECIMIENTO (por EMPRESA CLIENTE, modelo B2B)")
print("=" * 70)
resultados_escenarios = []
for n_empresas in escenarios_empresas:
    analisis_mes = n_empresas * ANALISIS_POR_EMPRESA_AL_DIA * 30
    costo_gemini_mes_clp = analisis_mes * costo_por_analisis_clp
    excede_limite_propio = analisis_mes > LIMITE_PROPIO_ANALISIS_MES

    # Render: el free tier tiene cold starts (30-60s) y duerme tras 15 min
    # de inactividad. Con varias empresas usando la plataforma en horario
    # laboral simultaneamente, el cold start ya no es aceptable (mala
    # experiencia para un cliente que paga), independiente de si el costo
    # de Gemini sigue siendo bajo. El umbral se fija en >3 empresas porque
    # ahi ya hay tráfico suficientemente constante para justificar un
    # plan que no "duerma".
    necesita_render_pago = n_empresas > 3

    resultados_escenarios.append({
        "empresas_cliente": n_empresas,
        "analisis_estimados_mes": analisis_mes,
        "costo_gemini_mes_clp": round(costo_gemini_mes_clp, 2),
        "excede_limite_seguridad_propio": excede_limite_propio,
        "necesita_render_pago": necesita_render_pago,
    })
    print(f"  {n_empresas:>3} empresas -> {analisis_mes:>5} analisis/mes -> "
          f"CLP {costo_gemini_mes_clp:>10,.2f}/mes Gemini -> "
          f"{'EXCEDE limite propio' if excede_limite_propio else 'OK limite propio'} -> "
          f"{'Render pago necesario' if necesita_render_pago else 'Render free OK'}")
print()

# ============================================================
# BLOQUE 5: FLUJO DE CAJA PROYECTADO A 5 ANIOS
# ============================================================
# Modelo SaaS B2B: se cobra una suscripcion mensual POR EMPRESA cliente
# (no por usuario individual). El precio es deliberadamente bajo porque
# el usuario pidio "cubrir gastos operacionales, sin ganancia significativa
# en el MVP" -- el negocio es de costo marginal casi nulo (ver Bloque 3:
# CLP ~0.5 por analisis), por lo que un precio bajo ya genera margen alto
# a escala. Esto se explica honestamente en el informe como una
# caracteristica tipica de software con IA (apalancamiento operativo alto).

# Precio: suscripcion mensual por empresa. Se fija deliberadamente bajo
# (referencia: bastante por debajo de herramientas SaaS de gestion de
# requerimientos en el mercado, que suelen cobrar USD 20-50/usuario/mes)
# para reflejar que el objetivo declarado es cubrir costos, no maximizar
# ingresos en esta etapa.
PRECIO_MENSUAL_POR_EMPRESA_CLP = 15_000

# Crecimiento de empresas-cliente: adopcion B2B tipicamente lenta al inicio
# (ciclo de venta, validacion interna, piloto) y acelerando si el producto
# demuestra valor. Partimos de 1 (la operacion piloto actual) y proyectamos
# un crecimiento conservador-realista para un MVP sin equipo de ventas dedicado.
empresas_por_anio = [1, 3, 8, 18, 35]

TASA_DESCUENTO = 0.12
TASA_IMPUESTO = 0.27

# Depreciacion: no hay activos fisicos depreciables (todo es cloud/SaaS de
# terceros: Render, Google AI Studio), por lo que la depreciacion contable
# es CLP 0 en este modelo. Esto es una diferencia real y justificada frente
# al caso de ejemplo del curso (que si compra servidores fisicos): el modelo
# "todo en la nube" evita CAPEX de infraestructura, a cambio de OPEX variable.
DEPRECIACION_ANUAL = 0

flujo_filas = []
flujo_filas.append({"anio": 0, "ingresos": 0, "costos_opex": 0, "capex": total_capex,
                     "depreciacion": 0, "uai": -total_capex, "impuesto": 0,
                     "flujo_neto": -total_capex})

RENDER_PLAN_PAGO_USD_MES = 7  # Render "Starter", referencia de mercado

for anio_idx, n_empresas in enumerate(empresas_por_anio, start=1):
    ingresos_anuales = n_empresas * PRECIO_MENSUAL_POR_EMPRESA_CLP * 12
    analisis_anuales = n_empresas * ANALISIS_POR_EMPRESA_AL_DIA * 365
    costo_gemini_anual = analisis_anuales * costo_por_analisis_clp

    necesita_render_pago = n_empresas > 3
    costo_render_anual = (RENDER_PLAN_PAGO_USD_MES * USD_A_CLP * 12) if necesita_render_pago else 0

    costos_opex_anuales = costo_gemini_anual + costo_render_anual

    uai = ingresos_anuales - costos_opex_anuales - DEPRECIACION_ANUAL
    impuesto = max(0, uai * TASA_IMPUESTO)
    flujo_neto = uai - impuesto + DEPRECIACION_ANUAL

    flujo_filas.append({
        "anio": anio_idx,
        "empresas_cliente": n_empresas,
        "ingresos": round(ingresos_anuales, 0),
        "costos_opex": round(costos_opex_anuales, 0),
        "capex": 0,
        "depreciacion": DEPRECIACION_ANUAL,
        "uai": round(uai, 0),
        "impuesto": round(impuesto, 0),
        "flujo_neto": round(flujo_neto, 0),
    })

print("=" * 70)
print("BLOQUE 5: FLUJO DE CAJA PROYECTADO (CLP) - Modelo B2B por empresa cliente")
print("=" * 70)
for fila in flujo_filas:
    print(fila)
print()

# ============================================================
# BLOQUE 6: VAN, TIR, PAYBACK
# ============================================================

def calcular_van(tasa, flujos):
    return sum(flujo / ((1 + tasa) ** i) for i, flujo in enumerate(flujos))


def calcular_tir(flujos, estimacion_inicial=0.1):
    # Metodo simple de busqueda binaria ya que no usamos numpy/scipy aqui
    tasa_baja, tasa_alta = -0.99, 10.0
    for _ in range(200):
        tasa_media = (tasa_baja + tasa_alta) / 2
        van_medio = calcular_van(tasa_media, flujos)
        if abs(van_medio) < 1:
            return tasa_media
        if van_medio > 0:
            tasa_baja = tasa_media
        else:
            tasa_alta = tasa_media
    return tasa_media


flujos_netos = [fila["flujo_neto"] for fila in flujo_filas]
van = calcular_van(TASA_DESCUENTO, flujos_netos)
tir = calcular_tir(flujos_netos)

# Payback simple (no descontado) y descontado
acumulado = 0
payback_simple = None
for i, flujo in enumerate(flujos_netos):
    acumulado += flujo
    if acumulado >= 0 and payback_simple is None:
        # interpolacion dentro del anio
        acumulado_anterior = acumulado - flujo
        fraccion = -acumulado_anterior / flujo if flujo != 0 else 0
        payback_simple = (i - 1) + fraccion
        break

print("=" * 70)
print("BLOQUE 6: INDICADORES")
print("=" * 70)
print(f"VAN (12%): CLP {van:,.0f}")
print(f"TIR: {tir*100:.1f}%")
print(f"Payback simple: {payback_simple:.2f} anios" if payback_simple else "Payback: no se recupera en el horizonte")
print()

# ============================================================
# BLOQUE 7: ANALISIS DE SENSIBILIDAD
# ============================================================

def construir_flujos_con_factor(factor_empresas=1.0, factor_precio=1.0, factor_costo=1.0):
    filas = [-total_capex]
    for n_empresas in empresas_por_anio:
        n_ajustado = n_empresas * factor_empresas
        ingresos = n_ajustado * PRECIO_MENSUAL_POR_EMPRESA_CLP * factor_precio * 12
        analisis = n_ajustado * ANALISIS_POR_EMPRESA_AL_DIA * 365
        costo_gemini = analisis * costo_por_analisis_clp * factor_costo
        costo_render = (RENDER_PLAN_PAGO_USD_MES * USD_A_CLP * 12) if n_ajustado > 3 else 0
        costos = costo_gemini + costo_render
        uai = ingresos - costos
        impuesto = max(0, uai * TASA_IMPUESTO)
        filas.append(uai - impuesto)
    return filas


print("=" * 70)
print("BLOQUE 7: SENSIBILIDAD DEL VAN")
print("=" * 70)
escenarios_sensibilidad = {
    "Empresas cliente -20%": construir_flujos_con_factor(factor_empresas=0.8),
    "Base": construir_flujos_con_factor(),
    "Empresas cliente +20%": construir_flujos_con_factor(factor_empresas=1.2),
    "Costos IA +15%": construir_flujos_con_factor(factor_costo=1.15),
    "Precio -10%": construir_flujos_con_factor(factor_precio=0.9),
}
resultados_sensibilidad = {}
for nombre, flujos in escenarios_sensibilidad.items():
    van_escenario = calcular_van(TASA_DESCUENTO, flujos)
    resultados_sensibilidad[nombre] = round(van_escenario, 0)
    print(f"  {nombre}: VAN = CLP {van_escenario:,.0f}")
print()

# ============================================================
# EXPORTAR TODO A JSON PARA USAR EN INFORME Y DASHBOARD
# ============================================================

modelo_completo = {
    "supuestos": {
        "tarifa_hora_clp": TARIFA_HORA_CLP,
        "horas_totales_desarrollo": horas_totales,
        "plan_claude_clp": PLAN_CLAUDE_CLP,
        "google_ai_studio_mensual_clp": GOOGLE_AI_STUDIO_MENSUAL_CLP,
        "usd_a_clp": USD_A_CLP,
        "costo_por_analisis_clp": round(costo_por_analisis_clp, 4),
        "precio_mensual_por_empresa_clp": PRECIO_MENSUAL_POR_EMPRESA_CLP,
        "analisis_por_empresa_dia": ANALISIS_POR_EMPRESA_AL_DIA,
        "tasa_descuento": TASA_DESCUENTO,
        "tasa_impuesto": TASA_IMPUESTO,
        "empresas_por_anio": empresas_por_anio,
        "render_plan_pago_usd_mes": RENDER_PLAN_PAGO_USD_MES,
    },
    "capex": capex,
    "total_capex": total_capex,
    "opex_base_mensual": opex_base_mensual,
    "total_opex_base_mensual": total_opex_base_mensual,
    "flujo_caja": flujo_filas,
    "van": round(van, 0),
    "tir": round(tir, 4),
    "payback_anios": round(payback_simple, 2) if payback_simple else None,
    "escenarios_crecimiento": resultados_escenarios,
    "sensibilidad": resultados_sensibilidad,
}

with open("/home/claude/proyecto-final/modelo_completo.json", "w", encoding="utf-8") as f:
    json.dump(modelo_completo, f, ensure_ascii=False, indent=2)

print("Modelo exportado a modelo_completo.json")

# ============================================================
# BLOQUE 8: PUNTO DE EQUILIBRIO Y PRECIO MINIMO VIABLE
# ============================================================
# Pregunta clave que haria un inversionista real: dado que el costo
# marginal es casi cero, ¿cual es el precio MINIMO que igual recupera
# el CAPEX en el horizonte de 5 anios? Esto es mas informativo que
# solo mostrar el VAN del escenario base.

def van_con_precio(precio_mensual_empresa):
    filas = [-total_capex]
    for n_empresas in empresas_por_anio:
        ingresos = n_empresas * precio_mensual_empresa * 12
        analisis = n_empresas * ANALISIS_POR_EMPRESA_AL_DIA * 365
        costo_gemini = analisis * costo_por_analisis_clp
        costo_render = (RENDER_PLAN_PAGO_USD_MES * USD_A_CLP * 12) if n_empresas > 3 else 0
        costos = costo_gemini + costo_render
        uai = ingresos - costos
        impuesto = max(0, uai * TASA_IMPUESTO)
        filas.append(uai - impuesto)
    return calcular_van(TASA_DESCUENTO, filas)


# Busqueda binaria del precio que hace VAN = 0 (precio minimo viable)
precio_bajo, precio_alto = 0, PRECIO_MENSUAL_POR_EMPRESA_CLP
for _ in range(100):
    precio_medio = (precio_bajo + precio_alto) / 2
    if van_con_precio(precio_medio) > 0:
        precio_alto = precio_medio
    else:
        precio_bajo = precio_medio
precio_minimo_viable = precio_alto

print()
print("=" * 70)
print("BLOQUE 8: PRECIO MINIMO VIABLE (VAN = 0)")
print("=" * 70)
print(f"Precio actual asumido: CLP {PRECIO_MENSUAL_POR_EMPRESA_CLP:,.0f}/mes por empresa")
print(f"Precio minimo que aun recupera el CAPEX en 5 anios: CLP {precio_minimo_viable:,.0f}/mes por empresa")
print(f"Margen de seguridad del precio actual: {((PRECIO_MENSUAL_POR_EMPRESA_CLP/precio_minimo_viable)-1)*100:.0f}% por encima del minimo")

with open("/home/claude/proyecto-final/modelo_completo.json", "r", encoding="utf-8") as f:
    modelo_completo = json.load(f)

modelo_completo["precio_minimo_viable_clp"] = round(precio_minimo_viable, 0)

with open("/home/claude/proyecto-final/modelo_completo.json", "w", encoding="utf-8") as f:
    json.dump(modelo_completo, f, ensure_ascii=False, indent=2)

print()
print("JSON actualizado con precio minimo viable.")
