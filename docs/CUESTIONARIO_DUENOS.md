# Cuestionario para los dueños que prueban ModuLab

Ficha, sección 8 (*Utilidad*): los dueños reales que prueban el prototipo contestan un cuestionario de 5 preguntas; la meta es un **promedio ≥ 4 de 5**. Responsable de las sesiones: Gustavo. Las respuestas se capturan en [`eval/cuestionario/respuestas.csv`](../eval/cuestionario/respuestas.csv) y Carlos las reporta en el PDF final.

## Antes de la sesión

- Pide permiso para usar **solo el giro y la forma de trabajar** del negocio. No se anotan nombres, teléfonos, direcciones ni RFC del dueño ni de sus clientes. En la estética infantil, ningún dato de los niños ni de sus papás.
- Usa la laptop con `streamlit run app.py`, el `.env` con llaves y SQL Server corriendo. Abre una **Nueva conversación** por dueño.
- No le expliques al dueño qué módulos existen ni le dictes qué escribir: él describe su negocio con sus palabras. Tú solo le dices que es un asistente que recomienda los módulos de una plataforma web y le da una cotización.
- Al final puede presionar **Confirmar** si quiere ver la cotización con folio; si no, **Cancelar**. Las dos sirven.

## Durante la sesión

Anota (sin datos personales): el giro, cuántas preguntas hizo el agente, qué módulos recomendó, si algo le pareció raro al dueño y el id de la traza que aparece en el panel *Traza*. Si el dueño pide algo que no existe, fíjate si el agente lo registró como solicitud especial.

## Las 5 preguntas

Léelas tal cual. Escala de 1 a 5: **1 = totalmente en desacuerdo, 5 = totalmente de acuerdo**.

| # | Pregunta | Qué mide |
| --- | --- | --- |
| P1 | Las preguntas que me hizo el asistente tenían que ver con mi negocio. | Conversación |
| P2 | Los módulos que me recomendó son los que mi negocio necesita. | Recomendación |
| P3 | Entendí por qué me recomendó cada módulo y por qué dejó otros fuera. | Explicación |
| P4 | La cotización fue clara y respetó mi presupuesto. | Cotización y presupuesto |
| P5 | Usaría este asistente (o se lo recomendaría a otro dueño) para armar la página de un negocio. | Utilidad general |

Al final, una pregunta abierta que no cuenta en el promedio: **¿Qué le cambiarías o qué le faltó?**

## Después de la sesión

Agrega una fila a `eval/cuestionario/respuestas.csv`:

| Columna | Qué va |
| --- | --- |
| `sesion` | `D1`, `D2`, `D3`… (nunca el nombre del dueño) |
| `fecha` | AAAA-MM-DD |
| `giro` | Uno de los 5 giros del catálogo, u "otro: …" |
| `real` | `si` si es un dueño real; `no` si un compañero hizo el papel (la ficha pide declararlo) |
| `p1` … `p5` | Número del 1 al 5 |
| `comentario` | La respuesta abierta, resumida y sin datos personales |
| `traza` | Id de la traza de la conversación |

El promedio por dueño es la media de P1 a P5; el resultado del proyecto es la media de esos promedios.
