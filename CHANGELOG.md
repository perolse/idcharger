# Changelog Home Assistant VW Id Charger addon

## 0.1.0

**New features:**

- `host` can be an IP address or a URL (https:// is added when missing)
- Sensors get state class `measurement`, a device, and an availability topic (unavailable when the charger cannot be read)
- MQTT discovery messages are retained and resent on every reconnect, so the sensors survive Home Assistant restarts
- Pinned Python 3.12 and library versions; paho-mqtt 2 callback API
- Passwords are masked in the add-on options

**Fixed bugs:**

- Login failure at start-up stopped all further attempts ("can only concatenate str (not NoneType)")
- Token refresh crashed after 2 minutes (`refresh()` called without `self`), so values stopped
- Network errors are retried with back-off (30 s up to 10 min)
- A rejected login (HTTP 4xx, a reply without token, or 3 failed replies in a row) stops polling instead of retrying, so the charger does not lock the password (PUK)
- The token is renewed after 4 minutes, and on HTTP 401/403

## 0.0.4

**New features:**

- Use of refresh token on Id charger API

**Fixed bugs:**

- None

## 0.0.3

**New features:**

- More logging added and timeout set

**Fixed bugs:**

- None

## 0.0.2

**New features:**

- Logging added

**Fixed bugs:**

- None

## 0.0.1

**New features:**

- Initial version

**Fixed bugs:**

- None
