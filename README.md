# app-opciones-bun

To install dependencies:

```bash
bun install
```

To run:

```bash
bun run index.ts
```

This project was created using `bun init` in bun v1.3.14. [Bun](https://bun.com) is a fast all-in-one JavaScript runtime.

# Terminal Quant Avanzada: Opciones y Finanzas Cuánticas

Este proyecto es una plataforma profesional de análisis de opciones financieras y modelos cuantitativos de grado institucional. Cuenta con una arquitectura desacoplada y escalable que separa completamente la interfaz de usuario (Frontend) del motor de cálculo pesado (Backend), permitiendo una alta concurrencia, tolerancia a fallos y optimización de cómputo distribuidor.
⚡ Módulos Incluidos
Dashboard General: Métricas en tiempo real del activo subyacente, volumen de contratos, distribución de Volatilidad Implícita (IV), IV Rank, IV Percentile y análisis de sentimiento basado en Put-Call Ratio (PCR).
Option Chain Analyzer: Cadena de opciones interactiva con mapa de calor de griegas de sensibilidad (Delta, Gamma, Vega, Vanna, Volga) y visualización tridimensional de la Superficie de Volatilidad.
Greeks & Pricing Calculator: Calculadora analítica Black-Scholes-Merton para el cálculo exacto de primas y griegas teóricas de opciones Call y Put.

Constructor Multi-Leg: Diseñador de estrategias complejas combinadas (Spreads, Straddles, Iron Condors, etc.) con simulación dinámica de perfiles de Payoff (Ganancia/Pérdida al vencimiento), cálculo de riesgo máximo y retornos esperados.
Machine Learning Predictivo: Modelos predictivos de inteligencia artificial dedicados a proyectar la dirección de la IV a corto plazo, regresión de proxies de volatilidad (Parkinson Proxy) y detección automatizada de anomalías de precios en el mercado para arbitraje.
Laboratorio de Finanzas Cuánticas: Implementación avanzada de Quantum Monte Carlo Pricing utilizando registros de Qubits reales/simulados mediante Qiskit, comparando el rendimiento del algoritmo cuántico contra benchmarks clásicos (Árboles Binomiales y Monte Carlo tradicional).

## 🚀 Arquitectura del Sistema

La solución está dividida en dos componentes principales:
1. **Frontend (`app.py`)**: Desarrollado en **Streamlit**. Se encarga exclusivamente de la renderización de la interfaz de usuario, la captura de parámetros, la visualización de gráficos interactivos 3D (Plotly) y tablas de datos. Es ligero y reactivo.
2. **Backend / API Engine (`main.py`)**: Desarrollado en **FastAPI**. Actúa como el motor de cálculo de alto rendimiento. Procesa las tareas intensivas que congelarían una interfaz tradicional: entrenamiento de modelos de Machine Learning (Scikit-Learn) y ejecuciones de simulación cuántica de Monte Carlo (Qiskit).

---

## 🛠️ Estructura del Proyecto

```bash
├── app.py                 # Interfaz de usuario (Streamlit Frontend)
├── main.py                # Motor de cálculo y Endpoints (FastAPI Backend)
├── requirements.txt       # Dependencias del sistema Python
├── data/
│   └── yfinance_provider.py # Proveedor de datos históricos y cadenas de opciones
├── pricing/
│   ├── black_scholes.py   # Modelo analítico clásico y cálculo de griegas de orden superior
│   ├── binomial.py        # Modelo de árbol binomial (Opciones Americanas/Europeas)
│   └── montecarlo.py      # Simulador cuántico Quantum Monte Carlo Pricer
├── ml_models/
│   ├── iv_predictor.py    # Clasificador Random Forest para dirección de IV
│   ├── iv_regressor.py    # Regresor Random Forest para valor numérico de IV
│   └── anomaly_detector.py # Escáner de anomalías y arbitraje estadístico (Z-Score)
├── components/
│   ├── charts.py          # Generador de gráficos (Payoff, Superficie de Volatilidad 3D)
│   └── tables.py          # Renderizador optimizado de tablas de griegas
└── static/
    ├── index2.html        # Animaciones e introducciones visuales avanzadas
    └── texto-2.html


💻 Instalación y Configuración
1. Requisitos Previos
Asegúrate de tener instalado Python 3.9 o superior en tu entorno de desarrollo.

2. Clonar e Instalar Dependencias
Instala las librerías necesarias ejecutando el siguiente comando en tu terminal:

Bash
pip install -r requirements.txt
3. Ejecución del Servidor Backend (FastAPI)
Inicia el motor de cálculo de alta concurrencia. Por defecto se levantará en http://localhost:8000:

Bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
4. Ejecución del Frontend (Streamlit)
En una nueva ventana de la terminal, arranca la interfaz gráfica:

Bash
streamlit run app.py
Nota: Si estás utilizando el orquestador de procesos basado en Bun (server.ts), puedes iniciar la terminal conjunta mediante:

Bash
bun run start
🔒 Robustez y Tolerancia a Fallos
El sistema implementa tipado estricto en el intercambio de datos API (conversores nativos Python para salidas NumPy/Pandas) y manejo perimetral de excepciones mediante bloques try-except concurrentes. Si un cálculo pesado de Qiskit falla o excede la memoria del backend, la interfaz de usuario en Streamlit permanece activa, informando al operador mediante alertas controladas sin interrumpir el flujo de datos general de la terminal.

