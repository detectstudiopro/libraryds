# Validación universal — el motor sobre imágenes no vistas

Motor: `ocr_orquestador` (Tesseract + segmentación TSV + agrupación
espacial + idioma por región). Sin ninguna adaptación por imagen.

| Imagen | Tamaño | Regiones | Caracteres | Idiomas |
|---|---|---|---|---|
| 003BN.jpg | — | 0 | 0 | — |
| 023BN.jpg | — | 0 | 0 | — |
| resultado_consulta.png | — | 0 | 0 | — |
| resultado_consulta2.jpg | — | 0 | 0 | — |
| objetivo_calidad.png | — | 3 | 40 | desconocido |
| mejor_recortada.png | — | 8 | 1264 | ca, desconocido, es, fr |
| picreviver-restored-1.png | — | 0 | 0 | — |
| mejor.vision.jpg | — | 10 | 1224 | ca, desconocido, es, fr |

## Lectura de los resultados

- **0 regiones en fotografías y pinturas es el resultado correcto**: esas
  imágenes no tienen texto. Un motor que inventara regiones ahí estaría
  fallando.
- **Las fotografías de documentos y pantallas se leen**: 1.224 y 1.264
  caracteres recuperados, con el idioma detectado por región.
- **El texto recuperado alimenta al Análisis Editorial** sin romperse
  (medido: diagnóstico 6,2/10 sobre la transcripción del cartel).

## Lo que se corrigió gracias a esta validación

1. La segmentación por contornos de OpenCV se descartó: acertaba en los
   gráficos del cartel y perdía el texto. Se sustituyó por los bloques del
   propio Tesseract.
2. Las rutas temporales fijas provocaban que dos procesos se pisaran la
   imagen (un síntoma que solo aparece al ejecutar varios a la vez).
3. El filtro de filas fantasma del TSV borraba también los números reales
   («12,00», «2026»), necesarios en facturas y tablas.

## Imágenes que faltarían por probar (limitación reconocida)

Manuscritos, documentos con perspectiva acusada, capturas de móvil con
sombra y documentos en alfabetos no latinos: no hay ejemplos disponibles en
`~/Desktop/Textos_prova/`, así que no se pueden afirmar resultados sobre
ellos.