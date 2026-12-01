# Comparativa de motores — IMG_2885.png

Motor: Tesseract 5.5.3 · RapidOCR (no disponible en este equipo) ·
NVIDIA Step 5 Preview (visión) · OpenCV (enderezado).
Imagen: 5712 × 4284 px, cuatro bloques lingüísticos, mapa, señalización.

## Medidas reales

| Motor | Caracteres | Regiones | Tiempo | Comentario |
|---|---|---|---|---|
| Tesseract 5.5.3 solo (local) | 4.014 | 7 | ~45 s | catalán correcto; pierde puntuación y alguna tilde |
| Tesseract TSV + agrupación en columnas | 5.215 | 7 | ~44 s | separa los cuatro idiomas; mantiene trazabilidad |
| RapidOCR | 5.298 | más regiones | no medible aquí | según medición anterior: más regiones, catalán peor |
| NVIDIA Step 5 Preview (visión) | 5.215 (mismo documento, todas las regiones releídas) | 7 | 1.627 s | corrige el catalán y la señalización |
| Tesseract + IA por franjas (proceso completo) | 5.215 + 4.165 + 1.481 | 7 | ~45 min | el más completo |

## Conclusiones

1. **Tesseract lee mejor el catalán** que RapidOCR en esta imagen; RapidOCR
   detecta más regiones. La segmentación por bloques del propio Tesseract
   (TSV nivel 5) es la más fiable de las probadas: da regiones de texto reales,
   no recortes de gráficos.
2. **La visión multimodal corrige lo que ninguno de los dos lee bien**:
   «hàbils» (Tesseract: «habils»), «Sant Miquel d'Olèrdola» (Tesseract:
   «d'Olèrdola —. (Ofirgolay»), «Perfectament» etc.
3. **La fragmentación de RapidOCR** se resuelve igual que la de Tesseract: por
   agrupación espacial (líneas → trozos por huecos → párrafos), no por motor.
4. **El resultado combinado es superior a cada motor por separado**: el
   documento final usa la lectura de visión donde existe y la local donde no.

## Cómo se decide qué motor se usa (reglas generales)

- Si RapidOCR está instalado: sus cuadros son la segmentación.
- Si no: bloques de Tesseract TSV.
- Regiones sin texto o con confianza < 50 %: se marcan **dudosas**, nunca se
  inventan.
- Regiones en orden de lectura (hasta 7): pasan por la capa de visión.
- Región más ancha de ~1,3 MB o 2.600 px: se divide en franjas con reintentos.
- Un fallo de red (504) degrada a la lectura local: el documento nunca se cae.
