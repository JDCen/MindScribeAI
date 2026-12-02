# Real-Time Meet Transcriber & Hybrid LLM Assistant

Aplicación de escritorio local para capturar audio de Google Meet, transcribirlo
en tiempo real con **Azure Speech Service** y generar respuestas inteligentes
mediante una **arquitectura híbrida de dos capas LLM desacopladas**.

Este `README.md` funciona como contrato de **Spec-Driven Development** para Cursor.

## Current Status

| Component | Status |
|---|---|
| WASAPI loopback capture | Working |
| Azure Speech transcription | Working |
| Azure AI Foundry (Refiner + Expert) | Working |
| Ollama local provider | Implemented, untested |
| Monica AI automation (Playwright) | In progress, not working yet |
| Generic API / MCP / WebSocket providers | Implemented, partially tested |

## Known Issues / Next Steps
- [ ] Refiner receives the Expert system prompt (factory does not pass `role`)
- [ ] Double refinement in `ask_llm`
- [ ] UI updates from Azure SDK threads should use Qt signals
- [ ] Automatic fallback to local provider
- [ ] Validate Ollama end-to-end
- [ ] Fix or drop the Monica provider
- [ ] Check Limit context token in Expert rol 

---

## Tabla de Contenido

1. [Descripción del Proyecto](#1-descripción-del-proyecto)
2. [Objetivos del Proyecto](#2-objetivos-del-proyecto)
3. [Alcance Inicial](#3-alcance-inicial)
4. [Arquitectura Híbrida](#4-arquitectura-híbrida)
5. [Principios de Diseño](#5-principios-de-diseño)
6. [Stack Tecnológico](#6-stack-tecnológico)
7. [Requerimientos del Sistema](#7-requerimientos-del-sistema)
8. [Estructura del Proyecto](#8-estructura-del-proyecto)
9. [Variables de Entorno](#9-variables-de-entorno)
10. [Instalación](#10-instalación)
11. [Ejecución](#11-ejecución)
12. [Captura de Audio](#12-captura-de-audio)
13. [Transcripción con Azure Speech Service](#13-transcripción-con-azure-speech-service)
14. [Capa de Abstracción LLM](#14-capa-de-abstracción-llm)
15. [Proveedor 1: Modelo Local (Ollama)](#15-proveedor-1-modelo-local-ollama)
16. [Proveedor 2: Azure AI Foundry (Refiner + Expert)](#16-proveedor-2-azure-ai-foundry-refiner--expert)
17. [Proveedor 3: Monica AI Automation (Playwright)](#17-proveedor-3-monica-ai-automation-playwright)
18. [Proveedor 4: Generic API](#18-proveedor-4-generic-api)
19. [Proveedor 5: MCP](#19-proveedor-5-mcp)
20. [Proveedor 6: Custom Protocol](#20-proveedor-6-custom-protocol)
21. [Orquestador Híbrido LLM](#21-orquestador-híbrido-llm)
22. [Integración con la UI](#22-integración-con-la-ui)
23. [Flujo de Uso](#23-flujo-de-uso)
24. [Manejo de Errores](#24-manejo-de-errores)
25. [Privacidad y Seguridad](#25-privacidad-y-seguridad)
26. [Pruebas](#26-pruebas)
27. [Roadmap](#27-roadmap)
28. [Prompts Sugeridos para Cursor](#28-prompts-sugeridos-para-cursor)
29. [Criterios de Aceptación](#29-criterios-de-aceptación)

---

# 1. Descripción del Proyecto

**Real-Time Meet Transcriber & Hybrid LLM Assistant** es una aplicación local
de escritorio que:

- Captura el audio de Google Meet via loopback WASAPI.
- Transcribe en tiempo real con **Azure Speech Service**.
- Procesa la transcripción en dos capas LLM desacopladas:
  - **Capa Refiner:** Limpia, resume y reduce el ruido del texto transcrito.
  - **Capa Expert:** Responde preguntas usando el contexto refinado.
- Permite cambiar cualquier capa de proveedor sin tocar la lógica central.

### Proveedores disponibles (intercambiables):

| Rol | Proveedor actual | Alternativas futuras |
|---|---|---|
| **Refiner** | Azure AI Foundry (Student) | Ollama local, Groq, Generic API |
| **Expert** | Azure AI Foundry (Student) | Monica Automation, Ollama, Groq |
| **Fallback** | Modelo local Ollama | Cualquier proveedor registrado |

---

# 2. Objetivos del Proyecto

## 2.1 Objetivos Funcionales

- Capturar audio del sistema usando loopback WASAPI.
- Transcribir en tiempo real con Azure Speech Service.
- Mostrar transcripción parcial y final en la UI.
- Seleccionar fragmentos del texto transcrito.
- Enviar el fragmento al **Refiner** para limpiarlo.
- Enviar el texto refinado + pregunta al **Expert** para responder.
- Mostrar la respuesta en la UI.
- Cambiar Refiner y Expert de forma independiente desde `.env` o la UI.

## 2.2 Objetivos Técnicos

- Usar una interfaz común `LLMProvider` para todos los proveedores.
- Implementar un `HybridLLMOrchestrator` con roles `refiner` y `expert`.
- Usar una `LLMProviderFactory` para crear instancias por nombre.
- Mantener la UI completamente separada de la lógica LLM.
- Permitir agregar nuevos proveedores sin modificar el orquestador ni la UI.
- Soportar modo **single-provider** (un solo LLM hace todo) y modo **hybrid**
  (refiner + expert separados).

## 2.3 Objetivos de Privacidad

- No almacenar audio en disco por defecto.
- Procesar buffers de audio en memoria.
- Documentar qué datos salen del equipo según el proveedor activo.
- Mantener credenciales fuera del repositorio.

---

# 3. Alcance Inicial

## Incluido en la primera versión

- Aplicación de escritorio en Python con PyQt6.
- Captura de audio WASAPI loopback en Windows.
- Transcripción en tiempo real con Azure Speech Service.
- Orquestador híbrido con roles Refiner y Expert.
- Provider: Azure AI Foundry (Refiner y Expert).
- Provider: Monica AI Automation con Playwright (bajo costo).
- Provider: Modelo local con Ollama (fallback y alternativa gratuita, opcional). 
- Provider: Generic API (compatible OpenAI).
- Provider: MCP simplificado.
- Provider: Custom Protocol WebSocket.
- Pruebas unitarias para factory y orquestador.

## No incluido inicialmente

- Grabación persistente de audio.
- Diarización de hablantes.
- Autenticación de usuarios.
- Base de datos persistente.
- Integración directa con Google Meet API.
- Empaquetado con instalador Windows.

---

# 4. Arquitectura Híbrida

La arquitectura sigue separación por capas con un orquestador de dos roles.

````text
+------------------------------------------------------------------+
|                         User Interface (PyQt6)                   |
|  - Audio selector   - Transcript panel   - Context panel         |
|  - Question input   - Response panel     - Provider selectors    |
+-----------------------------+------------------------------------+
                              |
                              v
+------------------------------------------------------------------+
|                   HybridLLMOrchestrator                          |
|                                                                  |
|  refiner: LLMProvider  ──►  Limpia transcripción bruta           |
|  expert:  LLMProvider  ──►  Responde con contexto refinado       |
|                                                                  |
|  Modo single: refiner == expert (un solo provider hace todo)     |
|  Modo hybrid: refiner != expert (dos providers especializados)   |
+-----------------------------+------------------------------------+
                              |
                              v
+------------------------------------------------------------------+
|                    LLMProvider Interface (base.py)               |
|  generate(prompt, context, options) -> str                       |
|  stream(prompt, context, options) -> AsyncIterator[str]          |
+-----------------------------+------------------------------------+
                              |
          ┌───────────────────┼───────────────────┐
          v                   v                   v
+------------------+ +------------------+ +------------------+
| AzureFoundry     | | LocalLLM         | | MonicaAutomation |
| Provider         | | Provider         | | Provider         |
| (Refiner/Expert) | | (Ollama fallback) | | (Playwright)     |
+------------------+ +------------------+ +------------------+
          |                   |                   |
+------------------+ +------------------+ +------------------+
| GenericAPI       | | MCPProvider      | | CustomProtocol   |
| Provider         | | (HTTP/stdio)     | | Provider (WS)    |
+------------------+ +------------------+ +------------------+
````

### Flujo de datos completo:

````text
[Audio WASAPI] 
    → [Azure Speech Service] 
    → [Texto bruto con ruido]
    → [Refiner Provider] → [Texto limpio y resumido]
    → [Expert Provider]  → [Respuesta final]
    → [UI: Panel de respuesta]
````

---

# 5. Principios de Diseño

## 5.1 Bajo Acoplamiento

La UI y el orquestador nunca llaman directamente a un proveedor concreto.

Incorrecto:
````python
response = await azure_foundry_client.complete(prompt)
````

Correcto:
````python
response = await llm_provider.generate(prompt, context)
````

## 5.2 Roles Intercambiables

El `HybridLLMOrchestrator` recibe dos instancias de `LLMProvider`.
Cambiar el proveedor del rol `refiner` o `expert` no requiere modificar
el orquestador ni la UI.

````python
# Hoy: Azure como refiner, Monica como expert
orchestrator = HybridLLMOrchestrator(
    refiner=AzureFoundryLLMProvider(config),
    expert=MonicaAutomationProvider(config)
)

# Mañana: Local como refiner, Azure como expert
orchestrator = HybridLLMOrchestrator(
    refiner=LocalLLMProvider(config),
    expert=AzureFoundryLLMProvider(config)
)

# Pasado mañana: Un solo provider para todo
orchestrator = HybridLLMOrchestrator(
    refiner=LocalLLMProvider(config),
    expert=LocalLLMProvider(config)
)
````

## 5.3 Open/Closed Principle

Agregar un nuevo proveedor requiere solo:
1. Crear `src/llm/nuevo_provider.py` que herede de `LLMProvider`.
2. Registrarlo en `factory.py`.
3. Añadir sus variables en `.env.example`.

No se modifica el orquestador, la UI ni ningún otro provider.

## 5.4 Configuración Externa

Los roles se configuran desde `.env`:
````env
LLM_REFINER_PROVIDER=azure_foundry
LLM_EXPERT_PROVIDER=azure_foundry
````

O desde la UI en tiempo de ejecución.

## 5.5 Modo Degradado

Si el Expert falla, el sistema puede usar el Refiner como fallback.
Si ambos fallan, el sistema usa el provider local (Ollama).

## 5.6 Separación de capas (invariante)

| Capa | Ruta | Puede importar de |
|---|---|---|
| UI | `src/ui/` | `src/services/`, tipos de `src/config.py` |
| Servicios | `src/services/` | `src/audio/`, `src/transcription/`, `src/llm/` (interfaces y factory) |
| LLM | `src/llm/` | SDKs externos; **sin** PyQt6 |
| Infraestructura | `src/audio/`, `src/transcription/` | librerías de audio/Azure; **sin** UI ni providers concretos en UI |

Reglas obligatorias:

- `src/ui/` **nunca** importa `src/llm/*_provider.py` ni SDKs (`openai`, `playwright`, etc.).
- La UI recibe servicios inyectados (`TranscriptionService`, `HybridLLMOrchestrator`, `LLMProviderFactory`).
- Configuración global en `src/config.py` (`AppConfig`); configuración solo LLM en `src/llm/config.py` (`LLMConfig`).
- Imports absolutos desde el paquete raíz: `from src.llm.factory import LLMProviderFactory`.
- Logging con el módulo `logging` según `AppConfig.log_level`; evitar `print()` en código de producción.
- Type hints en todas las interfaces públicas; modelos Pydantic v2 para `AppConfig` y `LLMConfig`.

---

# 6. Stack Tecnológico

## Lenguaje Principal
- Python 3.11+ (probado con 3.11.15 en Windows)
- Gestor de entorno recomendado: [uv](https://github.com/astral-sh/uv) 0.11.x

## UI
- PyQt6
- qasync (integración asyncio + PyQt6)

## Audio
- soundcard (WASAPI loopback)
- pyaudio (opcional)

## Transcripción
- Azure Speech Service
- SDK: `azure-cognitiveservices-speech`

## LLM Providers
- **Azure AI Foundry:** `openai` SDK con endpoint Azure
- **Ollama:** HTTP local via `httpx`
- **Monica AI Automation:** `playwright` (headless Chromium)
- **Generic API:** `httpx` compatible OpenAI
- **MCP:** `httpx` HTTP simplificado
- **WebSocket:** `websockets`

## Configuración
- `python-dotenv`
- `pydantic`

## Testing
- `pytest`
- `pytest-asyncio`
- `respx` para mock HTTP

---

# 7. Requerimientos del Sistema

## Sistema Operativo
- Windows 10 o Windows 11 (recomendado para WASAPI loopback).

## Python
- Python 3.11 o superior (3.11.15 verificado en el entorno de desarrollo).

## Hardware mínimo
- CPU Intel i5 o AMD Ryzen 5.
- 8 GB RAM.
- SSD.
- Conexión a internet para Azure Speech Service y Azure AI Foundry.

## Hardware recomendado
- CPU Intel i7 / Ryzen 7.
- 16 GB RAM.
- GPU NVIDIA 4 GB VRAM si se usa modelo local.
- SSD NVMe.

## Para modelos locales (Ollama)

| Modelo | RAM mínima | Recomendado |
|---|---:|---:|
| Qwen 2.5 0.5B | 4 GB | 8 GB |
| Qwen 2.5 1.5B | 8 GB | 16 GB |
| Llama 3.2 1B | 8 GB | 16 GB |
| Llama 3.2 3B | 12 GB | 16 GB + GPU |
| Phi-3.5 Mini | 8 GB | 16 GB |

---

# 8. Estructura del Proyecto

````text
SpeechtoTextAIApp/          # <project-root> — nombre de carpeta local
│
├── README.md
├── plan.md                 # guía paso a paso de implementación (opcional)
├── requirements.txt        # fuente de verdad de dependencias
├── .env.example
├── .gitignore
│
├── src/
│   ├── __init__.py         # necesario para python -m src.main
│   ├── main.py
│   ├── config.py           # AppConfig global (env → Pydantic)
│   │
│   ├── audio/
│   │   ├── __init__.py
│   │   ├── audio_capture.py          # Interfaz base AudioCapture
│   │   ├── devices.py                # Listado de dispositivos
│   │   └── wasapi_loopback_capture.py
│   │
│   ├── transcription/
│   │   ├── __init__.py
│   │   ├── base.py                   # Interfaz base Transcriber
│   │   ├── azure_speech_transcriber.py
│   │   └── transcription_service.py
│   │
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── base.py                   # Interfaz LLMProvider
│   │   ├── config.py                 # LLMConfig (Pydantic)
│   │   ├── factory.py                # LLMProviderFactory
│   │   ├── local_provider.py         # Ollama
│   │   ├── azure_foundry_provider.py # Azure AI Foundry (Refiner y Expert)
│   │   ├── monica_automation_provider.py  # Playwright headless
│   │   ├── generic_api_provider.py   # Compatible OpenAI
│   │   ├── mcp_provider.py           # MCP HTTP
│   │   └── custom_protocol_provider.py   # WebSocket
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── hybrid_llm_orchestrator.py  # Orquestador Refiner + Expert
│   │   ├── meeting_context_service.py  # Buffer de transcripción
│   │   └── settings_service.py
│   │
│   └── ui/
│       ├── __init__.py
│       ├── main_window.py
│       └── widgets.py
│
└── tests/
    ├── __init__.py
    ├── conftest.py             # FakeLLMProvider y fixtures comunes
    ├── test_llm_factory.py
    ├── test_local_provider.py
    ├── test_azure_foundry_provider.py
    ├── test_monica_automation_provider.py
    ├── test_generic_api_provider.py
    └── test_hybrid_orchestrator.py
````

La UI (`src/ui/`) solo depende de `src/services/` y tipos de configuración; los proveedores LLM concretos viven en `src/llm/` y se instancian vía factory desde `src/main.py` o servicios, nunca desde widgets.

---

# 9. Variables de Entorno

## `.env.example`

````env
# =========================================================
# APPLICATION
# =========================================================

APP_ENV=development
LOG_LEVEL=INFO

# =========================================================
# AZURE SPEECH SERVICE
# Transcripción en tiempo real
# =========================================================

AZURE_SPEECH_KEY=your_azure_speech_key
AZURE_SPEECH_REGION=eastus
AZURE_SPEECH_LANGUAGE=es-CO

# =========================================================
# ORQUESTADOR HÍBRIDO
#
# LLM_REFINER_PROVIDER: limpia y resume la transcripción bruta
# LLM_EXPERT_PROVIDER:  responde preguntas con el contexto refinado
#
# Opciones para cada rol:
#   azure_foundry       → Azure AI Foundry (recomendado con créditos Student)
#   local               → Ollama local (gratis, sin internet)
#   monica_automation   → Monica AI Starter vía Playwright (gratis, frágil)
#   generic_api         → Cualquier API compatible OpenAI
#   mcp                 → Servidor MCP local
#   custom_protocol     → WebSocket personalizado
#
# Modo single (un solo provider para todo):
#   LLM_REFINER_PROVIDER=local
#   LLM_EXPERT_PROVIDER=local
#
# Modo hybrid (recomendado):
#   LLM_REFINER_PROVIDER=azure_foundry
#   LLM_EXPERT_PROVIDER=azure_foundry
# =========================================================

LLM_REFINER_PROVIDER=azure_foundry
LLM_EXPERT_PROVIDER=azure_foundry

# =========================================================
# AZURE AI FOUNDRY
# Usar con créditos Azure Student
# Sirve tanto de Refiner como de Expert
# =========================================================

AZURE_AI_FOUNDRY_ENDPOINT=https://your-resource.services.ai.azure.com/
AZURE_AI_FOUNDRY_KEY=your_azure_student_key
AZURE_AI_FOUNDRY_REFINER_MODEL=gpt-4o-mini
AZURE_AI_FOUNDRY_EXPERT_MODEL=gpt-4o-mini
AZURE_AI_FOUNDRY_API_VERSION=2024-02-15-preview

# =========================================================
# LOCAL LLM (Ollama)
# Fallback gratuito sin internet
# =========================================================

LOCAL_LLM_BASE_URL=http://localhost:11434
LOCAL_LLM_MODEL=qwen2.5:1.5b

# =========================================================
# MONICA AI AUTOMATION (Playwright)
# Usa la cuenta Monica Starter sin costo de API
# ADVERTENCIA: Frágil. Usar como alternativa temporal.
# Primera ejecución: cambiar MONICA_HEADLESS=false para loguearte
# =========================================================

MONICA_BOT_URL=https://monica.im/home/chat/test/aq7SGxOR
MONICA_USER_DATA_DIR=./web_session
MONICA_HEADLESS=true

# =========================================================
# GENERIC API
# Compatible con OpenAI, Groq, Mistral, Perplexity, etc.
# =========================================================

GENERIC_API_URL=https://api.provider.com/v1/chat/completions
GENERIC_API_KEY=your_generic_api_key
GENERIC_API_MODEL=fast-model

# =========================================================
# MCP
# =========================================================

MCP_SERVER_URL=http://localhost:8765
MCP_TOOL_NAME=meeting_assistant

# =========================================================
# CUSTOM PROTOCOL (WebSocket)
# =========================================================

CUSTOM_PROTOCOL_URL=ws://localhost:9001/llm
CUSTOM_PROTOCOL_TOKEN=internal_token
````

---

# 10. Instalación

## 10.1 Clonar repositorio

````bash
git clone https://github.com/your-user/SpeechtoTextAIApp.git
cd SpeechtoTextAIApp
````

## 10.2 Crear entorno virtual

**Opción A — uv (recomendada)**

````powershell
uv venv .venv --python 3.11
.\.venv\Scripts\activate
````

**Opción B — venv estándar**

````powershell
python3.11 -m venv .venv
.\.venv\Scripts\activate
python -m ensurepip --upgrade
````

Linux/macOS (cualquiera de las opciones anteriores, adaptando rutas):

````bash
source .venv/bin/activate
````

## 10.3 Instalar dependencias

Con **uv** (recomendado; el entorno `.venv` puede no incluir `pip`):

````powershell
uv pip install -r requirements.txt
````

Con **pip** clásico (tras `ensurepip` si hace falta):

````bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
````

> **Nota:** `uv` es herramienta de gestión de entornos, no dependencia runtime de la app. Puede omitirse de `requirements.txt` en despliegues o moverse a `requirements-dev.txt`.

## 10.4 `requirements.txt`

Fuente de verdad: el archivo [`requirements.txt`](requirements.txt) en la raíz del proyecto.
Versiones alineadas con Python 3.11:

````text
# UI
PyQt6==6.11.0
PyQt6-Qt6==6.11.1
PyQt6_sip==13.11.1
qasync==0.28.0

# Config
python-dotenv==1.2.2
pydantic==2.7.4

# Audio
soundcard==0.4.2
pyaudio==0.2.14

# Transcripción (≥1.48.2 evita fallos CRL en Windows)
azure-cognitiveservices-speech>=1.48.2

# LLM / HTTP
httpx==0.27.2
openai==1.30.5
websockets==12.0
playwright==1.44.0

# Utilidades
requests==2.32.3

# Testing (o requirements-dev.txt en producción)
pytest==8.2.2
pytest-asyncio==0.23.7
respx==0.21.1
````

## 10.5 Instalar Playwright (solo si usas Monica Automation)

````bash
playwright install chromium
````

## 10.6 Primera vez con Monica Automation

Cambiar en `.env`:
````env
MONICA_HEADLESS=false
````

Ejecutar la app una vez, iniciar sesión en Monica en el navegador que abre,
cerrar la app. La sesión queda guardada en `./web_session`.
Cambiar de vuelta a `MONICA_HEADLESS=true`.

---

# 11. Ejecución

## 11.1 Ejecutar aplicación

Desde la raíz del proyecto, use el intérprete del entorno virtual (recomendado en Windows si `activate` falla por ExecutionPolicy):

````powershell
.\.venv\Scripts\python.exe -m src.main
````

Con el venv activado:

````bash
python -m src.main
````

## 11.2 Ejecutar pruebas

````bash
pytest
````

## 11.3 Modo recomendado (Azure Student, costo mínimo)

````env
LLM_REFINER_PROVIDER=azure_foundry
LLM_EXPERT_PROVIDER=azure_foundry
AZURE_AI_FOUNDRY_REFINER_MODEL=gpt-4o-mini
AZURE_AI_FOUNDRY_EXPERT_MODEL=gpt-4o-mini
````

## 11.4 Modo gratuito total (sin internet para LLM)

````env
LLM_REFINER_PROVIDER=local
LLM_EXPERT_PROVIDER=local
LOCAL_LLM_MODEL=qwen2.5:1.5b
````

## 11.5 Modo híbrido con Monica (bajo costo)

````env
LLM_REFINER_PROVIDER=azure_foundry
LLM_EXPERT_PROVIDER=monica_automation
AZURE_AI_FOUNDRY_REFINER_MODEL=gpt-4o-mini
````

---

# 12. Captura de Audio

## 12.1 Interfaz Base

Archivo: `src/audio/audio_capture.py`

````python
from abc import ABC, abstractmethod
from typing import Iterator


class AudioCapture(ABC):
    @abstractmethod
    def start(self) -> None:
        pass

    @abstractmethod
    def stop(self) -> None:
        pass

    @abstractmethod
    def read_chunks(self) -> Iterator[bytes]:
        pass
````

## 12.2 Listado de dispositivos

Archivo: `src/audio/devices.py`

````python
import soundcard as sc


def list_speakers():
    return sc.all_speakers()


def get_default_speaker():
    return sc.default_speaker()
````

## 12.3 Implementación WASAPI Loopback

Archivo: `src/audio/wasapi_loopback_capture.py`

La clase concreta **debe heredar** `AudioCapture` para que `TranscriptionService` pueda intercambiar implementaciones.

````python
import soundcard as sc
from typing import Iterator

from src.audio.audio_capture import AudioCapture


class WasapiLoopbackAudioCapture(AudioCapture):
    def __init__(
        self,
        sample_rate: int = 16000,
        channels: int = 1,
        block_size: int = 1024
    ):
        self.sample_rate = sample_rate
        self.channels = channels
        self.block_size = block_size
        self.running = False
        self.speaker = sc.default_speaker()

    def start(self) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False

    def read_chunks(self) -> Iterator[bytes]:
        self.running = True
        with self.speaker.recorder(
            samplerate=self.sample_rate,
            channels=self.channels
        ) as recorder:
            while self.running:
                data = recorder.record(numframes=self.block_size)
                pcm_data = (data * 32767).astype("int16").tobytes()
                yield pcm_data
````

---

# 13. Transcripción con Azure Speech Service

## 13.1 Interfaz Base

Archivo: `src/transcription/base.py`

````python
from abc import ABC, abstractmethod
from typing import Callable


class Transcriber(ABC):
    @abstractmethod
    def start(self) -> None:
        pass

    @abstractmethod
    def stop(self) -> None:
        pass

    @abstractmethod
    def set_on_partial_result(self, callback: Callable[[str], None]) -> None:
        pass

    @abstractmethod
    def set_on_final_result(self, callback: Callable[[str], None]) -> None:
        pass
````

## 13.2 Implementación Azure Speech

Archivo: `src/transcription/azure_speech_transcriber.py`

La clase concreta **debe heredar** `Transcriber` (misma regla que `AudioCapture` en §12.3).

````python
import azure.cognitiveservices.speech as speechsdk
from typing import Callable, Optional

from src.transcription.base import Transcriber


class AzureSpeechTranscriber(Transcriber):
    def __init__(self, speech_key: str, region: str, language: str = "es-CO"):
        self.on_partial_result: Optional[Callable[[str], None]] = None
        self.on_final_result: Optional[Callable[[str], None]] = None

        speech_config = speechsdk.SpeechConfig(
            subscription=speech_key,
            region=region
        )
        speech_config.speech_recognition_language = language

        audio_format = speechsdk.audio.AudioStreamFormat(
            samples_per_second=16000,
            bits_per_sample=16,
            channels=1
        )
        self.push_stream = speechsdk.audio.PushAudioInputStream(
            stream_format=audio_format
        )
        audio_config = speechsdk.audio.AudioConfig(stream=self.push_stream)
        self.recognizer = speechsdk.SpeechRecognizer(
            speech_config=speech_config,
            audio_config=audio_config
        )
        self.recognizer.recognizing.connect(self._handle_partial)
        self.recognizer.recognized.connect(self._handle_final)

    def _handle_partial(self, evt):
        if evt.result and evt.result.text and self.on_partial_result:
            self.on_partial_result(evt.result.text)

    def _handle_final(self, evt):
        if evt.result and evt.result.text and self.on_final_result:
            self.on_final_result(evt.result.text)

    def write_audio(self, audio_chunk: bytes) -> None:
        self.push_stream.write(audio_chunk)

    def start(self) -> None:
        self.recognizer.start_continuous_recognition()

    def stop(self) -> None:
        self.recognizer.stop_continuous_recognition()
        self.push_stream.close()

    def set_on_partial_result(self, callback: Callable[[str], None]) -> None:
        self.on_partial_result = callback

    def set_on_final_result(self, callback: Callable[[str], None]) -> None:
        self.on_final_result = callback
````

## 13.3 Servicio de Transcripción

Archivo: `src/transcription/transcription_service.py`

````python
import threading


class TranscriptionService:
    def __init__(self, audio_capture, transcriber):
        self.audio_capture = audio_capture
        self.transcriber = transcriber
        self.running = False

    def start(self):
        self.running = True
        self.audio_capture.start()
        self.transcriber.start()
        self.thread = threading.Thread(target=self._audio_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False
        self.audio_capture.stop()
        self.transcriber.stop()

    def _audio_loop(self):
        for chunk in self.audio_capture.read_chunks():
            if not self.running:
                break
            self.transcriber.write_audio(chunk)
````

---

# 14. Capa de Abstracción LLM

## 14.1 Interfaz Común

Archivo: `src/llm/base.py`

````python
from abc import ABC, abstractmethod
from typing import AsyncIterator, Optional, Dict, Any


class LLMProvider(ABC):
    """
    Interfaz común para todos los proveedores LLM.

    Regla fundamental: la UI y el orquestador dependen de esta interfaz,
    nunca de implementaciones concretas.
    """

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> str:
        """Genera una respuesta completa."""
        pass

    async def stream(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> AsyncIterator[str]:
        """
        Streaming de tokens.
        Si el proveedor no soporta streaming, retorna la respuesta completa
        como un único chunk.
        """
        response = await self.generate(prompt, context, options)
        yield response
````

## 14.2 Configuración LLM

Archivo: `src/llm/config.py`

````python
from pydantic import BaseModel
from typing import Optional


class LLMConfig(BaseModel):
    # Roles del orquestador
    refiner_provider: str = "azure_foundry"
    expert_provider: str = "azure_foundry"

    # Local (Ollama)
    local_base_url: Optional[str] = None
    local_model: Optional[str] = None

    # Azure AI Foundry
    azure_ai_foundry_endpoint: Optional[str] = None
    azure_ai_foundry_key: Optional[str] = None
    azure_ai_foundry_refiner_model: Optional[str] = None
    azure_ai_foundry_expert_model: Optional[str] = None
    azure_ai_foundry_api_version: Optional[str] = None

    # Monica AI Automation
    monica_bot_url: Optional[str] = None
    monica_user_data_dir: Optional[str] = None
    monica_headless: bool = True

    # Generic API
    generic_api_url: Optional[str] = None
    generic_api_key: Optional[str] = None
    generic_api_model: Optional[str] = None

    # MCP
    mcp_server_url: Optional[str] = None
    mcp_tool_name: Optional[str] = None

    # Custom Protocol
    custom_protocol_url: Optional[str] = None
    custom_protocol_token: Optional[str] = None
````

## 14.3 Factory de Providers

Archivo: `src/llm/factory.py`

````python
from src.llm.config import LLMConfig
from src.llm.base import LLMProvider
from src.llm.local_provider import LocalLLMProvider
from src.llm.azure_foundry_provider import AzureFoundryLLMProvider
from src.llm.monica_automation_provider import MonicaAutomationProvider
from src.llm.generic_api_provider import GenericAPILLMProvider
from src.llm.mcp_provider import MCPLLMProvider
from src.llm.custom_protocol_provider import CustomProtocolLLMProvider


class LLMProviderFactory:
    @staticmethod
    def create(provider_name: str, config: LLMConfig) -> LLMProvider:
        name = provider_name.lower().strip()

        if name == "local":
            return LocalLLMProvider(config)

        if name == "azure_foundry":
            return AzureFoundryLLMProvider(config)

        if name == "monica_automation":
            return MonicaAutomationProvider(config)

        if name == "generic_api":
            return GenericAPILLMProvider(config)

        if name == "mcp":
            return MCPLLMProvider(config)

        if name == "custom_protocol":
            return CustomProtocolLLMProvider(config)

        raise ValueError(f"Proveedor LLM no soportado: '{provider_name}'")

    @staticmethod
    def create_refiner(config: LLMConfig) -> LLMProvider:
        return LLMProviderFactory.create(config.refiner_provider, config)

    @staticmethod
    def create_expert(config: LLMConfig) -> LLMProvider:
        return LLMProviderFactory.create(config.expert_provider, config)
````

---

# 15. Proveedor 1: Modelo Local (Ollama)

## 15.1 Descripción

Ejecuta modelos localmente. Costo $0. Sin internet. Máxima privacidad.
Ideal como fallback cuando los proveedores cloud no están disponibles.

Modelos recomendados:
- `qwen2.5:0.5b` (muy rápido, poco RAM)
- `qwen2.5:1.5b` (balance velocidad/calidad)
- `llama3.2:1b`
- `phi3.5`

## 15.2 Configuración

````env
LLM_REFINER_PROVIDER=local
LLM_EXPERT_PROVIDER=local
LOCAL_LLM_BASE_URL=http://localhost:11434
LOCAL_LLM_MODEL=qwen2.5:1.5b
````

## 15.3 Instalación de Ollama

````bash
# Descargar desde https://ollama.com
ollama run qwen2.5:1.5b
````

## 15.4 Implementación

Archivo: `src/llm/local_provider.py`

````python
import httpx
from typing import Optional, Dict, Any

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class LocalLLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        self.base_url = config.local_base_url or "http://localhost:11434"
        self.model = config.local_model or "qwen2.5:1.5b"

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> str:
        payload = {
            "model": self.model,
            "prompt": self._build_prompt(prompt, context),
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 200
            }
        }
        if options:
            payload["options"].update(options)

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json=payload
            )
            response.raise_for_status()

        return response.json().get("response", "").strip()

    def _build_prompt(self, prompt: str, context: Optional[str]) -> str:
        return (
            "Eres un asistente de reuniones en tiempo real. "
            "Responde de forma breve, clara y profesional.\n\n"
            f"Contexto:\n{context or ''}\n\n"
            f"Solicitud:\n{prompt}"
        )
````

---

# 16. Proveedor 2: Azure AI Foundry (Refiner + Expert)

## 16.1 Descripción

Proveedor principal recomendado. Usa los créditos de Azure Student.
Funciona tanto como **Refiner** (limpia texto) como **Expert** (responde).

El mismo provider puede cumplir ambos roles con modelos distintos
configurados en `.env`.

## 16.2 Beneficios

- Alta calidad de respuesta con GPT-4o-mini.
- Créditos Azure Student disponibles.
- Integración natural con Azure Speech Service.
- Sin costo de infraestructura local.
- Fácil de reemplazar si cambia el proveedor.

## 16.3 Configuración

````env
LLM_REFINER_PROVIDER=azure_foundry
LLM_EXPERT_PROVIDER=azure_foundry

AZURE_AI_FOUNDRY_ENDPOINT=https://your-resource.services.ai.azure.com/
AZURE_AI_FOUNDRY_KEY=your_azure_student_key
AZURE_AI_FOUNDRY_REFINER_MODEL=gpt-4o-mini
AZURE_AI_FOUNDRY_EXPERT_MODEL=gpt-4o-mini
AZURE_AI_FOUNDRY_API_VERSION=2024-02-15-preview
````

## 16.4 Implementación

Archivo: `src/llm/azure_foundry_provider.py`

````python
from typing import Optional, Dict, Any
from openai import AsyncAzureOpenAI

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class AzureFoundryLLMProvider(LLMProvider):
    """
    Proveedor para Azure AI Foundry.
    Compatible con Azure OpenAI y modelos desplegados en Azure AI Studio.

    Puede usarse como Refiner (limpieza de texto) o como Expert (respuestas).
    El rol se determina por el modelo configurado en LLMConfig.
    """

    REFINER_SYSTEM_PROMPT = (
        "Eres un procesador de texto especializado en reuniones. "
        "Tu única tarea es limpiar y resumir el texto que recibes: "
        "elimina muletillas ('ehm', 'este', 'o sea'), repeticiones, "
        "frases incompletas y ruido. "
        "Devuelve únicamente el texto limpio y resumido, sin comentarios adicionales. "
        "Máximo 3 párrafos cortos."
    )

    EXPERT_SYSTEM_PROMPT = (
        "Eres un asistente experto de reuniones en tiempo real. "
        "Responde de forma concisa, precisa y profesional. "
        "Usa el contexto de la reunión para fundamentar tu respuesta. "
        "No inventes información. Si falta contexto, dilo explícitamente. "
        "Si corresponde, usa bullets o listas cortas."
    )

    def __init__(self, config: LLMConfig, role: str = "expert"):
        """
        role: 'refiner' o 'expert'
        Determina el system prompt y el modelo a usar.
        """
        if not config.azure_ai_foundry_endpoint:
            raise ValueError("AZURE_AI_FOUNDRY_ENDPOINT es requerido")
        if not config.azure_ai_foundry_key:
            raise ValueError("AZURE_AI_FOUNDRY_KEY es requerido")

        self.role = role
        self.model = (
            config.azure_ai_foundry_refiner_model
            if role == "refiner"
            else config.azure_ai_foundry_expert_model
        ) or "gpt-4o-mini"

        self.client = AsyncAzureOpenAI(
            azure_endpoint=config.azure_ai_foundry_endpoint,
            api_key=config.azure_ai_foundry_key,
            api_version=config.azure_ai_foundry_api_version or "2024-02-15-preview"
        )

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> str:
        options = options or {}

        system_prompt = (
            self.REFINER_SYSTEM_PROMPT
            if self.role == "refiner"
            else self.EXPERT_SYSTEM_PROMPT
        )

        user_content = (
            f"Texto a limpiar:\n{context or prompt}"
            if self.role == "refiner"
            else f"Contexto de la reunión:\n{context or ''}\n\nSolicitud:\n{prompt}"
        )

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content}
            ],
            temperature=options.get("temperature", 0.2 if self.role == "refiner" else 0.4),
            max_tokens=options.get("max_tokens", 300 if self.role == "refiner" else 200)
        )

        return response.choices[0].message.content.strip()
````

---

# 17. Proveedor 3: Monica AI Automation (Playwright)

## 17.1 Descripción

Permite usar la cuenta **Monica AI Starter** sin costo de API mediante
automatización del navegador con Playwright.

**Cuándo usarlo:**
- Como Expert cuando los créditos Azure Student se agotan.
- Como alternativa de bajo costo para respuestas no urgentes.

**Cuándo NO usarlo:**
- Como Refiner (es demasiado lento para limpiar texto en tiempo real).
- En entornos de producción críticos (es frágil por naturaleza).

## 17.2 Advertencias

| Riesgo | Descripción |
|---|---|
| **Fragilidad** | Si Monica cambia su HTML, los selectores se rompen |
| **Velocidad** | 5-15 segundos por respuesta (vs 1-3s de API) |
| **Sesiones** | La sesión puede caducar y requerir re-login manual |
| **CAPTCHAs** | Monica puede bloquear si detecta automatización |
| **Términos de uso** | Verificar que la automatización no viola los ToS de Monica |

## 17.3 Configuración

````env
LLM_EXPERT_PROVIDER=monica_automation

MONICA_BOT_URL=https://monica.im/home/chat/test/aq7SGxOR
MONICA_USER_DATA_DIR=./web_session
MONICA_HEADLESS=true
````

## 17.4 Implementación

Archivo: `src/llm/monica_automation_provider.py`

````python
import asyncio
from typing import Optional, Dict, Any

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class MonicaAutomationProvider(LLMProvider):
    """
    Proveedor que usa Playwright para interactuar con Monica AI Starter.

    Ventaja: Usa la suscripción Starter sin costo de API.
    Desventaja: Frágil, lento y dependiente del HTML de Monica.

    IMPORTANTE: Este provider es intercambiable. Si Monica AI lanza
    una API oficial o si decides migrar a otro proveedor, simplemente
    cambia LLM_EXPERT_PROVIDER en .env sin tocar el orquestador.

    Primera ejecución:
        1. Cambiar MONICA_HEADLESS=false en .env
        2. Ejecutar la app
        3. Iniciar sesión en Monica manualmente
        4. Cerrar la app
        5. Cambiar MONICA_HEADLESS=true
        La sesión queda guardada en MONICA_USER_DATA_DIR
    """

    # Selectores CSS de Monica AI (actualizar si Monica cambia su UI)
    CHAT_INPUT_SELECTOR = "textarea"
    RESPONSE_SELECTOR = ".chat-message-content"
    SEND_BUTTON_SELECTOR = "button[type='submit']"

    def __init__(self, config: LLMConfig):
        self.bot_url = config.monica_bot_url or "https://monica.im/home/chat/test/aq7SGxOR"
        self.user_data_dir = config.monica_user_data_dir or "./web_session"
        self.headless = config.monica_headless
        self._playwright = None
        self._browser = None
        self._page = None

    async def _ensure_browser(self):
        """Inicializa el navegador si no está activo."""
        if self._browser is None:
            from playwright.async_api import async_playwright
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch_persistent_context(
                user_data_dir=self.user_data_dir,
                headless=self.headless,
                args=["--no-sandbox", "--disable-dev-shm-usage"]
            )
            pages = self._browser.pages
            self._page = pages[0] if pages else await self._browser.new_page()
            await self._page.goto(self.bot_url, wait_until="networkidle")

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> str:
        await self._ensure_browser()

        # Construir el mensaje combinando contexto y pregunta
        # Nota: el contexto ya viene refinado por el Refiner
        full_query = prompt
        if context:
            full_query = f"Contexto de la reunión:\n{context}\n\nSolicitud:\n{prompt}"

        # Contar respuestas antes de enviar
        responses_before = await self._page.query_selector_all(self.RESPONSE_SELECTOR)
        count_before = len(responses_before)

        # Escribir y enviar el mensaje
        await self._page.fill(self.CHAT_INPUT_SELECTOR, full_query)
        await self._page.press(self.CHAT_INPUT_SELECTOR, "Enter")

        # Esperar a que aparezca una nueva respuesta
        timeout = options.get("timeout_seconds", 30) if options else 30
        for _ in range(timeout * 2):
            await asyncio.sleep(0.5)
            responses = await self._page.query_selector_all(self.RESPONSE_SELECTOR)
            if len(responses) > count_before:
                # Esperar un poco más para que termine de escribir
                await asyncio.sleep(2)
                responses = await self._page.query_selector_all(self.RESPONSE_SELECTOR)
                return (await responses[-1].inner_text()).strip()

        return "Error: Monica AI no respondió en el tiempo esperado."

    async def close(self):
        """Cierra el navegador al terminar la sesión."""
        if self._browser:
            await self._browser.close()
        if self._playwright:
            await self._playwright.stop()
        self._browser = None
        self._page = None
        self._playwright = None
````

---

# 18. Proveedor 4: Generic API

## 18.1 Descripción

Compatible con cualquier API HTTP tipo OpenAI. Permite conectar con:
OpenAI, Groq, Mistral, Together AI, Perplexity, Anthropic (proxy), etc.

## 18.2 Configuración

````env
LLM_EXPERT_PROVIDER=generic_api

GENERIC_API_URL=https://api.groq.com/openai/v1/chat/completions
GENERIC_API_KEY=your_groq_key
GENERIC_API_MODEL=llama3-8b-8192
````

## 18.3 Implementación

Archivo: `src/llm/generic_api_provider.py`

````python
import httpx
from typing import Optional, Dict, Any

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class GenericAPILLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        if not config.generic_api_url:
            raise ValueError("GENERIC_API_URL es requerido")
        self.api_url = config.generic_api_url
        self.api_key = config.generic_api_key
        self.model = config.generic_api_model

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> str:
        options = options or {}
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "Eres un asistente de reuniones. Responde breve y profesionalmente."
                },
                {
                    "role": "user",
                    "content": f"Contexto:\n{context or ''}\n\nSolicitud:\n{prompt}"
                }
            ],
            "temperature": options.get("temperature", 0.3),
            "max_tokens": options.get("max_tokens", 200)
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(self.api_url, headers=headers, json=payload)
            response.raise_for_status()

        try:
            return response.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            return str(response.json())
````

---

# 19. Proveedor 5: MCP

## 19.1 Descripción

Model Context Protocol. Permite conectar con herramientas, bases de
conocimiento, CRM, documentos y agentes especializados.

## 19.2 Implementación

Archivo: `src/llm/mcp_provider.py`

````python
import httpx
from typing import Optional, Dict, Any

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class MCPLLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        if not config.mcp_server_url:
            raise ValueError("MCP_SERVER_URL es requerido")
        self.server_url = config.mcp_server_url.rstrip("/")
        self.tool_name = config.mcp_tool_name or "meeting_assistant"

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> str:
        payload = {
            "tool": self.tool_name,
            "arguments": {
                "prompt": prompt,
                "context": context or "",
                "options": options or {}
            }
        }
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(f"{self.server_url}/invoke", json=payload)
            response.raise_for_status()

        return response.json().get("result", "").strip()
````

---

# 20. Proveedor 6: Custom Protocol

## 20.1 Descripción

Para integraciones via WebSocket, gRPC, Named Pipes, Azure Service Bus,
RabbitMQ o cualquier protocolo personalizado.

## 20.2 Implementación

Archivo: `src/llm/custom_protocol_provider.py`

````python
import json
import websockets
from typing import Optional, Dict, Any

from src.llm.base import LLMProvider
from src.llm.config import LLMConfig


class CustomProtocolLLMProvider(LLMProvider):
    def __init__(self, config: LLMConfig):
        if not config.custom_protocol_url:
            raise ValueError("CUSTOM_PROTOCOL_URL es requerido")
        self.url = config.custom_protocol_url
        self.token = config.custom_protocol_token

    async def generate(
        self,
        prompt: str,
        context: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None
    ) -> str:
        payload = {
            "type": "generate",
            "token": self.token,
            "payload": {
                "prompt": prompt,
                "context": context or "",
                "options": options or {}
            }
        }
        async with websockets.connect(self.url) as ws:
            await ws.send(json.dumps(payload))
            raw = await ws.recv()

        return json.loads(raw).get("response", "").strip()
````

---

# 21. Orquestador Híbrido LLM

El corazón del sistema. Coordina el Refiner y el Expert.

## 21.1 Implementación

Archivo: `src/services/hybrid_llm_orchestrator.py`

````python
from typing import Optional, Dict, Any

from src.llm.base import LLMProvider


class HybridLLMOrchestrator:
    """
    Orquestador de dos capas LLM desacopladas.

    Flujo:
        1. Refiner: limpia y resume la transcripción bruta
        2. Expert:  responde la pregunta usando el texto refinado

    Intercambiabilidad:
        - Cambiar refiner o expert no requiere modificar este orquestador.
        - Cambiar el proveedor solo requiere actualizar .env o llamar
          a set_refiner() / set_expert() en runtime.

    Modo single:
        Si refiner y expert son el mismo provider, el texto se procesa
        en un solo paso.
    """

    def __init__(self, refiner: LLMProvider, expert: LLMProvider):
        self.refiner = refiner
        self.expert = expert

    def set_refiner(self, provider: LLMProvider) -> None:
        self.refiner = provider

    def set_expert(self, provider: LLMProvider) -> None:
        self.expert = provider

    async def answer_question(
        self,
        question: str,
        raw_transcript: str,
        options: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Flujo completo: transcripción bruta → texto refinado → respuesta.

        Args:
            question: Pregunta o solicitud del usuario.
            raw_transcript: Texto bruto de la transcripción (con ruido).
            options: Opciones adicionales para los providers.

        Returns:
            Respuesta generada por el Expert.
        """
        # Paso 1: Refiner limpia el texto
        # Esto reduce tokens enviados al Expert y mejora la calidad
        refined_context = await self.refiner.generate(
            prompt="Limpia y resume este texto de reunión.",
            context=raw_transcript,
            options=options
        )

        # Paso 2: Expert responde con el contexto limpio
        return await self.expert.generate(
            prompt=self._build_expert_prompt(question),
            context=refined_context,
            options=options
        )

    async def refine_only(self, raw_text: str) -> str:
        """Solo limpia el texto sin generar respuesta."""
        return await self.refiner.generate(
            prompt="Limpia y resume este texto.",
            context=raw_text
        )

    def _build_expert_prompt(self, question: str) -> str:
        return (
            f"Responde la siguiente solicitud usando el contexto de la reunión.\n\n"
            f"Solicitud: {question}\n\n"
            f"Reglas:\n"
            f"- Sé claro y breve.\n"
            f"- No inventes datos.\n"
            f"- Si falta información, dilo explícitamente.\n"
            f"- Usa bullets si corresponde."
        )
````

---

# 22. Integración con la UI

## 22.1 Descripción

La UI tiene dos selectores de provider: uno para el Refiner y otro para el Expert.
Esto permite al usuario cambiar cada capa de forma independiente en runtime.

## 22.2 Main Window

Archivo: `src/ui/main_window.py`

````python
import asyncio
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QPushButton, QComboBox, QLabel, QSplitter
)
from PyQt6.QtCore import Qt


PROVIDERS = ["azure_foundry", "local", "monica_automation", "generic_api", "mcp", "custom_protocol"]


class MainWindow(QMainWindow):
    def __init__(self, transcription_service, orchestrator, llm_config, llm_factory):
        super().__init__()
        self.transcription_service = transcription_service
        self.orchestrator = orchestrator
        self.llm_config = llm_config
        self.llm_factory = llm_factory

        self.setWindowTitle("Real-Time Meet Transcriber & Hybrid LLM Assistant")
        self.resize(1400, 900)

        # Paneles de texto
        self.transcript_panel = QTextEdit()
        self.context_panel = QTextEdit()
        self.question_panel = QTextEdit()
        self.refined_panel = QTextEdit()
        self.refined_panel.setReadOnly(True)
        self.response_panel = QTextEdit()
        self.response_panel.setReadOnly(True)

        # Selectores de provider
        self.refiner_selector = QComboBox()
        self.refiner_selector.addItems(PROVIDERS)
        self.refiner_selector.setCurrentText(llm_config.refiner_provider)
        self.refiner_selector.currentTextChanged.connect(self.on_refiner_changed)

        self.expert_selector = QComboBox()
        self.expert_selector.addItems(PROVIDERS)
        self.expert_selector.setCurrentText(llm_config.expert_provider)
        self.expert_selector.currentTextChanged.connect(self.on_expert_changed)

        # Botones
        self.start_btn = QPushButton("▶ Iniciar transcripción")
        self.stop_btn = QPushButton("■ Detener transcripción")
        self.copy_btn = QPushButton("→ Copiar selección al contexto")
        self.ask_btn = QPushButton("⚡ Generar respuesta")

        self.start_btn.clicked.connect(self.start_transcription)
        self.stop_btn.clicked.connect(self.stop_transcription)
        self.copy_btn.clicked.connect(self.copy_selection_to_context)
        self.ask_btn.clicked.connect(self.ask_llm)

        self._build_layout()

        # Conectar callbacks de transcripción
        self.transcription_service.transcriber.set_on_final_result(
            self.append_final_transcript
        )

    def _build_layout(self):
        main = QVBoxLayout()

        # Fila de selectores
        providers_row = QHBoxLayout()
        providers_row.addWidget(QLabel("🔧 Refiner (limpia texto):"))
        providers_row.addWidget(self.refiner_selector)
        providers_row.addWidget(QLabel("🧠 Expert (responde):"))
        providers_row.addWidget(self.expert_selector)
        main.addLayout(providers_row)

        # Columnas principales
        columns = QHBoxLayout()

        # Columna izquierda: transcripción
        left = QVBoxLayout()
        left.addWidget(QLabel("📝 Transcripción en vivo"))
        left.addWidget(self.transcript_panel)
        left.addWidget(self.start_btn)
        left.addWidget(self.stop_btn)
        left.addWidget(self.copy_btn)

        # Columna derecha: consulta y respuesta
        right = QVBoxLayout()
        right.addWidget(QLabel("📋 Contexto seleccionado"))
        right.addWidget(self.context_panel)
        right.addWidget(QLabel("❓ Pregunta"))
        right.addWidget(self.question_panel)
        right.addWidget(self.ask_btn)
        right.addWidget(QLabel("✨ Texto refinado (por Refiner)"))
        right.addWidget(self.refined_panel)
        right.addWidget(QLabel("💬 Respuesta del Expert"))
        right.addWidget(self.response_panel)

        columns.addLayout(left)
        columns.addLayout(right)
        main.addLayout(columns)

        container = QWidget()
        container.setLayout(main)
        self.setCentralWidget(container)

    def start_transcription(self):
        self.transcription_service.start()

    def stop_transcription(self):
        self.transcription_service.stop()

    def append_final_transcript(self, text: str):
        self.transcript_panel.append(text)

    def copy_selection_to_context(self):
        cursor = self.transcript_panel.textCursor()
        selected = cursor.selectedText()
        if selected:
            self.context_panel.setPlainText(selected)

    def on_refiner_changed(self, provider_name: str):
        self.llm_config.refiner_provider = provider_name
        provider = self.llm_factory.create_refiner(self.llm_config)
        self.orchestrator.set_refiner(provider)

    def on_expert_changed(self, provider_name: str):
        self.llm_config.expert_provider = provider_name
        provider = self.llm_factory.create_expert(self.llm_config)
        self.orchestrator.set_expert(provider)

    def ask_llm(self):
        question = self.question_panel.toPlainText().strip()
        raw_context = self.context_panel.toPlainText().strip()

        if not question:
            self.response_panel.setPlainText("⚠️ Escribe una pregunta primero.")
            return

        async def run():
            try:
                self.ask_btn.setEnabled(False)
                self.response_panel.setPlainText("⏳ Procesando...")
                self.refined_panel.setPlainText("⏳ Refinando texto...")

                # Paso 1: Refinar el texto
                refined = await self.orchestrator.refine_only(raw_context)
                self.refined_panel.setPlainText(refined)

                # Paso 2: Obtener respuesta del Expert
                response = await self.orchestrator.answer_question(
                    question=question,
                    raw_transcript=raw_context
                )
                self.response_panel.setPlainText(response)

            except Exception as e:
                self.response_panel.setPlainText(f"❌ Error: {str(e)}")
            finally:
                self.ask_btn.setEnabled(True)

        asyncio.ensure_future(run())
````

> **Nota:** Usar `qasync` para integrar PyQt6 con asyncio correctamente.
> En `src/main.py` inicializar el event loop con `qasync.QEventLoop`.

## 22.3 Convenciones PyQt6 y threading

- **Async en UI:** patrón obligatorio con `qasync.QEventLoop` y `asyncio.ensure_future()` en callbacks Qt; **no** usar `asyncio.run()` dentro de slots o señales.
- **Inyección de dependencias:** `MainWindow(transcription_service, orchestrator, llm_config, llm_factory)` — la UI solo habla con servicios y la factory, nunca con providers concretos.
- **Audio y transcripción:** `TranscriptionService` lee chunks en un hilo daemon; las actualizaciones de widgets deben ir por **señales Qt** (`pyqtSignal`) o `QMetaObject.invokeMethod`, nunca mutar la UI desde el hilo de captura o callbacks del SDK de Azure Speech.
- **Imports:** absolutos desde `src.` (ej. `from src.services.hybrid_llm_orchestrator import HybridLLMOrchestrator`).

---

# 23. Flujo de Uso

## 23.1 Flujo Principal

````text
1.  Usuario abre Google Meet en el navegador.
2.  Usuario abre la aplicación.
3.  Usuario selecciona Refiner Provider (recomendado: azure_foundry).
4.  Usuario selecciona Expert Provider (recomendado: azure_foundry).
5.  Usuario hace clic en "▶ Iniciar transcripción".
6.  La app captura audio del sistema via WASAPI loopback.
7.  Azure Speech Service devuelve texto parcial/final.
8.  La UI muestra la transcripción en tiempo real.
9.  Usuario selecciona un fragmento relevante del texto.
10. Usuario hace clic en "→ Copiar selección al contexto".
11. Usuario escribe una pregunta en el panel de pregunta.
12. Usuario hace clic en "⚡ Generar respuesta".
13. El Refiner limpia el texto (se muestra en "Texto refinado").
14. El Expert responde usando el texto refinado.
15. La respuesta aparece en el panel "Respuesta del Expert".
````

## 23.2 Ejemplos de Preguntas

- Resume este punto en una frase.
- ¿Cuál sería una buena respuesta profesional?
- Extrae los compromisos mencionados.
- Genera una respuesta breve para el cliente.
- ¿Qué riesgos se mencionan en este fragmento?
- Convierte esto en una lista de tareas.
- Dame una respuesta en inglés para esta objeción.
- Identifica decisiones tomadas.

## 23.3 Cambio de Proveedor en Runtime

El usuario puede cambiar Refiner o Expert en cualquier momento desde
los selectores de la UI sin reiniciar la aplicación.

Ejemplo de escenario:
````text
Durante la reunión:
  Refiner = azure_foundry  (rápido, limpia bien)
  Expert  = azure_foundry  (alta calidad)

Si se agotan créditos Azure:
  Refiner = local           (Ollama, gratis)
  Expert  = monica_automation (Starter, gratis)

Para privacidad total:
  Refiner = local
  Expert  = local
````

---

# 24. Manejo de Errores

## 24.1 Errores de Audio

- No hay dispositivo de salida disponible.
- No se puede abrir loopback WASAPI.
- Permisos insuficientes en Windows.
- Formato de audio incompatible con Azure Speech.

## 24.2 Errores de Azure Speech

- API key inválida o expirada.
- Región incorrecta.
- Sin conexión a internet.
- Límite de cuota alcanzado.

## 24.3 Errores LLM por Provider

| Provider | Errores comunes |
|---|---|
| `azure_foundry` | Key inválida, cuota agotada, endpoint incorrecto |
| `local` | Ollama no iniciado, modelo no instalado, timeout |
| `monica_automation` | Sesión caducada, selectores CSS rotos, CAPTCHA |
| `generic_api` | Key inválida, rate limit, modelo no disponible |
| `mcp` | Servidor MCP caído, tool no encontrada |
| `custom_protocol` | WebSocket desconectado, token inválido |

## 24.4 Estrategia de Manejo

Cada provider debe lanzar excepciones descriptivas.
La UI debe mostrar mensajes amigables al usuario.

````python
# En cada provider, capturar errores específicos:
try:
    response = await self.client.chat.completions.create(...)
except openai.AuthenticationError:
    raise ValueError("Azure AI Foundry: API key inválida. Verifica AZURE_AI_FOUNDRY_KEY.")
except openai.RateLimitError:
    raise RuntimeError("Azure AI Foundry: Cuota agotada. Cambia a provider local.")
except httpx.ConnectError:
    raise ConnectionError("No se pudo conectar con el servicio. Verifica tu conexión.")
````

## 24.5 Fallback Automático (Opcional - Fase 2)

````python
# En HybridLLMOrchestrator, implementar fallback:
async def answer_question_with_fallback(self, question, raw_transcript):
    try:
        return await self.answer_question(question, raw_transcript)
    except Exception as primary_error:
        # Fallback al provider local si el principal falla
        fallback = LocalLLMProvider(self.config)
        return await fallback.generate(question, raw_transcript)
````

---

# 25. Privacidad y Seguridad

## 25.1 Qué datos salen del equipo según provider

| Provider | Datos enviados fuera | Nivel de privacidad |
|---|---|---|
| `local` | Ninguno | ✅ Máximo |
| `azure_foundry` | Texto a Azure (Microsoft) | ⚠️ Medio |
| `monica_automation` | Texto a Monica AI | ⚠️ Medio |
| `generic_api` | Texto al proveedor configurado | ⚠️ Variable |
| `mcp` | Texto al servidor MCP local | ✅ Alto (si es local) |
| `custom_protocol` | Texto al servidor configurado | ⚠️ Variable |

## 25.2 Audio

- El audio se procesa en memoria, nunca se guarda en disco por defecto.
- El usuario debe dar consentimiento explícito para exportar audio.

## 25.3 Transcripción

- Se mantiene en memoria durante la sesión.
- Se puede exportar solo bajo acción explícita del usuario.

## 25.4 Monica Automation

- La carpeta `./web_session` contiene cookies y tokens de sesión.
- Debe incluirse en `.gitignore`.
- No compartir ni subir al repositorio.

## 25.5 Secretos

No subir al repositorio:
- `.env`
- `./web_session/`
- API keys
- tokens
- endpoints privados

## 25.6 `.gitignore`

````text
venv/
.venv/
.env
.env.local
__pycache__/
*.pyc
.pytest_cache/
playwright-report/
dist/
build/
*.log
.DS_Store
web_session/
````

---

# 26. Pruebas

## 26.1 Prueba Factory

Archivo: `tests/test_llm_factory.py`

````python
import pytest
from src.llm.config import LLMConfig
from src.llm.factory import LLMProviderFactory
from src.llm.local_provider import LocalLLMProvider
from src.llm.azure_foundry_provider import AzureFoundryLLMProvider


def test_factory_creates_local_provider():
    config = LLMConfig(
        refiner_provider="local",
        expert_provider="local",
        local_base_url="http://localhost:11434",
        local_model="qwen2.5:1.5b"
    )
    provider = LLMProviderFactory.create("local", config)
    assert isinstance(provider, LocalLLMProvider)


def test_factory_creates_azure_foundry_provider():
    config = LLMConfig(
        refiner_provider="azure_foundry",
        expert_provider="azure_foundry",
        azure_ai_foundry_endpoint="https://test.services.ai.azure.com/",
        azure_ai_foundry_key="test_key",
        azure_ai_foundry_expert_model="gpt-4o-mini"
    )
    provider = LLMProviderFactory.create("azure_foundry", config)
    assert isinstance(provider, AzureFoundryLLMProvider)


def test_factory_raises_on_invalid_provider():
    config = LLMConfig(refiner_provider="invalid", expert_provider="invalid")
    with pytest.raises(ValueError, match="no soportado"):
        LLMProviderFactory.create("invalid", config)


def test_factory_creates_refiner_and_expert_independently():
    config = LLMConfig(
        refiner_provider="local",
        expert_provider="local",
        local_base_url="http://localhost:11434",
        local_model="qwen2.5:1.5b"
    )
    refiner = LLMProviderFactory.create_refiner(config)
    expert = LLMProviderFactory.create_expert(config)
    assert isinstance(refiner, LocalLLMProvider)
    assert isinstance(expert, LocalLLMProvider)
````

## 26.2 Prueba Orquestador Híbrido

Archivo: `tests/test_hybrid_orchestrator.py`

````python
import pytest
from src.llm.base import LLMProvider
from src.services.hybrid_llm_orchestrator import HybridLLMOrchestrator


class FakeRefiner(LLMProvider):
    async def generate(self, prompt, context=None, options=None):
        return f"[REFINADO]: {context or prompt}"


class FakeExpert(LLMProvider):
    async def generate(self, prompt, context=None, options=None):
        return f"[RESPUESTA]: {prompt} | contexto={context}"


@pytest.mark.asyncio
async def test_orchestrator_uses_refiner_then_expert():
    orchestrator = HybridLLMOrchestrator(
        refiner=FakeRefiner(),
        expert=FakeExpert()
    )
    response = await orchestrator.answer_question(
        question="Resume esto",
        raw_transcript="texto bruto con ehm y ruido"
    )
    assert "[RESPUESTA]" in response
    assert "[REFINADO]" in response


@pytest.mark.asyncio
async def test_orchestrator_refine_only():
    orchestrator = HybridLLMOrchestrator(
        refiner=FakeRefiner(),
        expert=FakeExpert()
    )
    refined = await orchestrator.refine_only("texto con ruido")
    assert "[REFINADO]" in refined


@pytest.mark.asyncio
async def test_orchestrator_set_provider_at_runtime():
    orchestrator = HybridLLMOrchestrator(
        refiner=FakeRefiner(),
        expert=FakeExpert()
    )

    class NewExpert(LLMProvider):
        async def generate(self, prompt, context=None, options=None):
            return "nuevo expert"

    orchestrator.set_expert(NewExpert())
    response = await orchestrator.answer_question("pregunta", "contexto")
    assert response == "nuevo expert"
````

## 26.3 Casos a cubrir

- Crear cada provider desde la factory (`test_llm_factory.py`).
- Provider inválido lanza `ValueError`.
- Orquestador llama al Refiner antes que al Expert (`test_hybrid_orchestrator.py`).
- Cambio de provider en runtime funciona sin reiniciar.
- Errores del provider se propagan con mensajes claros.
- `refine_only` funciona de forma independiente.
- Providers HTTP: `test_local_provider.py`, `test_generic_api_provider.py`, `test_azure_foundry_provider.py` (mocks con `respx`).
- Monica: `test_monica_automation_provider.py` (mock de Playwright).

---

# 27. Roadmap

## Fase 1: Estructura Base
- Crear estructura de carpetas y archivos.
- Crear `.env.example` con todas las variables.
- Crear interfaces `LLMProvider`, `AudioCapture`, `Transcriber`.
- Crear `LLMProviderFactory` y `LLMConfig`.

## Fase 2: Transcripción
- Implementar WASAPI loopback.
- Implementar Azure Speech Transcriber.
- Conectar callbacks a la UI.

## Fase 3: Providers LLM
- Implementar `AzureFoundryLLMProvider` (Refiner + Expert).
- Implementar `LocalLLMProvider` (Ollama fallback).
- Implementar `MonicaAutomationProvider` (Playwright).
- Implementar `GenericAPILLMProvider`.
- Implementar `MCPLLMProvider`.
- Implementar `CustomProtocolLLMProvider`.

## Fase 4: Orquestador y UI
- Implementar `HybridLLMOrchestrator`.
- Implementar `MainWindow` con selectores duales.
- Integrar `qasync` para asyncio + PyQt6.
- Mostrar texto refinado y respuesta final por separado.

## Fase 5: Pruebas
- Pruebas unitarias de factory y orquestador.
- Pruebas con mocks para todos los providers.
- Prueba de cambio de provider en runtime.

## Fase 6: Mejoras
- Streaming de tokens en el panel de respuesta.
- Indicador de estado por provider (conectado/desconectado).
- Historial de preguntas y respuestas.
- Exportar transcripción a `.txt`.
- Plantillas de prompts rápidos.

## Fase 7: Producción
- Empaquetado con PyInstaller para Windows.
- Logging estructurado.
- Manejo avanzado de errores con retry.
- Configuración desde UI (sin editar `.env`).

---

# 28. Prompts Sugeridos para Cursor

## 28.1 Generar estructura inicial

````text
Basándote en @README.md, genera la estructura completa del proyecto Python.
Crea todos los paquetes, archivos __init__.py, requirements.txt,
.env.example y .gitignore exactamente como se describe en la sección 8.
No implementes lógica todavía. Solo la estructura base.
````

## 28.2 Implementar capa LLM completa

````text
Basándote en @README.md, implementa la capa src/llm/ completa:
- base.py (interfaz LLMProvider)
- config.py (LLMConfig con Pydantic)
- factory.py (LLMProviderFactory con create_refiner y create_expert)
- local_provider.py (Ollama)
- azure_foundry_provider.py (Azure AI Foundry, roles refiner y expert)
- monica_automation_provider.py (Playwright headless)
- generic_api_provider.py
- mcp_provider.py
- custom_protocol_provider.py

Todos los providers deben implementar LLMProvider.
````

## 28.3 Implementar orquestador híbrido

````text
Basándote en @README.md, implementa src/services/hybrid_llm_orchestrator.py.
Debe:
- Recibir un refiner y un expert (ambos LLMProvider).
- Llamar al refiner primero para limpiar el texto.
- Luego llamar al expert con el texto refinado.
- Permitir cambiar refiner y expert en runtime con set_refiner() y set_expert().
- Tener un método refine_only() para solo limpiar texto.
````

## 28.4 Implementar transcripción

````text
Basándote en @README.md, implementa la capa src/transcription/:
- base.py (interfaz Transcriber)
- azure_speech_transcriber.py
- transcription_service.py

Debe soportar callbacks para resultados parciales y finales.
Debe usar PushAudioInputStream para recibir audio en tiempo real.
````

## 28.5 Implementar UI con selectores duales

````text
Basándote en @README.md, implementa src/ui/main_window.py con PyQt6.
Debe tener:
- Selector de Refiner Provider (independiente del Expert)
- Selector de Expert Provider
- Panel de transcripción en vivo
- Panel de contexto seleccionado
- Panel de texto refinado (solo lectura)
- Input de pregunta
- Panel de respuesta del Expert (solo lectura)
- Botones: iniciar, detener, copiar selección, generar respuesta
- Integración con qasync para llamadas async sin bloquear la UI
````

## 28.6 Implementar pruebas

````text
Basándote en @README.md, crea pruebas unitarias con pytest en tests/:
- conftest.py (FakeLLMProvider y fixtures comunes)
- test_llm_factory.py
- test_hybrid_orchestrator.py
- test_local_provider.py (con mock HTTP usando respx)
- test_azure_foundry_provider.py (con mock)
- test_monica_automation_provider.py (con mock de Playwright)
- test_generic_api_provider.py (con mock HTTP usando respx)

Usa FakeLLMProvider en conftest.py para aislar el orquestador de los providers reales.
````

## 28.7 Implementar main.py con qasync

````text
Basándote en @README.md, implementa src/main.py.
Debe:
- Cargar configuración desde .env con python-dotenv.
- Crear LLMConfig desde variables de entorno.
- Crear refiner y expert usando LLMProviderFactory.
- Crear HybridLLMOrchestrator con refiner y expert.
- Crear TranscriptionService con WASAPI loopback y Azure Speech.
- Inicializar QApplication con qasync.QEventLoop.
- Mostrar MainWindow.
````

---

# 29. Criterios de Aceptación

## 29.1 Arquitectura

- Existe interfaz `LLMProvider` en `src/llm/base.py`.
- Todos los providers implementan `LLMProvider`.
- La UI nunca llama directamente a Ollama, Azure, Monica ni ningún provider.
- El orquestador usa solo la interfaz `LLMProvider`.
- La factory crea providers por nombre de string.
- Cambiar `LLM_REFINER_PROVIDER` o `LLM_EXPERT_PROVIDER` en `.env`
  cambia el comportamiento sin tocar código.

## 29.2 Funcionalidad

- La app inicia correctamente con `python -m src.main`.
- La transcripción se muestra en tiempo real.
- El texto refinado aparece en su panel separado.
- La respuesta del Expert aparece en su panel.
- El usuario puede cambiar Refiner y Expert desde la UI en runtime.

## 29.3 Configuración

- `.env.example` incluye todas las variables documentadas.
- El modo recomendado (Azure Foundry para ambos roles) funciona con
  solo configurar `AZURE_AI_FOUNDRY_ENDPOINT` y `AZURE_AI_FOUNDRY_KEY`.
- El modo gratuito total (`local` para ambos roles) funciona con Ollama.

## 29.4 Seguridad

- `.env` y `web_session/` están en `.gitignore`.
- No hay API keys hardcodeadas en el código.
- El audio no se guarda en disco por defecto.

## 29.5 Pruebas

- `pytest` corre sin errores.
- La factory tiene cobertura para todos los providers.
- El orquestador tiene cobertura para flujo híbrido y cambio en runtime.
- Los providers se pueden probar con mocks sin dependencias externas.

---

