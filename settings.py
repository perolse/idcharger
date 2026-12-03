import json


class Settings:
    """Add-on options from /data/options.json (written by the Supervisor)."""

    def __init__(self, settings_filename):
        with open(settings_filename) as settings_file:
            self.settings = json.load(settings_file)

    @property
    def host(self):
        return self.settings.get('host') or ''

    @property
    def password(self):
        return self.settings.get('password') or ''

    @property
    def mqtt_broker(self):
        return self.settings.get('mqttBroker') or ''

    @property
    def mqtt_port(self):
        return int(self.settings.get('mqttPort') or 1883)

    @property
    def mqtt_user(self):
        return self.settings.get('mqttUser') or ''

    @property
    def mqtt_password(self):
        return self.settings.get('mqttPassword') or ''
