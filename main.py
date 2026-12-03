import json
import logging
import signal
import threading
import uuid

import paho.mqtt.client as mqtt

from idcharger import AuthError, IdCharger
from settings import Settings

OPTIONS_FILE = '/data/options.json'
STATE_TOPIC = 'vw/idcharger/ctcoil'
AVAILABILITY_TOPIC = 'vw/idcharger/status'
DISCOVERY_TOPIC = 'homeassistant/sensor/vwidcharger/ct{n}/config'
POLL_SECONDS = 10
RETRY_MIN_SECONDS = 30
RETRY_MAX_SECONDS = 600

stop_event = threading.Event()


def discovery_payload(n):
    return json.dumps({
        "name": "Ct-Coil-%d" % n,
        # unique_id kept from 0.0.x so the existing entities and their history stay
        "unique_id": "ct%d" % n,
        "device_class": "current",
        "state_class": "measurement",
        "unit_of_measurement": "A",
        "state_topic": STATE_TOPIC,
        "value_template": "{{ value_json.CT%d }}" % n,
        "availability_topic": AVAILABILITY_TOPIC,
        "device": {
            "identifiers": ["vwidcharger"],
            "name": "VW ID Charger",
            "manufacturer": "Volkswagen",
            "model": "ID. Charger",
        },
    })


class MqttPublisher:
    def __init__(self, settings):
        self.available = False
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id='VWIdCharger_' + uuid.uuid4().hex[:8])
        if settings.mqtt_user or settings.mqtt_password:
            self.client.username_pw_set(settings.mqtt_user, settings.mqtt_password)
        self.client.will_set(AVAILABILITY_TOPIC, 'offline', retain=True)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.reconnect_delay_set(min_delay=1, max_delay=60)
        logging.info("Connecting to MQTT broker %s:%s", settings.mqtt_broker, settings.mqtt_port)
        self.client.connect_async(settings.mqtt_broker, settings.mqtt_port, keepalive=60)
        self.client.loop_start()

    def _on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            logging.error("MQTT connect failed: %s", reason_code)
            return
        logging.info("Connected to MQTT broker")
        for n in (1, 2, 3):
            client.publish(DISCOVERY_TOPIC.format(n=n), discovery_payload(n), retain=True)
        client.publish(AVAILABILITY_TOPIC, 'online' if self.available else 'offline', retain=True)

    def _on_disconnect(self, client, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            logging.warning("MQTT disconnected (%s), reconnecting", reason_code)

    def set_available(self, available):
        if available != self.available:
            self.available = available
            self.client.publish(AVAILABILITY_TOPIC, 'online' if available else 'offline', retain=True)

    def send_values(self, ct):
        self.client.publish(STATE_TOPIC, json.dumps({"CT1": ct[0], "CT2": ct[1], "CT3": ct[2]}))

    def close(self):
        try:
            self.client.publish(AVAILABILITY_TOPIC, 'offline', retain=True).wait_for_publish(timeout=5)
        except Exception:
            pass
        self.client.disconnect()
        self.client.loop_stop()


def main():
    logging.basicConfig(format='%(asctime)s %(levelname)s: %(message)s',
                        datefmt='%Y-%m-%d %H:%M:%S', level=logging.INFO)
    signal.signal(signal.SIGTERM, lambda *_: stop_event.set())
    signal.signal(signal.SIGINT, lambda *_: stop_event.set())

    settings = Settings(OPTIONS_FILE)
    if not settings.host or not settings.password or not settings.mqtt_broker:
        logging.error("host, password and mqttBroker must be set in the add-on options")
        return
    charger = IdCharger(settings.host, settings.password)
    publisher = MqttPublisher(settings)

    retry = RETRY_MIN_SECONDS
    failing = False
    try:
        while not stop_event.is_set():
            try:
                ct = charger.read_ct_currents()
            except AuthError as e:
                logging.error("ID Charger login failed (%s). Polling stopped so the charger does not "
                              "lock the password. Check host and password in the add-on options, "
                              "then restart the add-on.", e)
                publisher.set_available(False)
                stop_event.wait()
                break
            except Exception as e:
                logging.warning("Could not read CT currents: %s (retry in %d s)", e, retry)
                failing = True
                publisher.set_available(False)
                stop_event.wait(retry)
                retry = min(retry * 2, RETRY_MAX_SECONDS)
                continue
            if failing or not publisher.available:
                logging.info("Reading CT currents: %.1f / %.1f / %.1f A", *ct)
            failing = False
            retry = RETRY_MIN_SECONDS
            publisher.send_values(ct)
            publisher.set_available(True)
            stop_event.wait(POLL_SECONDS)
    finally:
        publisher.close()
        charger.close()
        logging.info("Stopped")


if __name__ == '__main__':
    main()
