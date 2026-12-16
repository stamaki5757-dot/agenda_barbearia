import os
import tempfile
from datetime import date
import streamlit.components.v1 as components

_HTML_CONTENT = """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {
    box-sizing: border-box;
    font-family: "Source Sans Pro", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }
  html, body {
    margin: 0;
    padding: 0;
    background: transparent;
    overflow: hidden;
  }
    label {
    display: block;
    font-size: 13px !important; /* Mantém o rótulo "Data" no tamanho padrão */
    font-weight: 400;
    line-height: 1.6;
    margin-bottom: 4px;
    color: var(--text-color, #31333F);
  }
  input[type="date"] {
    width: 100%;
    height: 38px;
    padding: 0 14px;
    font-size: 12px !important; /* Data selecionada menor (era 14px) */
    font-weight: 400;
    border-radius: 8px;
    border: 1px solid rgba(49, 51, 63, 0.2);
    background-color: var(--secondary-bg, #F0F2F6);
    color: var(--text-color, #31333F);
    outline: none;
    cursor: pointer;
    -webkit-appearance: none;
  }
  input[type="date"]::-webkit-datetime-edit,
  input[type="date"]::-webkit-datetime-edit-fields-wrapper,
  input[type="date"]::-webkit-datetime-edit-text,
  input[type="date"]::-webkit-datetime-edit-month-field,
  input[type="date"]::-webkit-datetime-edit-day-field,
  input[type="date"]::-webkit-datetime-edit-year-field {
    font-size: 12px !important; /* Força 12px nos números da data */
    font-family: "Source Sans Pro", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    padding: 0;
  }
  input[type="date"]::-webkit-calendar-picker-indicator {
    width: 16px;
    height: 16px;
    opacity: 0.75;
    cursor: pointer;
  }
  input[type="date"]:focus {
    border-color: #FF4B4B;
  }
</style>
</head>
<body>
  <label id="lbl"></label>
  <input type="date" id="dt" />

  <script>
    function sendMessageToStreamlitClient(type, data) {
      window.parent.postMessage(
        Object.assign({ isStreamlitMessage: true, type: type }, data),
        "*"
      );
    }

    const input = document.getElementById("dt");
    const label = document.getElementById("lbl");

    window.addEventListener("message", function (event) {
      if (event.data.type !== "streamlit:render") return;

      const args = event.data.args;
      const theme = event.data.theme;

      if (theme) {
        document.documentElement.style.setProperty("--text-color", theme.textColor);
        document.documentElement.style.setProperty("--secondary-bg", theme.secondaryBackgroundColor);
      }

      label.textContent = args.label || "";
      if (args.min_value) input.min = args.min_value;
      if (args.max_value) input.max = args.max_value;
      if (args.value && !input.value) {
        input.value = args.value;
      }

      /* Altura exata: 22px (label) + 4px (margem) + 38px (input) = 64px */
      sendMessageToStreamlitClient("streamlit:setFrameHeight", { height: 66 });
    });

    input.addEventListener("change", function () {
      sendMessageToStreamlitClient("streamlit:setComponentValue", {
        value: input.value
      });
    });

    sendMessageToStreamlitClient("streamlit:componentReady", { apiVersion: 1 });
  </script>
</body>
</html>
"""

_COMPONENT_DIR = os.path.join(tempfile.gettempdir(), "st_native_date_picker_v8")
os.makedirs(_COMPONENT_DIR, exist_ok=True)
_INDEX_PATH = os.path.join(_COMPONENT_DIR, "index.html")

with open(_INDEX_PATH, "w", encoding="utf-8") as f:
    f.write(_HTML_CONTENT)

_native_date_func = components.declare_component("native_date_picker_v8", path=_COMPONENT_DIR)


def native_date_input(
    label: str = "Data",
    value: date | None = None,
    min_value: date | None = None,
    max_value: date | None = None,
    key: str | None = None,
) -> date:
    if value is None:
        value = date.today()

    raw_val = _native_date_func(
        label=label,
        value=value.isoformat(),
        min_value=min_value.isoformat() if min_value else None,
        max_value=max_value.isoformat() if max_value else None,
        default=value.isoformat(),
        key=key,
    )

    if isinstance(raw_val, str) and raw_val:
        return date.fromisoformat(raw_val)
    return value
