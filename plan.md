# Guía de construcción — Real-Time Meet Transcriber

Documento ejecutable para implementar la aplicación descrita en [`README.md`](README.md), de cero hasta validación end-to-end. La especificación funcional y de arquitectura sigue siendo el README; este archivo define **orden, comandos y criterios de verificación**.

---

## 1. Prerrequisitos

### Sistema y herramientas

| Requisito | Detalle |
|-----------|---------|
| SO | Windows 10/11 (WASAPI loopback es el flujo principal) |
| Python | **3.11+** (probado con 3.11.15) |
| Gestor de entorno | **uv** 0.11.x (recomendado) o `venv` + `pip` |
| Git | Para clonar y versionar el repositorio |

### Servicios externos (según modo de uso)

| Modo | Necesitas |
|------|-----------|
| Transcripción en vivo | [Azure Speech](https://azure.microsoft.com/products/ai-services/speech-to-text): `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION` |
| LLM híbrido (recomendado) | [Azure AI Foundry](https://ai.azure.com/): endpoint, key, modelos refiner/expert |
| LLM local (gratis) | [Ollama](https://ollama.com/) en `http://localhost:11434` y modelo descargado (ej. `qwen2.5:1.5b`) |
| Monica automation (opcional) | Cuenta Monica Starter + `playwright install chromium` |

### Invariantes de arquitectura (no negociables)

```text
src/ui/          → solo importa src/services/ y tipos de config
src/services/    → orquesta audio, transcripción y LLM vía interfaces
src/llm/         → proveedores concretos; sin dependencia de PyQt6
```

- Imports absolutos desde `src.` (ej. `from src.llm.factory import LLMProviderFactory`).
- UI: inyección de dependencias en `MainWindow` — nunca instanciar `*_provider.py` desde widgets.
- Async en UI: `qasync.QEventLoop` + `asyncio.ensure_future()`; **no** usar `asyncio.run()` en callbacks Qt.
- Audio/transcripción: callbacks al hilo de UI vía `pyqtSignal`, no mutar widgets desde el hilo de captura.

---

## 2. Bootstrap del proyecto

### 2.1 Clonar y entrar al directorio

```powershell
git clone https://github.com/your-user/SpeechtoTextAIApp.git
cd SpeechtoTextAIApp
```

### 2.2 Crear estructura de carpetas (si no existe o si ya existe que no solape función)

Ejecutar desde la raíz del proyecto (`SpeechtoTextAIApp/`):

```powershell
$dirs = @(
  "src", "src/audio", "src/transcription", "src/llm", "src/services", "src/ui", "tests"
)
foreach ($d in $dirs) { New-Item -ItemType Directory -Force -Path $d | Out-Null }

$files = @(
  "src/__init__.py", "src/main.py", "src/config.py",
  "src/audio/__init__.py", "src/audio/audio_capture.py", "src/audio/devices.py",
  "src/audio/wasapi_loopback_capture.py",
  "src/transcription/__init__.py", "src/transcription/base.py",
  "src/transcription/azure_speech_transcriber.py", "src/transcription/transcription_service.py",
  "src/llm/__init__.py", "src/llm/base.py", "src/llm/config.py", "src/llm/factory.py",
  "src/llm/local_provider.py", "src/llm/azure_foundry_provider.py",
  "src/llm/monica_automation_provider.py", "src/llm/generic_api_provider.py",
  "src/llm/mcp_provider.py", "src/llm/custom_protocol_provider.py",
  "src/services/__init__.py", "src/services/hybrid_llm_orchestrator.py",
  "src/services/meeting_context_service.py", "src/services/settings_service.py",
  "src/ui/__init__.py", "src/ui/main_window.py", "src/ui/widgets.py",
  "tests/__init__.py", "tests/conftest.py",
  "tests/test_llm_factory.py", "tests/test_local_provider.py",
  "tests/test_azure_foundry_provider.py", "tests/test_monica_automation_provider.py",
  "tests/test_generic_api_provider.py", "tests/test_hybrid_orchestrator.py"
)
foreach ($f in $files) {
  if (-not (Test-Path $f)) { New-Item -ItemType File -Force -Path $f | Out-Null }
}
```

Árbol objetivo (resumen): ver sección 8 del README.

### 2.3 Archivos raíz obligatorios

| Archivo | Acción |
|---------|--------|
| [`.env.example`](.env.example) | Copiar bloque de variables del README §9 |
| [`.gitignore`](.gitignore) | Incluir `.venv/`, `.env`, `web_session/`, `__pycache__/`, `.pytest_cache/`, `playwright-report/` |
| [`requirements.txt`](requirements.txt) | Fuente de verdad de dependencias (README §10.4) |

### 2.4 Entorno virtual e instalación

**Opción A — uv (recomendada)**

```powershell
uv venv .venv --python 3.11
.\.venv\Scripts\activate
uv pip install -r requirements.txt
```

**Opción B — venv estándar**

```powershell
python -m venv .venv
.\.venv\Scripts\activate
python -m ensurepip --upgrade
python -m pip install -r requirements.txt
```

**Solo si usarás Monica automation:**

```powershell
playwright install chromium
```

**Opcional — `pyproject.toml`** para pytest:

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

---

## 3. Configuración de entorno

### 3.1 Crear `.env` local

```powershell
Copy-Item .env.example .env
```

Editar `.env` con credenciales reales. **Nunca** commitear `.env`.

### 3.2 Perfiles mínimos

**Modo Azure (transcripción + LLM Foundry)**

```env
AZURE_SPEECH_KEY=<tu_key>
AZURE_SPEECH_REGION=eastus
AZURE_SPEECH_LANGUAGE=es-CO

LLM_REFINER_PROVIDER=azure_foundry
LLM_EXPERT_PROVIDER=azure_foundry

AZURE_AI_FOUNDRY_ENDPOINT=https://your-resource.services.ai.azure.com/
AZURE_AI_FOUNDRY_KEY=<tu_key>
AZURE_AI_FOUNDRY_REFINER_MODEL=gpt-4o-mini
AZURE_AI_FOUNDRY_EXPERT_MODEL=gpt-4o-mini
```

**Modo local total (sin Azure LLM; transcripción aún requiere Azure Speech salvo que implementes otro transcriber)**

```env
LLM_REFINER_PROVIDER=local
LLM_EXPERT_PROVIDER=local

LOCAL_LLM_BASE_URL=http://localhost:11434
LOCAL_LLM_MODEL=qwen2.5:1.5b
```

Antes de probar local: `ollama pull qwen2.5:1.5b` y verificar `curl http://localhost:11434/api/tags`.

### 3.3 Separación de configuración en código

| Módulo | Responsabilidad |
|--------|-----------------|
| `src/config.py` | `AppConfig`: Azure Speech, `APP_ENV`, `LOG_LEVEL` |
| `src/llm/config.py` | `LLMConfig`: providers, endpoints, modelos por rol |

Ambos cargan desde variables de entorno vía `from_env()` (y `load_dotenv()` en `main.py`).

---

## 4. Implementación por capas (orden estricto)

Cada paso debe dejar el proyecto **importable** (`python -c "import src.main"`) antes de pasar al siguiente. Ejecutar tests relevantes tras cada bloque LLM.

### Fase 0 — Scaffolding

- Todos los `__init__.py` creados.
- Stubs mínimos que no rompan imports entre paquetes.
- **Verificación:** `python -c "import src; import src.llm; import src.ui"`

### Paso 4.1 — Configuración (`src/config.py` + `src/llm/config.py`)

**`AppConfig` (Pydantic v2)**

- Campos: `APP_ENV`, `LOG_LEVEL`, `AZURE_SPEECH_*`.
- Método `from_env()` leyendo `os.environ`.
- Validación: fallar con mensaje claro si faltan keys obligatorias al iniciar transcripción (no necesariamente al importar).

**`LLMConfig`**

- Campos para cada provider documentado en `.env.example`.
- Propiedades o métodos para `refiner_provider` y `expert_provider` (strings normalizados).
- **Verificación:** test unitario o REPL: `LLMConfig.from_env()` con `.env` de ejemplo.

### Paso 4.2 — Interfaces ABC

| Archivo | Interfaz | Métodos clave |
|---------|----------|---------------|
| `src/audio/audio_capture.py` | `AudioCapture` | `start()`, `stop()`, callback de chunks |
| `src/audio/wasapi_loopback_capture.py` | `WasapiLoopbackAudioCapture(AudioCapture)` | soundcard / WASAPI loopback |
| `src/transcription/base.py` | `Transcriber` | callbacks parcial/final, `start`/`stop` |
| `src/transcription/azure_speech_transcriber.py` | `AzureSpeechTranscriber(Transcriber)` | Push audio stream, SDK ≥1.48.2 |
| `src/llm/base.py` | `LLMProvider` | `async def generate(...)`, `async def stream(...)` |

**Regla:** las clases concretas **heredan** explícitamente de la ABC correspondiente.

### Paso 4.3 — Factory y providers LLM

**Orden de implementación recomendado:**

1. `src/llm/factory.py` — `LLMProviderFactory.create_refiner()` / `create_expert()` por nombre.
2. `local_provider.py` — httpx → Ollama `/api/chat`.
3. `azure_foundry_provider.py` — `AsyncAzureOpenAI`, prompts distintos refiner vs expert.
4. `generic_api_provider.py` — API compatible OpenAI.
5. `mcp_provider.py` — HTTP al servidor MCP.
6. `custom_protocol_provider.py` — WebSocket (`websockets`).
7. `monica_automation_provider.py` — Playwright (último; más frágil).

Tras **cada** provider:

```powershell
pytest tests/test_<provider>.py -q
```

**Factory:** debe lanzar `ValueError` con nombre de provider desconocido; cubrir todos los nombres en `test_llm_factory.py`.

### Paso 4.4 — `HybridLLMOrchestrator`

Archivo: `src/services/hybrid_llm_orchestrator.py`

- Constructor: `refiner` y `expert` (`LLMProvider`).
- `refine_only(raw_text)` → texto limpio.
- `answer_question(question, raw_transcript)` → refiner primero, luego expert con contexto refinado.
- `set_refiner()` / `set_expert()` para cambio en runtime.
- **Verificación:** `pytest tests/test_hybrid_orchestrator.py -q` con `FakeLLMProvider` en `conftest.py`.

### Paso 4.5 — Audio, Azure Speech y `TranscriptionService`

1. `wasapi_loopback_capture.py` — captura PCM en hilo daemon.
2. `azure_speech_transcriber.py` — `PushAudioInputStream`, eventos recognizing/recognized.
3. `transcription_service.py` — une capture + transcriber; expone callbacks o señales hacia UI.

**Thread-safety:** el servicio no actualiza widgets; emite eventos que `MainWindow` conecta en el hilo Qt.

### Paso 4.6 — Servicios auxiliares

| Servicio | Rol |
|----------|-----|
| `meeting_context_service.py` | Buffer en memoria de fragmentos seleccionados |
| `settings_service.py` | Persistir/cambiar preferencias de provider en runtime (opcional en MVP: solo memoria) |

### Paso 4.7 — UI PyQt6 + qasync

**`src/ui/widgets.py`**

- Paneles reutilizables, selectores de Refiner/Expert, áreas de solo lectura.

**`src/ui/main_window.py`**

- Constructor: `MainWindow(transcription_service, orchestrator, llm_config, llm_factory, ...)`.
- Controles: iniciar/detener transcripción, copiar selección al contexto, generar respuesta.
- Paneles: transcripción en vivo, contexto, texto refinado, pregunta, respuesta expert.
- Selectores duales independientes (Refiner ≠ Expert).
- Llamadas async: `asyncio.ensure_future(self._on_generate())` con `qasync`.

**Prohibido en UI:** `from src.llm.local_provider import ...` o imports de SDKs externos.

### Paso 4.8 — `src/main.py` (wiring completo)

Secuencia en `main()`:

1. `load_dotenv()`
2. `AppConfig.from_env()` → `configure_logging()`
3. `LLMConfig.from_env()` → factory → refiner + expert → `HybridLLMOrchestrator`
4. `WasapiLoopbackAudioCapture` + `AzureSpeechTranscriber` → `TranscriptionService`
5. `QApplication` + `qasync.QEventLoop`
6. `MainWindow(...)` → `show()` → `loop.run_forever()`

**Verificación:**

```powershell
python -m src.main
```

La ventana debe abrir sin traceback (aunque transcripción falle hasta configurar Azure).

---

## 5. Pruebas

### 5.1 Ejecutar suite completa

```powershell
.\.venv\Scripts\activate
pytest -q
```

Con cobertura opcional:

```powershell
pytest -q --tb=short
```

### 5.2 Checklist por archivo de test

| Archivo | Qué valida |
|---------|------------|
| `tests/conftest.py` | `FakeLLMProvider`, fixtures HTTP |
| `tests/test_llm_factory.py` | Creación por nombre; provider inválido |
| `tests/test_local_provider.py` | Ollama vía **respx** |
| `tests/test_azure_foundry_provider.py` | Foundry vía mock OpenAI/httpx |
| `tests/test_generic_api_provider.py` | API genérica vía respx |
| `tests/test_monica_automation_provider.py` | Mock de Playwright (sin navegador real) |
| `tests/test_hybrid_orchestrator.py` | Flujo refiner→expert; `set_refiner`/`set_expert` |

### 5.3 Aislamiento

- Tests de orquestador: solo `FakeLLMProvider`.
- Tests de providers: mocks HTTP/WebSocket; sin llamadas reales a Azure/Ollama/Monica en CI local.

---

## 6. Ejecución y smoke test

### 6.1 Arranque

```powershell
# Sin activar el venv (evita errores de ExecutionPolicy en PowerShell):
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m src.main

# Alternativa con activate (requiere Set-ExecutionPolicy RemoteSigned -Scope CurrentUser):
.\.venv\Scripts\activate
python -m src.main
```

### 6.2 Flujo manual (README §23.1)

1. Abrir Google Meet (u otra fuente de audio del sistema) en el navegador.
2. Abrir la aplicación.
3. Seleccionar **Refiner Provider** (recomendado: `azure_foundry`).
4. Seleccionar **Expert Provider** (recomendado: `azure_foundry`).
5. Clic en **▶ Iniciar transcripción**.
6. Confirmar que aparece texto parcial/final en el panel de transcripción.
7. Seleccionar un fragmento → **→ Copiar selección al contexto**.
8. Escribir pregunta → **⚡ Generar respuesta**.
9. Verificar panel **Texto refinado** y panel **Respuesta del Expert**.
10. Cambiar un selector de provider sin reiniciar → repetir paso 8.

### 6.3 Smoke test rápido de logging

Con `LOG_LEVEL=DEBUG` en `.env`, revisar consola: sin `print()` en producción; solo `logging`.

---

## 7. Troubleshooting

| Síntoma | Causa probable | Acción |
|---------|----------------|--------|
| `ModuleNotFoundError: src` | Ejecutar desde raíz incorrecta o sin `src/__init__.py` | `cd SpeechtoTextAIApp`; usar `python -m src.main` |
| `ModuleNotFoundError: pydantic` (u otro paquete) | Se usó Python del sistema, no el `.venv` | `.\.venv\Scripts\python.exe -m pip install -r requirements.txt` y `.\.venv\Scripts\python.exe -m src.main` |
| `activate.ps1 cannot be loaded` | ExecutionPolicy de PowerShell | `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser` o ejecutar sin `activate` (ver §6.1) |
| `AttributeError: '_Speaker' object has no attribute 'recorder'` | API loopback incorrecta (versión antigua) | Actualizar código: loopback vía `get_microphone(..., include_loopback=True)` |
| `pip` no encontrado en `.venv` | Entorno creado con uv sin pip | Usar `uv pip install -r requirements.txt` |
| Transcripción vacía | Key/región Azure incorrecta o sin audio en loopback | Verificar `.env`; reproducir audio en el dispositivo de salida por defecto |
| Error WASAPI / loopback | Permisos o dispositivo de salida ausente | Comprobar dispositivo predeterminado en Windows; reiniciar app |
| `Connection refused` Ollama | Ollama no está corriendo | `ollama serve` y `ollama pull <modelo>` |
| `AuthenticationError` Azure Foundry | Key o endpoint mal configurados | Revisar `AZURE_AI_FOUNDRY_*` en portal Azure AI |
| Playwright falla al iniciar Monica | Chromium no instalado | `playwright install chromium` |
| Monica no responde / timeout | Sesión caducada o selectores rotos | `MONICA_HEADLESS=false`, login manual, revisar `MONICA_BOT_URL` |
| UI congelada al generar respuesta | `asyncio.run()` en callback Qt | Usar `qasync` + `ensure_future` |
| Widgets no actualizan con transcripción | Callback desde hilo de audio | Conectar `pyqtSignal` en `MainWindow` |
| CRL / certificados (SDK Speech antiguo) | Versión &lt; 1.48.2 | `azure-cognitiveservices-speech>=1.48.2` en requirements |

---

## 8. Criterios de aceptación

Copiados del README §29. La entrega MVP cumple cuando todos los ítems son verdaderos.

### 8.1 Arquitectura

- [ ] Existe interfaz `LLMProvider` en `src/llm/base.py`.
- [ ] Todos los providers implementan `LLMProvider`.
- [ ] La UI nunca llama directamente a Ollama, Azure, Monica ni ningún provider concreto.
- [ ] El orquestador usa solo la interfaz `LLMProvider`.
- [ ] La factory crea providers por nombre de string.
- [ ] Cambiar `LLM_REFINER_PROVIDER` o `LLM_EXPERT_PROVIDER` en `.env` cambia el comportamiento sin tocar código.

### 8.2 Funcionalidad

- [ ] La app inicia correctamente con `python -m src.main`.
- [ ] La transcripción se muestra en tiempo real.
- [ ] El texto refinado aparece en su panel separado.
- [ ] La respuesta del Expert aparece en su panel.
- [ ] El usuario puede cambiar Refiner y Expert desde la UI en runtime.

### 8.3 Configuración

- [ ] `.env.example` incluye todas las variables documentadas.
- [ ] Modo Azure Foundry (ambos roles) funciona con endpoint y key configurados.
- [ ] Modo `local` / `local` funciona con Ollama en ejecución.

### 8.4 Seguridad

- [ ] `.env` y `web_session/` están en `.gitignore`.
- [ ] No hay API keys hardcodeadas en el código.
- [ ] El audio no se guarda en disco por defecto.

### 8.5 Pruebas

- [ ] `pytest` corre sin errores.
- [ ] La factory tiene cobertura para todos los providers.
- [ ] El orquestador tiene cobertura para flujo híbrido y cambio en runtime.
- [ ] Los providers se pueden probar con mocks sin dependencias externas.

---

## 9. Roadmap post-MVP

Referencia al README §27 — trabajo **después** de cumplir la sección 8.

| Fase | Contenido |
|------|-----------|
| **Fase 6 — Mejoras UX** | Streaming de tokens en respuesta; indicador de estado por provider; historial Q&A; exportar transcripción `.txt`; plantillas de prompts |
| **Fase 7 — Producción** | PyInstaller para Windows; logging estructurado; retry avanzado; configuración desde UI sin editar `.env` |
| **Opcional §24.5** | Fallback automático en orquestador (primary → `local`) |

### Orden histórico del README (ya cubierto por esta guía en MVP)

1. Estructura base + interfaces + factory  
2. Transcripción (WASAPI + Azure Speech)  
3. Providers LLM (todos)  
4. Orquestador + UI + qasync  
5. Pruebas unitarias  

---

## Referencias rápidas

| Recurso | Ubicación |
|---------|-----------|
| Especificación completa | [`README.md`](README.md) |
| Variables de entorno | [`.env.example`](.env.example), README §9 |
| Dependencias | [`requirements.txt`](requirements.txt) |
| Prompts para Cursor | README §28 |
| Flujo de usuario | README §23 |

---

*Última alineación: Python 3.11+, PyQt6 6.11, Azure Speech SDK ≥1.48.2, gestor uv recomendado.*
