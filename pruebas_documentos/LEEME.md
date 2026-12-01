# Documento de referencia para pruebas

`DetectStudio_documento_prueba_20_paginas.docx` — documento SINTÉTICO creado
expresamente para evaluar los motores de LibraryDS. Contiene, a propósito:

- 20 capítulos con encabezados (para probar anclas y segmentación).
- 11 909 caracteres y 1 872 palabras.
- 6 palabras duplicadas consecutivas, incluidos DOS «extraño extraño».
- 6 frases repetidas (10 apariciones cada una).
- errores ortográficos y de puntuación, diálogos con raya, repeticiones,
  nombres propios recurrentes (Clara, Andrea) y construcciones temporales.

## Uso
Lo usa `backend/pruebas_auditoria_v2515.py` (auditoría v2.6.0). Si el fichero
está presente, las pruebas se ejecutan sobre él; si no, se usa un texto
sintético equivalente incrustado en la prueba.

## Protección
El fichero está en modo solo lectura (chmod 444) para que ninguna prueba pueda
modificarlo por accidente. **No lo edites**: sirve precisamente para detectar
inserciones, pérdidas y duplicaciones de texto. Si necesitas una variante, crea
otro fichero y apunta a él desde la prueba.
