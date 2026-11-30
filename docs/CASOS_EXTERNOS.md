# Casos de evaluación redactados por personas ajenas al equipo

**Para qué sirve.** La evaluación de ModuLab pide que al menos 8 casos no los escriba el equipo (ficha v3, sección 7).
Quien conoce el catálogo escribe casos que "le gustan" al agente; una persona ajena describe su negocio con sus propias
palabras, y eso es lo que de verdad hará un dueño. Estos casos van al conjunto reservado, así que **no se usan para ajustar prompts**.

## Reglas para quien los pide

- Pide **2 o 3 negocios por persona** y al menos **8 en total**, de personas que no sean del equipo (compañeros de otras materias,
  familiares, conocidos). El cliente (desarrollador) cuenta como externo si él redacta alguno.
- **No les enseñes el catálogo ni la lista de módulos.** Si lo ven, escriben pensando en los módulos y el caso pierde valor.
- No deben escribir nombres, teléfonos, direcciones ni RFC de personas reales; un negocio real puede describirse sin su nombre.
- Quien describe un negocio real (por ejemplo los dueños que probarán el prototipo) debe dar su permiso para usar la descripción.
- Aclara que no tiene que escribir "bonito" ni usar términos técnicos; entre más natural, mejor.
- Guarda el mensaje original tal cual lo escribieron: es el `descripcion_inicial` del caso.

## Mensaje para pedirlo (se puede pegar en WhatsApp)

> Hola, ¿me ayudas 5 minutos con un proyecto de la escuela? Imagina un negocio pequeño (una tienda, un consultorio, una escuela,
> una fonda, una estética, un taller… el que quieras, real o inventado) que quiere hacerse una página web con funciones útiles
> (agendar citas, llevar ventas, controlar productos, recibir pedidos…).
>
> Escríbeme como si se lo contaras a alguien: **a qué se dedica, cómo trabaja hoy, qué le gustaría poder hacer con su página y
> cuánto podría invertir en pesos.** No hace falta usar términos técnicos ni que quede perfecto. Si puedes, hazlo con 2 o 3
> negocios distintos. Por favor, sin nombres ni teléfonos de personas reales. ¡Gracias!

## Hoja que llena cada persona (opcional, si prefieren formato)

| Campo | Qué escribir |
|---|---|
| Giro | A qué se dedica el negocio |
| Descripción | 3 a 5 líneas, con sus palabras (esto es lo que el dueño le diría al asistente al empezar) |
| Presupuesto | Cuánto podría invertir, en pesos |
| Si le preguntan… | Datos que daría solo si se los preguntan (cuántos clientes al día, si vende productos, qué le urge más) |
| ¿Pediría algo raro? | Algo que quizá no exista en una página (opcional) |

## Qué hace el equipo con cada caso

1. **Etiquetado doble y ciego.** Dos integrantes que **no hayan visto** cómo se espera que quede el caso deciden por separado qué
   módulos le corresponden (sin M01 a M03, con las dependencias). Para los casos redactados por el equipo, los etiquetadores
   recomendados son Gustavo y Jesús; Carlos coordina y concilia los desacuerdos.

   ```bash
   python -m eval.etiquetado plantilla gustavo     # hoja en blanco: eval/etiquetas/gustavo.json
   python -m eval.etiquetado plantilla jesus
   python -m eval.etiquetado acuerdo gustavo jesus # casos idénticos, Jaccard y kappa; lista los desacuerdos
   ```

   La hoja en blanco no incluye lo esperado para no sesgar. Si se agregan casos nuevos, se vuelve a generar la hoja:
   **no pisa lo que ya llenaste**, solo agrega los casos que faltan.

   Los casos externos pendientes aparecen en la hoja con un campo extra, `fuera_catalogo`: ponlo en `true` si lo que la
   persona pide (por ejemplo, un buscador por año y modelo o facturas del SAT) **no existe** en el catálogo, y en `false`
   si sí existe. Si queda en `null`, nadie lo decidió.
2. **Conciliar** los desacuerdos entre los dos etiquetadores y dejar anotado cuál fue el criterio.
3. **Crear el caso** con los módulos acordados. El texto original de cada persona vive en `eval/fuentes_externas/` y
   **nunca se borra** (es la evidencia de quién lo redactó y con qué palabras). `--desde` toma de ahí el id, el origen, el
   giro, el mensaje, el presupuesto y los datos extra; tú pones lo que acordó el etiquetado (valida que los módulos
   existan, que no se listen los base y que quepan en el presupuesto):

   ```bash
   python -m eval.nuevo_caso --desde externo-01 --esperados M04 --fuera-catalogo
   python -m eval.nuevo_caso --desde externo-05 --sin-modulos --excede     # el etiquetado acordó que no corresponde ningún módulo
   ```

   Sin fuente, se puede crear a mano:

   ```bash
   python -m eval.nuevo_caso --id externo-11 --autor "compañera de un integrante" --giro "ferretería o tienda" \
       --descripcion "Tengo una tienda de abarrotes y quiero mostrar mis productos. Tengo $5,000." \
       --presupuesto 5000 --esperados M08 --hecho "productos|Unos 300 productos"
   ```

   Hasta que se crea con `nuevo_caso`, el caso **no entra a ninguna evaluación**: las fuentes no se cargan como casos.

   Opciones útiles: `--prohibidos`, `--dependencias`, `--fuera-presupuesto`, `--fuera-catalogo`, `--excede`,
   `--vago` (la descripción es vaga y el agente debe preguntar antes de proponer), `--no-revelable "tema|valor"`,
   `--categoria`, `--split dev|reservado` (por defecto `reservado`).

   Si el dueño pide algo que no existe en el catálogo, **ponlo en la descripción inicial** (no solo en `--hecho`):
   el usuario simulado solo cuenta lo que le preguntan.
4. Verificar: `python -m pytest -q tests/test_eval.py` y `python -m eval.run_eval --split reservado --sistema reglas`.

## Qué se reporta en el documento final

Cuántos casos son externos, quién los redactó (sin datos personales), el acuerdo entre etiquetadores y cualquier caso que
se haya corregido después de ver los resultados (debe quedar dicho).
