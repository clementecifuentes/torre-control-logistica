# Torre de control logística 🚚

Análisis de performance de entregas sobre **~95.000 pedidos reales** de e-commerce
(dataset público de Olist, Brasil 2017-2018): entregas a tiempo, descomposición
del lead time por etapa, performance regional y calibración de la promesa de entrega.

**Stack:** Python · Pandas · Matplotlib

---

## Resultados

- El nivel de servicio promedio fue de 91,8% de entregas a tiempo, pero con
  caídas fuertes: en marzo de 2018 se tocó un piso de 79%, justo después del
  pico de demanda navideño, con el correo saturado.
- El tránsito del correo se lleva ~70% del tiempo total de entrega (entre 8 y
  13 días según el mes). La preparación del vendedor aporta unos 3 días y la
  aprobación del pago menos de medio día. Conclusión práctica: cualquier mejora
  de servicio pasa por el carrier, no por apurar a los vendedores.
- La brecha regional es enorme. São Paulo recibe en 8,8 días promedio y Bahía
  espera 19,4, más del doble. El nordeste es la zona crítica.
- Las promesas de entrega están infladas: se prometen ~24 días y se entrega
  en ~12. Hay margen para comunicar fechas más agresivas sin romper el
  cumplimiento, que es una palanca comercial interesante.

## Visualizaciones

### Nivel de servicio
![Entregas a tiempo por mes](figures/01_entregas_a_tiempo.png)

### ¿Dónde se va el tiempo? Lead time por etapa
![Lead time promedio por etapa](figures/02_lead_time_etapas.png)

### Brecha regional
![Tiempo de entrega promedio por estado](figures/03_tiempo_por_estado.png)

### Calibración de la promesa
![Promesa de entrega vs entrega real](figures/04_promesa_vs_real.png)

## Fuente de datos

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
(licencia CC BY-NC-SA 4.0) — ~100.000 pedidos reales anonimizados con
timestamps completos del ciclo de entrega: compra, aprobación del pago,
despacho al correo, entrega al cliente y fecha prometida.

## Reproducir el análisis

```bash
pip install -r requirements.txt

# 1. Descargar los datos (~42 MB)
python src/download_data.py

# 2. Generar las figuras
python src/analysis.py
```

## Estructura

```
├── src/
│   ├── download_data.py     # descarga de los 4 datasets necesarios
│   └── analysis.py          # KPIs logísticos y visualizaciones
├── figures/                 # gráficos generados (PNG)
├── data/                    # datos crudos (no versionados)
└── requirements.txt
```

## Notas metodológicas

- Solo se analizan pedidos con estado `delivered` y trazabilidad completa de
  timestamps (94.819 de ~100k).
- Ventana de análisis: enero 2017 → agosto 2018 (se excluye el piloto de 2016 y
  el último mes incompleto del dataset).
- "A tiempo" = fecha de entrega real ≤ fecha estimada comunicada al cliente.
- Registros con etapas de duración negativa (correcciones del sistema de origen)
  se excluyen.

---

**Clemente Cifuentes** — Data Analyst ·
[LinkedIn](https://www.linkedin.com/in/clemente-cifuentes/) ·
[Portafolio](https://github.com/clementecifuentes)
