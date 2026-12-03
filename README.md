# idcharger
Home Assistant add-on for the VW ID. Charger. It reads the currents measured by the charger's CT coils (load management / overload protection) from the charger's local API and publishes them to Home Assistant via MQTT discovery as `VW ID Charger Ct-Coil-1..3`.

## Options

- `host`: the charger's IP address or URL, e.g. `192.0.2.10` or `https://192.0.2.10`
- `password`: the charger's local password (from the sticker). Note: the charger locks the password after a few failed logins, so the add-on stops polling when the password is rejected.
- `mqttBroker`, `mqttPort`, `mqttUser`, `mqttPassword`: the MQTT broker, e.g. `core-mosquitto`, port 1883

The add-on only reads values; it never changes charger settings.
