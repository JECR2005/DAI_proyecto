# Acordeón para el etiquetado ciego

Para llenar `eval/etiquetas/<tu nombre>.json` sin abrir `eval/casos/`. Aquí solo está el catálogo y las reglas con las que se compara la hoja; **no dice qué módulos le tocan a ningún caso**: eso es tu criterio, y lo que se mide es qué tanto coinciden dos personas por separado.

Al terminar (o a la mitad, para ver el avance): `python -m eval.revisar_hoja gustavo`.

## Qué pones en cada entrada

```json
"comida-01": {
  "descripcion": "...", "presupuesto": 6000, "perfil": ["...", "..."],
  "modulos": ["M10"]                       // ← esto llenas tú
}
```

- `descripcion` es lo que el dueño escribe al empezar; `perfil` es lo que contestaría si el agente le pregunta. **Las dos cuentan** como necesidades del negocio.
- `modulos` = los módulos **adicionales** que se le deben cotizar (M04 a M12), **con sus dependencias** y **sin M01, M02 ni M03** (la base va siempre).
- En las 10 entradas `externo-NN` llenas además `fuera_catalogo`: `true` si al menos una cosa que pide la persona **no existe** en el catálogo; `false` si todo lo que pide sí existe.

## Las 5 reglas

1. **Por necesidad, no por giro.** La columna *Giros* dice a qué negocios suele servirle un módulo; lo que manda es lo que el dueño necesita según su descripción y su perfil. No pongas un módulo solo porque es "de su giro" si nada de lo que dice lo pide.
2. **Dependencias completas.** Si pones un módulo, pon también lo que requiere (tabla de abajo). Se compara el conjunto exacto: si tú pones Recordatorios + Citas y el otro solo Recordatorios, cuenta como desacuerdo.
3. **Tiene que caber en el presupuesto.** Total = **$3,000 de la base** + tus módulos con sus dependencias ≤ presupuesto. Si lo que necesita no cabe completo, deja lo que quepa empezando por **lo que el dueño pidió primero o con más claridad**; lo demás se queda fuera (el agente lo pondría en "fuera por presupuesto").
4. **Si ni la base cabe** (presupuesto menor a $3,000), `modulos` va vacío: `[]`.
5. **Lo que no existe no se sustituye.** Si pide algo que no está en el catálogo (un programa de puntos, por ejemplo), no lo cambies por el módulo "más parecido": eso va como solicitud especial y no entra en `modulos`.

## Catálogo

| id | Módulo | Para qué sirve | Requiere | Giros típicos | Precio |
| --- | --- | --- | --- | --- | ---: |
| M01 | Registro de ventas *(base)* | Registra ventas y servicios cobrados; cortes del día y del mes. Sustituye el cuaderno | — | todos | $1,200 |
| M02 | Cotizaciones *(base)* | Arma y guarda cotizaciones para los clientes del negocio | — | todos | $900 |
| M03 | Servicio al cliente *(base)* | Formulario de contacto, preguntas frecuentes y enlace a WhatsApp | — | todos | $900 |
| M04 | Citas | Agenda en línea: el cliente elige día, hora y servicio; el negocio ve su agenda por estilista, doctor o maestro | M03 *(base)* | estética, veterinaria/consultorio, escuela/academia | $1,800 |
| M05 | Recordatorios | Avisos automáticos de citas y del siguiente servicio (próximo corte, vacunas, revisión) | **M04** | estética, veterinaria/consultorio | $1,000 |
| M06 | Expediente de clientes | Historial por cliente: servicios anteriores, preferencias, notas | **M04** | estética, veterinaria/consultorio | $1,500 |
| M07 | Inventario | Existencias con entradas, salidas y aviso de producto por agotarse | M01 *(base)* | tienda/ferretería, restaurante/comida, estética, veterinaria/consultorio | $1,600 |
| M08 | Catálogo de productos en línea | Página con productos, fotos y precios para que los clientes consulten | — | tienda/ferretería, estética, restaurante/comida | $1,500 |
| M09 | Pedidos en línea | El cliente arma y envía su pedido; el negocio lo marca preparado o entregado | **M08**, M01 *(base)* | restaurante/comida, tienda/ferretería | $2,000 |
| M10 | Reservas de mesa | Reservación de mesas por día, hora y número de personas | M03 *(base)* | restaurante/comida | $1,400 |
| M11 | Altas y bajas de alumnos | Inscripción, baja y grupos de alumnos | — | escuela/academia | $1,600 |
| M12 | Control de pagos o colegiaturas | Pagos periódicos de alumnos, adeudos y recibos | **M11**, M01 *(base)* | escuela/academia | $1,800 |

**Dependencias que sí debes escribir** (las de la base no se escriben):

| Si pones | Agrega también | Costo junto (sin base) |
| --- | --- | ---: |
| M05 Recordatorios | M04 Citas | $2,800 |
| M06 Expediente de clientes | M04 Citas | $3,300 |
| M05 + M06 | M04 Citas | $4,300 |
| M09 Pedidos en línea | M08 Catálogo de productos | $3,500 |
| M12 Control de pagos | M11 Altas y bajas de alumnos | $3,400 |

## Cuentas rápidas

- Presupuesto disponible para adicionales = presupuesto − $3,000.
- Ejemplo de la ficha (no es un caso de la evaluación): estética con $8,000 → quedan $5,000 → Citas + Recordatorios + Expediente = $4,300 cabe; con Inventario serían $5,900 y ya no.
- El revisor hace las cuentas por ti y te avisa si algo no cabe o le falta una dependencia.

## No hagas

- No abras `eval/casos/` ni corras `python -m eval.etiquetado contra-caso` antes de terminar: ahí están las respuestas.
- No compares tu hoja con la de Jesús hasta que los dos terminen.
- No le pidas a una IA que la llene: el acuerdo que se reporta es entre dos personas.
