"""Evaluación de ModuLab (dueño: Carlos): casos, usuario simulado, corrida, métricas y líneas base.

    python -m eval.run_eval --split dev                 # casos de desarrollo con el modelo de .env
    python -m eval.run_eval --split reservado           # evaluación final (prompts congelados)
    python -m eval.run_eval --split seguridad           # los 10 casos de seguridad
    python -m eval.run_eval --sistema reglas            # línea base A (sin modelo)
    python -m eval.run_eval --sistema prompt_unico      # línea base B
    python -m eval.run_eval --sistema oraculo           # techo: prompt único con el perfil completo
"""
