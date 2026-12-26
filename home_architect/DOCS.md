# Home Architect

Home Architect is a local, text-first Home Assistant sidebar assistant. It connects to an Ollama server, retrieves task-relevant Home Assistant context, and answers solar, climate, and energy questions.

Version 0.2.0 joins the Home Assistant entity, device, area, and floor registries. Climate proposals prioritize real temperature and HVAC entities with known locations. A change proposal is not added to the review queue if it references an entity ID that does not exist in Home Assistant.

Version 0.2.1 requires a verified indoor temperature sensor for the upper, main, and lower floors before a three-floor mapping can enter the review queue. Equipment temperatures such as solar inverter, battery, CPU, GPU, and drive sensors are excluded. While viewing review issues, **Clear** now clears the review queue rather than chat history.

Version 0.2.2 preserves exact entity IDs even when they contain long numeric device identifiers. Climate prompts also exclude equipment-temperature entities before context is sent to the model.

Version 0.2.3 recognizes Second Floor, First Floor, and Ground as upper, main, and lower respectively. Roof, patio, garage, outdoor, and weather temperature entities are excluded from indoor mappings.

Version 0.2.4 accepts either numeric temperature sensors or verified thermostat entities that expose a numeric `current_temperature` attribute.

Version 0.3.0 raises output and memory limits (`num_predict` default 1024 / max 2048, `num_ctx` default 4096 / max 8192, `max_history_messages` default 12 / max 24, `max_context_entities` default 20 / max 40) so structured proposals do not truncate. Context selection now includes thermostat setpoints (`target_temperature`, `target_temp_low`, `target_temp_high`), `hvac_action`, `fan_mode`, `preset_mode`, and humidity; carries forward domain context on short follow-ups like `proceed`; prepends deterministic floor-temperature spread and thermostat diagnostics; and renders safe markdown without horizontal clipping.

## Setup

Configure `ollama_url` with an Ollama endpoint reachable from this App container and select a model such as `qwen3:8b`. The default assumes a resolvable host named `ollama`; replace it with the hostname or IP exposed by your Ollama App. `localhost` normally will not reach a separate App.

Home Architect does not execute changes. Configuration and automation requests are stored as pending review issues with the assistant's proposal, validated entity list, registry status, validation steps, and rollback plan.
