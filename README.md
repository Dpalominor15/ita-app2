# ITA Piel · Fitzpatrick

Web app (PWA) para registrar, por participante, el **ITA°** de la piel (desde una foto de celular), el **fototipo Fitzpatrick** (por cuestionario) y la **escala Monk (MST)**, como variables para modelos de ML sobre señales PPG.

**Versión 1.5.0.** Corrección solo con gris y blanco; bloquea fotos congeladas. **1.4.0:** Tarjeta verificada contra una referencia medida en el propio celular y linealización por tramos. **1.3.0:** Fototipo con 2 preguntas ancladas (quemadura y bronceado). **1.2.0:** Tarjeta de 3 zonas (blanco, gris 18 %, negro) con verificación, ajuste por canal, incertidumbre del ITA, ID automático y nivel con el sensor de orientación. Ver [Cambios en 1.2.0](#cambios-en-120).

## Por qué el tono de piel importa para este PPG (rojo e infrarrojo)

El sensor del estudio usa solo **rojo (~660 nm) e infrarrojo (~880–940 nm)**; no hay canal verde. La frecuencia cardíaca se obtiene del canal infrarrojo y la SpO₂ de la razón de razones (AC/DC del rojo entre AC/DC del infrarrojo). La melanina absorbe bastante más en rojo que en infrarrojo, así que baja la componente pulsátil del rojo y desplaza esa razón; en el infrarrojo el efecto es menor. Por eso el ITA° se registra como covariable continua y para estratificar la muestra.

Todo funciona dentro del celular: sin servidor, sin cuenta y sin internet después de la primera carga. Los datos se guardan en el navegador y salen en dos CSV: participantes y sesiones.

## Publicarla (la cámara necesita HTTPS)

Sube la carpeta completa (`index.html`, `manifest.webmanifest`, `sw.js`, `icon.svg`) a cualquier hosting estático con HTTPS:

- **Netlify Drop**: entra a app.netlify.com/drop y arrastra la carpeta. Te da una URL `https://…`.
- **GitHub Pages**: crea un repositorio, sube los archivos y activa Pages.

Abre la URL en el celular y, en el menú del navegador, elige **“Agregar a pantalla de inicio”**. La página no contiene datos: los registros nunca salen del celular hasta que exportas.

Sin HTTPS (por ejemplo abriendo el archivo directamente) solo funciona el botón **“Usar app de cámara”**.

## Flujo

1. **Calibración de sesión.** La app la exige antes del primer participante de cada día. Se repite con “Recalibrar” si cambia la luz.
   - Monta el celular en el soporte y pulsa **Fijar cámara**.
   - Fotografía la tarjeta de 3 zonas, cada zona en su círculo (BLANCO, GRIS, NEGRO), y si lo activaste el objeto de referencia.
   - La primera sesión de cada celular y fuente de captura es la **sesión base**.
2. **ID del participante.** La app propone el siguiente ID libre (`P-001`, `P-002`…). Para repetir a la misma persona se escribe su ID y se guarda como `P-001-R2`, `P-001-R3`…
3. **Cuestionario Fitzpatrick** (10 preguntas) y **escala Monk**, que evalúa el operador **antes** de ver el ITA.
4. **Tres fotos del antebrazo**, con la tarjeta de 3 zonas obligatoria en cada una. Solo se puede disparar con el nivel en verde.
5. **Resumen**, con campos opcionales para la lectura del colorímetro. Al guardar pasa al siguiente participante.

## Protocolo de captura

1. **Sin flash.** Iluminación del laboratorio constante, sin luz solar directa ni sombras.
2. **Sitio:** cara dorsal del antebrazo distal, centrado entre radio y cúbito, 3 traveses de dedo proximal a la articulación de la muñeca (el mismo punto del sensor PPG). Mide **antes** de colocar el sensor, porque la presión deja marca.
3. Celular en un soporte fijo, paralelo a la piel. Con el celular ya montado, pulsa **Activar nivel** y, si el soporte no queda horizontal, **Poner nivel en cero**. La captura exige inclinación ≤ 3° respecto a ese cero y 1 s sin movimiento. El sensor mide el celular, no el brazo: el antebrazo debe apoyarse en una superficie horizontal.
4. **Tarjeta de 3 zonas** (blanco, gris 18 %, negro) en el mismo plano que la piel, cada zona en su círculo. Es obligatoria. Escribe en Configuración la reflectancia de cada zona según la ficha del fabricante.
5. Dentro del círculo verde no debe haber vello denso, venas visibles, lunares ni tatuajes. Toca la imagen para mover el círculo.

## Cálculo

1. Los píxeles dentro del círculo se pasan de sRGB a RGB lineal.
2. Se calcula una media robusta: se descarta el 10 % más oscuro y el 10 % más brillante (vello, poros y brillos).
3. **Verificación de la tarjeta:** se mide q = (Y_blanco − Y_negro)/(Y_gris − Y_negro). La imagen del celular no es lineal (la curva de tono comprime los blancos y levanta los negros), así que q **no** coincide con el nominal (ρ_b − ρ_n)/(ρ_g − ρ_n): en una simulación con curva de tono típica, una tarjeta real da q ≈ 3,8 frente a 5,8 nominal. Por eso, en la primera calibración de sesión el operador confirma que es la tarjeta real y su q queda como **referencia de ese celular**; después cada foto debe coincidir con ella (±25 % por defecto). Además, q < 2 bloquea siempre: una hoja blanca u otro objeto claro en el círculo GRIS da q ≈ 1.
4. **Linealización con gris y blanco (desde 1.5.0):** por cada canal se ajusta y = y_gris·(ρ/0,18)^γ con las zonas gris y blanca, y la reflectancia de la piel es ρ̂ = 0,18·(y/y_gris)^(1/γ). Corrige exposición, balance de blancos y la curva de tono. **El negro no entra en la corrección:** en el montaje real casi siempre tiene reflejo (γ negro–gris 0,3–0,5 el 6 dic.), y en simulación eso sesgaba el ITA hasta −13°; con solo gris y blanco el error simulado fue ≤ 2° (hasta 4,5° en piel muy oscura). El negro se usa solo para verificar (orden y q ≥ 2) y para avisar `negro_con_reflejo`.
5. RGB lineal (reflectancia) → XYZ → CIE L\*a\*b\* (D65).
6. `ITA° = arctan((L* − 50) / b*) × 180 / π`.
7. **Incertidumbre (método delta):** con r = √((L\*−50)² + b\*²), la sensibilidad es |∂ITA/∂(L\*, b\*)| = (180/π)/r grados por unidad (`ITA_sens`). La dispersión entre fotos de L\* y b\*, con su covarianza, se propaga al ITA: σ²_ITA = (180/π)²·(g_L²σ_L² + g_b²σ_b² + 2g_Lg_b·cov), con g_L = b\*/r² y g_b = −(L\*−50)/r² (`ITA_u_prop`). Si la sensibilidad supera 5°/unidad se marca `ita_sensible`.
8. Categorías (Chardon 1991; Del Bino 2006):

   | Categoría | ITA° |
   |---|---|
   | Muy clara | > 55 |
   | Clara | 41–55 |
   | Intermedia | 28–41 |
   | Bronceada | 10–28 |
   | Marrón | −30–10 |
   | Oscura | < −30 |

**Fototipo (Fitzpatrick), versión FB2-v1 (desde 1.3.0).** El cuestionario puntuado de 10 preguntas se retiró: mezclaba rasgos heredados (ojos, cabello, pecas), reacción al sol y hábitos recientes, y daba resultados distintos para la misma persona en días seguidos. El fototipo se define por la respuesta de la piel al sol, así que ahora se pregunta solo eso, con una situación concreta que el operador lee tal cual:

> Piense en la primera vez que toma sol fuerte después de varios meses sin sol (por ejemplo, el primer día de playa del verano): unos 30 a 45 minutos cerca del mediodía y sin bloqueador.

1. **Quemadura:** ¿su piel se quema? Seis opciones, cada una es un tipo: siempre, a veces con ampollas (I) · casi siempre (II) · a veces un poco (III) · rara vez (IV) · casi nunca (V) · nunca (VI) · No sé.
2. **Bronceado una semana después:** nada, solo se pela (I) · muy poco (II) · poco a poco, parejo (III) · bien y con facilidad (IV) · mucho y rápido (V) · piel muy oscura natural que casi no cambia (VI) · No sé.

**Regla del estudio:** el tipo es el de la quemadura; el bronceado comprueba la coherencia (`fitz_flag = discordante` si difieren 2 tipos o más). Sin dato de quemadura se usa el bronceado (`sin_quemadura`); sin ninguno, el tipo queda vacío (`sin_dato`). No hay puntaje sumado.

Dos preguntas más **no cambian el tipo** y se guardan como covariables del ITA: sol en el antebrazo más de 1 h seguida en las últimas 4 semanas (`sun_4w`) y crema, bloqueador, maquillaje o autobronceador hoy en el antebrazo (`product_forearm`).

Esta redacción es propia del estudio y no es un instrumento validado: hay que declararlo como limitación. Su repetibilidad se mide con las repeticiones `-R2`, `-R3` (concordancia exacta de `fitz_type` en `analisis/repetibilidad.py`).

**Escala Monk:** 10 tonos (Google, CC-BY 4.0). Los colores en pantalla varían entre celulares; para el estudio conviene usar la tarjeta MST impresa.

## CSV de participantes

| Columna | Descripción |
|---|---|
| participant_id | ID escrito por el operador (el mismo de la grabación PPG) |
| session_id | Sesión de calibración vigente al medir |
| timestamp, photo_time_first | Fecha y hora de registro y de la primera foto (ISO 8601) |
| operator, device_label, body_site | Datos de configuración |
| n_photos | Fotos aceptadas |
| L_mean, a_mean, b_mean | CIE L\*a\*b\* promedio, corregido con la tarjeta gris |
| ITA_mean, ITA_sd, ITA_per_photo | ITA° promedio, desviación estándar y valor de cada foto |
| ITA_category / ITA_category_es | Categoría ITA (código en inglés / texto en español) |
| ITA_uncorrected_mean | ITA sin corrección de la tarjeta (para control) |
| ITA_u_prop, ITA_sens | Incertidumbre del ITA propagada desde L\* y b\* (°) y sensibilidad (° por unidad) |
| gray_card_used, card_fit | Uso de la tarjeta y γ por foto (`γnegro–gris/γgris–blanco` para R, G y B) |
| card_ratio_rel_max, card_q_mean, card_q_ref | Mayor desvío relativo de q respecto a la referencia, q medio y referencia |
| tilt_deg_max | Mayor inclinación del celular al disparar (°), si hay sensor |
| capture_source | `camara_web` (cámara en vivo) o `app_camara` (app nativa) |
| cam_locked, cam_* | Estado y valores de la cámara, cuando el navegador los informa |
| quality_flags | Alertas de calidad, separadas por `;` |
| fitz_version, fitz_burn, fitz_tan | Versión del cuestionario y tipo según quemadura y según bronceado (1–6; vacío = No sé) |
| fitz_type, fitz_type_num, fitz_rule, fitz_flag | Fototipo (romano y número), pregunta que lo definió y aviso (`discordante`, `sin_quemadura`, `sin_dato`) |
| sun_4w, product_forearm | Covariables: sol reciente en el antebrazo y producto aplicado hoy |
| monk_mst | Escala Monk, 1–10 |
| colorimeter_instrument, colorimeter_L/a/b, colorimeter_ITA | Lectura del colorímetro (solo en la submuestra de validación) |
| notes, user_agent, app_version | Notas y trazabilidad |

## CSV de sesiones

| Columna | Descripción |
|---|---|
| session_id, timestamp, date, operator, device_label | Identificación |
| cam_* | Valores de la cámara al calibrar |
| gray_lin_r/g/b, gray_raw_L/a/b | Zona gris sin corregir: RGB lineal y L\*a\*b\* (exposición y balance del día) |
| card_ratio_rel, card_q, card_q_ref, card_fit, tilt_deg | Verificación y linealización de la tarjeta, e inclinación |
| ref_used, ref_L/a/b, ref_ITA | Objeto de referencia, corregido con la tarjeta (si se usa) |
| baseline_session_id | Sesión base del mismo celular |
| gray_dL_vs_baseline | Cambio de L\* de la tarjeta respecto a la sesión base |
| ref_dE_vs_baseline, ref_dITA_vs_baseline | Cambio de la referencia respecto a la sesión base |
| quality_flags | `deriva_exposicion` si \|ΔL\*\| > 3 con la cámara fijada (con exposición automática no aplica); `deriva_referencia` si ΔE > 3 o \|ΔITA\| > 2°; `camara_sin_fijar` |

## Alertas de calidad

**Bloqueantes** (la foto no se acepta):

| Alerta | Significado |
|---|---|
| `tarjeta_oscura` | No se detectó la tarjeta o la zona gris está muy oscura |
| `tarjeta_saturada` | La zona blanca o gris está sobreexpuesta |
| `tarjeta_no_gris` | El círculo GRIS tiene croma > 20, así que no está sobre la zona gris |
| `tarjeta_orden` | Las zonas no cumplen blanco > gris > negro |
| `tarjeta_no_verificada` | q < 2, o q fuera de la tolerancia respecto a la referencia registrada |
| `piel_fuera_de_rango` | La reflectancia corregida de la piel queda fuera de 0–1 (L\* > 100, por ejemplo) |
| `roi_pequena` | El círculo de piel tiene muy pocos píxeles |

**Fuertes** (se pide confirmar):

| Alerta | Significado |
|---|---|
| `piel_saturada` | Más del 0,5 % de los píxeles de piel están saturados |
| `piel_subexpuesta` | Más del 5 % de los píxeles de piel son casi negros |
| `b_bajo_ita_inestable` | b\* ≤ 1, el ITA no es fiable |

**Avisos:**

| Alerta | Significado |
|---|---|
| `piel_no_uniforme` | La desviación estándar de L\* en la piel es mayor que 5 |
| `tarjeta_no_uniforme` | Sombra o reflejo sobre la tarjeta |
| `tarjeta_dudosa` | Croma de la zona gris entre 12 y 20, o q con más de la mitad de la tolerancia |
| `tarjeta_sin_referencia` | Todavía no se registró la referencia de la tarjeta (se pide confirmar) |
| `ita_sensible` | Sensibilidad del ITA > 5° por unidad de L\* o b\* |
| `variabilidad_alta` | La desviación estándar del ITA entre fotos es mayor que 3° |

## Repetibilidad (sin colorímetro)

Sin instrumento de referencia no se puede afirmar exactitud absoluta; sí se puede medir la **precisión**:

1. Dos personas del equipo se miden repetidas veces (al menos 5–6 por persona, en días distintos), con el mismo celular, soporte, luz y tarjeta. Cada repetición se guarda como `P-001-R2`, `P-001-R3`…
2. `python analisis/repetibilidad.py ita_participantes_….csv ita_sesiones_….csv` calcula la desviación estándar intra-sujeto (Sw), el coeficiente de repetibilidad CR = 2,77·Sw (Bland y Altman 1996), la concordancia de Fitzpatrick y Monk entre repeticiones y los umbrales sugeridos para `variabilidad_alta` y para la tolerancia de la tarjeta. Con solo dos personas no se reporta ICC.
3. El CSV de sesiones (`card_q`, `card_ratio_rel`) muestra si la respuesta de la cámara es estable entre días.

Si más adelante se consigue un colorímetro, los campos de “Validación con colorímetro” siguen disponibles (Lin y Bland-Altman entre `ITA_mean` y `colorimeter_ITA`).

## Limitaciones (para la sección de métodos)

- El ITA de celular es **relativo al dispositivo**. Usa un solo celular para todo el estudio; la concordancia entre celulares distintos es baja (ICC ≈ 0,40, arXiv 2512.21988).
- La imagen del navegador ya viene procesada por la cámara (no es RAW). Fijar la cámara y usar la tarjeta gris reducen esa variación, pero no la eliminan.
- **Sin colorímetro**, la app reporta precisión (repetibilidad), no exactitud absoluta.
- El ITA mide **color**; el Fitzpatrick mide **respuesta al sol**; la escala Monk es una **evaluación visual**. No son intercambiables: usa las tres como variables separadas.

## Referencias

- Bland JM, Altman DG. Measurement error. *BMJ.* 1996;313:744.

- Chardon A, Cretois I, Hourseau C. Skin colour typology and suntanning pathways. *Int J Cosmet Sci.* 1991;13:191–208.
- Del Bino S, et al. Relationship between skin response to ultraviolet exposure and skin color type. *Pigment Cell Res.* 2006;19:606–614.
- Fitzpatrick TB. The validity and practicality of sun-reactive skin types I through VI. *Arch Dermatol.* 1988;124:869–871.
- Eilers S, et al. Accuracy of self-report in assessing Fitzpatrick skin phototypes I through VI. *JAMA Dermatol.* 2013;149:1289–1294.
- Monk E. Monk Skin Tone Scale. skintone.google (CC-BY 4.0).
- Smartphone-based ITA (SITA): arXiv 2411.13832.
- Color-clinical decoupling in smartphone dermatology: arXiv 2512.21988.

## Cambios en 1.2.0

- Tarjeta de 3 zonas obligatoria con verificación por cociente (una hoja blanca u otro objeto ya no pasa) y ajuste afín por canal.
- Bloqueo de piel corregida fuera de rango (L\* > 100).
- Incertidumbre del ITA (sensibilidad y método delta) en el CSV.
- ID automático `P-NNN` y repeticiones `-R2`, `-R3`.
- Nivel y quietud con el sensor de orientación; la inclinación queda en el CSV.
- La sesión base es por celular y fuente de captura; `deriva_exposicion` solo con la cámara fijada.
- **Corregido:** `gray_lin_b` exportaba el b\* en lugar del azul lineal.
- Script `analisis/repetibilidad.py`.
- **Columnas:** `wb_gains_rgb` se reemplaza por `card_fit`; los CSV de 1.1.0 y 1.2.0 no se deben mezclar sin revisar.

## Cambios en 1.3.0

- Fototipo FB2-v1: 2 preguntas ancladas (quemadura y bronceado), sin puntaje; covariables `sun_4w` y `product_forearm`.
- **Columnas:** `fitz_q1…fitz_q10` y `fitz_score` se reemplazan por `fitz_version`, `fitz_burn`, `fitz_tan`, `fitz_rule`, `fitz_flag`, `sun_4w`, `product_forearm`.

## Cambios en 1.4.0

- La tarjeta se verifica contra su propio cociente q medido en este celular (registrado al confirmar la primera calibración), no contra el nominal, que la curva de tono del celular hace inalcanzable.
- Linealización por tramos (potencia entre zonas vecinas) en lugar del ajuste afín.
- Configuración: muestra la referencia y permite olvidarla (tarjeta o celular nuevos).
- **Columnas:** `card_dE_max` se reemplaza por `card_q` / `card_q_mean` y `card_q_ref`; `card_fit` guarda los γ.

## Cambios en 1.5.0

- Corrección con gris y blanco; el negro solo verifica. Aviso `negro_con_reflejo`.
- Se retira el aviso por diferencia con la referencia de q (con exposición automática salía en casi todas las fotos); q se sigue guardando.
- Bloquea una foto idéntica a una anterior (vista de cámara congelada).
- Bloqueo por γ gris–blanco fuera de [0,3; 3].
